"""OS-boundary tests; launch outside Codex's inherited sandbox on macOS.

These are synthetic policies/observations. No environment or evaluation seed
is used. A denied nested sandbox launch is an expected fail-closed result.
"""
import json
import os
from pathlib import Path
import socket
import time
import unittest

from policy_process import PolicyError, PolicyProcess, ROOT, DEFAULT_PYTHON

OBS = {"objects": [], "episode_step": 0}


class PolicyProcessTests(unittest.TestCase):
    def test_standard_library_memory_reset_and_print(self):
        source = """
import math, statistics
class Policy:
    def __init__(self): self.n = 0
    def reset(self): self.n = 0
    def act(self, obs):
        assert set(obs) == {'objects', 'episode_step'}
        print('Policy stdout must not corrupt protocol')
        self.n += int(statistics.mean([math.sqrt(4), 0]))
        return self.n
"""
        with PolicyProcess(source) as policy:
            self.assertEqual(policy.act(OBS), 1)
            self.assertEqual(policy.act(OBS), 2)
            policy.reset()
            self.assertEqual(policy.act(OBS), 1)

    def test_malicious_access_blocked(self):
        upstream = Path(DEFAULT_PYTHON).absolute().parents[2] / "upstream/src/jaxatari/games/jax_seaquest.py"
        self.assertTrue(upstream.is_file(), "security test must target actual shared source, not a missing worktree path")
        paths = [str(ROOT / "PROJECT_STATE.md"), str(upstream), str(Path.home() / ".codex/config.toml")]
        listener = socket.socket()
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        port = listener.getsockname()[1]
        source = f"""
import os, socket, subprocess
def denied(fn):
    try: fn()
    except PermissionError: return
    raise AssertionError('Access was not denied')
class Policy:
    def act(self, obs):
        for p in {paths!r}: denied(lambda: open(p).read())
        denied(lambda: os.listdir('/'))
        denied(lambda: open('/private/tmp/jax-policy-forbidden-write', 'w'))
        denied(lambda: socket.socket().connect(('127.0.0.1', {port})))
        denied(lambda: subprocess.run(['/usr/bin/true'], check=True))
        denied(lambda: os.fork())
        assert 'JAX_POLICY_TEST_SECRET' not in os.environ
        assert 'HOME' not in os.environ
        return 17
"""
        os.environ["JAX_POLICY_TEST_SECRET"] = "must-not-cross-boundary"
        try:
            with PolicyProcess(source) as policy:
                self.assertEqual(policy.act(OBS), 17)
        finally:
            listener.close()
            del os.environ["JAX_POLICY_TEST_SECRET"]

    def test_invalid_actions_fail_closed(self):
        for result in ("True", "18", "-1", "float('nan')", "'3'"):
            with self.subTest(result=result):
                with PolicyProcess(f"class Policy:\n def act(self, obs): return {result}") as policy:
                    with self.assertRaises(PolicyError):
                        policy.act(OBS)
                    self.assertIsNone(policy.process)

    def test_timeout_kills_worker(self):
        with PolicyProcess("class Policy:\n def act(self, obs):\n  while True: pass", timeout=.15) as policy:
            started = time.monotonic()
            with self.assertRaisesRegex(PolicyError, "timeout"):
                policy.act(OBS)
            self.assertLess(time.monotonic() - started, 1.)
            self.assertIsNone(policy.process)

    def test_private_observation_rejected(self):
        with PolicyProcess("class Policy:\n def act(self, obs): return 0") as policy:
            with self.assertRaises(ValueError):
                policy.act(dict(OBS, seed=123))
            with self.assertRaises(ValueError):
                policy.act({"objects": [{"spawn_timer": 3}], "episode_step": 0})


if __name__ == "__main__":
    unittest.main(verbosity=2)
