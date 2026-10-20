"""Explicit private Pi-v2 metadata quota; no SDK-session capacity claim."""
import hashlib
import json
from pathlib import Path
import shutil

REVISION='foundry-pi-events-v2.1'
ADAPTER_REVISION='foundry-pi-adapter-event-v2.1'
FIELDS=('pi_event_revision','pi_event_contract','pi_event_contract_sha256')

def identity(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def profile(log_bytes=64*1024**2,event_slots=None,streams=16):
    event_slots=log_bytes//16384 if event_slots is None else event_slots
    if type(log_bytes) is not int or not 3*16384<=log_bytes<=1024**3 or type(event_slots) is not int or not 3<=event_slots<=log_bytes//16384 or type(streams) is not int or not 1<=streams<=64:
        raise ValueError('Explicit bounded Pi event quota required')
    return dict(schema='foundry-pi-event-storage-v1',log_bytes=log_bytes,event_slots=event_slots,streams=streams,max_event_bytes=16384,control_bytes=65536,
                archive_reserve_bytes=(log_bytes*9+7)//8+1024**2,admission='nonrefundable-worst-case-event-slots',
                reopen='orderly-closed-writer-only-crash-owner-unknown-refused',scope='metadata-only-SDK-session-tool-output-and-other-run-storage-excluded')

def validate(config):
    selected=config.get('pi_event_contract')
    if selected is None:
        if any(config.get(k) is not None for k in FIELDS) or config.get('pi_adapter_revision')==ADAPTER_REVISION:raise ValueError('Incomplete explicit Pi event selection')
        return
    if config.get('learner_backend')!='pi' or selected!=profile(selected.get('log_bytes'),selected.get('event_slots'),selected.get('streams')) or config.get('pi_event_revision')!=REVISION or config.get('pi_adapter_revision')!=ADAPTER_REVISION or config.get('pi_event_contract_sha256')!=identity(selected):raise ValueError('Pi event profile/revision identity changed')

def preflight(config):
    validate(config);selected=config.get('pi_event_contract')
    if selected is None:return None
    private=Path(config['private_dir'])
    if private.resolve()!=private or private.is_symlink():raise ValueError('Canonical private Pi telemetry authority required')
    if (private/'pi-events-v2').exists():raise ValueError('Fresh supervisor may not reuse private Pi telemetry')
    existing=private
    while not existing.exists():existing=existing.parent
    required=selected['log_bytes']+selected['control_bytes']+selected['archive_reserve_bytes']
    free=shutil.disk_usage(existing).free
    if free<required:raise ValueError('Insufficient current Pi metadata/archive headroom')
    return dict(required_free_bytes=required,observed_free_bytes=free,exclusive_host_reservation=False)
