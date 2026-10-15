"""Read/hash portable records and historical Git objects; no runtime or probe."""
import hashlib
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]


def sha(data):return hashlib.sha256(data).hexdigest()


def verify():
    manifest=json.loads((HERE/'evidence/manifest.json').read_bytes())
    for name,item in manifest['files'].items():
        data=(HERE/'evidence'/name).read_bytes()
        if len(data)!=item['bytes'] or sha(data)!=item['sha256']:raise ValueError('Portable record changed: '+name)
    for name in ('deadline-qualification.json','startup-qualification.json'):
        record=json.loads((HERE/'evidence'/name).read_bytes())
        if record['status']!='passed' or record['final_source_commit']!=record['source_commit'] or record['tracked_source_clean'] is not True:
            raise ValueError('Qualification did not retain a clean exact source')
        for path,expected in record['source_files'].items():
            data=subprocess.check_output(['git','-C',str(ROOT),'show',record['source_commit']+':'+path])
            if sha(data)!=expected:raise ValueError('Historical qualification source changed')
    for name,expected in manifest['unchanged_foundation_files'].items():
        data=subprocess.check_output(['git','-C',str(ROOT),'show',manifest['source_lineage']['foundation']+':'+name])
        if sha(data)!=expected or sha((ROOT/name).read_bytes())!=expected:raise ValueError('Foundation runtime changed')
    return {'status':'passed','portable_files':len(manifest['files']),
            'unchanged_foundation_files':len(manifest['unchanged_foundation_files']),
            'qualification_repeated':False,'actual_native_game_frames':0,'model_requests':0}


if __name__=='__main__':print(json.dumps(verify()))
