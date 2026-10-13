"""Source-closure, immutable submission and real-worker tests; no game frames."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

TEMPLATE = Path(__file__).resolve().parents[1] / 'template'
sys.path.insert(0, str(TEMPLATE))
from policy_bundle import capture_policy, pack_policy, freeze_policy, verify_frozen_policy


class BundleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.policy = self.root / 'policy'
        self.policy.mkdir()
        (self.policy / 'policy.py').write_text('from behavior import Agent\ndef make_policy(): return Agent()\n')
        (self.policy / 'behavior').mkdir()
        (self.policy / 'behavior/__init__.py').write_text('from .agent import Agent\n')
        (self.policy / 'behavior/agent.py').write_text('from .values import VALUE\nclass Agent:\n def act(self, obs): return VALUE\n')
        (self.policy / 'behavior/values.py').write_text('VALUE = 3\n')

    def execute(self, source):
        program = source + '\nprint(Policy().act({"objects": [], "episode_step": 0}))\n'
        return subprocess.check_output([sys.executable, '-I', '-S', '-c', program], text=True).strip()


    def test_freeze_and_tamper_detection_cover_all_source_files(self):
        out = self.root / 'frozen'
        manifest = freeze_policy(self.root, out)
        self.assertTrue(verify_frozen_policy(out, manifest))
        (out / 'policy-sources/behavior/values.py').write_text('VALUE = 17\n')
        self.assertFalse(verify_frozen_policy(out, manifest))


@unittest.skipUnless(os.environ.get('RUN_SEATBELT_TESTS') == '1', 'opt-in real Seatbelt workers')
class IsolatedBundleTests(unittest.TestCase):
    setUp = BundleTests.setUp
    def test_real_package_worker_reset_and_filesystem_denial(self):
        sys.path.insert(0, str(TEMPLATE.parents[1]))
        import policy_process
        python = os.environ['POLICY_TEST_PYTHON']
        (self.policy / 'behavior/agent.py').write_text('''import os
from .values import VALUE
class Agent:
 def __init__(self): self.n=0
 def reset(self): self.n=0
 def act(self, obs):
  try: open('/private/tmp/forbidden-bundle-write','w')
  except PermissionError: pass
  else: raise AssertionError('filesystem write allowed')
  try: open(''' + repr(str(TEMPLATE / 'RUN.md')) + ''').read()
  except PermissionError: pass
  else: raise AssertionError('repository read allowed')
  self.n+=1
  return 'RIGHT' if self.n==1 else 'LEFT'
''')
        with policy_process.PolicyProcess(pack_policy(self.policy), python=python) as worker:
            self.assertEqual(worker.act({'objects':[], 'episode_step':0}), 3)
            self.assertEqual(worker.act({'objects':[], 'episode_step':1}), 4)
            worker.reset()
            self.assertEqual(worker.act({'objects':[], 'episode_step':0}), 3)


if __name__ == '__main__': unittest.main()
