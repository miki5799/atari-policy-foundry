"""Optional own-run capability packaging; initially empty, no game knowledge.

Registration/packing reads learner-owned source/data without executing it. Packed
source executes only as the submitted Policy inside the ordinary policy worker.
No artifact label independently proves discovery, correctness or learning value.
"""
import ast
import hashlib
import json
from pathlib import Path
import re

REVISION='a3.2-own-capabilities.1'
MARKER='# OWN_CAPABILITY_BUNDLE_V1\n'
MAX_POLICY_BYTES=200_000


def sha(data):return hashlib.sha256(data).hexdigest()


def json_data(value):
    encoded=json.dumps(value,allow_nan=False,sort_keys=True,separators=(',',':')).encode()
    if len(encoded)>MAX_POLICY_BYTES:raise ValueError('Own capability data exceeds policy size ceiling')
    return json.loads(encoded),sha(encoded)


def version(record):
    fields={key:record[key] for key in ('name','source_sha256','data_sha256','max_decisions')}
    return record['name']+'-'+sha(json.dumps(fields,sort_keys=True,separators=(',',':')).encode())[:20]


def validate_records(manifest,definitions,owner_run_id):
    if set(manifest)!={'revision','owner_run_id','capabilities'} or manifest['revision']!=REVISION or manifest['owner_run_id']!=owner_run_id:
        raise ValueError('Own-run capability manifest identity mismatch')
    records=manifest['capabilities']
    if not isinstance(records,list) or set(definitions)!={r['version'] for r in records} or len(definitions)!=len(records):
        raise ValueError('Distinct selected capability versions required')
    for record in records:
        if set(record)!={'name','version','source_file','source_sha256','data','data_sha256','max_decisions','evidence'}:
            raise ValueError('Capability record fields mismatch')
        if not isinstance(record['name'],str) or not re.fullmatch('[a-z][a-z0-9_]{0,47}',record['name']):raise ValueError('Simple capability name required')
        if type(record['max_decisions']) is not int or record['max_decisions']<=0:raise ValueError('Positive activation decision bound required')
        if not isinstance(record['evidence'],list) or any(not isinstance(x,str) for x in record['evidence']):raise ValueError('Optional evidence references must be strings')
        source=definitions[record['version']]
        if not isinstance(source,str) or sha(source.encode())!=record['source_sha256']:raise ValueError('Capability source identity changed')
        data,data_hash=json_data(record['data'])
        if data!=record['data'] or data_hash!=record['data_sha256'] or version(record)!=record['version']:
            raise ValueError('Capability data/version identity changed')
        if record['source_file']!=record['version']+'.py':raise ValueError('Capability version file identity changed')
    return manifest


RUNTIME_SOURCE=r'''
import copy as _cap_copy
import sys as _cap_sys
import types as _cap_types

class CapabilitySet:
    """One episode's own controller state; no environment or simulator handle."""
    def __init__(self, manifest, definitions):
        self.manifest=_cap_copy.deepcopy(manifest)
        self.definitions=dict(definitions)
        self.records={r['version']:r for r in self.manifest['capabilities']}
        self.reset()
    def reset(self):
        self.active=None;self.driver=None;self.calls=0;self.activation=0
        self.state='idle';self.reason='reset'
    def activate(self, version, observation):
        if self.driver is not None:raise ValueError('Deactivate or finish current capability before switching')
        record=self.records[version]
        self.activation+=1;self.active=version;self.calls=0
        self.state='activating';self.reason='activation_requested';self.driver=None
        try:
            module=_cap_types.ModuleType('own_capability_'+version.replace('-','_'))
            _cap_sys.modules[module.__name__]=module
            exec(self.definitions[version],module.__dict__)
            driver=module.__dict__['Capability'](_cap_copy.deepcopy(record['data']))
            for name in ('reset','act','can_start','finished'):
                if not callable(getattr(driver,name,None)):raise ValueError('Capability needs reset/act/can_start/finished')
            driver.reset()
            eligible=driver.can_start(_cap_copy.deepcopy(observation))
            if type(eligible) is not bool:raise ValueError('can_start must return bool')
        except BaseException:
            self.deactivate('activation_error');raise
        self.driver=driver if eligible else None
        self.state='active' if eligible else 'rejected'
        self.reason='activated' if eligible else 'precondition_false'
        return self.status()
    def deactivate(self, reason='explicit'):
        if not isinstance(reason,str):raise ValueError('Deactivation reason must be text')
        self.driver=None;self.state='inactive';self.reason=reason
        return self.status()
    def observe(self, observation):
        if self.driver is not None:
            try:
                done=self.driver.finished(_cap_copy.deepcopy(observation))
                if type(done) is not bool:raise ValueError('finished must return bool')
            except BaseException:
                self.deactivate('postcondition_error');raise
            if done:self.deactivate('observed_postcondition')
            elif self.calls>=self.records[self.active]['max_decisions']:self.deactivate('activation_decision_bound')
        return self.status()
    def act(self, observation):
        self.observe(observation)
        if self.driver is None:return None
        try:
            action=self.driver.act(_cap_copy.deepcopy(observation))
            if type(action) is not int or not 0<=action<18:raise ValueError('Capability action must be0..17')
        except BaseException:
            self.deactivate('action_error');raise
        self.calls+=1
        return action
    def status(self):
        record=self.records.get(self.active)
        return {'version':self.active,'activation':self.activation,'state':self.state,'reason':self.reason,
                'decisions':self.calls,'source_sha256':record['source_sha256'] if record else None,
                'data_sha256':record['data_sha256'] if record else None}

def own_capabilities():
    return CapabilitySet(_CAPABILITY_BUNDLE,_CAPABILITY_DEFINITIONS)
'''


def render(manifest,definitions,entry):
    validate_records(manifest,definitions,manifest['owner_run_id'])
    if not isinstance(entry,str) or not entry.strip():raise ValueError('Own policy entry source required')
    source=(MARKER+'_CAPABILITY_BUNDLE = '+repr(manifest)+'\n_CAPABILITY_DEFINITIONS = '+repr(definitions)+
            '\n_CAPABILITY_ENTRY = '+repr(entry)+'\n'+RUNTIME_SOURCE+'\nexec(_CAPABILITY_ENTRY,globals())\n')
    if len(source.encode())>MAX_POLICY_BYTES:raise ValueError('Packed policy exceeds existing200KB policy limit')
    return source


def inspect_packed(source,owner_run_id):
    """Static reconstruction only; never exec/eval learner source."""
    if not source.startswith(MARKER):return None
    tree=ast.parse(source)
    fields={}
    for node in tree.body[:3]:
        if not isinstance(node,ast.Assign) or len(node.targets)!=1 or not isinstance(node.targets[0],ast.Name):raise ValueError('Canonical own-capability bundle required')
        fields[node.targets[0].id]=ast.literal_eval(node.value)
    if set(fields)!={'_CAPABILITY_BUNDLE','_CAPABILITY_DEFINITIONS','_CAPABILITY_ENTRY'}:raise ValueError('Packed policy envelope mismatch')
    manifest=fields['_CAPABILITY_BUNDLE'];definitions=fields['_CAPABILITY_DEFINITIONS'];entry=fields['_CAPABILITY_ENTRY']
    validate_records(manifest,definitions,owner_run_id)
    if source!=render(manifest,definitions,entry):raise ValueError('Packed policy bytes differ from the declared canonical bundle')
    return {'revision':REVISION,'owner_run_id':owner_run_id,'manifest':manifest,
            'policy_entry_sha256':sha(entry.encode()),'packed_policy_sha256':sha(source.encode()),
            'runtime_sha256':sha(RUNTIME_SOURCE.encode()),'provenance':'Declared own-run source/data; no independent authorship or skill-success proof'}


class Registry:
    def __init__(self,directory='.'):
        self.directory=Path(directory).resolve();self.path=self.directory/'capabilities.json'
        if self.path.is_symlink():raise ValueError('Capability manifest may not be aliased')
        self.manifest=json.loads(self.path.read_text())
        self.owner_run_id=self.manifest['owner_run_id']
        self._definitions()  # Validate all existing versions without executing any.
    def _definitions(self):
        definitions={}
        for record in self.manifest['capabilities']:
            path=self.directory/record['source_file']
            if path.parent!=self.directory or path.is_symlink():raise ValueError('Own capability source must be a local regular version file')
            definitions[record['version']]=path.read_text()
        validate_records(self.manifest,definitions,self.owner_run_id)
        return definitions
    def register(self,name,source,*,data=None,max_decisions,evidence=()):
        data,data_hash=json_data(data)
        record={'name':name,'source_sha256':sha(source.encode()),'data':data,'data_sha256':data_hash,
                'max_decisions':max_decisions,'evidence':list(evidence)}
        record['version']=version(record);record['source_file']=record['version']+'.py'
        selected={'revision':REVISION,'owner_run_id':self.owner_run_id,'capabilities':[record]}
        validate_records(selected,{record['version']:source},self.owner_run_id)
        definitions=self._definitions();previous=[r for r in self.manifest['capabilities'] if r['version']==record['version']]
        if previous:
            if previous!=[record]:raise ValueError('Existing capability version metadata differs')
            return record['version']
        path=self.directory/record['source_file']
        with path.open('x') as stream:stream.write(source)
        new={**self.manifest,'capabilities':[*self.manifest['capabilities'],record]}
        temp=self.path.with_suffix('.json.tmp')
        if temp.exists():raise ValueError('Unfinished registry write requires inspection')
        with temp.open('x') as stream:json.dump(new,stream,allow_nan=False,indent=2)
        temp.replace(self.path);self.manifest=new
        return record['version']
    def pack(self,entry_source,*,versions=None):
        definitions=self._definitions()
        selected=list(definitions) if versions is None else list(versions)
        if len(set(selected))!=len(selected) or any(v not in definitions for v in selected):raise ValueError('Select distinct registered own versions')
        records={r['version']:r for r in self.manifest['capabilities']}
        manifest={**self.manifest,'capabilities':[records[v] for v in selected]}
        source=render(manifest,{v:definitions[v] for v in selected},entry_source)
        return source,inspect_packed(source,self.owner_run_id)
