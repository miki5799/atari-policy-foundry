import copy
import sys
import types
_DEFINITIONS = {'synthetic_observed_stage-03eb2c041fe0db35': {'source': 'from dataclasses import dataclass\n@dataclass\nclass Policy:\n    calls: int = 0\n    def reset(self): self.calls = 0\n    def marker(self, observation):\n        return next(o["value"] for o in observation["objects"] if o["category"] == "Marker")\n    def can_start(self, observation): return self.marker(observation) >= 1\n    def finished(self, observation): return self.marker(observation) >= 2\n    def act(self, observation):\n        self.calls += 1\n        return self.calls\n', 'maximum': 3}, 'synthetic_bounded_stage-aeea39bf50ffe53c': {'source': 'class Driver:\n    def reset(self): pass\n    def act(self, observation): return 4\ndef make_policy(): return Driver()\n', 'maximum': 2}}
_PLAN = ('synthetic_observed_stage-03eb2c041fe0db35', 'synthetic_bounded_stage-aeea39bf50ffe53c', 'synthetic_observed_stage-03eb2c041fe0db35')
_FALLBACK = 0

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
