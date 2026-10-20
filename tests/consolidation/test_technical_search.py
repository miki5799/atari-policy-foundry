"""Named short S/R lifecycle contracts; synthetic Broker only, no native starts."""
import copy
import json
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import test_current_search as source_fixture
from jaxatari_harness.controllers.search import validate_profile
from jaxatari_harness.controllers.search_contracts import (
    PROFILE_IDS, QUALIFICATION_IDS, SCIENTIFIC, TECHNICAL, limits_for, qualification_profile)
from jaxatari_harness.controllers.search_generation import WRAPPER
from jaxatari_harness.controllers.search_panels import build_request
from jaxatari_harness.execution import execute
from jaxatari_harness.foundation_storage import storage_contract
from jaxatari_harness.foundation_telemetry import telemetry_contract
from jaxatari_harness.recipes import PROFILE_ROOT


class HorizonRuntime(source_fixture.Runtime):
    def step(self, action):
        self.total_native_frames += 4
        self.total_decisions += 1
        self.index += 1
        return dict(observation={"episode_step":self.index,"objects":[]}, reward=action,
                    terminated=False, truncated=self.index == self.max_decisions,
                    termination_reason="decision_guard" if self.index == self.max_decisions else None,
                    native_frames=4, episode_native_frames=self.total_native_frames)

    def fork(self):
        return HorizonRuntime()


class BoundedFinal(source_fixture.FinalEvaluator):
    def __init__(self, test, *, overrun=False):
        super().__init__()
        self.test, self.overrun = test, overrun

    def evaluate(self, recipe, policy, seeds, directory):
        profile = recipe.as_dict()["profile"]
        self.test.assertEqual(profile["final_max_decisions"],25)
        self.test.assertEqual(profile["final_timeout_seconds"],180)
        self.calls.append((policy,seeds,directory))
        return {"status":"completed", "episodes":[
            {"seed":seed, "status":"completed", "outcome":"decision_guard", "return":12+i*2,
             "decisions":26 if self.overrun and i == 0 else 25,
             "native_frames":104 if self.overrun and i == 0 else 100}
            for i,seed in enumerate(seeds)], "scoring":{"primary_mean":99999}}


class TechnicalSearchTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.object(storage_contract.shutil,"disk_usage",
            return_value=SimpleNamespace(free=64*storage_contract.GiB)))
        self.fixture = source_fixture.CurrentSearchTests()
        self.fixture.root = self.root
        self.fixture.identity = {"files":{}, "source_commit":"fixture", "limitation":"synthetic technical runtime only"}
        self.fixture.selected = self.selected

    def selected(self, arm):
        return json.loads((PROFILE_ROOT / (QUALIFICATION_IDS[arm] + ".json")).read_text())

    def build(self, arm, **options):
        recipe,run,generator,_,studies = self.fixture.build(arm,**options)
        run.runtime = HorizonRuntime()
        final = run.final_evaluator = BoundedFinal(self,overrun=arm == "R")
        original_generate = generator.generate
        def bounded_generate(**kwargs):
            remaining = kwargs["deadline_monotonic"] - time.monotonic()
            self.assertGreater(remaining,175)
            self.assertLessEqual(remaining,180)
            return original_generate(**kwargs)
        generator.generate = bounded_generate
        return recipe,run,generator,final,studies

    def test_fixed_named_derivatives_preserve_parent_and_reject_overrides(self):
        for arm in ("S","R"):
            parent_path = PROFILE_ROOT / (PROFILE_IDS[arm]+".json")
            before = parent_path.read_bytes()
            parent = json.loads(before)
            profile = self.selected(arm)
            self.assertEqual(profile,qualification_profile(parent))
            self.assertEqual(parent_path.read_bytes(),before)
            self.assertEqual(limits_for(parent),SCIENTIFIC)
            self.assertEqual(limits_for(profile),TECHNICAL)
            validate_profile(profile)
            self.assertTrue(profile["technical_only"])
            self.assertEqual(profile["parent_profile"],parent["id"])
            self.assertEqual(profile["storage_contract"],storage_contract.profile(4000))
            self.assertEqual(profile["telemetry_contract"],telemetry_contract.profile(4000))
            self.assertEqual(profile["scoring_contract"]["native_frame_horizon"],100)
            self.assertEqual(profile["paper_profile"]["generations"],4)
            self.assertEqual((profile["search_contract"]["A"],profile["search_contract"]["V"],profile["search_contract"]["F"]),(2,3,2))
            self.assertEqual(profile["generation_context"],parent["generation_context"])
            for key,value in (("learning_native_frames",4004),("learning_seconds",901),
                              ("final_max_decisions",26),("final_timeout_seconds",181),
                              ("technical_only",False),("parent_profile",PROFILE_IDS["R" if arm == "S" else "S"])):
                changed = copy.deepcopy(profile)
                changed[key] = value
                with self.assertRaises(ValueError): limits_for(changed)
                with self.assertRaises(ValueError): validate_profile(changed)
            changed = copy.deepcopy(profile)
            changed["search_contract"]["panel_max_decisions"] = 26
            with self.assertRaises(ValueError): limits_for(changed)
            changed = copy.deepcopy(profile)
            changed["id"] = "arbitrary-short-search"
            with self.assertRaises(ValueError): limits_for(changed)
            changed = copy.deepcopy(parent)
            changed["technical_only"] = True
            with self.assertRaises(ValueError): limits_for(changed)

    def test_short_A_V_and_F_with_private_selection_and_technical_result_scope(self):
        first_prompts = []
        for arm in ("S","R"):
            with self.subTest(arm=arm):
                recipe,run,generator,final,studies = self.build(arm)
                result = execute(recipe,run)
                first_prompts.append(generator.inputs[0])
                self.assertEqual(result["consumed_slots"],[1,2,3,4])
                self.assertEqual(result["selection"]["slot"],3)
                self.assertEqual(result["selection"]["mean_return"],225)
                self.assertEqual(result["prefinal_budget"]["native_frame_budget"],4000)
                self.assertEqual(result["prefinal_budget"]["charged_native_frames"],1500)
                self.assertEqual(result["scoring"]["contract"]["native_frame_horizon"],100)
                self.assertEqual(result["scoring"]["primary_mean"],13 if arm == "S" else None)
                self.assertEqual(result["scoring"]["status"],"complete" if arm == "S" else "incomplete")
                self.assertTrue(result["technical_only"])
                self.assertEqual(result["parent_profile"],PROFILE_IDS[arm])
                state = json.loads((run.private / "search-state.json").read_text())
                status = json.loads((run.private / "status.json").read_text())
                self.assertTrue(state["technical_only"] and status["technical_only"])
                self.assertTrue(run.closed and generator.closed and final.closed)
                self.assertEqual(run.state["records"][0]["policy_status"],"syntax_error")
                self.assertEqual(run.state["records"][1]["v_panel"]["status"],"incomplete")
                self.assertEqual(run.state["records"][2]["v_panel"]["native_frame_horizon"],100)
                self.assertEqual(run.state["records"][2]["v_panel"]["max_decisions"],25)
                for job in studies[0]._broker.evaluations.jobs.values():
                    self.assertEqual(job["max_decisions"],25)
                payloads = [json.loads(prompt[len(WRAPPER):]) for prompt in generator.inputs]
                self.assertTrue(all(set(row)=={"base_brief","prior_attempts"} for row in payloads))
                self.assertIn("not a research run",payloads[0]["base_brief"])
                self.assertIn("integer 0 (NOOP)",payloads[0]["base_brief"])
                if arm == "S":
                    self.assertTrue(all(row["prior_attempts"] == [] for row in payloads))
                else:
                    self.assertEqual([len(row["prior_attempts"]) for row in payloads],[0,1,2,3])
                    self.assertEqual(payloads[2]["prior_attempts"][1]["a_feedback"],
                                     {"status":"complete","mean_return":425.0})
                self.assertNotIn("10000000","".join(generator.inputs))
                self.assertNotIn("private-V","".join(generator.inputs))
        self.assertEqual(*first_prompts)

    def test_missing_policy_uses_technical_final_bounds_without_F_start(self):
        recipe,run,generator,final,_ = self.build("S",all_invalid=True)
        result = execute(recipe,run)
        self.assertEqual(result["selection"]["status"],"missing")
        self.assertEqual(result["scoring"]["contract"]["native_frame_horizon"],100)
        self.assertIsNone(result["scoring"]["primary_mean"])
        self.assertTrue(result["technical_only"])
        self.assertEqual(final.calls,[])
