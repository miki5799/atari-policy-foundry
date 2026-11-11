"""Shared final episodes with profile-declared completed/natural aggregation."""
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import time

from .broker import write_json
from .installation import local_root
from .recipes import recorded_contract


def final_episode(recipe, source, seed, output, *, runtime_factory=None, policy_factory=None):
    if runtime_factory is None:
        from .environments.runtime import Runtime
        runtime_factory = Runtime
    if policy_factory is None:
        from .policies.policy_process import PolicyProcess
        policy_factory = PolicyProcess
    profile=recorded_contract(recipe.as_dict())
    result={'seed':seed,'status':'running','return':0.0,'decisions':0}
    write_json(output,result)
    started=time.time();worker=None;rt=None
    try:
        rt=runtime_factory(profile['game'],training=False,max_decisions=profile['final_max_decisions'],
                   sticky_probability=profile['sticky_probability'],
                   startup_noops=profile.get('startup_noops'),
                   native_seed_mapping=profile.get('native_seed_mapping','v4-split-first'))
        worker=policy_factory(source,policy_contract=profile['policy_format'])
        worker.reset()
        environment_seed=profile.get('evaluation_start_seed', seed)
        obs=rt.reset(environment_seed)
        result['environment_seed']=environment_seed
        if profile.get('startup_noops') is not None:
            result.update(start_noops=rt.last_start_noops,
                          startup_native_frames=rt.last_start_native_frames,
                          native_frames=rt.total_native_frames)
            if rt.startup_terminated:
                result.update(status='completed',outcome='game_over')
        i = 0
        while profile['final_max_decisions'] is None or i < profile['final_max_decisions']:
            if result['status']=='completed':break
            tr=rt.step(worker.act(obs));obs=tr['observation']
            result.update({'return':result['return']+tr['reward'],'decisions':i+1,
                           'native_frames':rt.total_native_frames})
            if (i+1)%1000==0:write_json(output,result)
            i += 1
            if tr['terminated'] or tr['truncated']:
                result.update(status='completed',outcome=tr['termination_reason']);break
    except Exception as exc:
        result.update(status='failed', error=type(exc).__name__+': '+str(exc)[:300])
        if rt is not None:
            result['native_frames'] = rt.total_native_frames
    finally:
        if worker is not None:
            try: worker.close()
            except Exception: result['cleanup_error'] = 'policy cleanup failed'
        result['seconds']=time.time()-started;write_json(output,result)
    return result


def _natural_summary(rows, profile):
    """Preserve fixed-count and partial-natural IQM source distinctions."""
    values=sorted(row['return'] for row in rows
                  if row.get('status')=='completed' and row.get('outcome')=='game_over')
    mean=sum(values)/len(values) if values else None
    median=(values[(len(values)-1)//2]+values[len(values)//2])/2 if values else None
    required=profile['iqm_required_count']
    if required != 'at-least-four-natural' and (type(required) is not int or required < 4):
        raise ValueError('invalid natural IQM contract')
    eligible=(len(values)>=4 if required=='at-least-four-natural' else len(values)==required)
    trim=len(values)//4
    iqm=sum(values[trim:len(values)-trim])/(len(values)-2*trim) if eligible else None
    reference=profile['hns_reference']
    random_score,human_score=reference['random'],reference['human']
    hns=lambda value: None if value is None else 100*(value-random_score)/(human_score-random_score)
    startup=profile['startup_noops']
    return {
        'status':'completed' if len(values)==len(rows) else 'completed_with_limitations',
        'episodes':rows,'primary_metric':'complete_natural_episode_return',
        'full_natural_episodes':sum(row.get('outcome')=='game_over' for row in rows),
        'guard_censored':sum(row.get('outcome')=='decision_guard' for row in rows),
        'completed_returns_mean':mean,'completed_returns_median':median,'completed_returns_iqm':iqm,
        'hns_percent':{'mean':hns(mean),'median':hns(median),'iqm':hns(iqm)},
        'hns_reference':{**reference,
            'limitation':'Reference scale only; JAXAtari dynamics/sensor and 0..30 no-op protocol are not ALE equivalence.'},
        'evaluation_protocol':{'sticky_probability':profile['sticky_probability'],
            'action_repeat':profile['action_repeat'],
            'random_noop_start':{key:startup[key] for key in ('min','max','distribution')},
            'held_out_native_seeds':len(rows)},
    }


def summarize(rows, *, profile=None, expected_seeds=None):
    if profile is not None and 'evaluation_contract' in profile:
        from .scoring import score_panel
        config = profile['evaluation_contract']
        return score_panel(rows, list(expected_seeds or []), metric=config['metric'], frames=config.get('frames'))
    if profile is not None and (profile.get('foundation_contract') is not None or
            profile.get('return_aggregation') == 'bounded-complete-panel-primary'):
        if expected_seeds is None:
            raise ValueError('Foundation scoring requires the complete reserved seed panel')
        from .evaluation_foundation import summarize as foundation_summary
        return foundation_summary(rows,profile=profile,expected_seeds=list(expected_seeds))
    aggregation=profile.get('return_aggregation','completed') if profile is not None else 'completed'
    if aggregation=='natural-only':return _natural_summary(rows,profile)
    if aggregation!='completed':raise ValueError('unsupported return aggregation')
    values=sorted(row['return'] for row in rows if row.get('status')=='completed')
    result={'status':'completed' if len(values)==len(rows) else 'completed_with_limitations',
            'episodes':rows,'full_natural_episodes':sum(r.get('outcome')=='game_over' for r in rows),
            'guard_censored':sum(r.get('outcome')=='decision_guard' for r in rows),
            'completed_returns_mean':sum(values)/len(values) if values else None,
            'completed_returns_median':(values[(len(values)-1)//2]+values[len(values)//2])/2 if values else None}
    if len(values)==20:result['completed_returns_iqm']=sum(values[5:15])/10
    if profile is not None and 'validation-a' in profile['panels']:
        natural=[r['return'] for r in rows if r.get('status')=='completed' and r.get('outcome')=='game_over']
        reference={'frostbite':(65.2,4334.7)}.get(profile['game'])
        mean=sum(natural)/len(natural) if natural else None
        result.update(natural_returns_mean=mean,
            natural_mean_scope='conditional subset if any episodes are censored or failed',
            failed_episodes=sum(r.get('status')=='failed' for r in rows),
            operational_censored=sum(r.get('outcome')=='operational_timeout' for r in rows),
            natural_hns_mean_percent=100*(mean-reference[0])/(reference[1]-reference[0]) if natural and reference else None,
            hns_reference_status='available' if reference else 'unavailable; raw return only')
    return result


class SubprocessFinalEvaluator:
    def __init__(self, python=None):
        self.python=Path(python) if python else local_root()/'venv/bin/python'

    def evaluate(self, recipe, frozen, seeds, output):
        output=Path(output);output.mkdir(exist_ok=False)
        profile=recorded_contract(recipe.as_dict())
        if hashlib.sha256(Path(frozen.path).read_bytes()).hexdigest()!=frozen.sha256:
            raise ValueError('policy hash changed')
        recipe_file=output/'recipe.json';write_json(recipe_file,recipe.as_dict())
        panel={'seeds':list(seeds),'status':'consumed-before-first-episode',
               'policy_sha256':frozen.sha256,'recipe_sha256':recipe.sha256}
        if profile.get('startup_noops') is not None:
            panel.update(action_repeat=profile['action_repeat'],sticky_probability=profile['sticky_probability'],
                         startup_noops=profile['startup_noops'],native_seed_mapping=profile['native_seed_mapping'])
        supplemental = profile.get('supplemental_final_development_seeds', [])
        if supplemental:
            panel['supplemental_development_seeds'] = list(supplemental)
            panel['supplemental_scope'] = 'Excluded from fresh-start primary summary'
        write_json(output/'panel.json',panel)
        def launch(seed):
            target=output/f'seed-{seed}.json'
            command=[str(self.python),'-m','jaxatari_harness.evaluation',str(recipe_file),frozen.path,str(seed),str(target)]
            env=dict(os.environ,PYTHONPATH=str(Path(__file__).resolve().parents[1]))
            with (output/f'seed-{seed}.log').open('w') as log:
                proc=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,env=env,start_new_session=True)
                timed_out=False
                try:
                    proc.wait(timeout=profile['final_timeout_seconds'])
                except subprocess.TimeoutExpired:
                    timed_out=True
                finally:
                    # Only this owned episode group, including its policy child.
                    try:os.killpg(proc.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    proc.wait(timeout=5)
            row=json.loads(target.read_text()) if target.exists() else {'seed':seed}
            if timed_out:row.update(status='censored',outcome='operational_timeout')
            elif proc.returncode or row.get('status') not in ('completed','failed'):
                row.update(status='failed',error='episode process failed before a terminal result')
            write_json(target,row)
            return row
        # Sequential owned episodes avoid multiplying JAX compilation memory.
        rows = [launch(seed) for seed in seeds]
        result = summarize(rows,profile=profile,expected_seeds=seeds)
        if supplemental:
            result['development_seed_diagnostic'] = {
                'scope': 'Frozen policy on consumed development seed; excluded from fresh-start primary mean',
                'expected_seeds': list(supplemental),
                'episodes': [launch(seed) for seed in supplemental]}
        return result


if __name__=='__main__':
    import sys
    from .recipes import ResolvedRecipe, canonical
    config,policy,seed,output=sys.argv[1:]
    final_episode(ResolvedRecipe(canonical(json.loads(Path(config).read_text()))),
                  Path(policy).read_bytes().decode('utf-8'),int(seed),Path(output))
