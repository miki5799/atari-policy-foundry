"""Centrally generated durable storage capacities for positive frame budgets.

These are independent binding quotas, not a promise to execute the entire frame
budget for arbitrary payloads. Historical configs are never upgraded implicitly.
"""
import hashlib
import json
from pathlib import Path
import shutil
import zlib

MiB=1024**2
GiB=1024**3
PREFIX=b'foundry-zlib-json-v1\0'

class StorageQuotaError(ValueError):
    pass

def profile(frames):
    if type(frames) is not int or frames <= 0:
        raise ValueError('Positive native-frame budget required')
    pilot=frames<=100_000
    scale=max(1,(frames+999_999)//1_000_000)
    return dict(schema='foundry-bounded-storage-v1',learning_frame_ceiling=frames,
                history_bytes=512*MiB if pilot else 4*GiB*scale,
                history_rows=frames+4096,history_branches=4096,
                receipt_bytes=GiB if pilot else 4*GiB*scale,receipts=frames+16384,
                request_raw_bytes=300_000,response_raw_bytes=300*MiB,
                checkpoint_bytes=512*MiB,ledger_reservations=frames,
                database_bytes=3*GiB if pilot else 12*GiB*scale)

def validate(config,frames):
    selected = (search_baseline_profile(frames)
                if isinstance(config, dict) and config.get('resource_profile') == 'search-baseline-pilot-v1'
                else profile(frames))
    if config != selected:
        raise ValueError('Storage contract differs from the selected bounded revision')
    return config

def identity(config):
    return hashlib.sha256(json.dumps(config,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def encode(value,raw_limit):
    raw=json.dumps(value,sort_keys=False,separators=(',',':'),allow_nan=False).encode()
    if len(raw)>raw_limit:
        raise StorageQuotaError('durable record exceeds declared uncompressed limit')
    return PREFIX+zlib.compress(raw)

def decode(value):
    # Existing uncompressed receipt rows remain readable in their original
    # revision. A new storage contract still requires its own checkpoint schema.
    if isinstance(value,bytes):
        if not value.startswith(PREFIX):raise ValueError('Unknown durable receipt encoding')
        return json.loads(zlib.decompress(value[len(PREFIX):]))
    return json.loads(value)

def encoded_bound(raw_bytes):
    # Conservative bound for the selected default zlib encoder, including header.
    # Larger than compressBound's default deflate overhead; no compression ratio
    # assumption is used for admission of an in-flight response.
    return raw_bytes+raw_bytes//8+raw_bytes//64+64+len(PREFIX)

def database_size(private):
    private=Path(private)
    return sum(path.stat().st_size for name in ('public-history.sqlite','budget-ledger.sqlite')
               for suffix in ('','-journal','-wal','-shm')
               if (path:=private/(name+suffix)).is_file())

def ensure_database_capacity(private,config,*,startup=False):
    reserve=config['checkpoint_bytes']+encoded_bound(config['response_raw_bytes'])+64*MiB
    if database_size(private)+reserve>config['database_bytes']:
        raise StorageQuotaError('declared physical broker database quota reached')
    required=config['database_bytes']+reserve if startup else reserve
    existing=Path(private)
    while not existing.exists():existing=existing.parent
    if shutil.disk_usage(existing).free<required:
        raise StorageQuotaError('insufficient free disk for declared broker database reserve')


def search_baseline_profile(frames):
    """Explicit current-search byte quotas, from paper source 393103ab.

    Default historical quotas and the 200K frame/count ceilings are unchanged.
    """
    if type(frames) is not int or frames != 200_000:
        raise ValueError('Search-baseline pilot storage requires exactly200000 frames')
    selected = profile(frames)
    selected.update(resource_profile='search-baseline-pilot-v1',
                    history_bytes=512*MiB, receipt_bytes=GiB, database_bytes=3*GiB)
    return selected
