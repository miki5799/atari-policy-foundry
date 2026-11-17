"""Hash-only curation verifier; no native/SDK/runtime/model execution."""
import hashlib
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]


def sha(data):return hashlib.sha256(data).hexdigest()


def main():
    manifest_path=HERE/'evidence-manifest.json';manifest_data=manifest_path.read_bytes();manifest=json.loads(manifest_data)
    checked=0;historical=0
    for relative,expected in manifest['files'].items():
        data=(HERE/relative).read_bytes()
        if sha(data)!=expected:raise ValueError('Curated evidence bytes changed')
        record=json.loads(data);checked+=1
        for path,identity in record.get('source_hashes',{}).items():
            data=subprocess.check_output(['git','-C',str(ROOT),'show',record['source_commit']+':'+path])
            if sha(data)!=identity:raise ValueError('Historical source hash differs')
            historical+=1
        for name,identity in record.get('preserved_source_hashes',{}).items():
            path='research/jaxatari/scaffolds/common/'+name
            data=subprocess.check_output(['git','-C',str(ROOT),'show',record['source_commit']+':'+path])
            if sha(data)!=identity:raise ValueError('Preserved source hash differs')
            historical+=1
    print(json.dumps({'curated_files_verified':checked,'historical_source_hashes_verified':historical,
        'manifest_sha256':sha(manifest_data),'native_probes_repeated':0,'game_frames':0}))


if __name__=='__main__':main()
