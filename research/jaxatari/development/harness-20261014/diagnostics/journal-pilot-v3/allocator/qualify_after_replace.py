"""Exactly one isolated ToyJSON effect-after-replace error case. No production reads."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile

HERE = Path(__file__).resolve().parent
source = HERE / 'reserve_six.py'
source_raw = source.read_bytes()
spec = importlib.util.spec_from_file_location('six_slot_mutator_component', source)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

with tempfile.TemporaryDirectory(prefix='journal-mutator-toy-', dir='/private/tmp') as directory:
    root = Path(directory)
    target, temporary = root / 'toy-registry.json', root / 'toy-registry.tmp'
    before = b'{"toy_generation":1}\n'
    after = b'{"toy_generation":2}\n'
    target.write_bytes(before)
    original = OSError('synthetic directory fsync failure after replace')
    replaced, sync_calls = [], []
    actual_replace = module.os.replace
    def replace(src, dst):
        assert Path(src) == temporary and Path(dst) == target
        actual_replace(src, dst)
        replaced.append(True)
    def fail_sync(path):
        assert Path(path) == root
        sync_calls.append(True)
        raise original
    module.os.replace = replace
    module.sync_dir = fail_sync
    caught = None
    try:
        try: module.atomic_registry_replace(target, temporary, hashlib.sha256(before).hexdigest(), after)
        except OSError as error: caught = error
    finally: module.os.replace = actual_replace
    assert caught is original and len(replaced) == len(sync_calls) == 1
    assert target.read_bytes() == after and not temporary.exists()
    assert caught.allocation_effect_state == 'unknown_after_replace_attempt'
    result = {'schema':'single-after-replace-toy-fault-v1','passed':True,'cases':1,
        'mutator_sha256':hashlib.sha256(source_raw).hexdigest(), 'actual_replace_calls':1,
        'injected_directory_sync_failure':True,'original_exception_preserved':True,
        'effect_state':caught.allocation_effect_state,'toy_target_has_after_bytes':True,
        'production_registry_reads':0,'production_registry_writes':0,'models':0,'auth':0,'game_frames':0,
        'scope':'Only atomic replacement helper with private ToyJSON; no whole allocator/Main/EX-CAS qualification.'}
    print(json.dumps(result,sort_keys=True))
