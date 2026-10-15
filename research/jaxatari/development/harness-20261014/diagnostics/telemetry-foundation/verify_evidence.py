"""Verify curated input bytes and their committed source pins; run no tests."""
import hashlib
import json
from pathlib import Path
import subprocess

BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[3]
sha=lambda raw:hashlib.sha256(raw).hexdigest()


def main():
    raw=(BASE/'evidence/manifest.json').read_bytes();manifest=json.loads(raw)
    expected=set(manifest['files'])|{'manifest.json'}
    if {p.name for p in (BASE/'evidence').iterdir()}!=expected:raise ValueError('Evidence file set changed')
    checked_sources=0
    for name,entry in manifest['files'].items():
        raw=(BASE/'evidence'/name).read_bytes()
        if sha(raw)!=entry['sha256'] or len(raw)!=entry['bytes']:raise ValueError('Evidence bytes changed')
        record=json.loads(raw)
        if record.get('schema')!='a32-foundation-telemetry-qualification-v1':continue
        for relative,expected_sha in record['source_hashes'].items():
            source=subprocess.check_output(['git','-C',str(ROOT),'show',record['source_commit']+':'+relative])
            if sha(source)!=expected_sha:raise ValueError('Historical source pin changed')
            checked_sources+=1
        if record['status']!='passed' or any(record[key]!=0 for key in ('actual_game_frames','real_model_requests','external_provider_requests','auth_imports','actual_reservations')):
            raise ValueError('Qualification scope/status changed')
    print(json.dumps({'evidence_files':len(expected),'historical_source_files_verified':checked_sources,
        'manifest_sha256':sha((BASE/'evidence/manifest.json').read_bytes()),'qualification_rerun':False}))


if __name__=='__main__':main()
