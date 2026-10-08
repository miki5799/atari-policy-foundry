"""Focused next-run checks. RUN_SEATBELT_TESTS=1 enables real isolated workers.

All environment objects below are fake: these tests execute zero native frames.
"""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import time
import sys
import types
import unittest
from unittest.mock import Mock, patch

import test_support as diagnostics
from test_support import FakePolicyProcess, HERE, load_module


@unittest.skipUnless(os.environ.get("RUN_SEATBELT_TESTS") == "1", "requires macOS execution outside an enclosing sandbox")
class IsolatedValidationTests(unittest.TestCase):
    evaluate = diagnostics.BrokerFixture.evaluate

    def setUp(self):
        diagnostics.BrokerFixture.setUp(self)
        process_module = load_module("revision_policy_process", HERE.parents[1] / "policy_process.py")
        selected = Path(os.environ["TEST_MAIN_VENV_PYTHON"])
        self.module.PolicyProcess = lambda source: process_module.PolicyProcess(source, python=selected)


    def test_constructor_and_reset_hangs_are_bounded_and_free_of_frames(self):
        for method, bound in (("__init__",15),("reset",6)):
            source = f"class Policy:\n def {method}(self):\n  while True: pass\n def act(self,obs): return 0"
            started=time.monotonic()
            with self.subTest(method=method), self.assertRaises(Exception):
                self.evaluate(source=source)
            self.assertLess(time.monotonic()-started,bound)
            self.assertEqual(self.broker.charged_frames,0)
            self.assertEqual(self.broker.runtime.total_native_frames,0)


    def test_real_workers_reset_across_seeds_and_action_failures_stay_charged(self):
        source = "class Policy:\n def reset(self): self.n=0\n def act(self,obs):\n  assert obs['episode_step']==self.n\n  self.n+=1\n  return 0"
        self.evaluate(source=source,seeds=[0,1],max_steps=3)
        self.assertEqual(self.broker.charged_frames,24)
        self.assertEqual(self.broker.completed_frames,24)
        source = "class Policy:\n def act(self,obs): raise RuntimeError()"
        with self.assertRaises(Exception): self.evaluate(source=source,max_steps=4)
        self.assertEqual(self.broker.charged_frames,40)
        self.assertEqual(self.broker.completed_frames,24)


if __name__ == "__main__":
    unittest.main()
