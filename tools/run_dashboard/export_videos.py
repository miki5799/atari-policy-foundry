#!/usr/bin/env python3
"""Resumable offline final viewing export. Never writes to a run or trains a policy."""
from __future__ import annotations
import argparse, fcntl, functools, gzip, hashlib, importlib.metadata, importlib.util, json, os, pathlib, re, signal, subprocess, sys, time

HERE = pathlib.Path(__file__).resolve().parent

def default_repo():
    common = subprocess.check_output(['git', '-C', str(HERE), 'rev-parse', '--git-common-dir'], text=True).strip()
    return (HERE / common).resolve().parent

def default_media(repo):
    return pathlib.Path(repo).resolve().parent / 'dashboard-atari-learner/.local/videos'

@functools.lru_cache(maxsize=4)
def storage_runtime(repo):
    """Use the same hash-pinned read resolver as supported local starts."""
    common = pathlib.Path(subprocess.check_output(['git', '-C', str(repo), 'rev-parse', '--path-format=absolute', '--git-common-dir'], text=True).strip()).resolve()
    if common.name != '.git': raise ValueError('Conventional shared Git installation required')
    root = common.parent
    routing = json.loads((root/'.local/jaxatari/run-storage-routing.json').read_text())
    library = root/'.local/jaxatari/run-storage-runtime/run_storage.py'
    if hashlib.sha256(library.read_bytes()).hexdigest() != routing.get('storage_runtime_sha256'):
        raise ValueError('Installed storage resolver differs from its routing hash')
    spec = importlib.util.spec_from_file_location('video_run_storage', library)
    module = importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    # The shared installation was established above. This private module copy
    # avoids repeating Git subprocesses for every runtime-manifest input.
    module.install_root = lambda repository=None: root
    return module

def input_path(path, repo=None):
    path = pathlib.Path(path)
    if repo is not None: return storage_runtime(str(pathlib.Path(repo).resolve())).resolve_path(path, repository=repo)
    return path if path.is_file() else path.with_name(path.name+'.gz')

def input_exists(path, repo):
    try: return input_path(path, repo).exists()
    except FileNotFoundError: return False

def resolve_entry(entry, repo):
    """Keep the media manifest immutable and resolve its exact catalog owner."""
    storage = storage_runtime(str(pathlib.Path(repo).resolve()))
    root = storage.install_root(repo)
    index = json.loads((root/'.runs/index.json').read_text())
    if index.get('schema') != 'foundry-run-index-v1': raise ValueError('Unsupported shared run catalog')
    original = entry['root']
    matches = [row for section in ('records', 'technical_packages') for row in index.get(section, [])
               if original in (row.get('path'), row.get('original_path'), row.get('current_path'), *row.get('original_paths', []))]
    if len(matches) != 1: raise ValueError('Viewing input has no unique catalog owner')
    row = matches[0]
    if not row.get('available') or not row.get('current_path'): raise ValueError('Viewing input is reserved, absent or deleted')
    if row.get('run_id') and entry.get('run_id') not in (row['run_id'], row.get('catalog_id')):
        raise ValueError('Viewing run identity differs from its catalog owner')
    current = input_path(row['current_path'], root)
    if not current.is_dir(): raise ValueError('Catalog viewing input is not a run directory')
    return {**entry, 'root': str(current), '_catalog_result': row.get('result_path')}

def sha(path, repo=None):
    actual = input_path(path, repo)
    with (gzip.open if actual.suffix == '.gz' else open)(actual, 'rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def read(path, repo=None):
    actual = input_path(path, repo)
    with (gzip.open if actual.suffix == '.gz' else open)(actual, 'rt') as stream:
        return json.load(stream)

def write(path, value):
    path=pathlib.Path(path); temporary=path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value,indent=2)+'\n');os.replace(temporary,path)

def upper_middle(episodes):
    rows=[e for e in episodes if isinstance(e.get('return'),(int,float)) and e.get('seed') is not None and e.get('status') not in ('failed','running')]
    if not rows: raise ValueError('No complete individual final episodes')
    return sorted(rows,key=lambda e:(e['return'],e['seed']))[len(rows)//2]

def source_snapshot(repo, commit):
    if not re.fullmatch(r"[0-9a-f]{40}",str(commit)): raise ValueError('Invalid retained evaluator commit')
    target=repo/'.local/run-dashboard-media/sources'/commit
    files=subprocess.check_output(['git','-C',str(repo),'ls-tree','-r','--name-only',commit,'research/jaxatari'],text=True).splitlines()
    files=[n for n in files if (n.endswith('.py') and ('/scaffolds/common/' in n or len(pathlib.Path(n).parts)==3)) or (n.endswith('.json') and '/scaffolds/' in n)]
    if not files: raise ValueError('Retained evaluator Git source unavailable')
    for name in files:
        blob=subprocess.check_output(['git','-C',str(repo),'show',commit+':'+name])
        path=target/name
        if path.exists():
            if path.is_symlink() or path.read_bytes()!=blob: raise ValueError('Observer source snapshot changed')
        else:
            path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(blob)
    return target

def validate_ocatari(entry, repo):
    entry=resolve_entry(entry,repo)
    root=pathlib.Path(entry['root']);cap=root/'capsule';private=root/'private'
    config=read(root/'config.json',repo);runtime=read(private/'runtime-identity.json',repo);inputs=read(root/'input-manifest.json',repo)
    for name,digest in runtime['hashes'].items():
        if not input_exists(name,repo) or sha(name,repo)!=digest: raise ValueError('OCAtari runtime pin changed: '+name)
    for name,digest in inputs.items():
        if name.startswith('arcade/') or name.endswith('/game.json'):
            if not input_exists(cap/name,repo) or sha(cap/name,repo)!=digest: raise ValueError('Frozen OCAtari trusted capsule changed: '+name)
    summary_path=entry.get('_catalog_result')
    if not summary_path: raise ValueError('No catalog-selected held-out summary')
    summary=read(summary_path,repo)
    episode=next(e for e in summary['episodes'] if e['seed']==entry['episode']['seed'])
    artifact=summary['artifact'];policy=pathlib.Path(artifact['policy'])
    if not policy.is_absolute(): policy=cap/policy
    policy=input_path(policy,repo)
    for name,digest in artifact.get('source_manifest',{}).items():
        if sha(cap/name,repo)!=digest: raise ValueError('Frozen OCAtari policy source changed: '+name)
    if sha(policy)!=artifact['sha256']: raise ValueError('Frozen OCAtari policy hash changed')
    game=read(cap/'envs'/entry['game']/'game.json');regime=summary['regime']
    for field in ('frameskip','grounding'):
        if game[field]!=regime[field]: raise ValueError('Recorded OCAtari regime mismatch: '+field)
    if game['repeat_action_probability']!=regime['repeat_action_probability']: raise ValueError('Recorded OCAtari sticky control mismatch')
    if any(episode.get(k) is None for k in ('seed','return','steps','outcome','deaths')): raise ValueError('Raw OCAtari episode counters missing')
    return {'backend':'OCAtari','capsule':str(cap),'python':config['python'],'policy':str(policy),'policy_sha256':sha(policy),'packages':runtime['versions'],'limit':200000,'timeout':7200,'identity_scope':'retained OCAtari dependency/ROM hashes, trusted capsule inputs, frozen policy source manifest and recorded episode parity','episode':episode}

def validate(entry, repo):
    entry=resolve_entry(entry,repo)
    if entry['run_id'].startswith('ocatari-'): return validate_ocatari(entry,repo)
    root=pathlib.Path(entry['root']);private=root/'private';freeze_path=private/'frozen/freeze.json'
    ablation=entry['run_id']=='donkeykong-v4-no-sticky-20260929'
    supplemental=(input_exists(root/'original-freeze.json',repo) or ablation) and input_exists(root/'policy.py',repo)
    if supplemental: freeze_path=root/'original-freeze.json'
    if ablation:
        reserved=read(root/'reservation.json',repo);manifest=read(root/'runtime-before.json',repo)
        if sha(root/'evaluate.py',repo)!=reserved['evaluator_sha256']: raise ValueError('Original sticky ablation evaluator changed')
        freeze={'policy_sha256':reserved['policy_sha256'],'learner_python':{'selected_path':str(repo/'.local/jaxatari/venv/bin/python'),'executable_sha256':manifest['python_sha256']}}
    if not ablation and not input_exists(freeze_path,repo): raise ValueError('Retained final policy/runtime freeze missing or unsupported backend')
    if not ablation: freeze=read(freeze_path,repo)
    policy=input_path(root/'policy.py' if supplemental else private/'frozen/policy.py',repo)
    if not policy.exists() or sha(policy)!=freeze['policy_sha256']: raise ValueError('Frozen policy hash mismatch')
    config=read(private/'run-config.json',repo) if input_exists(private/'run-config.json',repo) else read(root/'reservation.json',repo) if supplemental else read(root/'config.json',repo)
    if supplemental:
        config['evaluation_max_decisions']=200000 if ablation else config.get('decision_limit')
    python=pathlib.Path(freeze.get('learner_python',{}).get('selected_path',config.get('learner_python',repo/'.local/jaxatari/venv/bin/python')))
    expected_python=freeze.get('learner_python',{}).get('executable_sha256')
    if not python.exists() or (expected_python and sha(python.resolve())!=expected_python): raise ValueError('Recorded interpreter unavailable or changed')
    manifest_path=root/'runtime-before.json' if supplemental else private/'runtime-before.json';identity_scope='compact source identity plus final episode parity'
    source=repo/'.local/jaxatari/sources'/str(entry.get('source_commit'))
    if input_exists(manifest_path,repo):
        manifest=read(manifest_path,repo)
        if manifest.get('python_sha256') and sha(python.resolve())!=manifest['python_sha256']: raise ValueError('Recorded interpreter manifest hash changed')
        expected=None if supplemental else freeze.get('runtime_manifest_sha256')
        if expected and sha(manifest_path)!=expected: raise ValueError('Frozen runtime manifest changed')
        mismatches=[]
        for name,digest in manifest.get('files',{}).items():
            if not input_exists(name,repo) or sha(name,repo)!=digest: mismatches.append(name)
        if mismatches: raise ValueError('Runtime pin mismatch: '+str(len(mismatches))+' files; '+mismatches[0])
        brokers=[input_path(n,repo) for n in manifest['files'] if n.endswith('/scaffolds/common/broker.py')]
        if not brokers: raise ValueError('Unsupported historical evaluator layout')
        common=brokers[0].parent;source=common.parents[3]
        identity_scope='all selected frozen runtime file hashes, interpreter and package versions'
    else:
        identity=read(private/'run-identity.json')
        if identity.get('dirty'): raise ValueError('Recorded evaluator source was dirty; exact frozen tree unavailable')
        source=source_snapshot(repo,identity['commit'])
        common=source/'research/jaxatari/scaffolds/common'
        upstream=repo/'.local/jaxatari/upstream'
        if subprocess.check_output(['git','-C',str(upstream),'rev-parse','HEAD'],text=True).strip()!=identity.get('upstream_commit'): raise ValueError('Upstream source identity changed')
        if subprocess.check_output(['git','-C',str(upstream),'status','--porcelain'],text=True).strip(): raise ValueError('Upstream source modified')
    if not (common/'broker.py').exists(): raise ValueError('Recorded evaluator source unavailable')
    limit=config.get('evaluation_max_decisions')
    if any(entry['episode'].get(k) is None for k in ('seed','return','decisions','native_frames','outcome')): raise ValueError('Raw final parity counters missing')
    if not isinstance(limit,int) or limit<entry['episode']['decisions']: raise ValueError('Recorded final decision guard missing or inconsistent')
    return {'runtime_override':'original_sticky0_ablation' if ablation else None,'common':str(common),'support':str(source/'research/jaxatari'),'python':str(python),'policy':str(policy),'policy_sha256':sha(policy),'limit':limit,'identity_scope':identity_scope,'timeout':min(7200,int(config.get('evaluation_episode_timeout_seconds',7200))), 'packages':read(manifest_path,repo).get('packages',{}) if input_exists(manifest_path,repo) else {}}

def worker_ocatari(plan, out):
    import numpy as np
    pin=plan['pin'];entry=plan['entry'];os.chdir(pin['capsule']);sys.path.insert(0,pin['capsule'])
    from arcade import measure, object_env
    encoder=None;frames=0;last_native=0
    original_reset=object_env.ArtifactEnvironment.reset;original_step=object_env.ArtifactEnvironment.step
    def capture(env):
        nonlocal encoder,frames,last_native
        backend=env._ObjectEnvironmentBase__backend;frame=np.asarray(backend.rgb(),dtype=np.uint8);last_native=env.telemetry().frame_number
        if encoder is None:
            h,w=frame.shape[:2]
            encoder=subprocess.Popen(['ffmpeg','-nostdin','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{w}x{h}','-framerate','15','-i','pipe:0','-an','-c:v','libx264','-threads','1','-preset','veryfast','-crf','23','-vf','pad=ceil(iw/2)*2:ceil(ih/2)*2','-pix_fmt','yuv420p','-movflags','+faststart',str(out/'pending.mp4')],stdin=subprocess.PIPE)
        encoder.stdin.write(frame.tobytes());frames+=1
        if frames%1000==0: write(out/'progress.json',{'frames':frames,'native_frames':last_native,'at':time.time()})
        if frames%1000==0 and (out/'pending.mp4').stat().st_size>512*1024**2: raise ValueError('Per-video media cap reached')
    def reset(env,*a,**kw):
        result=original_reset(env,*a,**kw);capture(env);return result
    def step(env,*a,**kw):
        result=original_step(env,*a,**kw);capture(env);return result
    object_env.ArtifactEnvironment.reset=reset;object_env.ArtifactEnvironment.step=step
    try:
        _,factory=measure.load_policy(pin['policy'])
        result=measure.run_episode(entry['game'],factory(),entry['episode']['seed'],max_steps=pin['limit']).to_dict()
        result['observed_native_frame_number']=last_native;write(out/'replay-result.json',result)
    finally:
        if encoder:
            encoder.stdin.close()
            if encoder.wait(timeout=60): raise ValueError('Video encoder failed')
    parity={k:result.get(k)==pin['episode'].get(k) for k in ('seed','return','steps','outcome','deaths')}
    if not all(parity.values()):write(out/'parity.json',{'matches':parity,'expected':pin['episode'],'actual':result});raise ValueError('OCAtari replay differs from recorded episode')
    validate(entry,pathlib.Path(plan['repo']))
    for name,version in pin['packages'].items():
        if importlib.metadata.version(name)!=version: raise ValueError('OCAtari package changed after replay: '+name)
    (out/'pending.mp4').rename(out/'final.mp4');write(out/'verified.json',{'parity':parity,'frames':frames,'bytes':(out/'final.mp4').stat().st_size,'sha256':sha(out/'final.mp4'),'identity_scope':pin['identity_scope'],'kind':'viewing_replay','sampling':'Initial RGB plus each original repeat-four policy decision at15fps; no intermediate native frames','observed_native_frames':last_native,'native_frame_parity_available':False,'at':time.time()})

def worker(plan_path):
    plan=read(plan_path);entry=plan['entry'];pin=plan['pin'];out=pathlib.Path(plan_path).parent
    if plan.get('exporter_sha256') and sha(__file__)!=plan['exporter_sha256']: raise ValueError('Observer exporter changed before execution')
    for name,version in pin.get('packages',{}).items():
        if importlib.metadata.version(name)!=version: raise ValueError('Package version changed: '+name)
    if pin.get('backend')=='OCAtari': return worker_ocatari(plan,out)
    sys.path[:0]=[pin['common'],pin['support']]
    import policy_process
    policy_process.DEFAULT_PYTHON=pathlib.Path(pin['python'])
    import runtime
    if pin.get('runtime_override')=='original_sticky0_ablation':
        original_advance=runtime.make_advance
        def no_sticky(native_step,project,frameskip=4,sticky_probability=.25):
            assert frameskip==4 and sticky_probability==.25
            return original_advance(native_step,project,frameskip=4,sticky_probability=0.0)
        runtime.make_advance=no_sticky
    import broker, jax, numpy as np
    encoder=None;frame_count=0
    original_reset=runtime.Runtime.reset;original_step=runtime.Runtime.step
    def capture(rt):
        nonlocal encoder,frame_count
        if not hasattr(rt,'_video_render'): rt._video_render=jax.jit(rt._env.render)
        frame=np.asarray(rt._video_render(rt._state.native),dtype=np.uint8)
        if frame.ndim!=3 or frame.shape[2]!=3: raise ValueError('Renderer did not return RGB')
        if encoder is None:
            height,width=frame.shape[:2]
            encoder=subprocess.Popen(['ffmpeg','-nostdin','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{width}x{height}','-framerate','15','-i','pipe:0','-an','-c:v','libx264','-threads','1','-preset','veryfast','-crf','23','-vf','pad=ceil(iw/2)*2:ceil(ih/2)*2','-pix_fmt','yuv420p','-movflags','+faststart',str(out/'pending.mp4')],stdin=subprocess.PIPE)
        encoder.stdin.write(frame.tobytes());frame_count+=1
        if frame_count%1000==0:
            write(out/'progress.json',{'frames':frame_count,'at':time.time()})
            if (out/'pending.mp4').stat().st_size>512*1024*1024: raise ValueError('Per-video 512MiB media cap reached')
    def reset(rt,*args,**kwargs):
        result=original_reset(rt,*args,**kwargs);capture(rt);return result
    def step(rt,*args,**kwargs):
        result=original_step(rt,*args,**kwargs);capture(rt);return result
    runtime.Runtime.reset=reset;runtime.Runtime.step=step
    try:
        source=pathlib.Path(pin['policy']).read_text()
        # Invoke unchanged frozen evaluator; observer hooks only render after transitions.
        result=broker.final_episode(source,entry['episode']['seed'],out/'replay-result.json',pin['limit'],game=entry['game'])
    finally:
        if encoder:
            encoder.stdin.close()
            if encoder.wait(timeout=60): raise ValueError('Video encoder failed')
    expected=entry['episode'];parity={k:result.get(k)==expected.get(k) for k in ('seed','return','decisions','native_frames','outcome') if expected.get(k) is not None}
    if result.get('status')=='failed' or not all(parity.values()):
        write(out/'parity.json',{'matches':parity,'expected':expected,'actual':result});raise ValueError('Replay final episode differs from recorded result')
    if not encoder or sha(pin['policy'])!=pin['policy_sha256']: raise ValueError('No frames or policy changed')
    validate(entry,pathlib.Path(plan.get('repo',str(pathlib.Path(os.environ['JAXATARI_INSTALL_ROOT']).parents[1]))))
    for name,version in pin.get('packages',{}).items():
        if importlib.metadata.version(name)!=version: raise ValueError('Package version changed after replay: '+name)
    (out/'pending.mp4').rename(out/'final.mp4')
    write(out/'verified.json',{'parity':parity,'frames':frame_count,'bytes':(out/'final.mp4').stat().st_size,'sha256':sha(out/'final.mp4'),'identity_scope':pin['identity_scope'],'sampling':'Initial frame and one post-transition frame per repeat-four policy decision at15fps; native intermediate frames not captured','kind':'viewing_replay','at':time.time()})

def batch(repo, media):
    repo=storage_runtime(str(pathlib.Path(repo).resolve())).install_root(repo)
    media=pathlib.Path(media);manifest_path=media/'manifest.json'
    reservation=read(media/'reservation.json');ledger=json.loads(subprocess.check_output(['git','-C',str(repo),'show','main:consolidation/CONSUMED_PANELS.json'],text=True))
    recorded=ledger.get('dashboard_video_viewing_20261004',{})
    if recorded.get('reservation_sha256')!=sha(media/'reservation.json'): raise ValueError('Canonical viewing reuse reservation missing or altered')
    lock=(media/'batch.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    manifest=read(manifest_path)
    reserved_by_id={e['run_id']:e for e in reservation['entries']}
    for key,entry in manifest['runs'].items():
        expected=reserved_by_id.get(entry['run_id'])
        if not re.fullmatch(r'[0-9a-f]{16}',key) or not expected or entry['episode']['seed']!=expected['episode']['seed'] or entry['episode']['return']!=expected['episode']['return'] or entry['game']!=expected['game']:
            raise ValueError('Media inventory differs from declared consumed-seed reuse')
    manifest['batch'].update(status='running',pid=os.getpid(),started_at=time.time());write(manifest_path,manifest)
    for key,entry in manifest['runs'].items():
        if entry['status'] in ('ready','unavailable','failed'): continue
        out=media/key;out.mkdir(exist_ok=True)
        if sum(p.stat().st_size for p in media.glob('*/*.mp4'))>20*1024**3:
            manifest['batch']['status']='media_cap';break
        try:
            pin=validate(entry,repo)
        except Exception as exc:
            entry.setdefault('attempts',[]).append({'at':time.time(),'stage':'preflight','reason':str(exc),'game_frames':0})
            entry.update(status='unavailable',reason=str(exc));write(manifest_path,manifest);continue
        entry.update(status='running',reason=None,started_at=time.time(),identity_scope=pin['identity_scope']);write(manifest_path,manifest)
        write(out/'plan.json',{'entry':entry,'pin':pin,'repo':str(repo),'exporter_sha256':sha(__file__)})
        env=dict(os.environ,JAX_PLATFORMS='cpu',JAXATARI_INSTALL_ROOT=str(repo/'.local/jaxatari'),OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
        with (out/'export.log').open('a') as log:
            process=subprocess.Popen([pin['python'],'-B',str(__file__),'--worker',str(out/'plan.json')],stdout=log,stderr=log,env=env,start_new_session=True)
            try: code=process.wait(timeout=pin['timeout']+60)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid,signal.SIGTERM)
                try: process.wait(timeout=10)
                except subprocess.TimeoutExpired: os.killpg(process.pid,signal.SIGKILL);process.wait()
                code=-15
        if code==0 and (out/'verified.json').exists():
            entry.update(status='ready',url=f'/run-videos/{key}/final.mp4',verification=read(out/'verified.json'),finished_at=time.time())
        else:
            tail=(out/'export.log').read_text(errors='replace')[-1500:]
            entry.update(status='failed',reason=tail.strip() or f'Exporter exit {code}',finished_at=time.time())
        write(manifest_path,manifest)
    else: manifest['batch']['status']='finished'
    manifest['batch']['finished_at']=time.time();write(manifest_path,manifest)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--repo',default=str(default_repo()));parser.add_argument('--media');parser.add_argument('--worker');args=parser.parse_args()
    if args.worker: worker(args.worker)
    else:
        repo=storage_runtime(str(pathlib.Path(args.repo).resolve())).install_root(args.repo)
        batch(repo,args.media or str(default_media(repo)))
