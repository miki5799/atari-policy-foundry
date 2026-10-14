import sys, json, hashlib, subprocess, importlib.metadata
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'source'))
from arcade.object_env import ArtifactEnvironment
from arcade.measure import load_policy
policy_path=root/'source/envs/kangaroo/policies/router.py'
sha=hashlib.sha256(policy_path.read_bytes()).hexdigest()
assert sha=='19ce99093bd0cdd09164c7aab09cc5310264d56d364dfc3d9713b154e185d930'
manifest={'scope':'Viewing replay of consumed seed 1000; no fresh evaluation or policy adaptation','source_commit':'0d95aafc3ed415c65057d0b72097d030ef4105ae','policy_sha256':sha,'seed':1000,'frameskip':4,'sticky':0.25,'status':'reserved-before-execution','packages':{p:importlib.metadata.version(p) for p in ['ale-py','gymnasium','ocatari','numpy']}}
manifest['source_hashes']={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (root/'source').rglob('*.py')}
(root/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
_,factory=load_policy(policy_path)
policy=factory(); policy.reset()
frames=0; total=0
with ArtifactEnvironment('kangaroo',seed=1000) as env:
    obs=env.reset(seed=1000)
    backend=env._ObjectEnvironmentBase__backend
    native=backend._env
    ale=native.unwrapped.ale
    rgb=ale.getScreenRGB(); h,w=rgb.shape[:2]
    enc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','60','-i','-','-vf','scale=640:840:flags=neighbor','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(root/'kangaroo-30600.mp4')],stdin=subprocess.PIPE)
    original_step=native.step
    def capture(action):
        global frames
        result=original_step(action)
        enc.stdin.write(ale.getScreenRGB().tobytes()); frames+=1
        return result
    native.step=capture
    try:
        for step in range(1,20001):
            trans=env.step(policy.act(obs)); total+=trans.reward; obs=trans.observation
            if step%1000==0: print(f'{step} decisions, score {total}',flush=True)
            if trans.terminated or trans.truncated: break
    finally:
        enc.stdin.close(); assert enc.wait()==0
    manifest.update(status='completed',score=total,decisions=step,native_frames=frames,terminated=trans.terminated,truncated=trans.truncated,duration_seconds=frames/60)
(root/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({k:v for k,v in manifest.items() if k!='source_hashes'}),flush=True)
