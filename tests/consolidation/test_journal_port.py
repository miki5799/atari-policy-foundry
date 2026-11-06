"""Pinned journal/context boundaries only; no simulator/model/backend imports."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from jaxatari_harness.capabilities import journal
from jaxatari_harness.configuration import method_profile
from jaxatari_harness.resources import text as resource_text


REPOSITORY = Path(__file__).resolve().parents[2]
JOURNAL_PIN = "73f2f88fbcb489520164a4e1b375e27313593260"
CONTEXT_PIN = "2722a5b53641e9954df2ba7812f389d8fdeab279"
FOUNDATION_PIN = "edb8e4fbd39d0423b96964a44922a1d8d286f0d1"
PREFIX = "research/jaxatari/scaffolds/"
POLICY = "# exact UTF-8 identity: λ\nclass Policy:\n def act(self, observation): return 0\n\n"


@lru_cache(None)
def source(pin, path):
    return subprocess.check_output(["git", "-C", str(REPOSITORY), "show", f"{pin}:{path}"])


def original_class():
    namespace = {"__name__": "pinned_source_journal"}
    exec(compile(source(JOURNAL_PIN, PREFIX + "common/research_contract.py"),
                 "pinned-research-contract", "exec"), namespace)
    return namespace["ResearchContract"]


def declaration(capability):
    return capability.dispatch(dict(method="declare", hypothesis="claim", prediction="prediction", test="test"))["id"]


def resolve(capability, token, receipt):
    return capability.dispatch(dict(method="result", id=token, observed="observed", revision="revised",
                                    evidence_refs=[receipt]))


def submit(capability, source_code=POLICY):
    return capability.dispatch(dict(method="submit", source=source_code, rationale="selected",
                                    unresolved=[], next_experiments=[]))


def event(capability, reference, fold, *, completed=True, count=4):
    digest = sha256(POLICY.encode()).hexdigest()
    capability.observe_event(dict(type="evaluation_submitted", job=reference, sha256=digest,
                                  fold=fold, seeds=[8, 9, 10, 11]))
    capability.observe_event(dict(type="async_evaluation_completed", job=reference,
        status="completed" if completed else "failed",
        episodes=[dict(status="completed", outcome="decision_guard")] * count))


class JournalPort(unittest.TestCase):
    def trace(self, implementation, path):
        status = lambda: dict(seconds_remaining=60, deadline=1000, charged_native_frames=128,
                              completed_native_frames=128, native_frame_budget=1000000)
        capability = (journal.Journal(SimpleNamespace(private=path, status=status), variant="opencode-reimagined-v1")
                      if implementation is journal.Journal else implementation(path, status))
        outputs = []
        def error(call):
            try:
                call()
            except ValueError as exc:
                return str(exc)
            self.fail("expected public contract refusal")
        old = capability.receipt(dict(op="experiment", method="steps"), {"rows": [{"reward": 0}]}, "old")
        token = declaration(capability)
        outputs.append(error(lambda: resolve(capability, token, old)))
        nonmeasurement = capability.receipt(dict(op="status"), status(), "status")
        outputs.append(error(lambda: resolve(capability, token, nonmeasurement)))
        capability.observe_event(dict(type="evaluation_submitted", job="a", sha256=sha256(POLICY.encode()).hexdigest(),
                                      fold="model-validation-1", seeds=[8, 9, 10, 11]))
        late = declaration(capability)
        capability.observe_event(dict(type="async_evaluation_completed", job="a", status="completed",
            episodes=[dict(status="completed", outcome="decision_guard")] * 4))
        receipt = capability.receipt(dict(op="evaluation", method="result", job="a"),
                                     dict(job="a", status="completed"), "a-result")
        outputs.append(error(lambda: resolve(capability, late, receipt)))
        outputs.append(resolve(capability, token, receipt))
        outputs.append(error(lambda: resolve(capability, token, receipt)))
        event(capability, "b", "promotion/1", count=3)
        outputs.append(error(lambda: submit(capability)))
        event(capability, "c", "promotion-1", completed=False)
        outputs.append(error(lambda: submit(capability)))
        event(capability, "d", "promotion-1")
        outputs.append(error(lambda: submit(capability, POLICY + "# changed\n")))
        outputs.append(submit(capability))
        outputs.append(error(lambda: declaration(capability)))
        outputs.append(capability.dispatch(dict(method="context", id=token)))
        outputs.append(capability.context())
        rows = [json.loads(line) for line in capability.journal.read_text().splitlines()]
        self.assertEqual([row["sequence"] for row in rows], list(range(1, len(rows) + 1)))
        self.assertNotIn(str(path), json.dumps(outputs))
        return outputs, rows, (path / "accepted-policy.py").read_bytes(), json.loads((path / "accepted-submission.json").read_text())

    def test_order_provenance_exact_source_and_durable_receipts_match_pin(self):
        self.assertEqual(source(JOURNAL_PIN, PREFIX + "common/research_contract.py"),
                         source(CONTEXT_PIN, PREFIX + "common/research_contract.py"))
        with tempfile.TemporaryDirectory() as temporary, patch.object(journal.time, "time", return_value=777):
            root = Path(temporary)
            old, new = root / "old", root / "new"
            old.mkdir(); new.mkdir()
            self.assertEqual(self.trace(original_class(), old), self.trace(journal.Journal, new))

    def accepted(self, root):
        capability = journal.Journal(SimpleNamespace(private=root, status=lambda: dict(seconds_remaining=60)),
                                     variant="opencode-reimagined-v1")
        token = declaration(capability)
        ref = capability.receipt(dict(op="experiment", method="steps"), {"rows": []}, "steps")
        resolve(capability, token, ref)
        event(capability, "a", "model-validation-1")
        event(capability, "b", "promotion-1")
        return capability

    def test_explicit_acceptance_event_freeze_input_and_persistence_failure(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            capability = self.accepted(root)
            self.assertFalse(capability.accepted_event.is_set())
            self.assertIsNone(capability.accepted_policy)
            prefix = capability.journal.read_bytes()
            accepted = submit(capability)
            self.assertTrue(capability.accepted_event.is_set())
            self.assertTrue(capability.journal.read_bytes().startswith(prefix))
            accepted["policy_sha256"] = "mutated public return"
            capability.accepted_submission["budget"]["seconds_remaining"] = 0
            (root / "policy.py").write_text("mutable current policy differs")
            selected = capability.accepted_policy
            self.assertEqual(selected.source, POLICY.encode())
            self.assertEqual(selected.sha256, sha256(POLICY.encode()).hexdigest())
            self.assertEqual(selected.path, root / "accepted-policy.py")
            self.assertEqual(capability.accepted_submission["budget"]["seconds_remaining"], 60)
            (root / "accepted-policy.py").write_text("tampered private policy")
            with self.assertRaisesRegex(journal.ResearchError, "changed before freeze"):
                _ = capability.accepted_policy
        with tempfile.TemporaryDirectory() as temporary:
            capability = self.accepted(Path(temporary))
            with patch.object(journal.os, "fsync", side_effect=OSError("synthetic disk failure")):
                with self.assertRaises(OSError):
                    submit(capability)
            self.assertFalse(capability.accepted_event.is_set())
            self.assertIsNone(capability.accepted_submission)
            self.assertIsNone(capability.accepted_policy)

    def test_full_compact_projection_matches_exact_javascript(self):
        hypotheses = [dict(id=f"h-{i}", state="open" if i % 3 == 0 else "resolved",
            hypothesis="claim", prediction="prediction", test="test", observed="observed", revision="revised",
            evidence_refs=["receipt"], ignored="must not enter compact") for i in range(8)]
        state = dict(contract="opencode-reimagined-v1", budget=dict(seconds_remaining=60), hypotheses=hypotheses,
            receipts=[dict(id=f"r-{i}", operation="experiment", method="steps", measured=i % 3 != 0,
                           execution_sequence=i, result_sha256="hash") for i in range(8)],
            candidates=[dict(sha256=str(i), evidence=[dict(fold="promotion-1", complete=True,
                reference="job", outcomes=["decision_guard"], seeds=[20, 21], started_sequence=1)]) for i in range(6)],
            accepted=None, journal_records=30, note="full-only note")
        fixtures = [dict(envelope=dict(ok=True, result=state), profile=profile) for profile in ("full", "compact")]
        fixtures += [dict(envelope=dict(ok=False, error="fixed public error"), profile="compact"),
                     dict(envelope=dict(ok=True, result=None), profile="compact")]
        javascript = source(CONTEXT_PIN, PREFIX + "opencode_integration/context_projection.mjs").decode()
        executable = shutil.which("node")
        self.assertIsNotNone(executable, "existing Node is required only for pure projection source comparison")
        script = ("import fs from 'fs';\n" + javascript +
                  "\nconst rows=JSON.parse(fs.readFileSync(0,'utf8'));\n" +
                  "process.stdout.write(JSON.stringify(rows.map(x=>projectContext(x.envelope,x.profile))));\n")
        expected = json.loads(subprocess.check_output([executable, "--input-type=module", "-e", script],
            input=json.dumps(fixtures), text=True, timeout=5))
        current = (Path(journal.__file__).parents[1] / 'backends/opencode/context_projection.mjs').read_text()
        actual_script = script.replace(javascript, current)
        actual = json.loads(subprocess.check_output([executable, "--input-type=module", "-e", actual_script],
            input=json.dumps(fixtures), text=True, timeout=5))
        self.assertEqual(actual, expected)
        compact = expected[1]
        self.assertEqual(compact["omitted"], {"recent_hypotheses": 3, "recent_candidates": 3})
        self.assertNotIn("seeds", compact["candidates"][0]["evidence"][0])
        self.assertNotIn("ignored", json.dumps(compact))

    def test_foundation_variant_remains_exact_voluntary_instruction_only(self):
        path = "research/jaxatari/studies/kingkong-journal-pilot-v2/"
        instruction = source(FOUNDATION_PIN, path + "JOURNAL_INSTRUCTION.txt")
        contract = json.loads(source(FOUNDATION_PIN, path + "contract.json"))
        self.assertEqual(sha256(instruction).hexdigest(), contract["intervention"]["instruction_sha256"])
        self.assertTrue(contract["intervention"]["voluntary"])
        self.assertEqual(contract["intervention"]["only_public_file_difference"], "RUN.md")
        self.assertTrue({"tools", "automatic context projection", "enforcement", "stopping rules", "candidate selection"}
                        <= set(contract["intervention"]["not_changed"]))
        profile = method_profile('foundation-voluntary-journal', 'kingkong')
        self.assertTrue(resource_text(profile, 'RUN.md').encode().endswith(instruction))
        with self.assertRaisesRegex(ValueError, "unsupported enforced"):
            journal.Journal(None, variant="foundation-voluntary-journal-v2")


if __name__ == "__main__":
    unittest.main()
