"""Retention and mailbox checks; no native simulation or learner launch."""
import gzip
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
from test_broker_diagnostics import load_module, HERE
import test_broker_diagnostics as diagnostics
from folds import DEFAULT_DEVELOPMENT_FOLDS


class RetentionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        runtime = types.ModuleType("runtime")
        runtime.LOCAL = runtime.ROOT = self.root
        broker = types.ModuleType("broker")
        broker.Broker = broker.final_episode = broker.write_json = None
        with patch.dict(sys.modules, runtime=runtime, broker=broker):
            self.supervisor=load_module("retention_supervisor", HERE/"supervisor.py")

    def test_compression_is_lossless_and_retry_is_harmless(self):
        path=self.root/"learner-events.jsonl"
        original=b'{"event":"public result"}\n'*10000
        path.write_bytes(original)
        self.supervisor.compress_artifact(path)
        self.assertFalse(path.exists())
        zipped=path.with_name(path.name+".gz")
        self.assertEqual(gzip.decompress(zipped.read_bytes()),original)
        self.assertLess(zipped.stat().st_size,len(original)//10)
        self.supervisor.compress_artifact(path)
        self.assertEqual(gzip.decompress(zipped.read_bytes()),original)

    def test_compression_failure_preserves_original(self):
        path=self.root/"learner-events.jsonl";path.write_bytes(b"evidence")
        with patch.object(self.supervisor.shutil,"copyfileobj",side_effect=OSError("disk full")):
            with self.assertRaises(OSError): self.supervisor.compress_artifact(path)
        self.assertEqual(path.read_bytes(),b"evidence")
        self.assertFalse(path.with_name(path.name+".gz.tmp").exists())

    def test_identity_excludes_historical_checks_but_tracks_production(self):
        root=self.root/"research/jaxatari/scaffolds"
        for name in ("common/runtime.py", "common/check.py", "template/environment.py",
                     "games/pong/GAME.md", "revision_v3_checks/capsule/environment.py"):
            p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text("fixture")
        # Unused named production files are allowed to be absent in this fixture.
        with patch.object(self.supervisor.subprocess,"check_output",side_effect=[b"",b"commit"]):
            identity=self.supervisor.runtime_identity()
        files=identity["files"]
        self.assertIn(str(root/"common/runtime.py"),files)
        self.assertIn(str(root/"template/environment.py"),files)
        self.assertNotIn(str(root/"common/check.py"),files)
        self.assertFalse(any("revision_v3_checks" in p for p in files))

    def test_supervisor_freezes_small_manifest_and_archives_success_and_failure(self):
        from test_experiments import Budget
        from experiments import Experiments
        import io
        for valid_policy in (True, False):
            with self.subTest(valid_policy=valid_policy):
                root=self.root/str(valid_policy);root.mkdir()
                capsule=root/"capsule";capsule.mkdir();private=root/"private"
                for name in ("RUN.md","TOOLS.md"):
                    (capsule/name).write_text("synthetic fixture")
                if valid_policy: (capsule/"policy.py").write_text("class Policy: pass")
                interpreter=self.root/"venv/bin/python";interpreter.parent.mkdir(parents=True,exist_ok=True)
                interpreter.write_text("fixture")
                cli=self.root/"codex";cli.write_text("fixture")
                config=dict(status="reserved-ready",game="mspacman",run_id="synthetic",model="fixture",
                    reasoning_effort="high",learning_seconds=7200,native_frame_budget=1000000,
                    development_folds=DEFAULT_DEVELOPMENT_FOLDS,
                    evaluation_seeds=list(range(100,120)),evaluation_max_decisions=200000,
                    evaluation_episode_timeout_seconds=7200,upstream_commit="fixture",
                    capsule_dir=str(capsule),private_dir=str(private),learner_python=str(interpreter),
                    codex_executable=str(cli),reservation_path=str(root/"reservation.json"))
                for name in ("config.json","reservation.json"):
                    (root/name).write_text(json.dumps(config))
                (root/"capsule-manifest.json").write_text(json.dumps({p.name:self.supervisor.sha(p) for p in capsule.iterdir()}))
                class Backend(Budget):
                    def __init__(self, capsule, private, deadline, budget, *, game, development_folds=None):
                        super().__init__(private);self.experiments=Experiments(self)
                        self.development_folds.claim("validation-a")
                        self.development_folds.claim("validation-b")
                    def status(self):
                        return {**super().status(),"seconds_remaining":1000,
                                "native_frame_budget":self.frame_budget,
                                "development_folds":self.development_folds.snapshot()}
                    def close(self): self.experiments.close()
                class Child:
                    returncode=0;pid=999999
                    def __init__(self): self.stdin=io.StringIO()
                    def poll(self): return 0
                    def wait(self, **kwargs): return 0
                def launch(cmd, **kwargs):
                    if cmd[0] == "/usr/bin/caffeinate": return Child()
                    if "--episode" in cmd:
                        Path(cmd[5]).write_text(json.dumps(dict(seed=int(cmd[4]),status="completed",
                                                             outcome="game_over",**{"return":0})))
                    else:
                        kwargs["stdout"].write('{"event":"synthetic learner"}\n')
                    return Child()
                s=self.supervisor
                s.Broker=Backend
                def write(path,data): Path(path).write_text(json.dumps(data))
                s.write_json=write
                with patch("sys.argv",["supervisor.py","--config",str(root/"config.json")]), \
                     patch.object(s,"runtime_identity",return_value={"upstream_commit":"fixture","files":{}}), \
                     patch.object(s.learner_runtime,"prepare",return_value={"cli_options":[],"environment":{},"identity":{}}), \
                     patch.object(s.learner_runtime,"python_identity",return_value={}), \
                     patch.object(s.subprocess,"Popen",side_effect=launch):
                    if valid_policy: s.main()
                    else:
                        with self.assertRaisesRegex(RuntimeError,"eligible"): s.main()
                self.assertTrue((private/"learner-events.jsonl.gz").is_file())
                self.assertTrue((private/"public-history.sqlite.gz").is_file())
                self.assertFalse((private/"learner-events.jsonl").exists())
                status=json.loads((private/"status.json").read_text())
                self.assertEqual(status["state"],"completed" if valid_policy else "failed")
                if valid_policy:
                    freeze=json.loads((private/"frozen/freeze.json").read_text())
                    self.assertFalse(freeze["stop_certificate_required"])
                    self.assertEqual(freeze["research_artifacts"],{})
                    self.assertNotIn("runtime",freeze)
                    self.assertEqual(freeze["runtime_manifest_sha256"],s.sha(private/"runtime-before.json"))
                    self.assertEqual(json.loads((private/"run-config.json").read_text()),config)


class MailboxTests(unittest.TestCase):
    setUp=diagnostics.DiagnosticsTests.setUp

    def test_uncollected_response_prevents_duplicate_execution(self):
        api=self.broker.experiments;sid=api.open()["session"];api.reset(sid,0)
        rid="a"*32
        request=self.broker.mailbox/"requests"/(rid+".json")
        request.write_text(json.dumps(dict(op="experiment",method="steps",session=sid,actions=[1])))
        self.assertTrue(self.broker.poll_once())
        self.assertFalse(self.broker.poll_once())
        self.assertEqual(self.broker.completed_frames,4)

    def test_client_cleans_success_after_reading_and_keeps_failure(self):
        client=load_module("cleanup_client",HERE.parent/"template/lab.py")
        client.CAPSULE=self.broker.capsule
        class FixedUUID:
            hex="b"*32
        def answer(_): self.broker.poll_once()
        with patch.object(client.uuid,"uuid4",return_value=FixedUUID()), patch.object(client.time,"sleep",answer):
            self.assertTrue(client.exchange({"op":"status"})["ok"])
            self.assertFalse(list((self.broker.mailbox/"requests").glob("*.json")))
            self.assertFalse(list((self.broker.mailbox/"responses").glob("*.json")))
            self.assertFalse(client.exchange({"op":"unknown"})["ok"])
            self.assertEqual(len(list((self.broker.mailbox/"requests").glob("*.json"))),1)
            self.assertEqual(len(list((self.broker.mailbox/"responses").glob("*.json"))),1)


if __name__=="__main__":unittest.main()
