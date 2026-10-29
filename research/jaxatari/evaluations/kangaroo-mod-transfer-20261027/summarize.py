import collections,gzip,itertools,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
RAW=ROOT/'.runs/_diagnostics/kangaroo-mod-transfer-20261027-02'
OUT=ROOT/'research/jaxatari/evaluations/kangaroo-mod-transfer-20261027'

def read(p):return json.loads(p.read_text())
def group(obs):
 d=collections.defaultdict(list)
 for o in obs['objects']:d[o['category']].append(o)
 return dict(d)
def first_delta(condition,policy):
 with gzip.open(RAW/'episodes'/('base--'+policy+'.jsonl.gz'),'rt') as f,gzip.open(RAW/'episodes'/(condition+'--'+policy+'.jsonl.gz'),'rt') as g:
  left=readline(f);right=readline(g);actions_same=True
  for i,(a,b) in enumerate(itertools.zip_longest(itertools.chain([left],map(json.loads,f)),itertools.chain([right],map(json.loads,g)))):
   if a is None or b is None:return {'first_difference':None,'compared_steps':i-1,'shorter_trace_ended':True}
   if i:actions_same=actions_same and a['action']==b['action']
   oa=a['initial_observation'] if i==0 else a['observation'];ob=b['initial_observation'] if i==0 else b['observation']
   if oa!=ob:
    ga,gb=group(oa),group(ob);cats=[c for c in sorted(set(ga)|set(gb)) if ga.get(c)!=gb.get(c)]
    return {'first_difference_decision':i,'same_action_prefix':actions_same,'changed_categories':cats,'before':{c:ga.get(c,[]) for c in cats},'after':{c:gb.get(c,[]) for c in cats}}
 return {'first_difference':None,'same_full_public_trace':True}
def readline(f):return json.loads(next(f))

def action_delta(condition,policy):
 # The frozen writer places decision and action first, before the large observation.
 with gzip.open(RAW/'episodes'/('base--'+policy+'.jsonl.gz'),'rt') as f,gzip.open(RAW/'episodes'/(condition+'--'+policy+'.jsonl.gz'),'rt') as g:
  for i,(a,b) in enumerate(itertools.zip_longest(f,g)):
   if i==0:continue
   if a is None or b is None:return {'first_difference_decision':None,'identical_prefix_decisions':i-1,'shorter_trace_ended':True}
   da=json.loads(a[:a.index(',"observation"')]+ '}');db=json.loads(b[:b.index(',"observation"')]+ '}')
   assert da['decision']==db['decision']==i
   if da['action']!=db['action']:return {'first_difference_decision':i,'base_action':da['action'],'mod_action':db['action']}
 return {'first_difference_decision':None,'identical_full_action_sequence':True,'decisions':i}

# Preserve the original committed 21 cells; derive only the added column.
import hashlib,subprocess
prior=json.loads(subprocess.check_output(['git','-C',str(ROOT),'show','77267e32:research/jaxatari/evaluations/kangaroo-mod-transfer-20261027/RESULTS.json'],text=True))
prior_raw=RAW
RAW=ROOT/'.runs/_diagnostics/kangaroo-mod-transfer-v412-20261027-01'
r=read(RAW/'result.json');reservation=read(RAW/'reservation.json')
assert r['runtime_and_policies_unchanged'] and len(r['episodes'])==7
base=next(e for e in r['episodes'] if e['condition']=='base')
assert base['status']=='completed'
added=[]
for e in r['episodes']:
 d={k:e.get(k) for k in ['condition','policy','seed','status','return','native_frames','decisions','end','outcome','seconds','life_losses','first_life_loss','error']}
 d['completed_layout_transitions']=max(0,len(e['level_visits'])-1)
 d['base_return']=base['return']
 d['return_relative_to_base']=d['return']/d['base_return'] if e['status']=='completed' and d['base_return'] else None
 if e['condition']!='base':d['observed_object_difference']=first_delta(e['condition'],e['policy'])
 if e['condition'] in ('high_thrown_coconuts','no_thrown_coconut'):d['action_comparison_with_base']=action_delta(e['condition'],e['policy'])
 added.append(d)
policies=['free','rollout','a32','v412'];conditions=reservation['conditions']
rows=[next(x for x in prior['rows']+added if x['condition']==c and x['policy']==p) for c in conditions for p in policies]
assert [x for x in rows if x['policy']!='v412']==prior['rows'], 'Original evidence changed'
summary={**prior,'scope':'Four frozen policies, six nonvisual object-visible modifications; no learning or adaptation',
 'candidates':{**prior['candidates'],'v412':{**reservation['candidates']['v412'],'base_control_return':base['return']}},
 'source_runs':[{'run_id':prior['source_run'],'source_commit':prior['source_commit'],'result_sha256':hashlib.sha256((prior_raw/'result.json').read_bytes()).hexdigest()},
                {'run_id':r['run_id'],'source_commit':reservation['source_commit'],'result_sha256':hashlib.sha256((RAW/'result.json').read_bytes()).hexdigest()}],
 'runtime_and_policies_unchanged':prior['runtime_and_policies_unchanged'] and r['runtime_and_policies_unchanged'],
 'evaluation_native_frames':prior['evaluation_native_frames']+r['evaluation_native_frames'],'rows':rows,
 'fourth_column_provenance':{'run_id':r['run_id'],'source_commit':reservation['source_commit'],'evaluation_native_frames':r['evaluation_native_frames'],'new_qualification_frames':0,'original_rows_preserved':True},
 'limitations':[('Three original 800K base scores reproduced exactly; v4.1.2 has a newly measured 800K base control, distinct from its historical 20M-frame result.' if x=='All base scores reproduced exactly before modified cells.' else x) for x in prior['limitations']]}
(OUT/'RESULTS.json').write_text(json.dumps(summary,indent=2)+'\n')
lines=['# Kangaroo frozen-policy transfer results','', 'Four unchanged policies, repeat4/sticky0/no startup NOOPs; up to 800K native frames per cell. The three original base returns reproduced exactly; v4.1.2 has a new 800K control.','', '| Condition | Free | Rollout | A3.2 | v4.1.2 (20M-cap run) |','|---|---:|---:|---:|---:|']
for c in conditions:
 cells=[next(x for x in rows if x['condition']==c and x['policy']==p) for p in policies]
 lines.append('| '+c+' | '+' | '.join(f"{x['return']:,.0f}" if x['status']=='completed' else 'FAILED' for x in cells)+' |')
lines+=['','## Frames and progression','','Cells show native frames / completed layout transitions. Natural game over stops a cell early.','','| Condition | Free | Rollout | A3.2 | v4.1.2 (20M-cap run) |','|---|---:|---:|---:|---:|']
for c in conditions:
 cells=[next(x for x in rows if x['condition']==c and x['policy']==p) for p in policies]
 lines.append('| '+c+' | '+' | '.join(f"{x['native_frames']:,} / {x['completed_layout_transitions']}" for x in cells)+' |')
lines+=['','Values are bounded raw returns. See RESULTS.json for natural/horizon endings, native frames, layout transitions, life losses and the first actual object-observation difference.','',f"Evaluation consumption: {summary['evaluation_native_frames']:,} native frames; 448 qualification frames total; zero learning/model calls. Frozen runtime and policies verified unchanged.",'','The raw rescues field is not a valid event count: a one-native-frame pulse is missed by action-repeat4 sampling. Reported progression uses completed layout transitions instead. No new simulation was used to derive this report.','','One deterministic trajectory per cell and one original learner per policy: descriptive transfer evidence, no causal method-superiority claim. The initial zero-action outer-sandbox setup failure remains separate; all original IDs retained.']
lines+=['','The pinned runtime terminates only when lives <= 0 and player y == 188. Free on inverted ladders and Rollout/v4.1.2 on four ladders lose lives repeatedly but reach the cap with zero points; these are stalled trajectories, not successful survival.','', '## Public perception and pipeline','', 'Previously: base native state → object sensor → frozen policy → action → repeat4 environment step. Here: modded native state → the same object sensor → the same frozen policy → action → repeat4 modded environment step. The policy receives no mod label or privileged state. Sticky0 and the Seatbelt policy worker are unchanged.','', 'Each policy has a base control before its modified cells; the three original base reproduction gates passed. The v4.1.2 column uses the same qualified runtime and settings. Coordinates, counts and trajectories change in the existing object schema. Qualification fixtures are never fed to a candidate policy. Actual trace differences are retained in RESULTS.json.','', '| Mod | Public change | First different observation |','|---|---|---|']
changes={'center_ladders':'Ladder x positions 132/20/132 → 76/76/76','invert_ladders':'Mirrored Ladder positions; Bell moves too','four_ladders':'Ladder count 3 → 4','spawn_on_second_floor':'Player y 148 → 52','high_thrown_coconuts':'ThrownCoconut vertical coordinates change (e.g. y 121 → 104)','no_thrown_coconut':'ThrownCoconut object absent at the first natural throw'}
for c,change in changes.items():
 ds=[x['observed_object_difference'] for x in rows if x['condition']==c]
 indices=sorted(set(d.get('first_difference_decision') for d in ds),key=lambda x:-1 if x is None else x)
 lines.append('| '+c+' | '+change+' | Decision '+', '.join(map(str,indices))+' |')
lines+=['','All policies have the same action prefix through their first public-observation difference. Decision 0 denotes the initial observation. No renderer input or pixel-only change is used.','', '## Interpretation','', 'Free identifies screens from platform counts; Rollout, A3.2 and v4.1.2 use ladder counts. The extra-ladder result is consistent with that source-level distinction. All four policies fail to sustain progression with centered/inverted ladders or changed spawn. A competent reference policy was not evaluated, so altered difficulty or reachability is not separated from route brittleness. These are mechanistic interpretations, without an ablation establishing causality.']
lines+=['','## Hazard action comparison','','| Mod | Policy | First action difference from base |','|---|---|---|']
for x in rows:
 if 'action_comparison_with_base' not in x:continue
 d=x['action_comparison_with_base']
 label=str(d['first_difference_decision']) if d['first_difference_decision'] is not None else ('None: identical full sequence' if d.get('identical_full_action_sequence') else 'None before shorter trace ended')
 lines.append('| '+x['condition']+' | '+x['policy']+' | '+label+' |')
lines+=['','Frozen policies: recent Free, recent Rollout, historical A3.2, and historical v4.1.2 from the 24,846,100-point / 20M-frame run. v4.1.2 consumed 4,004,531 learning frames under a 20M learning cap; the column label identifies its source cohort. Per-column reservations and source identities remain in RESULTS.json and RESERVATION_V412.json.']
lines+=['',f"The historical v4.1.2 result used a 25× longer evaluation cap (20M versus 800K frames). Its matched-cap base control here is {base['return']:,.0f}."]
lines += ['', '## Figures', '', "- [Score retention](figures/01_score_retention.png): compare each mod with the same policy's base at the matched cap.", '- [Duration and progression](figures/02_duration_and_progression.png): separate early game-over from capped, zero-progress stalls.', '- [Hazard inputs and actions](figures/03_hazard_input_and_actions.png): distinguish changed object input from changed action sequences.', '', '[Captions, editable SVG exports and Matplotlib source](figures/README.md). Figures use retained evidence only, with no new evaluation or uncertainty estimation.']
(OUT/'RESULT.md').write_text('\n'.join(lines)+'\n')
print('\n'.join(lines))
