from jaxatari_harness.configuration import method_profile
from jaxatari_harness.resources import asset as resource_asset, text as resource_text
from jaxatari_harness.configuration import method_profile
"""Current S/R K4 through the actual durable Broker; no model, JAX or game."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from jaxatari_harness.controllers.search import SearchRun, validate_profile
from jaxatari_harness.controllers.search_evaluator import open_candidate_evaluator
from jaxatari_harness.controllers.search_generation import FreshCodexGenerator, WRAPPER
from jaxatari_harness.execution import execute
from jaxatari_harness.foundation_storage import storage_contract
from jaxatari_harness.recipes import ResolvedRecipe, canonical


def code(slot):
    return "# SLOT=" + str(slot) + "\nclass Policy:\n    pass\n"


def episode(seed, value):
    return {"seed":seed, "status":"completed", "outcome":"game_over",
            "return":value, "decisions":1, "native_frames":4}


class Runtime:
    """One deterministic transition; only exercises the shared accounting path."""
    def __init__(self):
        self.total_native_frames = self.total_decisions = 0
        self.max_decisions = 2500

    def reset(self, seed):
        self.index = 0
        return {"episode_step":0, "objects":[]}

    def capture(self):
        return self.index, self.max_decisions

    def activate(self, state):
        self.index, self.max_decisions = state

    def step(self, action):
        self.total_native_frames += 4
        self.total_decisions += 1
        self.index += 1
        return dict(observation={"episode_step":self.index,"objects":[]}, reward=action,
                    terminated=True, truncated=False, termination_reason="game_over",
                    native_frames=4, episode_native_frames=4)

    def fork(self):
        return Runtime()


class Policy:
    def __init__(self, source):
        self.slot = int(source.split("SLOT=",1)[1].splitlines()[0])
    def reset(self): pass
    def act(self, observation):
        return 17 if self.slot == 2 else 9
    def close(self): pass


class Generator:
    def __init__(self, test, directory, *, suspended=False, all_invalid=False):
        self.test, self.directory = test, directory
        self.suspended, self.all_invalid = suspended, all_invalid
        self.inputs, self.closed = [], False

    def validate(self): pass

    def generate(self, *, prompt, consumed_slot, directory, deadline_monotonic):
        slot = consumed_slot["slot"]
        # The durable opportunity debit must precede even an injected generator.
        private = self.directory / "private"
        self.test.assertEqual(json.loads((private / f"consumed-slot-{slot}.json").read_text()), consumed_slot)
        saved = json.loads((private / "search-state.json").read_text())
        self.test.assertEqual(saved["consumed_slots"], list(range(1,slot+1)))
        self.test.assertEqual(saved["records"][slot-1]["attempt_status"], "aborted")
        self.test.assertEqual(directory, self.directory / "generations" / f"slot-{slot:02d}")
        self.test.assertFalse(directory.exists())
        self.inputs.append(prompt)
        directory.mkdir()
        source = "def broken(:\n" if slot == 1 or self.all_invalid else code(slot)
        return {"suspended":self.suspended, "slot_record":{
            "slot":slot, "attempt_status":"completed", "policy_status":"not_checked",
            "code":source, "candidate_sha":hashlib.sha256(source.encode()).hexdigest()}}

    def close(self): self.closed = True


class FinalEvaluator:
    def __init__(self): self.calls, self.closed = [], False
    def evaluate(self, recipe, policy, seeds, directory):
        self.calls.append((policy,seeds,directory))
        return {"status":"completed", "episodes":[episode(seed,12+i*2) for i,seed in enumerate(seeds)],
                "scoring":{"primary_mean":99999}}
    def close(self): self.closed = True


class CurrentSearchTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.object(storage_contract.shutil,"disk_usage",
            return_value=SimpleNamespace(free=64*storage_contract.GiB)))
        self.identity = {"files":{}, "source_commit":"fixture", "limitation":"synthetic runtime only"}

    def selected(self, arm):
        return method_profile("search-independent" if arm == "S" else "search-revision", "kingkong")

    def build(self, arm, **generator_options):
        directory = self.root / arm
        directory.mkdir()
        recipe = ResolvedRecipe(canonical({"profile":self.selected(arm)}))
        roster = {"A":[{"episode_id":f"private-A-{i}","seed":100000000+i} for i in range(2)],
                  "V":[{"episode_id":f"private-V-{i}","seed":100000002+i} for i in range(3)]}
        final = [{"episode_id":f"private-F-{i}","seed":100000005+i} for i in range(2)]
        reservation = {"run_id":"fixture-"+arm, "recipe_sha256":recipe.sha256,"python":"fixture-python",
            "panel_starts":roster, "f_starts":final,"evaluation_seeds":[row["seed"] for row in final],
            "generation_roots":[str(directory / "generations" / f"slot-{i:02d}") for i in range(1,5)],
            "core_source_identity":self.identity}
        generator = Generator(self,directory,**generator_options)
        evaluator = FinalEvaluator()
        studies = []
        def factory(root, **kwargs):
            study = open_candidate_evaluator(root,**kwargs)
            original = study._broker.evaluations.result
            def incomplete_snapshot(token):
                result = original(token)
                # A terminal native receipt can still lack one assigned result.
                if (result["policy_sha256"] == hashlib.sha256(code(2).encode()).hexdigest()
                        and result["seeds"] == [row["seed"] for row in roster["V"]]
                        and result["status"] == "completed"):
                    result = copy.deepcopy(result)
                    result["episodes"].pop()
                    result["scoring"] = {"status":"complete","primary_mean":99999}
                return result
            study._broker.evaluations.result = incomplete_snapshot
            studies.append(study)
            return study
        run = SearchRun(directory,generator,evaluator,reservation=reservation,
                        identity_provider=lambda:copy.deepcopy(self.identity),
                        evaluator_factory=factory, policy_factory=Policy, runtime=Runtime())
        return recipe,run,generator,evaluator,studies

    def test_four_opportunities_private_complete_V_tie_and_actual_lifecycle_for_S_and_R(self):
        first_prompts = []
        for arm in ("S","R"):
            with self.subTest(arm=arm):
                recipe,run,generator,final,studies = self.build(arm)
                result = execute(recipe,run)
                self.assertEqual(result["consumed_slots"],[1,2,3,4])
                self.assertEqual(result["selection"]["slot"],3)
                self.assertEqual(result["selection"]["mean_return"],9)
                self.assertEqual(result["scoring"]["primary_mean"],13)
                records = run.state["records"]
                self.assertEqual(records[0]["policy_status"],"syntax_error")
                self.assertNotIn("a_panel",records[0])
                self.assertEqual(records[1]["v_panel"]["status"],"incomplete")
                self.assertEqual(len(records[1]["v_panel"]["results"]),2)
                self.assertEqual(records[2]["v_panel"]["status"],"complete")
                self.assertEqual(records[3]["v_panel"]["status"],"complete")
                self.assertEqual(Path(final.calls[0][0].path).read_text(),code(3))
                self.assertEqual(final.calls[0][1],(100000005,100000006))
                self.assertEqual(result["prefinal_budget"]["charged_native_frames"],60)
                self.assertTrue(generator.closed and final.closed and run.closed)
                self.assertTrue(studies[0]._broker._closed)
                closure = json.loads((run.private / "closure.json").read_text())
                self.assertTrue(closure["closed"])
                rows = [json.loads(line) for line in run.telemetry.path.read_text().splitlines()]
                lifecycle = [row["type"] for row in rows if row["type"] in
                             {"broker_opened","broker_closed","supervisor_finished"}]
                self.assertEqual(lifecycle,["broker_opened","broker_closed","supervisor_finished"])
                receipts = studies[0]._state["receipts"]
                self.assertEqual(sum(row["method"] == "submit" for row in receipts),6)
                payloads = [json.loads(prompt[len(WRAPPER):]) for prompt in generator.inputs]
                first_prompts.append(generator.inputs[0])
                self.assertTrue(all(set(payload) == {"base_brief","prior_attempts"} for payload in payloads))
                if arm == "S":
                    self.assertTrue(all(payload["prior_attempts"] == [] for payload in payloads))
                else:
                    self.assertEqual([len(payload["prior_attempts"]) for payload in payloads],[0,1,2,3])
                    self.assertEqual(payloads[1]["prior_attempts"][0]["a_feedback"],{"status":"policy_unavailable"})
                    self.assertEqual(payloads[2]["prior_attempts"][1]["a_feedback"],
                                     {"status":"complete","mean_return":17.0})
                    for payload in payloads:
                        for row in payload["prior_attempts"]:
                            self.assertEqual(set(row),{"slot","attempt_status","policy_status","code","candidate_sha","a_feedback"})
                            self.assertNotIn("results",row["a_feedback"])
                    self.assertNotIn("10000000", "".join(generator.inputs))
                    self.assertNotIn("private-V", "".join(generator.inputs))
                self.assertEqual(json.loads((run.private / "status.json").read_text())["state"],"finished")
        self.assertEqual(*first_prompts)

    def test_suspended_generation_retains_debit_failure_and_closes_without_refill(self):
        recipe,run,generator,final,studies = self.build("R",suspended=True)
        with self.assertRaisesRegex(RuntimeError,"unresolved"):
            execute(recipe,run)
        self.assertEqual(run.state["consumed_slots"],[1])
        self.assertEqual(run.state["phase"],"suspended")
        self.assertEqual(len(generator.inputs),1)
        self.assertEqual(final.calls,[])
        self.assertTrue(generator.closed and final.closed and studies[0]._broker._closed)
        self.assertEqual(json.loads((run.private / "failure.json").read_text())["phase"],"learn")
        self.assertTrue((run.private / "generation-slot-1.json").exists())

    def test_no_eligible_policy_finishes_missing_with_no_F_effect(self):
        recipe,run,generator,final,studies = self.build("S",all_invalid=True)
        result = execute(recipe,run)
        self.assertEqual(result["selection"]["status"],"missing")
        self.assertEqual(result["scoring"]["status"],"incomplete")
        self.assertIsNone(result["scoring"]["primary_mean"])
        self.assertEqual(final.calls,[])
        self.assertEqual(result["consumed_slots"],[1,2,3,4])
        self.assertTrue(run.closed)

    def test_named_profile_validation_and_identity_refusal_precede_any_effect(self):
        for arm in ('S', 'R'):
            profile = self.selected(arm)
            for field,value in (('selection', 'wrong'), ('generation_tools', ['shell'])):
                changed = copy.deepcopy(profile);changed[field] = value
                with self.assertRaises(ValueError):validate_profile(changed)
        recipe,run,generator,final,_ = self.build("S")
        run.identity_provider = lambda:{"changed":True}
        with self.assertRaisesRegex(RuntimeError,"frozen common runtime"):
            execute(recipe,run)
        self.assertFalse(run.private.exists())
        self.assertEqual(generator.inputs,[])

    def test_grouped_search_freezes_selection_before_independent_evaluation(self):
        from jaxatari_harness.configuration import compile_run
        for arm, method in (('S','search-independent'), ('R','search-revision')):
            recipe, run, generator, final, studies = self.build(arm)
            recipe = compile_run({'task':{'game':'kingkong'}, 'learner':{'model':'gpt-6.1-sol','reasoning':'xhigh'},
                                  'experiment':{'profile':method}})
            run.reservation.update(recipe_sha256=recipe.sha256, evaluation_seeds=[], f_starts=[])
            run.f_starts = []
            result = execute(recipe, run)
            self.assertEqual(result['scope'], 'learning-only')
            self.assertEqual(result['selection']['slot'], 3)
            self.assertEqual(final.calls, [])
            freeze = json.loads((run.frozen/'freeze.json').read_text())
            self.assertEqual(freeze['recipe_sha256'], recipe.sha256)
            self.assertIn('policy_manifest', freeze)

    def test_actual_fresh_generator_composes_one_toolfree_bounded_turn(self):
        profile = self.selected("S")
        auth = self.root / "synthetic-auth.json"
        auth.write_text('{"fixture":"not-a-credential"}')
        catalog = resource_asset(profile, "trusted/learner-model-catalog.json")
        config = {"executable":"/synthetic/codex", "auth_file":str(auth), "model":"gpt-6.1-sol",
                  "reasoning_effort":"xhigh", "identity":{"catalog_path":str(catalog)}}
        launches = []
        def start(command, **kwargs):
            launches.append((command,kwargs))
            response = Path(command[command.index("--output-last-message")+1])
            response.write_text(json.dumps({"source":code(3)}))
            events = b'{"type":"turn.started"}\n{"type":"turn.completed","usage":{"input_tokens":2}}\n'
            stdout,stderr = tempfile.TemporaryFile(),tempfile.TemporaryFile()
            stdout.write(events); stdout.seek(0)
            return SimpleNamespace(stdout=stdout,stderr=stderr,
                                   poll=lambda:0,wait=lambda **_:0)
        directory = self.root / "fresh-slot"
        with patch("jaxatari_harness.controllers.search_generation.inspect_selection",return_value=config), \
             patch("jaxatari_harness.controllers.search_generation.subprocess.Popen",side_effect=start):
            generator = FreshCodexGenerator(profile,config)
            outcome = generator.generate(prompt="synthetic prompt",consumed_slot={"slot":1,"consumed":True},
                                         directory=directory,deadline_monotonic=time.monotonic()+10)
            generator.close()
        self.assertEqual(len(launches),1)
        command,options = launches[0]
        self.assertIn("--ephemeral",command)
        self.assertIn("--no-daemon",command)
        self.assertIn("--ignore-user-config",command)
        self.assertIn("--ignore-rules",command)
        self.assertIn('web_search="disabled"',command)
        self.assertIn("--output-schema",command)
        self.assertEqual(options["cwd"],directory / "capsule")
        self.assertEqual(set(options["env"]),{"PATH","HOME","CODEX_HOME","TMPDIR","TERM"})
        self.assertEqual(options["env"]["HOME"],str(directory / "codex-home"))
        self.assertTrue(options["start_new_session"])
        self.assertIsNotNone(options["stdout"])
        self.assertEqual((directory / "codex-home/auth.json").stat().st_mode & 0o777,0o600)
        self.assertEqual(outcome["slot_record"]["attempt_status"],"completed")
        self.assertEqual(outcome["slot_record"]["code"],code(3))
        self.assertFalse(outcome["suspended"])
        self.assertTrue(outcome["observation"]["capture"]["drain_threads_stopped"])
