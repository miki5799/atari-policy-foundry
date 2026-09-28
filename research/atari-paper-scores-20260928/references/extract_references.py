"""Reproduce raw reference tables from retained primary-source text extracts."""
import ast,csv,json,re,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
raw=ROOT/'raw'
def canon(s):
 s=re.sub('[^a-z0-9]','',s.lower().replace('ﬁ','fi'))
 return {'upanddown':'upndown','montezumasrevenge':'montezumarevenge','pitfall':'pitfall','yarsrevenge':'yarsrevenge'}.get(s,s)
def write(name,rows):
 (ROOT/(name+'.json')).write_text(json.dumps(rows,indent=2)+'\n')
 with (ROOT/(name+'.csv')).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
node=ast.parse((raw/'atari_data.py').read_text())
d=next(ast.literal_eval(x.value) for x in node.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_ATARI_DATA' for t in x.targets))
ref={canon(k):{'game':canon(k),'dqn_zoo_key':k,'random':r,'human':h,'reference_id':'deepmind_dqn_zoo_359945d','source_url':'https://github.com/google-deepmind/dqn_zoo/blob/359945dcb6f6a04f16e380b210c4f22b57681905/dqn_zoo/atari_data.py','protocol':'Atari57;1-30 initial noops;108000-frame cap;at least3 episodes;professional tester'} for k,(r,h) in d.items()}
assert len(ref)==57
write('human_random_57',list(ref.values()))
num=r'-?\d[\d,]*\.\d+'
txt=(raw/'ddqn.txt').read_text().split('===== PAGE 10 =====')[1].split('===== PAGE 11 =====')[0]
orig=[]
for line in txt.splitlines():
 m=re.match(r'\s*(.+?)\s+('+num+r')\s+('+num+r')\s+('+num+r')\s+('+num+r')\s*$',line)
 if not m: continue
 g=canon(m[1]);r,h,score,ddqn=map(lambda s:float(s.replace(',','')),m.groups()[1:]);z=ref[g]
 orig.append(dict(game=g,method='DQN',score=score,random_same_source=r,human_same_source=h,hns_same_source_pct=100*(score-r)/(h-r),hns_dqn_zoo_pct=100*(score-z['random'])/(z['human']-z['random']),reference_id='dqn_nature2015_via_ddqn_table3',source_url='https://arxiv.org/pdf/1509.06461v3',page=10,table='3',protocol='no-op starts up to30;5-minute emulator cap;DQN as Mnih2015'))
assert len(orig)==49,len(orig)
write('dqn_nature_49_noop5min',orig)
txt=(raw/'dueling.txt').read_text().split('Table2. Raw scores')[1].split('===== PAGE 13 =====')[0]
dqn=[]
for line in txt.splitlines():
 m=re.match(r'\s*(.+?)\s+(\d+)\s+('+num+r')\s+('+num+r')\s+('+num+')',line)
 if not m:continue
 g=canon(m[1]);r,h,score=map(lambda s:float(s.replace(',','')),m.groups()[2:]);z=ref[g]
 assert (r,h)==(z['random'],z['human']),(g,r,h,z)
 dqn.append(dict(game=g,method='DQN',score=score,random=r,human=h,hns_pct=100*(score-r)/(h-r),reference_id='dqn_dueling2016_table2',source_url='https://arxiv.org/pdf/1511.06581v3',page=12,table='2',protocol='57 games;up to30 no-op starts;DQN comparator reported by Wang2016;distinct from Nature2015 5-minute scores'))
assert len(dqn)==57,len(dqn)
write('dqn_dueling_57_noop',dqn)
txt=(raw/'ppo2017.txt').read_text().split('===== PAGE 12 =====')[1]
ppo=[]
for line in txt.splitlines():
 m=re.match(r'\s*(\S+)\s+('+num+r')\s+('+num+r')\s+('+num+r')\s*$',line)
 if not m:continue
 g=canon(m[1]);score=float(m[4]);z=ref[g]
 ppo.append(dict(game=g,method='PPO',score=score,random=z['random'],human=z['human'],hns_dqn_zoo_pct=100*(score-z['random'])/(z['human']-z['random']),reference_id='ppo_schulman2017_table6',source_url='https://arxiv.org/pdf/1707.06347v2',page=12,table='6',protocol='40M gameframes/10M steps;mean last100 training episodes;3 trials;original paper does not specify all evaluation-wrapper details;HNS posthoc cross-protocol'))
assert len(ppo)==49,len(ppo)
write('ppo_original_49',ppo)
byd={x['game']:x for x in dqn};byp={x['game']:x for x in ppo};byo={x['game']:x for x in orig}
combined=[]
for g,z in ref.items():
 p=byp.get(g,{});o=byo.get(g,{})
 combined.append(dict(game=g,random=z['random'],human=z['human'],dqn=byd[g]['score'],dqn_hns_pct=byd[g]['hns_pct'],ppo=p.get('score'),ppo_hns_posthoc_pct=p.get('hns_dqn_zoo_pct'),dqn_nature=o.get('score'),nature_random=o.get('random_same_source'),nature_human=o.get('human_same_source'),nature_hns_own_pct=o.get('hns_same_source_pct'),nature_hns_dqn_zoo_pct=o.get('hns_dqn_zoo_pct')))
write('reference_scores_57',combined)
manifest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in raw.glob('*') if p.is_file()}
(ROOT/'source_sha256.json').write_text(json.dumps(manifest,indent=2)+'\n')
print({'human_random':len(ref),'dqn57':len(dqn),'dqn_nature49':len(orig),'ppo49':len(ppo)})
