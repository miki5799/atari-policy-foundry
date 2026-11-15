"""Changed process wrapper: preserve timeout prefixes; no invented success."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from jaxatari_harness.configuration import compile_run
from jaxatari_harness.recipes import ResolvedRecipe, canonical
from jaxatari_harness.evaluation import SubprocessFinalEvaluator
from jaxatari_harness.execution import FrozenPolicy

class FinalFailures(unittest.TestCase):

    def test_timeout_and_missing_terminal_result_are_explicit(self):
        base = compile_run({'task': {'game': 'frostbite'},
                            'objective': {'metric': 'episode_return'}}).contract
        profile = {**base, 'final_timeout_seconds': 7200,
                   'evaluation_contract': {'metric': 'episode_return'}}
        recipe = ResolvedRecipe(canonical({'contract': profile}))
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            policy = root / 'policy.py'
            policy.write_text('fixture')
            frozen = FrozenPolicy(str(policy), hashlib.sha256(policy.read_bytes()).hexdigest(), 'python-bundle')
            for timeout in (True, False):

                class Process:
                    pid = 987654321
                    returncode = 0

                    def __init__(self, command, *, env, **kwargs):
                        self_test.assertTrue(env['PYTHONPATH'].endswith('/fixture/simulator/upstream/src'))
                        self.first = True
                        if timeout:
                            Path(command[-1]).write_text(json.dumps({'seed': 100, 'status': 'running', 'return': 7}))

                    def wait(self, timeout=None):
                        if self.first and timeout == 7200 and outer_timeout:
                            self.first = False
                            raise subprocess.TimeoutExpired('fixture', timeout)
                        return self.returncode
                outer_timeout, self_test = timeout, self
                with patch('jaxatari_harness.evaluation.subprocess.Popen', Process), \
                     patch('jaxatari_harness.evaluation.local_root', return_value=Path('/fixture/simulator')), \
                     patch('jaxatari_harness.evaluation.os.killpg') as kill:
                    result = SubprocessFinalEvaluator('/fixture/python').evaluate(recipe, frozen, (100,), root / str(timeout))
                    self.assertEqual(kill.call_args.args[0], 987654321)
                row = result['episodes'][0]
                self.assertEqual(row['status'], 'censored' if timeout else 'failed')
                self.assertEqual(result['status'], 'completed_with_limitations')
                if timeout:
                    self.assertEqual(row['return'], 7)
