import json,zlib,sqlite3,collections
from pathlib import Path
import argparse
parser=argparse.ArgumentParser(description='Read retained Seaquest traces only; never execute a policy or simulator.')
parser.add_argument('--root',type=Path,required=True,help='Authoritative installation containing .runs')
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
ROOT=args.root.resolve()
def get_rows(arm,branch):
 r=ROOT/'.runs/seaquest'/f'seedaccess-seaquest-fixed0-{arm}-20261021-01/private/public-history.sqlite';db=sqlite3.connect(f'file:{r}?mode=ro',uri=True)
 rows=[dict(index=i,**json.loads(zlib.decompress(b))) for i,b in db.execute('select depth,body from history where branch=? order by depth',(branch,))];db.close();return rows
h=lambda o:{x['category']:x['value'] for x in o['objects'] if x['hud']}
obj=lambda o,cat:next((x for x in o['objects'] if x['category']==cat),None)
ids={'free_v12':('free','814a35899823f83439c0f9129764091f'),'rollout_c3':('rollout','4fdd1929e5a8bf4acdd984363ee9bda3'),'rollout_c5':('rollout','024b086e0f0af0afba9ccda165e63d89'),'rollout_c6':('rollout','3c9b56b78eeedf73df01b24dab0176e1')}
out={};saved={}
for name,(arm,branch) in ids.items():
 rows=get_rows(arm,branch);saved[name]=rows
 stats={};prev_m=None;consistent=0;wrong_pos=0;snapshot=[]
 for row in rows[1:]:
  obs=row['observation'];m=obj(obs,'PlayerMissile');p=obj(obs,'Player')
  if m and prev_m and p and 17<=abs(m['x']-prev_m['x'])<=22:
   consistent+=1;v=1 if m['x']>prev_m['x'] else -1;pos=1 if m['x']>p['x']+8 else -1
   if v!=pos:
    wrong_pos+=1
    if len(snapshot)<3:snapshot.append({'step':row['index'],'previous_missile_x':prev_m['x'],'missile_x':m['x'],'player_x':p['x'],'travel_sign':v,'position_based_sign':pos})
  prev_m=m
 stats['position_based_missile_direction_diagnostic']={'stable_displacement_records':consistent,'contradictory_position_sign':wrong_pos,'scope':'Observed consecutive missile displacements17..22 px; excludes ambiguous records; heuristic can misidentify respawns, diagnostic not exact ground-truth identity','examples':snapshot}
 stats['checkpoints']={}
 for step in (5000,10000,15000,18239,20000,23106,25000):
  if step<len(rows):
   r=rows[step];o=r['next_observation'];stats['checkpoints'][str(step)]={'hud':h(o),'native_frames':r['episode_native_frames'],'player_xy':[obj(o,'Player')[c] for c in ('x','y')]}
 out[name]=stats
# The c3 -> c5 intervention is identical before the high-speed branch activates.
for a,b in [('rollout_c3','rollout_c5'),('rollout_c5','rollout_c6')]:
 first=next((i for i,(x,y) in enumerate(zip(saved[a][1:],saved[b][1:]),1) if x['action']!=y['action']),None)
 out[f'{a}_vs_{b}']={'first_recorded_action_divergence':first,'scope':'Both existing development trajectories use seed0; descriptive, no new actions executed.'}
args.output.write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
