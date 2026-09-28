import json,csv
from pathlib import Path
P=Path(__file__).parent
rows=[]
urls={'BlendRL':'https://arxiv.org/pdf/2410.11689v2','GRAIL':'https://arxiv.org/pdf/2604.16871v1','ESBM':'https://arxiv.org/pdf/2606.07127v1'}
def add(paper,game,method,mean,std=None,metric='raw_return',table='',page=None,setting='',provenance='own experiment',notes=''):
 rows.append(dict(paper=paper,game=game,method=method,mean=mean,std=std,metric=metric,table=table,page=page,setting=setting,provenance=provenance,notes=notes,source_url=urls[paper]))
bsetting={'kangaroo':'HackAtari: disable falling coconut, repeat first stage, random initial position','seaquest':'ALE/OCAtari; no modification in Table7','donkeykong':'HackAtari: repeat first stage, random initial position'}
methods=['DQN','PPO','NLRL','NUDGE','SCoBots','INTERPRETER','INSIGHT','BlendRL']
vals={'kangaroo':[(2696,None),(790,280.8),(3034,11),(3058,25),(4050,217.8),(1800,0),None,(12619,132)],'seaquest':[(2794,None),(837.3,46.7),(75,0),(64,0),(2411.3,377),(1092.9,154.6),(2665.7,728.2),(4204,10)],'donkeykong':[(253.3,45.1),(2080,1032),(29,0),(122,25),(426.7,64.3),(1837.7,459.4),None,(3541,43)]}
hns={'kangaroo':[98.4,26.1,111.2,112.1,149.7,64.4,None,474.4],'seaquest':[61.3,14.8,-3.3,-3.6,52.2,20.8,58.2,94.7],'donkeykong':[3.5,28.4,.4,1.7,5.8,25.1,None,48.4]}
for g,vs in vals.items():
 for m,v,h in zip(methods,vs,hns[g]):
  if v is None:continue
  prov='reported prior baseline or extended evaluation; per-cell origin not fully specified' if m in ['SCoBots','INTERPRETER','INSIGHT'] else 'paper-conducted experiment (DQN Kangaroo/Seaquest provenance ambiguous vs reused established values)'
  add('BlendRL',g,m,*v,table='Table3',page=24,setting=bsetting[g],provenance=prov,notes='3 seeded reruns for learning curves; baseline provenance statement p8; no uncertainty type stated in raw table.')
  add('BlendRL',g,m,h,metric='reported_hns_percent',table='Table1',page=7,setting=bsetting[g],provenance='paper normalization of Table3',notes='Paper-specific human reference; preserve printed values.')
for g,h,r in [('kangaroo',2739,100),('seaquest',4425,215.5),('donkeykong',7320,None)]:
 add('BlendRL',g,'Human',h,table='Table3',page=24,setting='paper reference baseline',provenance='paper-reported human baseline; protocol/source not specified')
 if r is not None:add('BlendRL',g,'Random',r,table='Table3',page=24,setting='paper reference baseline',provenance='paper-reported random baseline; protocol/source not specified')
for g,m,s in [('kangaroo',187,120),('seaquest',113,106),('donkeykong',263,124)]:
 for method,mean,std in [('PPO',0,0),('BlendRL',m,s)]:add('BlendRL',g,method,mean,std,metric='reported_return_scale_unspecified',table='Table2',page=9,setting='robustness: enemies/barrels removed; Kangaroo ladders relocated',notes='10 seeds; small returns are not explicitly identified as raw game scores, unlike Table3; do not compute canonical HNS.')
for method,values in [('BlendRL neural blending',[(91.6,43.6),(17.8,.55)]),('BlendRL logic blending',[(186,12),(39.9,7.12)])]:
 for g,v in zip(['kangaroo','seaquest'],values):add('BlendRL',g,method,*v,metric='reported_return_scale_unspecified',table='Table8',page=27,setting='neural vs logic blending ablation',notes='10 random seeds; caption calls average return, scale not specified; not Table3 raw-score scale.')
G={'PPO':[(1045,577),(453,93),(-5492,2496)],'BlendRL (no CA)':[(1280,372),(953,14),(-5086,128)],'BlendRL+Expert':[(3683,29),(983,93),None],'BlendRL+GPT-4o':[(1112,40),(783,63),(-5171,124)],'BlendRL+Claude':[(910,63),(559,46),(-5388,60)],'GRAIL (GPT-4o)':[(3540,131),(874,40),(-5253,95)],'GRAIL (Claude)':[(3625,36),(981,162),(-5021,22)]}
for method,vs in G.items():
 for g,v in zip(['kangaroo','seaquest','skiing'],vs):
  if v:add('GRAIL',g,method,*v,metric='episodic_return',table='Table1',page=13,setting='Stage1 simplified; enemies removed, logic only, high-level rewards; cap3000steps; 10M training steps',provenance='reported from original BlendRL per caption; exact source cell not found in BlendRL Tables1/3/8' if method=='BlendRL+Expert' else 'own experiment',notes='3 seeds;100episodes; std; CA best setting chosen sweep. Not standard environment raw score.')
for g,vs in [('kangaroo',[(2589,.65),(5925,3.48),(4993,.66),(8155,.79)]),('seaquest',[(2216,0),(4706,0),(334,1.05),(868,.87)])]:
 for m,(v,goals) in zip(['PPO','BlendRL (hard-coded)','GRAIL (GPT-4o)','GRAIL (Claude)'],vs):
  for metric,n in [('episodic_return',v),('goals_per_episode',goals)]:add('GRAIL',g,m,n,metric=metric,table='Figure11 annotated bars',page=16,setting='Stage2 full environment;60M training steps;3seeds/100episodes; cCA=.3',notes='Exact printed bar labels, no digitization; training reward20 level completion/1 other reward; reported episodic-return scaling not clarified.')
for g,vs in [('kangaroo',[.58,.63,.51,2,2]),('seaquest',[10.49,18.53,13.15,20.76,23.56])]:
 for m,v in zip(['PPO','BlendRL+GPT-4o','BlendRL+Claude','GRAIL (GPT-4o)','GRAIL (Claude)'],vs):add('GRAIL',g,m,v,metric='goals_per_episode',table='Figure8 annotated bars',page=14,setting='Stage1 simplified',notes='3 seeds;100episodes; errorbars std present but no numerical labels; not digitized.')
E={'DQN':[(2696,None),(2794,None),(1638.5,273.8)],'PPO':[(3800,None),(524,8.94),(1250,495)],'NUDGE':[(3058,25),(64,0),(866,56)],'BlendRL':[(12619,132),(4204,10),(858,379.2)],'EvoSymbol':[(96800,0),(8442,1509),(1426,503)],'ESBM':[(104010,32),(11716,3715),(2726,977)]}
for m,vs in E.items():
 for g,v in zip(['kangaroo','seaquest','kingkong'],vs):
  ext=m in ['DQN','NUDGE','BlendRL'];prov='copied external BlendRL Table3' if ext and g!='kingkong' else 'local JAXAtari semantic adapter' if ext else 'own same-wrapper experiment'
  st=bsetting[g] if ext and g!='kingkong' else 'JAXAtari;20,000rawframe cap;'+{'kangaroo':'firstlevel/no-falling-coconut','seaquest':'primary game','kingkong':'firstlevel only'}[g]
  add('ESBM',g,m,*v,table='Table2',page=10,setting=st,provenance=prov,notes='mean±sd over evaluation seeds when available; ESBM5seeds confirmed TableS10; only PPO/EvoSymbol/ESBM strict same-wrapper.')
S='''alien|290
asterix|96600|11036
asteroids|4774|2946
atlantis|56820|19463
bankheist|4185308
bankheist_no_portals|70632|5.48
berzerk|4400|377
blackjack|204|4.53
breakout|206
centipede|7401|3996
choppercommand|22540|462
enduro|105
fishingderby|103|1
flagcapture|16.6|1.52
freeway|80
frostbite|3426|972
galaxian|4260
hangman|168|3.36
haunted_house|113709|34403
human_cannonball|7
klax|2459|2964
lasergates|1830
namethisgame|5070|1096
phoenix|3080
pong|31
riverraid|9630
sir_lancelot|5302|8560
skiing|20
slotmachine|270|450
spaceinvaders|1097|670
spacewar|4
surround|10
tennis|0
tetris|113|23.4
timepilot|12460|3210
tron|494|269
turmoil|12022|643
videocheckers|6.4|3.44
videocube|953
videopinball|1842|1307
wordzapper|105058|163'''
for line in S.splitlines():
 a=line.split('|');add('ESBM',a[0],'ESBM',float(a[1]),float(a[2]) if len(a)>2 else None,table='TableS9',page=24,setting='JAXAtari additional games;20,000rawframe cap',notes='Appendix-only score context; seedcount not specified; no QA/worldmodel/recovery claims. JAX scores not established equivalent to ALE; e.g Pong31,Skiing20,Freeway80.')
for g,ppo,esbm,shift in [('kangaroo',[.54,.66,.12],[.71,.94,.23],'faster monkeys'),('seaquest',[.46,.60,.14],[.65,.90,.25],'faster oxygen decay'),('kingkong',[.38,.53,.15],[.61,.86,.25],'faster bombs')]:
 for m,vs in [('PPO',ppo),('ESBM',esbm)]:
  for metric,v in zip(['recovery_initial_ratio','recovery_final_ratio','recovery_gain'],vs):add('ESBM',g,m,v,metric=metric,table='Table5; duplicated TableS14',page=12,setting='mechanism change: '+shift,notes='Normalized to method original score; not HNS. TableS14 p26 duplicates; original ratio1.0.')
P.joinpath('blend_grail_esbm_scores.json').write_text(json.dumps(rows,indent=2)+'\n')
with P.joinpath('blend_grail_esbm_scores.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
print(len(rows),'rows',len(S.splitlines()),'S9 games')
