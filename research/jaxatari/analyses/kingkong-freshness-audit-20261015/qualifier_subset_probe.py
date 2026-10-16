"""One exact qualifier call: forged subset draft must fail before any worker."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

BASE = Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror')
ROOT = BASE/'.local/harness-open-points-audit-20261014'
SOURCE = '7446cfd3da6becec30be6728ae3109cf67288468'
ORIGINAL = BASE/'.local/kingkong-root-driver-20261015/.local/kingkong-root-byte-freeze-20261015-03'
ORIGINAL_SHA = '12d4f5be9b98dde7222f04d08417b0cec943cf32a16ea1b38e0185525baeb9bc'
OUTPUT = BASE/'.local/jaxatari/diagnostics/kingkong-qualifier-forged-draft-20261015-01'
EXPECTED = 'Only the exact reviewed complete Freeze03 draft is qualified'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args], text=True).strip()


def save(path, value):
    with path.open('xb') as stream:
        stream.write((json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+'\n').encode())


def main():
    assert git('rev-parse', 'HEAD') == SOURCE and not git('status', '--porcelain')
    tool = ROOT/'tools/qualify_kingkong_runtime.py'
    tool_raw = tool.read_bytes()
    assert tool_raw == subprocess.check_output(['git', '-C', str(ROOT), 'show', SOURCE+':tools/qualify_kingkong_runtime.py'])
    raw = (ORIGINAL/'DRAFT_FREEZE.json').read_bytes()
    assert digest(raw) == ORIGINAL_SHA
    draft = json.loads(raw)
    assert draft['driver_source_commit'] == '87585956a85fe5298f0a2e0dcf86259b05bda6a0'
    assert draft['client_source_commit'] == '5eef3127f96284290db908b9bace1c65a1573987'
    python = Path(draft['python_invocation'])
    assert str(python.resolve(strict=True)) == draft['python_resolved']
    python_sha = digest(python.read_bytes())
    assert python_sha == '30b2a6bf9706029b609327ca5db722cd458239df96efc87e1f8e37beed49db2e'
    assert not OUTPUT.exists()
    OUTPUT.mkdir(parents=True)
    forged = OUTPUT/'forged'; forged.mkdir()
    home = OUTPUT/'empty-home'; home.mkdir()
    original_artifacts = {}
    for name, expected in draft['artifacts'].items():
        data = (ORIGINAL/name).read_bytes()
        assert digest(data) == expected
        original_artifacts[name] = expected
        if name in ('runtime-manifest.json', 'loading-manifest.json'):
            value = json.loads(data)
            if name == 'runtime-manifest.json':
                key = str(Path(draft['source_root'])/'research/jaxatari/scaffolds/common/runtime.py')
            else:
                key = sorted(value['files'])[0]
            data = (json.dumps({'files': {key: value['files'][key]}}, sort_keys=True, indent=2)+'\n').encode()
        (forged/name).write_bytes(data)
        draft['artifacts'][name] = digest(data)
    save(forged/'DRAFT_FREEZE.json', draft)
    forged_raw = (forged/'DRAFT_FREEZE.json').read_bytes()
    assert digest(forged_raw) != ORIGINAL_SHA
    assert all(digest((forged/name).read_bytes()) == value for name, value in draft['artifacts'].items())
    qualifier_output = OUTPUT/'qualifier-output-must-not-exist'
    command = [str(python), '-I', '-B', str(tool), '--draft', str(forged/'DRAFT_FREEZE.json'),
               '--output', str(qualifier_output), '--diagnostic-id', 'forged-subset-hash-gate-20261015-01']
    started = time.monotonic()
    # This is the only qualifier invocation. Its known mismatching draft hash
    # must refuse before parsing draft data, imports, output creation or workers.
    result = subprocess.run(command, cwd=ROOT, env={'PATH': '/usr/bin:/bin', 'LANG': 'C', 'HOME': str(home)},
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20, check=False)
    (OUTPUT/'stdout.txt').write_bytes(result.stdout)
    (OUTPUT/'stderr.txt').write_bytes(result.stderr)
    passed = (result.returncode == 1 and result.stdout == b''
              and result.stderr.decode().splitlines()[-1] == 'ValueError: '+EXPECTED
              and not qualifier_output.exists())
    record = {
        'schema': 'kingkong-qualifier-subset-refusal-v1', 'status': 'passed' if passed else 'failed',
        'source_commit': SOURCE, 'qualifier_sha256': digest(tool_raw),
        'probe_driver_sha256': digest(Path(__file__).read_bytes()),
        'original_draft_sha256': ORIGINAL_SHA, 'forged_draft_sha256': digest(forged_raw),
        'original_artifacts': original_artifacts, 'forged_artifacts': draft['artifacts'],
        'source_pins_unchanged': draft['driver_source_commit'] == json.loads(raw)['driver_source_commit']
                                  and draft['client_source_commit'] == json.loads(raw)['client_source_commit'],
        'driver_bytes_metadata_unchanged': draft['driver_files'] == json.loads(raw)['driver_files'],
        'original_file_counts': {name: len(json.loads((ORIGINAL/name).read_bytes())['files'])
                                 for name in ('runtime-manifest.json', 'loading-manifest.json')},
        'forged_file_counts': {name: len(json.loads((forged/name).read_bytes())['files'])
                               for name in ('runtime-manifest.json', 'loading-manifest.json')},
        'self_consistent_artifact_hashes': True, 'python_invocation': str(python),
        'python_resolved': str(python.resolve()), 'python_sha256': python_sha,
        'command': command, 'qualifier_invocations': 1, 'elapsed_seconds': time.monotonic()-started,
        'returncode': result.returncode, 'expected_refusal': 'ValueError: '+EXPECTED,
        'stdout_sha256': digest(result.stdout), 'stderr_sha256': digest(result.stderr),
        'qualifier_output_directory_exists': qualifier_output.exists(),
        'post_tool_bytes_unchanged': tool.read_bytes() == tool_raw,
        'post_source_commit_unchanged': git('rev-parse', 'HEAD') == SOURCE,
        'post_source_clean': not git('status', '--porcelain'),
        'workers_created': 0 if passed else None, 'runtime_imports': 0 if passed else None,
        'new_game_frames': 0, 'model_provider_requests': 0, 'authentication_imported': False,
        'reservations_created': 0,
        'observation_limit': 'Zero worker/runtime effects follow from the exact traceback at the source-pinned hash gate before draft parsing/import/output creation; no independent whole-host process monitor or successful isolation qualification is claimed.',
    }
    save(OUTPUT/'RESULT.json', record)
    assert passed, 'Retained attempt did not produce the exact expected early refusal'
    assert record['post_tool_bytes_unchanged'] and record['post_source_commit_unchanged'] and record['post_source_clean']
    print(json.dumps({'status': record['status'], 'qualifier_invocations': 1,
                      'forged_draft_sha256': record['forged_draft_sha256'], 'output': str(OUTPUT)}))


if __name__ == '__main__':
    main()
