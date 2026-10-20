"""Pi source/transport checks: stdlib mocks and bounded pure metadata only."""
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from jaxatari_harness.backends.pi import PiBackend
from jaxatari_harness.backends.pi import contracts, event_contract, process_tree, runtime
from jaxatari_harness.recipes import ResolvedRecipe, canonical


ROOT = Path(__file__).resolve().parents[2]
PIN = "87e8df5097cc5220bb3b664edbe36aadaabf78ec"


@lru_cache(None)
def source(path):
    return subprocess.check_output(["git", "-C", str(ROOT), "show", PIN + ":" + path])


class PiBackendChecks(unittest.TestCase):
    def fixture(self, directory):
        root = Path(directory).resolve()
        capsule, private, sdk = root / "capsule", root / "private", root / "sdk"
        capsule.mkdir(); private.mkdir(); sdk.mkdir()
        node, sandbox, python, forbidden = [root / name for name in ("node", "sandbox", "python", "trusted")]
        for path in (node, sandbox, python, forbidden): path.write_text("synthetic fixture " + path.name)
        for name in ("RUN.md", "TOOLS.md"):
            (capsule / name).write_text("{{LEARNING_START_UTC}} {{LEARNING_DEADLINE_UTC}}")
        identity = {"schema": "synthetic-metadata-fixture", "provider": "openai-codex",
                    "model": "explicit-model", "effort": "high"}
        contract = {"public_api": "instruments-v412", "policy_format": "python-bundle",
                    "capabilities": ["evaluation", "sessions", "public-history", "checkpoints",
                                     "instruments", "repair", "policy-bundle"]}
        quota = event_contract.profile(log_bytes=8 * 16384, event_slots=8, streams=2)
        selected = {"provider": "openai-codex", "pi_adapter_revision": contracts.V2,
                    "pi_event_revision": event_contract.REVISION, "pi_event_contract": quota,
                    "pi_event_contract_sha256": event_contract.identity(quota),
                    "pi_pre_reservation_identity": identity, "broker_contract": contract}
        profile = {"id": "synthetic-pi", "controller": "autonomous", "backend": "pi",
                   "source_commit": PIN, "learning_seconds": 100, **contract, "backend_options": selected}
        recipe = ResolvedRecipe(canonical({"schema_version": 1, "profile": profile,
                                          "model": "explicit-model", "reasoning_effort": "high"}))
        public = {"identity": {"selected_path": str(python), "executable": str(python)},
                  "cli_options": ["-c", 'default_permissions="learning"'],
                  "environment": {"PATH": "public-python", "PYTHONNOUSERSITE": "1"}}
        backend = PiBackend(node, python, [forbidden], sandbox_executable=sandbox, sdk_root=sdk)
        return backend, recipe, capsule, private, node, sandbox, python, forbidden, public, identity

    def broker(self, recipe, now, mode):
        broker = SimpleNamespace(profile=recipe.as_dict()["profile"], deadline=1001,
            status=Mock(return_value={"charged_native_frames": 12, "completed_native_frames": 8}),
            public_dispatch=Mock(), evaluations=SimpleNamespace(dispatch=Mock()),
            experiments=SimpleNamespace(dispatch=Mock(), history=Mock(), clone=Mock(), restore=Mock()))
        def poll():
            if mode == "broker-error": raise RuntimeError("primary Broker failure")
            now[0] = 1002
            return True
        broker.poll_once = Mock(side_effect=poll)
        return broker

    def test_exact_source_kernels_pins_closure_and_declared_contract(self):
        provenance = json.loads((runtime.DIRECTORY / "PROVENANCE.json").read_text())
        self.assertEqual(provenance["source_commit"], PIN)
        for filename, record in provenance["files"].items():
            pinned = source(record["source_path"])
            self.assertEqual(sha256(pinned).hexdigest(), record["sha256"])
            if not record["adapted"]:
                self.assertEqual((runtime.DIRECTORY / filename).read_bytes(), pinned)
        self.assertEqual(runtime.pin()["version"], "1.0.2")
        self.assertEqual(runtime.pin()["node"]["version"], "v26.8.2")
        adapter = (runtime.DIRECTORY / "adapter.mjs").read_text()
        file_list = json.loads(adapter.split("const sourceFiles=", 1)[1].split(";", 1)[0])
        self.assertEqual(file_list, list(runtime.SOURCE_FILES))
        pinned_adapter = source("research/jaxatari/pi-adapter/adapter.mjs").decode()
        marker = "export function cleanupPreserving"
        self.assertEqual(adapter.split(marker, 1)[1], pinned_adapter.split(marker, 1)[1].replace(
            "public_contract:'unchanged v4.1.2 public capsule and broker; SDK serialization/system framing differs from Codex'",
            "public_contract:config.pi_broker_contract"))
        pinned_runner = source("research/jaxatari/pi-adapter/runner.mjs").decode()
        self.assertEqual((runtime.DIRECTORY / "runner.mjs").read_text(), pinned_runner.replace(
            "verifySourceClosure(config);\n", "verifySourceClosure(config);\n"
            "if(config.qualification_mode||config.pi_models_path!=null)throw Error('Qualification runtimes and custom registries are unavailable');\n"
        ).replace("'status.json'", "'learner-status.json'"))
        source_events = {}
        exec(compile(source("research/jaxatari/pi-adapter/event_contract.py"), "<pinned-pi-event-contract>", "exec"), source_events)
        for capacity in (3 * 16384, 8 * 16384, 64 * 1024**2):
            self.assertEqual(event_contract.profile(capacity), source_events["profile"](capacity))
        with tempfile.TemporaryDirectory() as directory:
            backend, recipe, _, private, node, sandbox, _, _, _, _ = self.fixture(directory)
            selected = contracts.options(recipe.as_dict()["profile"])
            self.assertEqual(selected["pi_adapter_revision"], contracts.V2)
            config = {"pi_source_closure": runtime.source_closure(), "pi_node_executable": str(node),
                      "codex_executable": str(sandbox)}
            with self.assertRaisesRegex(ValueError, "pinned Node"):
                runtime.verify(config)
            invalid = recipe.as_dict()["profile"]
            invalid["backend_options"]["broker_contract"]["policy_format"] = "single-file"
            with self.assertRaisesRegex(ValueError, "Broker contract"):
                contracts.options(invalid)
            invalid["backend_options"]["resume_file"] = "not-supported"
            with self.assertRaisesRegex(ValueError, "supported Pi"):
                contracts.options(invalid)

    def test_prepare_and_owned_stop_lifecycle_with_mocked_transport(self):
        for mode in ("deadline", "natural-exit", "broker-error", "hooks", "identity"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                backend, recipe, capsule, private, node, sandbox, python, forbidden, public, identity = self.fixture(directory)
                if mode == 'deadline':
                    data=recipe.as_dict()
                    backend.pre_reservation_identity=data['profile']['backend_options'].pop('pi_pre_reservation_identity')
                    recipe=ResolvedRecipe(canonical(data))
                now = [1000]
                broker = self.broker(recipe, now, mode)
                child = Mock(pid=12345, returncode=None)
                child.poll.side_effect = lambda: child.returncode
                if mode == "natural-exit":
                    broker.poll_once.side_effect = lambda: setattr(child, "returncode", 0) or True
                if mode == "hooks": broker.experiments.history = None
                def stop(process, *, force):
                    self.assertIs(process, child); self.assertTrue(force)
                    if mode == "broker-error": raise RuntimeError("cleanup failure")
                    if mode == "natural-exit":
                        return {"status": "root-already-exited", "live_owned_tree_verified": False}
                    child.returncode = -9
                    return {"status": "stopped", "live_owned_tree_verified": True, "owned": []}
                parent = {"PATH": "parent-path", "LANG": "C", "CODEX_HOME": "/not-imported",
                          "OPENAI_API_KEY": "not-imported", "NODE_REPL_HISTORY": "not-imported"}
                with patch.dict(os.environ, parent, clear=True), \
                     patch.object(runtime, "verify_selection", return_value=identity) as inspect, \
                     patch.object(runtime, "verify"), \
                     patch("jaxatari_harness.backends.pi.backend.learner_runtime.prepare", return_value=public) as preflight, \
                     patch("jaxatari_harness.backends.pi.backend.learner_runtime.python_identity", return_value=public["identity"]), \
                     patch("jaxatari_harness.backends.pi.backend.subprocess.Popen", return_value=child) as launch, \
                     patch.object(process_tree, "stop", side_effect=stop) as close, \
                     patch("jaxatari_harness.backends.pi.backend.time.time", side_effect=lambda: now[0]):
                    backend.prepare(recipe, capsule, private)
                    preflight.assert_called_once_with(capsule, python, sandbox,
                                                       (forbidden, private / "pi-run-config.json"))
                    launch.assert_not_called()
                    if mode == "identity": inspect.side_effect = ValueError("runtime identity drift")
                    if mode == "deadline":
                        outcome = backend.run(recipe, capsule, private, broker)
                        self.assertEqual(outcome.exit_code, -9)
                        self.assertTrue(outcome.deadline_reached)
                        status = json.loads((private / "learner-status.json").read_text())
                        self.assertEqual(status["session_receipt_status"], "missing-interrupted-or-failed")
                    else:
                        message = {"natural-exit": "closure is unqualified", "broker-error": "primary Broker failure",
                                   "hooks": "hook is unavailable", "identity": "identity drift"}[mode]
                        with self.assertRaisesRegex((ValueError, RuntimeError), message):
                            backend.run(recipe, capsule, private, broker)
                    if mode in ("hooks", "identity"):
                        launch.assert_not_called(); close.assert_not_called()
                    else:
                        self.assertEqual(launch.call_args.args[0], [str(node), str(runtime.DIRECTORY / "runner.mjs"),
                            "--config", str(private / "pi-run-config.json")])
                        self.assertEqual(launch.call_args.kwargs["env"], {"LANG": "C", "HOME": str(private / "pi-home"),
                            "PI_CODING_AGENT_DIR": str(private / "pi-home"), **public["environment"]})
                        close.assert_called_once()
                    if mode == "broker-error":
                        status = json.loads((private / "learner-status.json").read_text())
                        self.assertIn("cleanup failure", status["cleanup_errors"][0])
                    with self.assertRaisesRegex(RuntimeError, "prepare is required"):
                        backend.run(recipe, capsule, private, broker)

    def test_inspection_is_metadata_only_and_bounded_events_preserve_known_effect(self):
        with patch.object(runtime.subprocess, "run", return_value=SimpleNamespace(stdout='{"identity":"fixture"}')) as invoke, \
             patch.dict(os.environ, {"LANG": "C", "OPENAI_API_KEY": "not-imported", "CODEX_HOME": "/not-imported"}, clear=True):
            result = runtime.inspect_selection("/explicit/node", "/explicit/sdk", provider="openai-codex",
                                              model="explicit-model", reasoning_effort="high")
        self.assertEqual(result, {"identity": "fixture"})
        self.assertEqual(invoke.call_args.kwargs["env"], {"LANG": "C"})
        self.assertEqual(invoke.call_args.args[0][:2], ["/explicit/node", str(runtime.DIRECTORY / "inspect_model.mjs")])
        if shutil.which("node") is None:
            self.skipTest("pure metadata Node check unavailable; no SDK qualification attempted")
        script = r'''
import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';
import {EventBridgeV2} from './src/jaxatari_harness/backends/pi/event-bridge.mjs';
import {profile,stable,digest} from './src/jaxatari_harness/backends/pi/events-v2.mjs';
const directory=process.argv[1],selected=profile({log_bytes:3*16384,event_slots:3,streams:1});
const bridge=new EventBridgeV2({config:{run_id:'synthetic-metadata',pi_adapter_revision:'foundry-pi-adapter-event-v2.1',
  pi_event_revision:'foundry-pi-events-v2.1',pi_event_contract:selected,pi_event_contract_sha256:digest(stable(selected))},
  privateDir:directory,identity:{harness:'pi-sdk',version:'1.0.2',model:'synthetic',provider:'synthetic'}});
let effects=0;await assert.rejects(bridge.tool('blocked',{},null,async()=>{effects++;return {isError:false}}));
assert.equal(effects,0);bridge.close();
const post=Object.create(EventBridgeV2.prototype),failure=Error('metadata sink failed'),known={content:[{type:'text',text:'known effect result'}]};
post.writer={failure:null,check(){if(this.failure)throw this.failure},admit(){return {}},
  emit(type){if(type==='tool_completed')throw failure},poison(error){this.failure=error;return error}};
post.abort=null;
assert.equal(await post.tool('known',{},null,async()=>{effects++;return known}),known);
await assert.rejects(post.tool('next',{},null,async()=>{effects++;return known}));
assert.equal(effects,1);console.log('bounded pre-effect admission and post-effect result preserved');
'''
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run([shutil.which("node"), "--input-type=module", "-e", script, str(Path(directory).resolve())],
                                    cwd=ROOT, capture_output=True, text=True, timeout=10, check=True)
        self.assertIn("result preserved", result.stdout)

    def test_explicit_credential_source_is_private_and_source_provisioning_is_exclusive(self):
        with tempfile.TemporaryDirectory() as directory:
            backend, recipe, capsule, private, node, sandbox, python, forbidden, public, identity = self.fixture(directory)
            auth_source = Path(directory).resolve() / "explicit-synthetic-auth.json"
            synthetic = '{"synthetic-fixture":"not-a-real-provider-credential"}'
            auth_source.write_text(synthetic)
            backend = PiBackend(node, python, [forbidden], sandbox_executable=sandbox,
                                sdk_root=Path(directory).resolve() / "sdk", pi_auth_source=auth_source)
            with patch.object(runtime, "verify_selection", return_value=identity), \
                 patch.object(runtime, "verify"), \
                 patch("jaxatari_harness.backends.pi.backend.learner_runtime.prepare", return_value=public) as preflight:
                backend.prepare(recipe, capsule, private)
            preflight.assert_called_once_with(capsule, python, sandbox,
                (forbidden, private / "pi-run-config.json", auth_source))
            config = json.loads((private / "pi-run-config.json").read_text())
            self.assertEqual(config["pi_auth_source"], str(auth_source))
            self.assertFalse((private / "pi-home").exists())
            self.assertNotIn(synthetic, (private / "pi-run-config.json").read_text())
            for path in capsule.rglob("*"):
                if path.is_file(): self.assertNotIn(synthetic, path.read_text())
            # Execute only the exact source-owned copy/chmod block. No SDK,
            # provider runtime, credential discovery or real credential read.
            if shutil.which("node") is None:
                self.skipTest("pure Node credential-copy check unavailable")
            script = r'''
import assert from 'node:assert/strict';import fs from 'node:fs';import path from 'node:path';
const [adapter,auth,privateDir]=process.argv.slice(1),agentDir=path.join(privateDir,'pi-home');
const code=fs.readFileSync(adapter,'utf8').split('  if(!providedRuntime && config.pi_auth_source && !resumeFile) {')[1].split('\n  }')[0];
const copy=new Function('fs','path','config','agentDir',code);fs.mkdirSync(agentDir,{mode:0o700});
copy(fs,path,{pi_auth_source:auth},agentDir);
assert.equal(fs.readFileSync(path.join(agentDir,'auth.json'),'utf8'),fs.readFileSync(auth,'utf8'));
assert.equal(fs.statSync(path.join(agentDir,'auth.json')).mode&0o777,0o600);
assert.equal(fs.statSync(agentDir).mode&0o777,0o700);
assert.throws(()=>copy(fs,path,{pi_auth_source:auth},agentDir),{code:'EEXIST'});
console.log('source credential provisioning is private and exclusive');
'''
            result = subprocess.run([shutil.which("node"), "--input-type=module", "-e", script,
                str(runtime.DIRECTORY / "adapter.mjs"), str(auth_source), str(private)],
                capture_output=True, text=True, timeout=10, check=True)
            self.assertIn("private and exclusive", result.stdout)
            self.assertEqual(auth_source.read_text(), synthetic)


if __name__ == "__main__":
    unittest.main()
