from dataclasses import dataclass
@dataclass
class Policy:
    calls: int = 0
    def reset(self): self.calls = 0
    def marker(self, observation):
        return next(o["value"] for o in observation["objects"] if o["category"] == "Marker")
    def can_start(self, observation): return self.marker(observation) >= 1
    def finished(self, observation): return self.marker(observation) >= 2
    def act(self, observation):
        self.calls += 1
        return self.calls
