import unittest
from export_videos import upper_middle, default_media
from pathlib import Path
import gzip
import hashlib
import json
import sys
import tempfile
from unittest.mock import patch
import export_videos

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
from jaxatari_harness import storage as run_storage

class StorageInputTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.repo=Path(self.tmp.name).resolve();self.old=self.repo/'.local/ocatari/runs/fixture';self.current=self.repo/'.runs/kingkong/fixture'
  self.current.mkdir(parents=True)
  self.write(self.repo/'.runs/index.json',{'schema':'foundry-run-index-v1','records':[{'record_id':'fixture','run_id':'ocatari-fixture','path':str(self.old),'current_path':str(self.current),'available':True}], 'technical_packages':[]})
  self.write(self.repo/'.runs/_control/relocations.json',{'rules':[{'original_prefix':str(self.old),'target_prefix':str(self.current)}]})
  self.addCleanup(patch.stopall)
  patch.object(run_storage,'install_root',return_value=self.repo).start()
  patch.object(export_videos,'storage_runtime',return_value=run_storage).start()
 def write(self,path,value,compressed=False):
  path.parent.mkdir(parents=True,exist_ok=True);content=(json.dumps(value)+'\n').encode()
  if compressed:path.with_name(path.name+'.gz').write_bytes(gzip.compress(content))
  else:path.write_bytes(content)
  return content
 def test_catalog_relocation_gzip_and_tombstones(self):
  content=self.write(self.current/'config.json',{'run_id':'ocatari-fixture'},True)
  entry={'root':str(self.old),'run_id':'ocatari-fixture'}
  self.assertEqual(export_videos.resolve_entry(entry,self.repo)['root'],str(self.current))
  self.assertEqual(entry['root'],str(self.old))
  self.assertEqual(export_videos.read(self.old/'config.json',self.repo)['run_id'],'ocatari-fixture')
  self.assertEqual(export_videos.sha(self.old/'config.json',self.repo),hashlib.sha256(content).hexdigest())
  self.write(self.repo/'.runs/index.json',{'schema':'foundry-run-index-v1','records':[{'record_id':'fixture','path':str(self.old),'available':False,'kind':'deleted'}]})
  with self.assertRaisesRegex(ValueError,'absent or deleted'):export_videos.resolve_entry(entry,self.repo)
 def test_ocatari_preflight_reads_selected_gzip_summary_and_rejects_changed_support(self):
  cap=self.current/'capsule';policy=cap/'envs/kingkong/policies/policy.py';support=policy.with_name('jump_arc.py')
  policy.parent.mkdir(parents=True);policy.write_bytes(b'from jump_arc import Policy\n');support.write_bytes(b'class Policy: pass\n')
  hashes={str(p.relative_to(cap)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (policy,support)}
  summary=self.current/'capsule/envs/kingkong/out/held_out_selected.summary.json'
  old_summary=self.old/summary.relative_to(self.current)
  index=json.loads((self.repo/'.runs/index.json').read_text());index['records'][0]['result_path']=str(old_summary);self.write(self.repo/'.runs/index.json',index)
  self.write(self.current/'config.json',{'python':'/recorded/python'},True)
  self.write(self.current/'private/runtime-identity.json',{'hashes':{},'versions':{}},True)
  self.write(self.current/'input-manifest.json',{},True)
  self.write(cap/'envs/kingkong/game.json',{'frameskip':4,'grounding':'fixture','repeat_action_probability':.25})
  episode={'seed':7,'return':3,'steps':2,'outcome':'terminated','deaths':1}
  self.write(summary,{'episodes':[episode],'regime':{'frameskip':4,'grounding':'fixture','repeat_action_probability':.25},'artifact':{'policy':str(self.old/policy.relative_to(self.current)),'sha256':hashes[str(policy.relative_to(cap))],'source_manifest':hashes}},True)
  entry={'root':str(self.old),'run_id':'ocatari-fixture','game':'kingkong','episode':episode}
  pin=export_videos.validate_ocatari(entry,self.repo)
  self.assertEqual(pin['policy'],str(policy));self.assertEqual(pin['episode'],episode)
  support.write_bytes(b'changed\n')
  with self.assertRaisesRegex(ValueError,'policy source changed'):export_videos.validate_ocatari(entry,self.repo)

class SelectionTests(unittest.TestCase):
 def test_video_output_belongs_to_dashboard_project(self):
  self.assertEqual(default_media('/tmp/dev/atari_policy_foundry_mirror'),Path('/tmp/dev').resolve()/'dashboard-atari-learner/.local/videos')
 def test_even_selects_better_of_middle_pair(self):
  rows=[{'seed':i,'return':r,'status':'completed'} for i,r in enumerate([8,1,4,2])]
  self.assertEqual(upper_middle(rows)['return'],4)
 def test_odd_selects_middle(self):
  self.assertEqual(upper_middle([{'seed':1,'return':1},{'seed':2,'return':3},{'seed':3,'return':2}])['return'],2)
 def test_ties_are_stable_and_failures_excluded(self):
  self.assertEqual(upper_middle([{'seed':2,'return':4},{'seed':1,'return':4},{'seed':3,'return':100,'status':'failed'}])['seed'],2)
 def test_missing_final_cannot_fabricate_video(self):
  with self.assertRaises(ValueError):upper_middle([])
if __name__=='__main__':unittest.main()
