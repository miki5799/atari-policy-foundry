"""0-frame byte recheck, reusing qualified static loading closure without imports.

No scanner/otool, Runtime/JAX import, simulator, auth, registry or reservation.
Only known stdlib source from exact pinned Git bytes is executed here.
"""
import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import types

MIRROR = Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror')
SOURCE = MIRROR/'.local/harness-game-checkpoint-20261016'
SOURCE_COMMIT = '7252985f8f1aefed375e8a0d30fd37a66ad246f0'
HELPER_ROOT = MIRROR/'.local/kingkong-root-driver-20261015'
HELPER_COMMIT = '87585956a85fe5298f0a2e0dcf86259b05bda6a0'
OLD = HELPER_ROOT/'.local/kingkong-root-byte-freeze-20261015-03'
OUTPUT = MIRROR/'.local/jaxatari/diagnostics/harness-seaquest-checkpoint-20261016/freeze01'
RELATIVE = Path('research/jaxatari/scaffolds/game_checkpoint_checks')
HELPER_RELATIVE = Path('research/jaxatari/diagnostics/kingkong_variation/loading_closure.py')
PINS = {'DRAFT_FREEZE.json':'12d4f5be9b98dde7222f04d08417b0cec943cf32a16ea1b38e0185525baeb9bc',
 'loading-manifest.json':'e61a87a5a9efb07f793d85033342039e4d88768d962367d57a90cdbba1399eac',
 'loading-scan-input.json':'ffc5afd1a1821cbac69b7b5e17ee9f197eb320a661cee1607577baca3680653b',
 'static-macho.json':'bf87f7a5f80ab196afbdb90d972006a0c83b7a5de31aa052459d6c3f5f4187f7',
 'runtime-manifest.json':'be450dd008104168087cba470843ef6110a3d2fe8c1e9b88891cd61761707112'}


def sha(data): return hashlib.sha256(data).hexdigest()
def encoded(value): return json.dumps(value,sort_keys=True,indent=2,allow_nan=False).encode()+b'\n'
def git(root,*args): return subprocess.check_output(['git','-C',str(root),*args])
def need(condition,message):
    if not condition: raise ValueError(message)
def save(path,value):
    with Path(path).open('xb') as stream: stream.write(encoded(value))
def exact_source(root,commit):
    need(git(root,'rev-parse','HEAD').decode().strip()==commit,'Source HEAD changed')
    need(not git(root,'status','--porcelain').strip(),'Source worktree not clean')
def pinned_code(root,commit,relative):
    raw=(root/relative).read_bytes()
    need(raw==git(root,'show',commit+':'+str(relative)),'Source code not exact committed bytes')
    return raw

def load_exact(name,path,raw):
    module=types.ModuleType(name);module.__file__=str(path)
    exec(compile(raw,str(path),'exec'),module.__dict__)
    return module


def run():
    exact_source(SOURCE,SOURCE_COMMIT)
    helper_bytes=pinned_code(HELPER_ROOT,HELPER_COMMIT,HELPER_RELATIVE)
    probe_bytes=pinned_code(SOURCE,SOURCE_COMMIT,RELATIVE/'probe.py')
    # The two exact stdlib-only modules are inspected/pinned before execution.
    helper=load_exact('qualified_loading_byte_helper',HELPER_ROOT/HELPER_RELATIVE,helper_bytes)
    probe=load_exact('pinned_scripted_probe_metadata',SOURCE/RELATIVE/'probe.py',probe_bytes)
    original_bytes={name:(OLD/name).read_bytes() for name in PINS}
    need(all(sha(original_bytes[n])==h for n,h in PINS.items()),'Reused input bytes changed')
    parsed={name:json.loads(raw) for name,raw in original_bytes.items()}
    draft,loading,snapshot,static=(parsed[n] for n in ('DRAFT_FREEZE.json','loading-manifest.json','loading-scan-input.json','static-macho.json'))
    need(draft['artifacts']=={n:PINS[n] for n in ('runtime-manifest.json','loading-manifest.json','loading-scan-input.json','static-macho.json')},'Draft artifact pins differ')
    need(draft['driver_source_commit']==HELPER_COMMIT,'Wrong reused driver source')
    need(static['status']=='resolved-static-load-command-closure' and static['architecture']=='arm64','Wrong static loading scope')
    need(not any(static.get(n) for n in ('snapshot_mismatches','unresolved_dependencies','unexpanded_rpaths','tool_or_parser_errors')),'Incomplete historical static closure')
    need(static['snapshot_sha256']==PINS['loading-scan-input.json'],'Static record/snapshot identity mismatch')
    need(len(static['external_files'])==7 and len(static['external_load_paths'])==7,'Unexpected external loading scope')
    sources=probe.source_files()
    for relative,expected in sources.items():
        need(sha(pinned_code(SOURCE,SOURCE_COMMIT,Path(relative)))==expected,'Uncommitted source closure member')
    source_files={str(SOURCE/p):h for p,h in sources.items()}
    native=MIRROR/'.local/jaxatari/upstream/src/jaxatari/games/jax_seaquest.py'
    need(str(native.resolve(strict=True)) in snapshot['files'],'Seaquest missing from full selected upstream snapshot')
    native_expected=snapshot['files'][str(native.resolve(strict=True))]
    invocation=Path(draft['python_invocation'])
    need(invocation==MIRROR/'.local/jaxatari/venv/bin/python','Wrong venv invocation')
    python=invocation.resolve(strict=True)
    need(str(python)==draft['python_resolved'] and str(python)==snapshot['python'],'Python resolve identity changed')
    config=invocation.parent.parent/'pyvenv.cfg'
    config_bytes=config.read_bytes()
    OUTPUT.mkdir(parents=True,exist_ok=False)
    result={'status':'failed','source_commit':SOURCE_COMMIT,'started_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'actual_game_frames':0,'actual_resets':0,'runtime_or_jax_imports':0,'models':0,'auth_imports':0,'reservations':0,
            'static_rescan_performed':False,'source_of_static_evidence':PINS,'phase':'before-recheck'}
    primary=None
    try:
        def verify_all():
            exact_source(SOURCE,SOURCE_COMMIT)
            need(pinned_code(HELPER_ROOT,HELPER_COMMIT,HELPER_RELATIVE)==helper_bytes,'Qualified helper changed')
            need(pinned_code(SOURCE,SOURCE_COMMIT,RELATIVE/'probe.py')==probe_bytes,'Probe code changed')
            for n,raw in original_bytes.items(): need((OLD/n).read_bytes()==raw,'Reused metadata input changed')
            need(config.read_bytes()==config_bytes,'Venv configuration changed')
            need(invocation.resolve(strict=True)==python,'Venv binary invocation alias changed')
            # Exact qualified raw-directory-alias helper; full four-tree byte and
            # identity comparison, including current file set, not just old rows.
            helper.verify_manifest(loading)
            current={}
            for root in snapshot['roots']:
                for item in sorted(Path(root).rglob('*')):
                    if item.is_file():
                        resolved=item.resolve(strict=True)
                        current[str(resolved)]=helper.file_sha(resolved)
            current[str(python)]=helper.file_sha(python)
            need(current==snapshot['files'],'Loading resolved file set or bytes changed')
            for p,h in static['external_files'].items(): need(helper.file_sha(Path(p))==h,'External canonical library changed')
            for p,row in static['external_load_paths'].items():
                need(str(Path(p).resolve(strict=True))==row['resolved'],'Actual external loader alias target changed')
                need(helper.file_sha(Path(p).resolve(strict=True))==row['sha256'],'Actual external loader path bytes changed')
            for relative,h in sources.items():
                need(helper.file_sha(SOURCE/relative)==h,'Probe/Common/public source changed')
            need(helper.file_sha(native)==native_expected,'Actual Seaquest source changed')
            return {'selected_resolved_files':len(current),'selected_bytes':sum(Path(p).stat().st_size for p in current),
                'four_trees':loading['trees'],'directory_aliases':loading['directory_aliases'],
                'external_files':len(static['external_files']),'actual_external_load_paths':len(static['external_load_paths']),
                'source_files':len(sources),'same_resolved_set_and_bytes':True}
        before=verify_all();result['before']=before;result['phase']='constructing-freeze'
        reused=OUTPUT/'reused';reused.mkdir()
        for name,raw in original_bytes.items():
            with (reused/name).open('xb') as stream:stream.write(raw)
        helper_pin={'path':str(HELPER_ROOT/HELPER_RELATIVE),'sha256':sha(helper_bytes),'source_commit':HELPER_COMMIT}
        source_manifest={'source_root':str(SOURCE),'source_commit':SOURCE_COMMIT,'code_revision':'27e9056',
            'runtime_base':'c0866fcca6bcabd02beb4e2d51c352d170c278cc','source_files':sources,
            'historical_evidence':'1883dd4 is historical; current7252985 includes reviewed27e reporting guards',
            'actual_seaquest_source':{'path':str(native),'sha256':native_expected},'qualified_loading_helper':helper_pin}
        save(OUTPUT/'source-manifest.json',source_manifest)
        input_pins={'reused_inputs':{name:{'path':str(OLD/name),'sha256':h} for name,h in PINS.items()},
            'source_probe':{'path':str(SOURCE/RELATIVE/'probe.py'),'sha256':sha(probe_bytes),'source_commit':SOURCE_COMMIT},
            'qualified_loading_helper':helper_pin,'venv_configuration':{'path':str(config),'sha256':sha(config_bytes)},
            'python_invocation':str(invocation),'python_resolved':str(python)}
        save(OUTPUT/'INPUT_PINS.json',input_pins)
        files=dict(snapshot['files']);files.update(static['external_files'])
        files.update({p:r['sha256'] for p,r in static['external_load_paths'].items()});files.update(source_files)
        files[str(native)]=native_expected;files[str(config)]=sha(config_bytes)
        files[str(HELPER_ROOT/HELPER_RELATIVE)]=sha(helper_bytes)
        for name,h in PINS.items():files[str(OLD/name)]=h;files[str(reused/name)]=h
        for name in ('source-manifest.json','INPUT_PINS.json'):files[str(OUTPUT/name)]=helper.file_sha(OUTPUT/name)
        save(OUTPUT/'FILE_INVENTORY.json',{'files':files,'number_of_paths':len(files),'deduplication':'by exact absolute path; distinct actual loader aliases retained'})
        files[str(OUTPUT/'FILE_INVENTORY.json')]=helper.file_sha(OUTPUT/'FILE_INVENTORY.json')
        freeze={'schema':'scripted-checkpoint-runtime-bytefreeze-v1','execution_scope':probe.SCHEMA,'status':'byte-frozen-unreserved',
            'source_commit':SOURCE_COMMIT,'source_files':sources,'source_root':str(SOURCE),
            'python_invocation':str(invocation),'python_resolved':str(python),'python_binary_sha256':snapshot['files'][str(python)],
            'installation_root':draft['installation_root'],
            'files':[{'path':p,'sha256':h} for p,h in sorted(files.items())],
            'loading_closure':{'manifest_path':str(reused/'loading-manifest.json'),'manifest_sha256':PINS['loading-manifest.json'],
                'helper':helper_pin,'revision':loading['loading_closure_revision'],'trees':loading['trees'],'directory_aliases':loading['directory_aliases']},
            'external_library_closure':{'record_path':str(reused/'static-macho.json'),'record_sha256':PINS['static-macho.json'],
                'external_files':static['external_files'],'external_load_paths':static['external_load_paths']},
            'limits':['Complete current file-set/byte comparison within the four chosen trees and declared raw directory alias targets only.',
                'Static selected-arm64 LC_LOAD closure reused from qualified KingKongFreeze03; no new Mach-O scan, live load or OS qualification.',
                'Computed dlopen, OS/system library/dyld images and all unselected host files remain outside this closure.',
                'Original venv path is invoked without resolve; resolved binary and pyvenv.cfg are separately bound.',
                'No Runtime/JAX import, simulator reset/step, model/auth/CLI, reservation, authority or execution permission is created.',
                'Root must verify alias targets and full selected file set again at its before-arm gate; frozen bytes alone are not a directory-set or alias-target gate.']}
        result['phase']='after-recheck';after=verify_all();result['after']=after
        need(before==after,'Before/after file-set or byte snapshot differs')
        for p,h in files.items():need(helper.file_sha(Path(p).resolve(strict=True))==h,'Final frozen member changed')
        save(OUTPUT/'runtime-freeze.json',freeze)
        result.update(status='byte-frozen-unreserved',phase='complete',runtime_freeze_sha256=helper.file_sha(OUTPUT/'runtime-freeze.json'),
            frozen_paths=len(files),files_inventory_sha256=helper.file_sha(OUTPUT/'FILE_INVENTORY.json'),
            source_unchanged_before_after=True,known_limits=freeze['limits'])
        exact_source(SOURCE,SOURCE_COMMIT)
        print(json.dumps({'status':result['status'],'frozen_paths':len(files),'runtime_freeze_sha256':result['runtime_freeze_sha256']}))
    except BaseException as error:
        primary=error;result['error']={'type':type(error).__name__,'message':str(error)};raise
    finally:
        result['finished_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
        try:save(OUTPUT/'BYTE_RECHECK.json',result)
        except BaseException as reporting:
            if primary is not None:primary.add_note('Freeze reporting failed:'+type(reporting).__name__)
            else:raise


if __name__=='__main__':run()
