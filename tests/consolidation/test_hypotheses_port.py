"""Public specialist clients over the actual mailbox, with inert simulation."""
from pathlib import Path
import tempfile
import time
import unittest

from broker_fixture import open_broker
from jaxatari_harness.capsules import export, render
from jaxatari_harness.configuration import compile_run
from test_experiment_contract import Policy, Runtime, run_client


class BranchRuntime(Runtime):
    def step(self, action):
        if action == 17 and self.index == 1:
            raise RuntimeError("synthetic failure inside an action chunk")
        return super().step(action)


BASE = {
    "task": {"game": "frostbite"},
    "learner": {"backend": "opencode"},
    "objective": {"metric": "episode_return"},
    "tests": {"frames": 8, "mode": "sync"},
    "budget": {"frames": 100_000},
}

COMMON = r"""
from pathlib import Path
from environment import Environment
import lab
from predictions import test_predictions
from reports import compare_evaluations, history_page, page

Path('policy.py').write_text('class Policy:\n    def act(self, observation): return 1\n')
env = Environment()
env.reset(0)
cp = env.clone()
"""

CLASSIC = r"""
def measure(initial, rows, context):
    assert context["steps"] == len(rows)
    assert context["native_frames"] == 4 * len(rows)
    return {"first_reward": rows[0]["reward"] if rows else None,
            "position": rows[-1]["next_observation"]["episode_step"]
                        if len(rows) == context["requested_steps"] else None}

probe = lab.request(op="probe", checkpoint=cp.id, actions=[[1], [2]])
assert [branch[0]["reward"] for branch in probe["branches"]] == [1, 2]
report = test_predictions(env, cp, [1] * 4,
                          {4: {"position": 4, "reward": 3, "terminated": True}},
                          measure=measure)
assert report["status"] == "completed" and report["reason"] == "game_over"
targets = report["horizons"][0]["targets"]
assert targets["position"]["score"] is None
assert targets["reward"]["actual"] == 3 and targets["terminated"]["actual"] is True

failed = test_predictions(env, cp, [17] * 3, {3: {"reward": 51, "first_reward": 17}}, measure=measure)
assert failed["status"] == "failed" and failed["steps"] == 1 and failed["native_frames"] == 4
horizon = failed["horizons"][0]
assert horizon["observed"]["reward"] == 17
assert horizon["targets"]["reward"]["actual"] is None
assert horizon["targets"]["first_reward"]["actual"] == 17
assert history_page(failed["history"])["rows"][-1]["reward"] == 17
assert page([report, failed], limit=1)["next_start"] == 1
assert "unknown_targets" in repr(report) and '"horizons"' in repr(report)

def broken_measure(initial, rows, context):
    raise RuntimeError("synthetic measurement error")

measurement_failed = test_predictions(env, cp, [1], {1: {"reward": 1, "position": 1}},
                                      measure=broken_measure)
assert measurement_failed["status"] == "completed"
assert measurement_failed["measurement_errors"]
assert measurement_failed["horizons"][0]["targets"]["reward"]["actual"] == 1
assert measurement_failed["horizons"][0]["targets"]["position"]["score"] is None

from copy import deepcopy
left = lab.test(train=[0])
right = lab.test(train=[0])
pair = compare_evaluations(left, right)
assert pair["summary"]["valid_pairs"] == 1
assert pair["rows"][0]["baseline"]["episode_end"] == "horizon"
incomplete = deepcopy(right)
incomplete["episodes"][0].update(scoring_eligible=False, bounded_return=None)
assert compare_evaluations(left, incomplete)["rows"][0]["delta"] is None
missing = deepcopy(right)
missing["episodes"].clear()
assert compare_evaluations(left, missing)["rows"][0]["delta"] is None
duplicate = deepcopy(right)
duplicate["episodes"] += duplicate["episodes"]
foreign = deepcopy(right)
foreign["episodes"][0]["seed"] = 99
for invalid in (duplicate, foreign):
    try:
        compare_evaluations(left, invalid)
    except ValueError:
        pass
    else:
        raise AssertionError("duplicate or undeclared episode admitted")
other_start = deepcopy(right)
other_start["starts"]["sticky_probability"] = .25
try:
    compare_evaluations(left, other_start)
except ValueError:
    pass
else:
    raise AssertionError("identical numeric seed admitted under changed dynamics")
"""

INSTRUMENTS = r"""
from instruments import index_events, run_contract
from repair import record_case, replay_case, test_decisions

class Driver:
    def act(self, obs):
        return 1

try:
    lab.request(op="probe", checkpoint=cp.id, actions=[[1], [2]])
except ValueError:
    pass
else:
    raise AssertionError("instrument offer must not add the classic RPC")

success = lambda context: context["step"] == 1
violation = run_contract(env, Driver(), success=success, violation=success, max_steps=4)
assert violation["outcome"] == "fail" and violation["status"] == "completed"
env.restore(cp)
quick = run_contract(env, Driver(), success=success, max_steps=1)
assert quick["outcome"] == "pass" and quick["steps"] == 1
env.restore(cp)
handoff = run_contract(env, Driver(), success=success, max_steps=1, handoff_steps=1)
assert handoff["outcome"] == "unknown" and handoff["success_step"] == 1 and handoff["steps"] == 1
env.restore(cp)
natural = run_contract(env, Driver(), success=lambda context: False, max_steps=4)
assert natural["outcome"] == "unknown" and natural["reason"] == "game_over"
assert index_events(env, before=0, after=0)["summary"]["event_rows"] == 3

env.reset(0)
env.step(1)
case = record_case(env, name="prefix", seed=0, test="reward", test_version="v1", versions={"policy": "p1"})
replayed = replay_case(env, case)
assert history_page(replayed.history)["rows"][-1]["reward"] == 1
replayed.release()
report = test_decisions(env, cp, {"a": [1, 1], "b": [2, 2]}, {"a": 8, "b": 4}, model_version="v1")
assert report["derived_choice"] == "a" and report["derived_regret"] == 2
assert "declared_choice" not in report
"""

HYPOTHESES = r"""
from environment import limits
from hypotheses import find_disagreement, run_hypothesis_cases, test_hypotheses
from repair import record_case

class Actor:
    def __init__(self, action):
        self.action = action
    def act(self, obs):
        return self.action

models = {
    "low": lambda context, name, horizon: 3 if name == "one" else 1,
    "high": lambda context, name, horizon: 1 if name == "one" else 3,
}
found = find_disagreement(env, models, ["one", "two"], driver=Actor(1),
                          context=lambda obs, driver: {}, horizon=2, max_steps=2)
assert found["outcome"] == "found" and found["steps"] == 0
found["checkpoint"].release()

calls = []
def measure(initial, rows, context):
    calls.append((context["status"], context["steps"]))
    return {"utility": sum(row["reward"] for row in rows)} if context["steps"] == 2 else {}

arguments = dict(context={}, sources="policy.py", measure=measure, metric="horizon_return",
                 max_steps=2, memory_provenance={"one": "stateless", "two": "stateless"})
hypotheses = test_hypotheses(env, cp, {"low": models["low"]},
                            {"one": Actor(1), "two": Actor(2)},
                            choose={"low": lambda context, predictions: "two"}, **arguments)
assert hypotheses["forecast"]["derived_choice"] == {"low": "one"}
assert hypotheses["forecast"]["declared_choice"] == {"low": "two"}
assert hypotheses["regret"] == {"derived_choice": {"low": 2}, "declared_choice": {"low": 0}}
partial = test_hypotheses(env, cp, {"low": models["low"]},
                          {"one": Actor(1), "two": Actor(17)}, **arguments)
assert "declared_choice" not in partial["forecast"]
assert partial["regret"]["derived_choice"]["low"] is None
assert partial["trials"][1]["observed_return"] == 17 and partial["trials"][1]["value"] is None
assert calls[-1] == ("failed", 1)
assert "policy.py" in hypotheses["source_manifest"]["files"]
recipe = record_case(env, name="hypothesis", seed=0, history=cp.history,
                     test="reward", test_version="v1", versions={"model": "v1"})
before = limits()["checkpoints"]
case = {"recipe": recipe, "experiment": hypotheses}
def changed_metric(env, checkpoint, case):
    return {**arguments, "metric": "different"}

rerun = next(run_hypothesis_cases(env, [case], changed_metric))
assert rerun["summary"]["outcome"] == "unknown"
assert "changed test meaning" in rerun["error"]
assert limits()["checkpoints"] == before
"""


class SpecialistTools(unittest.TestCase):
    def test_exported_specialist_tools(self):
        with tempfile.TemporaryDirectory() as folder:
            for offer, program in (("classic", CLASSIC), ("instruments", INSTRUMENTS), ("hypotheses", HYPOTHESES)):
                with self.subTest(offer=offer):
                    root = Path(folder).resolve() / offer
                    recipe = compile_run({**BASE, "tools": offer})
                    export(recipe, root / "capsule")
                    broker = open_broker(recipe, root / "capsule", root / "private", time.time() + 60,
                                    runtime=BranchRuntime(), policy_factory=Policy)
                    try:
                        run_client(broker, COMMON + program + "\ncp.release()\nenv.close()\n")
                    finally:
                        broker.close()

    def test_instructions_assign_only_requested_research_work(self):
        for mode, offer in (("model", "classic"), ("repair", "instruments"), ("hypothesis", "hypotheses")):
            run = render(compile_run({**BASE, "tools": offer, "instructions": mode, "journal": "notes"}))["RUN.md"]
            self.assertEqual("Develop a useful model" in run, mode == "model")
            self.assertIn("Before a measurement, record the question and your prediction", run)
        files = render(compile_run({**BASE, "tools": "free", "journal": "structured"}))
        self.assertIn('lab.request("declare", op="research"', files["TOOLS.md"])
        self.assertNotIn("Keep a short research journal", files["RUN.md"])
