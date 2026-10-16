"""Root-only one-shot Slot4 terminal annotation; inert until explicitly invoked.

Failed Slot4 has no final starts; final charge0 is not a score or imputation.
No allocation, source/runtime change, Auth, CLI, model or game API. Full original
Registry bytes and a durable exclusive intent precede the single CAS replace.
"""
import argparse
import copy
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

ROOT = Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror')
REGISTRY = ROOT / '.local/jaxatari/run-registry.json'
LOCK = REGISTRY.with_name('run-registry.lock')
LOCK_IDENTITY = (16777233, 256448974)
BEFORE_SHA = '7a236b6f44c78031ca46a852eea48f37f78fda24c40773018562c630ac40a9fd'
RUN_ID = 'kingkong-journal-v3-b2-journal-20261016-01'
SLOT = 'B2.journal_instruction'
HELPER_ORIGIN_SHA = 'a9f387c596273318a1c1fe5c39b81af53013b436bf2532fe101953257cbe8529'

def require(ok, message):
    if not ok: raise ValueError(message)
def sha(raw): return hashlib.sha256(raw).hexdigest()
def encode(value): return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False) + '\n').encode()
def safe_read(path):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path, 'Canonical input path required')
    require(stat.S_ISREG(path.lstat().st_mode), 'Regular input file required')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        before = os.fstat(fd)
        with os.fdopen(fd, 'rb', closefd=False) as stream: raw = stream.read()
        after = path.stat()
        require((before.st_dev, before.st_ino) == (after.st_dev, after.st_ino), 'Input replaced while reading')
        return raw
    finally: os.close(fd)
def save_new(path, raw):
    with Path(path).open('xb') as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
def sync_dir(path):
    fd = os.open(path, os.O_RDONLY)
    try: os.fsync(fd)
    finally: os.close(fd)

def atomic_registry_replace(path, temporary, before_sha, after):
    """Existing owned-temp/fsync/replace/readback convention; original error kept.

    An error at or after replace is not proof that allocation did not happen.
    This helper deliberately never deletes retained temporary/effect evidence.
    """
    attempted = False
    try:
        save_new(temporary, after)
        require(sha(safe_read(path)) == before_sha, 'Registry changed before replace')
        attempted = True
        os.replace(temporary, path)
        sync_dir(Path(path).parent)
        require(safe_read(path) == after, 'Registry readback differs')
    except BaseException as original:
        original.allocation_effect_state = 'unknown_after_replace_attempt' if attempted else 'replace_not_attempted'
        original.add_note('Allocation effect: ' + original.allocation_effect_state + '; no automatic retry or unused/refund inference')
        raise


def validate_acceptance(raw):
    acceptance = json.loads(raw)
    require(acceptance.get('schema') == 'root-journal-v3-slot04-terminal-acceptance-v1', 'Root terminal acceptance schema differs')
    require(acceptance.get('run_id') == RUN_ID and acceptance.get('learner_slot') == SLOT, 'Slot identity differs')
    require(acceptance.get('registry_before_sha256') == BEFORE_SHA and acceptance.get('registry_status') == 'failed', 'Terminal/CAS decision differs')
    terminal = acceptance['terminal']
    accounting = terminal['accounting']
    require(set(accounting) == {'learning', 'final'}, 'Separate learning/final accounting required')
    fields = {'charged_native_frames', 'observed_native_frames', 'completed_native_frames', 'uncertain_native_frames_upper_bound'}
    for phase, frames in (('learning', 49222), ('final', 0)):
        values = accounting[phase]
        require(set(values) == fields and all(type(value) is int and value >= 0 for value in values.values()), 'Typed terminal frame accounting required')
        require(all(values[key] == frames for key in fields - {'uncertain_native_frames_upper_bound'}) and values['uncertain_native_frames_upper_bound'] == 0, 'Actual Slot4 accounting differs')
    artifacts = terminal['artifacts']
    require(isinstance(artifacts, list) and artifacts, 'Root terminal artifact pointers required')
    for item in artifacts:
        require(isinstance(item, dict) and set(item) == {'path', 'sha256'}, 'Exact passive artifact reference required')
        require(isinstance(item['path'], str) and Path(item['path']).is_absolute() and isinstance(item['sha256'], str) and len(item['sha256']) == 64 and all(c in '0123456789abcdef' for c in item['sha256']), 'Invalid terminal artifact pointer')
    # Root has verified the evidence. This bookkeeping component does not open
    # artifact bodies, read Auth, infer provider usage or re-execute their tests.
    return {'accounting': accounting, 'artifacts': artifacts}


def annotate(args):
    require(len(args.acceptance_sha256) == 64 and all(c in '0123456789abcdef' for c in args.acceptance_sha256), 'Explicit Root acceptance SHA required')
    acceptance_path = args.acceptance
    acceptance_raw = safe_read(acceptance_path)
    require(sha(acceptance_raw) == args.acceptance_sha256, 'Root acceptance bytes differ')
    terminal = validate_acceptance(acceptance_raw)
    own = Path(__file__).resolve(strict=True)
    own_raw = safe_read(own)
    output = args.evidence_dir
    require(output.is_absolute() and output.parent.resolve(strict=True) == output.parent, 'Canonical existing evidence parent required')
    require(not output.exists(), 'Retained annotation attempt; no automatic retry')
    require(LOCK.resolve(strict=True) == LOCK and (LOCK.stat().st_dev, LOCK.stat().st_ino) == LOCK_IDENTITY, 'Existing Registry lock identity differs')
    output.mkdir(exist_ok=False)
    lock_fd = os.open(LOCK, os.O_RDONLY | os.O_NOFOLLOW)
    primary = None
    effect = 'replace_not_attempted'
    def check_inputs():
        require(safe_read(acceptance_path) == acceptance_raw and safe_read(own) == own_raw, 'Reviewed annotation input/source changed')
        require(LOCK.resolve(strict=True) == LOCK and (LOCK.stat().st_dev, LOCK.stat().st_ino) == LOCK_IDENTITY, 'Existing Registry lock changed')
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        require(stat.S_ISREG(os.fstat(lock_fd).st_mode) and (os.fstat(lock_fd).st_dev, os.fstat(lock_fd).st_ino) == LOCK_IDENTITY, 'Opened Registry lock differs')
        check_inputs()
        before = safe_read(REGISTRY)
        require(sha(before) == BEFORE_SHA, 'Registry terminal annotation CAS differs')
        registry = json.loads(before)
        require(len(registry['runs']) == 155 and RUN_ID in registry['runs'], 'Existing155-row Registry/Slot4 required')
        require(type(registry['next_seed']) is int and registry['next_seed'] == 100001818, 'Namespace cursor differs')
        row = registry['runs'][RUN_ID]
        require(row.get('learner_slot') == SLOT and row.get('status') != 'failed' and 'terminal' not in row, 'Slot identity differs or already annotated')
        after = copy.deepcopy(registry)
        after['runs'][RUN_ID]['status'] = 'failed'
        after['runs'][RUN_ID]['terminal'] = {**terminal,
            'root_acceptance': {'path': str(acceptance_path), 'sha256': args.acceptance_sha256}}
        require({k:v for k,v in after.items() if k != 'runs'} == {k:v for k,v in registry.items() if k != 'runs'}, 'Namespace/cursor/other top-level metadata changed')
        require({k:v for k,v in after['runs'].items() if k != RUN_ID} == {k:v for k,v in registry['runs'].items() if k != RUN_ID}, 'Another Registry row changed')
        require({k:v for k,v in after['runs'][RUN_ID].items() if k not in ('status','terminal')} == {k:v for k,v in row.items() if k != 'status'}, 'Historical Slot4 allocation fields changed')
        after_raw = encode(after)
        save_new(output/'REGISTRY_BEFORE.json', before)
        require(safe_read(output/'REGISTRY_BEFORE.json') == before, 'Complete retained Beforebuffer readback differs')
        intent = {'schema':'root-journal-v3-slot04-terminal-intent-v1','run_id':RUN_ID,'learner_slot':SLOT,
            'at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'registry_before_sha256':BEFORE_SHA,'intended_registry_after_sha256':sha(after_raw),
            'retained_before_path':str(output/'REGISTRY_BEFORE.json'),
            'root_acceptance':{'path':str(acceptance_path),'sha256':args.acceptance_sha256},
            'mutator_sha256':sha(own_raw),'unchanged_other_rows':154,'next_seed_unchanged':100001818,
            'models':0,'auth':0,'frames':0,'new_allocations':0}
        save_new(output/'INTENT.json', encode(intent))
        sync_dir(output)
        check_inputs()
        effect = 'unknown_after_replace_attempt'
        atomic_registry_replace(REGISTRY, REGISTRY.with_name('run-registry.slot04-terminal-20261016.tmp'), BEFORE_SHA, after_raw)
        check_inputs()
        receipt = {'schema':'root-journal-v3-slot04-terminal-annotation-v1','run_id':RUN_ID,'learner_slot':SLOT,
            'status':'failed','registry_before_sha256':BEFORE_SHA,'registry_after_sha256':sha(after_raw),
            'root_acceptance':{'path':str(acceptance_path),'sha256':args.acceptance_sha256},
            'unchanged_other_rows':154,'namespace_and_cursor_unchanged':True,'new_allocations':0,
            'mutator_sha256':sha(own_raw),'frames':0,'models':0,'auth':0}
        receipt_raw = encode(receipt)
        save_new(output/'RECEIPT.json', receipt_raw)
        sync_dir(output)
        require(safe_read(output/'RECEIPT.json') == receipt_raw, 'Annotation receipt readback differs')
        effect = 'annotation-confirmed-in-this-process'
    except BaseException as original:
        primary = original
        effect = getattr(original, 'allocation_effect_state', effect)
        original.add_note('Terminal annotation effect: '+effect+'; retained evidence forbids automatic retry')
        try: print(json.dumps({'annotation_effect_state':effect,'error_class':type(original).__name__,'automatic_retry':False}),file=sys.stderr)
        except BaseException as reporting: original.add_note('Additional failure-report error: '+type(reporting).__name__)
        raise
    finally:
        errors = []
        for close in (lambda:fcntl.flock(lock_fd,fcntl.LOCK_UN),lambda:os.close(lock_fd)):
            try: close()
            except BaseException as cleanup: errors.append(cleanup)
        if errors:
            if primary is not None:
                for error in errors: primary.add_note('Additional lock cleanup: '+type(error).__name__)
            else:
                error = errors[0]
                error.add_note('Terminal annotation may already be present; reconcile retained Before/Intent/Receipt, no automatic retry')
                raise error
    try: print(json.dumps(receipt,sort_keys=True))
    except BaseException as reporting:
        reporting.add_note('Terminal annotation may already be present; retained receipt is not an automatic retry permit')
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--acceptance',type=Path,required=True)
    parser.add_argument('--acceptance-sha256',required=True)
    parser.add_argument('--evidence-dir',type=Path,required=True)
    annotate(parser.parse_args())
