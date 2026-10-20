"""Current S/R K4 controller through the common RunAdapter lifecycle.

Adapted from search_driver.py/StudyEvaluator at 393103abec904160477d7af1774167aa7024caa6.
Reservations, the source installation and all seven starts come from the common
starter. This module cannot allocate seeds, resume or replace consumed slots.
"""
import copy
import hashlib
import json
from pathlib import Path
import time

from ..execution import FrozenPolicy
from ..evaluation_foundation import scored_panel
from ..policies.policy_bundle import freeze_single_source, verify_frozen_policy
from .search_evaluator import _write, open_study
from .search_generation import build_prompt, syntax_status
from .search_panels import _plan
from .search_rules import candidate_sha, new_slots
from .search_contracts import PROFILE_IDS, QUALIFICATION_IDS, limits_for, qualification_profile


SOURCE_COMMIT = "393103abec904160477d7af1774167aa7024caa6"
BRIEF_SHA256 = "533bd4701a694865336aa3074bc84990e3fdf474d0600a1c926facadd7ebf391"
TECHNICAL_BRIEF_SHA256 = "bb929b32b26bba61b1b3291c519ac9827b4bb4b97093653d7335558d45fb4bba"
ROOT = Path(__file__).resolve().parents[3]


def _brief_sha(profile):
    return TECHNICAL_BRIEF_SHA256 if profile.get("technical_only") is True else BRIEF_SHA256


def validate_profile(profile):
    """Read-only admission for exact scientific and named technical contracts."""
    from ..foundation_storage import storage_contract
    from ..foundation_telemetry import telemetry_contract
    from .search_generation import _asset
    if not isinstance(profile,dict) or profile.get("id") not in {*PROFILE_IDS.values(), *QUALIFICATION_IDS.values()}:
        raise ValueError("unknown current controlled-search profile")
    expected = json.loads((ROOT / "configs/scaffolds" / (profile["id"] + ".json")).read_text())
    if profile != expected:
        raise ValueError("current controlled-search profile differs from the selected committed declaration")
    limits = limits_for(profile)
    arm = profile.get("search_contract",{}).get("arm")
    if profile.get("technical_only") is True:
        parent = json.loads((ROOT / "configs/scaffolds" / (PROFILE_IDS[arm] + ".json")).read_text())
        validate_profile(parent)
        if profile != qualification_profile(parent):
            raise ValueError("technical search differs from its exact named parent derivation")
    if (profile["source_commit"] != SOURCE_COMMIT or profile["controller"] != "controlled-search"
            or profile["paper_profile"]["development_frames"] != limits.learning_frames
            or profile["paper_profile"]["generations"] != 4
            or profile["paper_profile"]["final_episodes"] != 2):
        raise ValueError("current paper S/R K4 contract changed")
    storage_contract.validate(profile["storage_contract"],limits.learning_frames)
    telemetry_contract.validate_contract(profile["telemetry_contract"],limits.learning_frames)
    if (profile["storage_contract_sha256"] != storage_contract.identity(profile["storage_contract"])
            or profile["telemetry_contract_sha256"] != telemetry_contract.identity(profile["telemetry_contract"])):
        raise ValueError("current search storage/telemetry selection changed")
    for key in ("model_catalog","qualification"): _asset(profile,key)
    brief = ROOT / "configs/scaffolds/assets" / profile["capsule"]["assets"] / "KINGKONG_BASE_BRIEF.md"
    if hashlib.sha256(brief.read_bytes()).hexdigest() != _brief_sha(profile):
        raise ValueError("current search sanitized base brief changed")


def validate_assignment(panel_starts, f_starts):
    for role in ("A", "V"): _plan(panel_starts, role)
    if not isinstance(f_starts, list) or len(f_starts) != 2:
        raise ValueError("exactly the reserved F2 starts required")
    starts = [*panel_starts["A"], *panel_starts["V"], *f_starts]
    for start in f_starts:
        if (not isinstance(start, dict) or set(start) != {"episode_id", "seed"}
                or type(start["seed"]) is not int or not 0 <= start["seed"] < 2**32
                or not isinstance(start["episode_id"], str) or not start["episode_id"]):
            raise ValueError("explicit private F episode ID and uint32 seed required")
    if len({row["seed"] for row in starts}) != 7 or len({row["episode_id"] for row in starts}) != 7:
        raise ValueError("all seven A2/V3/F2 starts and IDs must be disjoint")


def admit_policy(record, *, policy_factory):
    """The existing isolated worker performs interface/reset before gameplay."""
    syntax = syntax_status(record["code"], record["candidate_sha"])
    if syntax["policy_status"] != "not_checked":
        return {**syntax, "failure_stage":None}
    worker, failure, stage = None, None, None
    try:
        worker = policy_factory(record["code"])
        worker.reset()
    except Exception as error:
        failure, stage = error, "interface"
    finally:
        if worker is not None:
            try: worker.close()
            except BaseException as error:
                if failure is not None: error.add_note("Prior policy admission failure: " + type(failure).__name__)
                failure, stage = error, "close"
    return {"candidate_sha":record["candidate_sha"], "policy_status":"valid" if failure is None else "interface_error",
            "failure_stage":stage, "error_type":type(failure).__name__ if failure is not None else None}


class SearchRun:
    def __init__(self, directory, generator, final_evaluator, *, reservation,
                 identity_provider, evaluator_factory=open_study, policy_factory=None,
                 runtime=None, monotonic=time.monotonic, wall_time=time.time):
        self.directory = Path(directory).resolve()
        self.private = self.directory / "private"
        self.generator, self.final_evaluator = generator, final_evaluator
        self.reservation = copy.deepcopy(reservation)
        self.identity_provider, self.evaluator_factory = identity_provider, evaluator_factory
        self.policy_factory, self.runtime = policy_factory, runtime
        self.monotonic, self.wall_time = monotonic, wall_time
        self.study = self.telemetry = self.budget = None
        self.closed = self._terminal_event = False
        self.state = {"schema_version":1, "controller":"current-sr-k4", "phase":"unprepared",
                      "records":new_slots(4), "consumed_slots":[], "bank_sha":None,
                      "selection":None, "prefinal_budget":None, "final":None}

    def _save(self):
        _write(self.private / "search-state.json", self.state)

    def _identity(self):
        if self.identity_provider() != self.runtime_identity:
            raise RuntimeError("frozen common runtime changed during controlled search")

    def _scope(self):
        if self.profile.get("technical_only") is True:
            return {"technical_only":True, "parent_profile":self.profile["parent_profile"],
                    "profile_id":self.profile["id"]}
        return {}

    def _before_start(self, required_seconds=0):
        self._identity()
        if self.monotonic() + required_seconds >= self.prefinal_deadline:
            raise TimeoutError("no new controlled-search start after the prefinal deadline")

    def prepare(self, recipe):
        self.recipe, self.profile = recipe, recipe.as_dict()["profile"]
        validate_profile(self.profile)
        self.limits = limits_for(self.profile)
        self.arm = self.profile.get("search_contract", {}).get("arm")
        if not self.directory.is_dir() or self.private.exists():
            raise ValueError("fresh centrally reserved run directory required; no resume")
        if self.reservation.get("recipe_sha256") != recipe.sha256:
            raise ValueError("search recipe differs from its reservation")
        self.panel_starts = copy.deepcopy(self.reservation["panel_starts"])
        self.f_starts = copy.deepcopy(self.reservation["f_starts"])
        validate_assignment(self.panel_starts, self.f_starts)
        if self.reservation.get("evaluation_seeds") != [row["seed"] for row in self.f_starts]:
            raise ValueError("reserved evaluation seeds must be the exact ordered F2 assignment")
        roots = [str(self.directory / "generations" / ("slot-" + str(slot).zfill(2))) for slot in range(1,5)]
        if self.reservation.get("generation_roots") != roots:
            raise ValueError("generation roots must derive from this central run directory")
        self.generation_roots = [Path(path) for path in roots]
        if any(path.exists() or path.is_symlink() or path.resolve() != path for path in self.generation_roots):
            raise ValueError("four fresh canonical generation roots required")
        self.runtime_identity = copy.deepcopy(self.reservation["core_source_identity"])
        self._identity()
        brief = ROOT / "configs/scaffolds/assets" / self.profile["capsule"]["assets"] / "KINGKONG_BASE_BRIEF.md"
        raw = brief.read_bytes()
        if hashlib.sha256(raw).hexdigest() != _brief_sha(self.profile):
            raise ValueError("frozen sanitized shared KingKong brief changed")
        self.brief = raw.decode("utf-8")
        self.generator.validate()
        if self.policy_factory is None:
            from ..policies.policy_process import PolicyProcess
            self.policy_factory = lambda source: PolicyProcess(source, python=self.reservation["python"], policy_contract="single-file")
        self.private.mkdir(mode=0o700)
        (self.directory / "generations").mkdir(mode=0o700)
        self.state.update(phase="prepared", arm=self.arm, recipe_sha256=recipe.sha256,
                          panel_starts=self.panel_starts, f_starts=self.f_starts,
                          runtime_identity=self.runtime_identity, **self._scope())
        _write(self.private / "recipe.json", recipe.as_dict())
        self._save()
        _write(self.private / "status.json", {"state":"prepared", "controller":"controlled-search", **self._scope()})

    def _panel(self, slot, role):
        self._before_start()
        deadline = min(self.prefinal_deadline, self.monotonic()+600)
        self.study.evaluate_panel(slot, role, deadline_monotonic=deadline,
                                  cancel_deadline_monotonic=deadline+30)
        self.state["records"] = self.study.records()
        self._save()

    def learn(self):
        if self.state["phase"] != "prepared": raise RuntimeError("matching search preparation required")
        self.prefinal_deadline = self.monotonic()+self.profile["learning_seconds"]
        self.state.update(phase="generation", prefinal_deadline_monotonic=self.prefinal_deadline)
        self._save()
        self.study = self.evaluator_factory(self.private / "evaluation", recipe=self.recipe, arm=self.arm,
            panel_starts=self.panel_starts, f_starts=self.f_starts,
            deadline=self.wall_time()+self.profile["learning_seconds"],
            runtime_identity=self.runtime_identity, runtime=self.runtime, policy_factory=self.policy_factory)
        self.telemetry = self.study.telemetry
        for slot in range(1,5):
            self._before_start(self.limits.generation_seconds)
            feedback = self.study.generator_feedback(slot)
            prompt = build_prompt(self.brief, feedback)
            receipt = {"schema_version":1, "run_id":self.reservation["run_id"], "arm":self.arm,
                       "slot":slot, "consumed":True, "run_directory":str(self.generation_roots[slot-1])}
            _write(self.private / ("consumed-slot-" + str(slot) + ".json"), receipt)
            self.state["consumed_slots"].append(slot)
            self.state["records"][slot-1].update(attempt_status="aborted")
            self._save()  # Opportunity debit is durable BEFORE any generator effect.
            outcome = self.generator.generate(prompt=prompt, consumed_slot=receipt,
                directory=self.generation_roots[slot-1], deadline_monotonic=min(self.prefinal_deadline,self.monotonic()+self.limits.generation_seconds))
            _write(self.private / ("generation-slot-" + str(slot) + ".json"), outcome)
            record = copy.deepcopy(outcome["slot_record"])
            self.state["records"][slot-1] = record
            self._save()
            if outcome.get("suspended"):
                raise RuntimeError("generation has unresolved tool/stop/drain state")
            admitted = admit_policy(record, policy_factory=self.policy_factory)
            _write(self.private / ("admission-slot-" + str(slot) + ".json"), admitted)
            if admitted["candidate_sha"] != record["candidate_sha"] or admitted["failure_stage"] == "close":
                raise RuntimeError("policy admission identity or worker closure unresolved")
            record["policy_status"] = admitted["policy_status"]
            self.study.register_attempt(record)
            self.state["records"] = self.study.records()
            self._save()
            if self.arm == "R" and record["attempt_status"] == "completed" and record["policy_status"] == "valid":
                self._panel(slot,"A")
        self._before_start()
        self.state["bank_sha"] = self.study.freeze_bank()
        self.state["phase"] = "frozen-bank"
        self._save()
        eligible = [row for row in self.state["records"]
                    if row["attempt_status"] == "completed" and row["policy_status"] == "valid"]
        if self.arm == "S":
            for row in eligible: self._panel(row["slot"],"A")
        for row in eligible: self._panel(row["slot"],"V")
        self._before_start()
        self.state["selection"] = self.study.private_selection()
        self.state["prefinal_budget"] = self.study.budget()
        self.budget = copy.deepcopy(self.state["prefinal_budget"])
        self._save()
        self.study.close()  # No live A/V work may overlap freeze or F2.
        self.state["phase"] = "selected"
        self._save()

    def freeze(self):
        if self.state["phase"] != "selected": raise RuntimeError("completed private search selection required")
        self._before_start()
        selected = self.state["selection"]
        if selected["status"] == "missing": return None
        row = self.state["records"][selected["slot"]-1]
        if candidate_sha(row["code"]) != selected["candidate_sha"]:
            raise RuntimeError("private selection differs from immutable candidate bank")
        self.frozen = self.private / "frozen"
        self.policy_manifest = freeze_single_source(row["code"].encode(), self.frozen)
        policy = FrozenPolicy(str(self.frozen / "policy.py"), selected["candidate_sha"], "single-file")
        _write(self.frozen / "freeze.json", {"recipe_sha256":self.recipe.sha256, "selection":selected,
            "policy_sha256":policy.sha256, "prefinal_budget":self.state["prefinal_budget"],
            "runtime_identity":self.runtime_identity, "bank_sha":self.state["bank_sha"]})
        return policy

    def evaluate_final(self, policy):
        self._before_start()
        seeds = tuple(row["seed"] for row in self.f_starts)
        if policy is None:
            result = scored_panel([], expected_seeds=list(seeds), native_frame_horizon=self.limits.final_frames,
                                  max_decisions=self.limits.final_decisions, learner_status="no_eligible_policy")
            result.update(status="no_eligible_policy", final_attempts=[], controller_status="finished")
        else:
            if not verify_frozen_policy(self.frozen,self.policy_manifest):
                raise RuntimeError("selected policy changed before F2")
            self.state["phase"] = "final"
            self._save()
            result = self.final_evaluator.evaluate(self.recipe,policy,seeds,self.private / "evaluation-final")
            unchanged = (self.identity_provider() == self.runtime_identity
                         and verify_frozen_policy(self.frozen,self.policy_manifest))
            if not unchanged:
                result = scored_panel(result.get("episodes",[]), expected_seeds=list(seeds),
                    native_frame_horizon=self.limits.final_frames, max_decisions=self.limits.final_decisions,
                    frozen_policy_unchanged=False, learner_status="frozen_selected_policy")
                result.update(status="completed_with_limitations", runtime_and_policy_unchanged=False)
            else:
                # Do not trust an injected evaluator's available-case mean.
                scored = scored_panel(result.get("episodes",[]), expected_seeds=list(seeds),
                    native_frame_horizon=self.limits.final_frames, max_decisions=self.limits.final_decisions,
                    learner_status="frozen_selected_policy", reporting_errors=result.get("reporting_errors",[]))
                result = {**result, **scored, "runtime_and_policy_unchanged":True}
        result.update(controller="controlled-search", arm=self.arm, selection=self.state["selection"],
                      prefinal_budget=self.state["prefinal_budget"], f_starts=self.f_starts,
                      bank_sha=self.state["bank_sha"], consumed_slots=list(self.state["consumed_slots"]), **self._scope())
        self.state["final"] = result
        self._save()
        return result

    def complete(self, policy, result):
        self.state["phase"] = "finished"
        _write(self.private / "result.json", {**result,"recipe_sha256":self.recipe.sha256})
        self._save()
        _write(self.private / "status.json", {"state":"finished", "controller":"controlled-search",
            "selection_status":self.state["selection"]["status"],
            "gameplay_status":result.get("gameplay_status"), "reporting_status":result.get("reporting_status"), **self._scope()})

    def failed(self, phase, error):
        if not self.private.exists(): return
        self.state.update(phase="suspended", failure={"phase":phase,"type":type(error).__name__,"message":str(error)[:2000]})
        self._save()
        _write(self.private / "failure.json", self.state["failure"])
        _write(self.private / "status.json", {"state":"failed","phase":phase, **self._scope()})

    def close(self):
        if self.closed: return
        failures = []
        for owner in (self.study,self.generator,self.final_evaluator):
            if owner is not None and callable(getattr(owner,"close",None)):
                try: owner.close()
                except BaseException as error: failures.append(error)
        if self.telemetry is not None and not self._terminal_event:
            try:
                self.telemetry.budget = None
                self.telemetry.emit("supervisor_finished", boundary="coordinator_run",
                    state=self.state["phase"], primary_failure=self.state.get("failure",{}).get("type"))
                self._terminal_event = True
            except BaseException as error: failures.append(error)
        self.closed = not failures
        if self.private.exists():
            _write(self.private / "closure.json", {"closed":self.closed,
                "owner":"controlled-search", "errors":[type(error).__name__ for error in failures]})
        if failures:
            for error in failures[1:]: failures[0].add_note("Search closure: " + type(error).__name__)
            raise failures[0]
