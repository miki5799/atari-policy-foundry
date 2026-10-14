#!/usr/bin/env python3
"""Empty per-run capability registry and bounded closed-loop composition.

Generic infrastructure only: no game skills, plans, prior policies or coordinator
findings are shipped. A learner supplies its own driver code and plan. Generated
source must execute through the qualified native sandboxed policy worker.
Adding this helper to a capsule is a separate declared intervention, not part of
the journal-instruction pilot. Existence does not establish a learning benefit.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re


class CapabilityRegistry:
    def __init__(self, directory, run_id, *, require_empty=False):
        self.directory = Path(directory)
        self.run_id = run_id
        self.manifest_path = self.directory / "manifest.json"
        self.manifest = {"schema": 1, "owner_run_id": run_id, "capabilities": []}
        if self.manifest_path.exists():
            self.manifest = json.loads(self.manifest_path.read_text())
            if self.manifest.get("owner_run_id") != run_id:
                raise ValueError("Foreign-run registry requires an explicit separate transfer contract")
        if require_empty and (self.manifest["capabilities"] or (self.directory.exists() and any(self.directory.iterdir()))):
            raise ValueError("Independent discovery requires an empty new capability registry")

    def register(self, name, source, *, max_decisions, evidence_record_ids):
        if not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", name):
            raise ValueError("Capability name must be a simple identifier")
        if not isinstance(source, str) or not 0 < len(source.encode()) <= 256_000:
            raise ValueError("Bounded learner-authored Python source required")
        if type(max_decisions) is not int or max_decisions <= 0:
            raise ValueError("Positive per-activation decision bound required")
        if not evidence_record_ids or any(not isinstance(x, str) or not x for x in evidence_record_ids):
            raise ValueError("Own public-development evidence references required; references are not proof of success")
        source_hash = hashlib.sha256(source.encode()).hexdigest()
        version_id = name + "-" + source_hash[:16]
        record = {"name": name, "version_id": version_id, "source_sha256": source_hash,
                  "source_file": version_id + ".py", "owner_run_id": self.run_id,
                  "max_decisions_per_activation": max_decisions,
                  "public_development_evidence_ids": list(evidence_record_ids),
                  "provenance_scope": "Declared own-run artifact; registry labels do not independently prove discovery or skill success"}
        previous = [r for r in self.manifest["capabilities"] if r["version_id"] == version_id]
        if previous:
            if previous != [record] or (self.directory / record["source_file"]).read_text() != source:
                raise ValueError("Existing immutable capability version differs")
            return version_id
        self.directory.mkdir(parents=True, exist_ok=True)
        with (self.directory / record["source_file"]).open("x") as stream:
            stream.write(source)
        self.manifest["capabilities"].append(record)
        temporary = self.manifest_path.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(self.manifest, ensure_ascii=False, indent=2) + "\n")
        temporary.replace(self.manifest_path)
        return version_id

    def compose(self, plan, *, fallback_action=0):
        if not plan or type(fallback_action) is not int or not 0 <= fallback_action < 18:
            raise ValueError("Nonempty explicit skill plan and legal fallback action required")
        by_id = {r["version_id"]: r for r in self.manifest["capabilities"]}
        if any(version not in by_id for version in plan):
            raise ValueError("Plan references an unregistered capability version")
        definitions = {}
        for version in dict.fromkeys(plan):
            record = by_id[version]
            path = self.directory / record["source_file"]
            source = path.read_text()
            if hashlib.sha256(source.encode()).hexdigest() != record["source_sha256"]:
                raise ValueError("Capability source bytes changed after registration")
            definitions[version] = {"source": source, "maximum": record["max_decisions_per_activation"]}
        # All source is packed into one closed policy entrypoint. No development
        # filesystem or prior registry is read during final evaluation.
        packed = "import copy\nimport sys\nimport types\n"
        packed += f"_DEFINITIONS = {definitions!r}\n_PLAN = {tuple(plan)!r}\n_FALLBACK = {fallback_action!r}\n"
        packed += COMPOSER_SOURCE
        metadata = {"schema": 1, "owner_run_id": self.run_id, "plan": list(plan),
                    "definitions": {v: by_id[v] for v in definitions},
                    "packed_policy_sha256": hashlib.sha256(packed.encode()).hexdigest(),
                    "composition": "Sequential observation-dependent bounded skills; reset on activation, no automatic learned planning",
                    "execution_requirement": "Run packed source through qualified sandboxed PolicyProcess, not privileged coordinator exec",
                    "claim_scope": "Packaging/reuse capability only; empirical utility and long-horizon competence remain unproven"}
        return packed, metadata


COMPOSER_SOURCE = '''
class Policy:
    def __init__(self): self.reset()
    def reset(self):
        self.index = 0
        self.active = None
        self.calls = 0
        self.transitions = []
    def _new(self, version):
        namespace = types.ModuleType("own_capability_" + version.replace("-", "_"))
        sys.modules[namespace.__name__] = namespace
        exec(_DEFINITIONS[version]["source"], namespace.__dict__)
        maker = namespace.__dict__.get("make_policy")
        driver = maker() if maker else namespace.__dict__["Policy"]()
        if hasattr(driver, "reset"): driver.reset()
        return driver
    def act(self, observation):
        # At most the fixed plan length can be traversed within one action call.
        for _ in range(len(_PLAN) + 1):
            if self.index >= len(_PLAN): return _FALLBACK
            version = _PLAN[self.index]
            if self.active is None:
                self.active = self._new(version)
                self.calls = 0
            can_start = getattr(self.active, "can_start", None)
            if self.calls == 0 and can_start is not None:
                eligible = can_start(copy.deepcopy(observation))
                if type(eligible) is not bool: raise ValueError("can_start must return bool")
                if not eligible: return _FALLBACK
            finished = getattr(self.active, "finished", None)
            done = finished(copy.deepcopy(observation)) if finished else False
            if type(done) is not bool: raise ValueError("finished must return bool")
            if done or self.calls >= _DEFINITIONS[version]["maximum"]:
                self.transitions.append({"version": version, "calls": self.calls,
                                         "reason": "observed_postcondition" if done else "activation_decision_bound"})
                self.index += 1
                self.active = None
                continue
            action = self.active.act(copy.deepcopy(observation))
            if type(action) is not int or not 0 <= action < 18: raise ValueError("skill action must be0..17")
            self.calls += 1
            return action
        return _FALLBACK
    def explain(self):
        return {"active_plan_step": self.index, "calls_in_step": self.calls,
                "completed_activations": len(self.transitions)}
'''


if __name__ == "__main__":
    print(json.dumps({"status": "prepared-empty-infrastructure", "preloaded_skills": 0,
                      "new_gameplay_frames": 0, "new_provider_requests": 0,
                      "factor": "Own-run capability packaging and bounded composition; separate from journal instruction"}))
