"""Portable retained byte/Git checks only; no repeated probe or dependency scan."""
import gzip
import hashlib
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]


def sha(data):return hashlib.sha256(data).hexdigest()
def git(ref,path):return subprocess.check_output(['git','-C',str(ROOT),'show',ref+':'+path])


def verify():
    manifest=json.loads((HERE/'manifest.json').read_bytes());raw={}
    for name,item in manifest['files'].items():
        path=HERE/name;assert not path.is_symlink();data=path.read_bytes()
        assert sha(data)==item['sha256'] and len(data)==item['bytes']
        if 'original_sha256' in item:
            original=gzip.decompress(data) if item['encoding']=='gzip' else data
            assert sha(original)==item['original_sha256'] and len(original)==item['original_bytes']
            raw[item['original_name']]=original
    draft=json.loads(raw['DRAFT_FREEZE.json']);post=json.loads(raw['POSTCHECK.json'])
    result=json.loads((HERE/'RESULT.json').read_bytes())
    assert draft['status']=='draft-unreserved' and sha(raw['DRAFT_FREEZE.json'])==result['draft_sha256']==post['draft_sha256']
    assert draft['driver_source_commit']==result['root_source_commit']
    assert draft['client_source_commit']==result['client_source_commit']
    for name,expected in draft['artifacts'].items():assert sha(raw[name])==expected
    for name,expected in draft['driver_files'].items():
        relative=str(Path(name).relative_to(result['root_checkout']))
        assert sha(git(draft['driver_source_commit'],relative))==expected
    comparison=json.loads((HERE/'SOURCE_COMPARISON.json').read_bytes())
    for name,expected in comparison['foundation_file_sha256'].items():
        for ref in (comparison['foundation_commit'],result['client_source_commit'],result['root_source_commit']):
            assert sha(git(ref,name))==expected
    for item in post['source_checks'].values():assert item['clean'] and not item['status_porcelain']
    assert post['source_checks']['root']['head']==result['root_source_commit']
    assert post['source_checks']['client']['head']==result['client_source_commit']
    macho=json.loads(raw['static-macho.json'])
    assert macho['status']=='resolved-static-load-command-closure'
    assert all(not macho[key] for key in ('snapshot_mismatches','unresolved_dependencies','unexpanded_rpaths','tool_or_parser_errors'))
    assert all(result[key]==0 for key in ('actual_native_game_frames','actual_native_resets','toy_frames','runtime_or_jax_imports','worker_or_cli_executions','provider_model_or_auth_actions','real_reservations'))
    print(json.dumps({'status':'retained-byte-checks-passed','records':len(manifest['files']),
                      'foundation_files':len(comparison['foundation_file_sha256']),
                      'new_scan_or_probe':False,'actual_native_game_frames':0}))


if __name__=='__main__':verify()
