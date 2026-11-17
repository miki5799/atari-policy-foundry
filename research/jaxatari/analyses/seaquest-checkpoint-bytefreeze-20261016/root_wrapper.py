"""Source-bound Root gate for unchanged725 scripted probe. Stdlib only.

No allocator/auth/model/Runtime imports. --execute requires immutable Rootintent
and Rootclaim plus binding and consumes a durable O_EXCL attempt before run.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time
import types

MIRROR=Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror')
SOURCE=MIRROR/'.local/harness-game-checkpoint-20261016'
SOURCE_COMMIT='7252985f8f1aefed375e8a0d30fd37a66ad246f0'
PROBE=SOURCE/'research/jaxatari/scaffolds/game_checkpoint_checks/probe.py'
HELPER_ROOT=MIRROR/'.local/kingkong-root-driver-20261015'
HELPER_COMMIT='87585956a85fe5298f0a2e0dcf86259b05bda6a0'
HELPER=HELPER_ROOT/'research/jaxatari/diagnostics/kingkong_variation/loading_closure.py'
FREEZE=MIRROR/'.local/jaxatari/diagnostics/harness-seaquest-checkpoint-20261016/freeze01/runtime-freeze.json'
FREEZE_SHA='b8771eb4f9f572a4184c56a3f971e57990647783137b8ac883f3469312d976e0'
IDENTIFIER='harness-seaquest-checkpoint-20261016'
SELF=Path(__file__).absolute()
SELF_ROOT=SELF.parents[4]


def need(value,message):
    if not value:raise ValueError(message)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(root,*args):return subprocess.check_output(['git','-C',str(root),*args])
def regular_bytes(path,limit=32*1024**2):
    path=Path(path);need(path.is_absolute(),'Absolute regular input required')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        before=os.fstat(fd);need(stat.S_ISREG(before.st_mode) and before.st_size<=limit,'Input is nonregular or oversized')
        chunks=[];count=0
        while block:=os.read(fd,65536):
            chunks.append(block);count+=len(block);need(count<=limit,'Input exceeds byte ceiling')
        after=os.fstat(fd)
        fields=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
        need(fields(before)==fields(after)==fields(path.stat()) and count==after.st_size,'Input changed while reading')
        return b''.join(chunks)
    finally:os.close(fd)
def sealed_json(item):
    raw=regular_bytes(item['path']);need(sha(raw)==item['sha256'],'Sealed JSON bytes changed')
    return json.loads(raw)
def exact_code(root,commit,path):
    need(isinstance(commit,str) and len(commit)==40 and all(c in '0123456789abcdef' for c in commit),'Full immutable Git commit required')
    raw=regular_bytes(path,2*1024**2)
    need(raw==git(root,'show',commit+':'+str(path.relative_to(root))),'Code differs from pinned Git bytes')
    return raw
def module(name,path,raw):
    result=types.ModuleType(name);result.__file__=str(path)
    exec(compile(raw,str(path),'exec'),result.__dict__);return result

def components(wrapper_commit):
    own=exact_code(SELF_ROOT,wrapper_commit,SELF)
    need(git(SOURCE,'rev-parse','HEAD').decode().strip()==SOURCE_COMMIT,'Probe source HEAD changed')
    need(not git(SOURCE,'status','--porcelain').strip(),'Probe source not clean')
    probe_raw=exact_code(SOURCE,SOURCE_COMMIT,PROBE)
    helper_raw=exact_code(HELPER_ROOT,HELPER_COMMIT,HELPER)
    freeze=sealed_json({'path':str(FREEZE),'sha256':FREEZE_SHA})
    probe=module('exact_scripted_probe',PROBE,probe_raw)
    helper=module('exact_qualified_loading_helper',HELPER,helper_raw)
    need(freeze['execution_scope']==probe.SCHEMA and freeze['source_commit']==SOURCE_COMMIT,'Freeze/probe scope differs')
    identity={'wrapper':{'path':str(SELF),'source_commit':wrapper_commit,'sha256':sha(own)},
        'probe':{'path':str(PROBE),'source_commit':SOURCE_COMMIT,'sha256':sha(probe_raw)},
        'loading_helper':{'path':str(HELPER),'source_commit':HELPER_COMMIT,'sha256':sha(helper_raw)},
        'runtime_freeze':{'path':str(FREEZE),'sha256':FREEZE_SHA}}
    return probe,helper,freeze,identity


def full_gate(probe,helper,freeze,identity):
    # Bind sources and parse/hash the very same buffers on every call.
    for key,root,path in (('wrapper',SELF_ROOT,SELF),('probe',SOURCE,PROBE),('loading_helper',HELPER_ROOT,HELPER)):
        item=identity[key];need(sha(exact_code(root,item['source_commit'],path))==item['sha256'],'Gate source changed')
    need(git(SOURCE,'rev-parse','HEAD').decode().strip()==SOURCE_COMMIT and not git(SOURCE,'status','--porcelain').strip(),'Gate probe source no longer clean/pinned')
    need(sealed_json(identity['runtime_freeze'])==freeze,'Freeze changed')
    loading=sealed_json({'path':freeze['loading_closure']['manifest_path'],'sha256':freeze['loading_closure']['manifest_sha256']})
    static=sealed_json({'path':freeze['external_library_closure']['record_path'],'sha256':freeze['external_library_closure']['record_sha256']})
    snapshot_path=Path(freeze['loading_closure']['manifest_path']).with_name('loading-scan-input.json')
    pins={r['path']:r['sha256'] for r in freeze['files']}
    snapshot=sealed_json({'path':str(snapshot_path),'sha256':pins[str(snapshot_path)]})
    need(static['snapshot_sha256']==pins[str(snapshot_path)] and static['architecture']=='arm64' and
         static['status']=='resolved-static-load-command-closure','Wrong static snapshot/architecture/scope')
    need(not any(static.get(k) for k in ('snapshot_mismatches','unresolved_dependencies','unexpanded_rpaths','tool_or_parser_errors')),'Static closure incomplete')
    need(static['external_files']==freeze['external_library_closure']['external_files'] and
         static['external_load_paths']==freeze['external_library_closure']['external_load_paths'],'External closure maps differ')
    need(len(static['external_files'])==7 and len(static['external_load_paths'])==7,'External scope changed')
    helper.verify_manifest(loading)
    current={}
    for root in snapshot['roots']:
        for item in sorted(Path(root).rglob('*')):
            if item.is_file():current[str(item.resolve(strict=True))]=helper.file_sha(item.resolve(strict=True))
    current[snapshot['python']]=helper.file_sha(Path(snapshot['python']))
    need(current==snapshot['files'],'Selected resolved file set/bytes changed')
    for path,expected in static['external_files'].items():need(helper.file_sha(path)==expected,'External canonical bytes changed')
    for path,row in static['external_load_paths'].items():
        need(str(Path(path).resolve(strict=True))==row['resolved'] and helper.file_sha(Path(path).resolve(strict=True))==row['sha256'],'External actual loader target/bytes changed')
    need(probe.source_files()==freeze['source_files'],'Probe/Common/public source set changed')
    invocation=Path(freeze['python_invocation']);need(str(invocation.resolve(strict=True))==freeze['python_resolved'],'Venv invocation alias changed')
    need(helper.file_sha(invocation.resolve(strict=True))==freeze['python_binary_sha256'],'Python binary changed')
    config=invocation.parent.parent/'pyvenv.cfg';need(helper.file_sha(config)==pins[str(config)],'Venv configuration changed')
    # Includes actual Seaquest, source/manifest bytes and every selected file;
    # this is additional to the whole-tree/alias-target checks above.
    for path,expected in pins.items():need(helper.file_sha(Path(path).resolve(strict=True))==expected,'Frozen file bytes changed')
    return {'status':'passed','at_unix':time.time(),'resolved_files':len(current),'frozen_paths':len(pins),
            'external_files':7,'external_load_paths':7,'runtime_imports':0,'gameframes':0}


def validate_claim(claim_item,binding_item,binding,identity):
    claim=sealed_json(claim_item)
    need(claim.get('schema')=='scripted-seaquest-root-claim-v1' and claim.get('execution_authorized') is True and claim.get('no_retry') is True,'Exact no-retry Rootclaim required')
    for key in ('wrapper','probe','loading_helper','runtime_freeze'):need(claim.get(key)==identity[key],'Claim identity differs:'+key)
    need(claim.get('binding')==binding_item,'Claim binding differs')
    need(claim.get('diagnostic_id')==binding.get('diagnostic_id')==IDENTIFIER,'Claim/binding ID differs')
    need(claim.get('source_commit')==binding['source_commit']==SOURCE_COMMIT,'Claim source differs')
    need(claim.get('output_root')==binding['output_root'],'Claim output differs')
    intent=sealed_json(claim['root_intent'])
    need(intent.get('schema')=='scripted-seaquest-root-intent-v1','Rootintent schema required')
    need('binding' not in intent and 'binding_sha256' not in intent,'Rootintent must not create binding hash cycle')
    for key in ('diagnostic_id','source_commit','output_root','runtime_freeze'):
        need(intent.get(key)==claim.get(key),'Intent/claim differs:'+key)
    output=Path(binding['output_root']).resolve()
    for item in (claim_item,claim['root_intent']):
        need(not Path(item['path']).resolve(strict=True).is_relative_to(output),'Authority must remain outside probe output')
    return claim


def validate_binding_identity(binding,identity,freeze):
    need(binding.get('runtime_freeze')==identity['runtime_freeze'],'Binding must select exact reviewed freeze')
    need(binding.get('diagnostic_id')==IDENTIFIER,'Binding diagnostic ID required')
    for key in ('source_commit','source_files','python_invocation','python_binary_sha256','installation_root'):
        need(binding.get(key)==freeze[key],'Binding/freeze identity differs:'+key)


def exclusive_json(path,value):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    try:
        raw=json.dumps(value,sort_keys=True,allow_nan=False).encode()+b'\n'
        with os.fdopen(fd,'wb',closefd=False) as stream:stream.write(raw);stream.flush();os.fsync(fd)
    finally:os.close(fd)
    directory=os.open(path.parent,os.O_RDONLY)
    try:os.fsync(directory)
    finally:os.close(directory)


def execute(probe,binding,claim_item,identity,gate):
    output=Path(binding['output_root'])
    attempt=output.with_name(output.name+'.attempt.json')
    report=output.with_name(output.name+'.wrapper-report.json')
    need(not os.path.lexists(output) and not os.path.lexists(report),'Retained output/report already exists; no retry')
    # Durable exclusive receipt is never deleted, including partial-write/error.
    exclusive_json(attempt,{'schema':'scripted-seaquest-exclusive-root-attempt-v1','claim':claim_item,
        'identity':identity,'output_root':str(output),'pid':os.getpid(),'started_at_unix':time.time(),'no_retry':True})
    result={'status':'failed','claim':claim_item,'attempt_path':str(attempt),'gates':[],'identity':identity}
    original=probe.run_arm;primary=None
    def guarded(*args,**kwargs):
        before=gate();result['gates'].append({'phase':'before-arm','arm':args[1],'receipt':before})
        return original(*args,**kwargs)
    probe.run_arm=guarded
    try:
        value=probe.run_probe(binding)
        result.update(status='completed',probe_status=value['status'])
    except BaseException as error:
        primary=error;result['primary_error']={'type':type(error).__name__,'message':str(error)[:500]};raise
    finally:
        probe.run_arm=original
        post_error=None
        try:result['gates'].append({'phase':'after-run','receipt':gate()})
        except BaseException as error:
            post_error=error;result['status']='postcheck_failed';result['postcheck_error']={'type':type(error).__name__,'message':str(error)[:500]}
            if primary is not None:primary.add_note('Wrapper postcheck failed:'+type(error).__name__)
        result['finished_at_unix']=time.time()
        try:exclusive_json(report,result)
        except BaseException as error:
            if primary is not None:primary.add_note('Wrapper reporting failed:'+type(error).__name__)
            elif post_error is not None:post_error.add_note('Wrapper reporting failed:'+type(error).__name__)
            else:raise
        if primary is None and post_error is not None:raise post_error
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--wrapper-source-commit',required=True)
    parser.add_argument('--binding',type=Path,required=True);parser.add_argument('--binding-sha256',required=True)
    choice=parser.add_mutually_exclusive_group(required=True);choice.add_argument('--check',action='store_true');choice.add_argument('--execute',action='store_true')
    parser.add_argument('--root-claim',type=Path);parser.add_argument('--root-claim-sha256')
    args=parser.parse_args()
    probe,helper,freeze,identity=components(args.wrapper_source_commit)
    binding_item={'path':str(args.binding),'sha256':args.binding_sha256}
    binding=probe.check_binding(args.binding,args.binding_sha256)
    validate_binding_identity(binding,identity,freeze)
    if args.check:
        print(json.dumps({'status':'readonly-check-passed','gate':full_gate(probe,helper,freeze,identity)}));return
    need(args.root_claim is not None and args.root_claim_sha256,'Rootclaim path and digest required')
    claim_item={'path':str(args.root_claim),'sha256':args.root_claim_sha256}
    validate_claim(claim_item,binding_item,binding,identity)
    def gate():
        # Authority files remain immutable across both arms and the final check;
        # no allocator/registry write and no new authority is created here.
        need(sealed_json(binding_item)==binding,'Binding changed after preflight')
        validate_claim(claim_item,binding_item,binding,identity)
        return full_gate(probe,helper,freeze,identity)
    result=execute(probe,binding,claim_item,identity,gate)
    print(json.dumps({'status':result['status'],'before_arm_gates':sum(x['phase']=='before-arm' for x in result['gates'])}))


if __name__=='__main__':main()
