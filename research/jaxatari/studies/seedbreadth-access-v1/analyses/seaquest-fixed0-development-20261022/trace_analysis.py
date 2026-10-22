import json,gzip,zlib,sqlite3,hashlib,collections,statistics
from pathlib import Path
import argparse
parser=argparse.ArgumentParser(description='Read retained Seaquest traces only; never execute a policy or simulator.')
parser.add_argument('--root',type=Path,required=True,help='Authoritative installation containing .runs')
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
ROOT=args.root.resolve()
def hud(o):return {x['category']:x['value'] for x in o['objects'] if x['hud']}
def player(o):
 p=next((x for x in o['objects'] if x['category']=='Player'),None)
 return [p['x'],p['y']] if p else None
out={}
for arm in ('free','rollout'):
 r=ROOT/'.runs/seaquest'/f'seedaccess-seaquest-fixed0-{arm}-20261021-01'
 names={}
 for p in (r/'capsule').glob('*.py'):names.setdefault(hashlib.sha256(p.read_bytes()).hexdigest(),[]).append(p.name)
 with gzip.open(r/'private/training-events.jsonl.gz','rt') as f:events=[json.loads(l) for l in f]
 submissions={x.get('job',x.get('request')):x for x in events if x['type'] in ('candidate','evaluation_submitted')}
 db=sqlite3.connect(f'file:{r/"private/public-history.sqlite"}?mode=ro',uri=True)
 evrows=[];used=[]
 for e in events:
  if e['type'] not in ('evaluation_completed','async_evaluation_completed'):continue
  sub=submissions[e.get('job',e.get('request'))];ep=e['episodes'][0];branch=ep['history'].split(':')[0];used.append(branch)
  rows=[dict(index=i,**json.loads(zlib.decompress(body))) for i,body in db.execute('select depth,body from history where branch=? order by depth',(branch,))]
  changes=[];surface_sessions=[];rescue_steps=[];total_reward=0;surface_reward=0;collected=0;lastscore=0
  for row in rows[1:]:
   before=row['observation'];after=row['next_observation'];a,b=hud(before),hud(after);px=player(after);total_reward+=row['reward']
   if b['CollectedDivers']>a['CollectedDivers'] and b['Lives']>=a['Lives']:
    collected+=b['CollectedDivers']-a['CollectedDivers'];rescue_steps.append(row['index'])
   if px and px[1]<=46:
    surface_reward+=row['reward']
   if a['CollectedDivers']==6 and b['CollectedDivers']<6 and b['Lives']>=a['Lives'] and px and px[1]<=46:surface_sessions.append(row['index'])
   if b['Lives']<a['Lives']:
    prev=rows[max(1,row['index']-25)]['observation'];ph=hud(prev)
    changes.append({'step':row['index'],'score':b['PlayerScore'],'life_before':a['Lives'],'life_after':b['Lives'],'oxygen_at_loss':b['OxygenBar'],'snapshot25_before':{'xy':player(prev),'oxygen':ph['OxygenBar'],'carried':ph['CollectedDivers'],'diver_objects':sum(o['category']=='Diver' for o in prev['objects'])}})
  last=hud(rows[-1]['next_observation']);native=sum(x['native_frames'] for x in rows[1:]);assert abs(total_reward-ep['return'])<.001 and native==ep['native_frames']
  summary={'names':names.get(sub['sha256'],[]),'sha256':sub['sha256'],'return':ep['return'],'decisions':ep['decisions'],'native_frames':native,'outcome':ep['outcome'],'max_decisions':sub['max_decisions'],'cumulative_frames_when_feedback_ready':e.get('charged_native_frames',e.get('budget',{}).get('charged_native_frames')),'final_hud':last,'reward_at_surface_y46':surface_reward,'reward_elsewhere':total_reward-surface_reward,'full_group_surface_entries':len(surface_sessions),'divers_collected':collected,'life_losses':changes,'rescue_steps':rescue_steps,'full_group_entry_steps':surface_sessions,'history':ep['history']}
  evrows.append(summary)
 extras=[]
 for bid,parent,fork,depth in db.execute('select id,parent,fork,depth from branches'):
  if bid in used:continue
  nf=sum(json.loads(zlib.decompress(b)).get('native_frames',0) for b, in db.execute('select body from history where branch=?',(bid,)))
  extras.append({'branch':bid,'depth':depth,'native_frames':nf,'parent':parent})
 db.close();frozen=json.loads((r/'private/frozen/freeze.json').read_text());final=json.loads((r/'private/result.json').read_text());episodes=final['episodes']
 out[arm]={'evaluations':evrows,'extra_interactive_sessions':extras,'learning_budget':frozen['learning_budget'],'final_summary':{'mean_return':final['scoring']['primary_mean'],'mean_native_frames':statistics.mean(x['native_frames'] for x in episodes),'aggregate_return_per_native_frame':sum(x['return'] for x in episodes)/sum(x['native_frames'] for x in episodes)},'frame_accounting':{'evaluation_native_frames':sum(x['native_frames'] for x in evrows),'interactive_native_frames':sum(x['native_frames'] for x in extras),'frozen_charged':frozen['learning_budget']['charged_native_frames']}}
args.output.write_text(json.dumps(out,indent=2)+'\n')
for arm,d in out.items():
 print(arm,'RESOURCES',d['frame_accounting'],'EXTRA',len(d['extra_interactive_sessions']))
 for e in d['evaluations']:
  if not any(n in e['names'] for n in ('policy_v12.py','policy_v14.py','policy_v15.py','policy_v18.py','planner_v3.py','planner_v4.py','candidate3.py','candidate4.py','candidate5.py','candidate6.py')):continue
  print('VERSION',e['names'],'return',e['return'],'rescued',e['divers_collected'],'fullgroups',e['full_group_surface_entries'],'surface_reward',e['reward_at_surface_y46'],'HUD',e['final_hud'])
  print('DEATHS',e['life_losses'])
