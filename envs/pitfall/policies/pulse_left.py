"""Robust but goal-stalled Pitfall survival baseline."""

POLICY_MANIFEST = {"imported": True, "grounded": False}
PERIOD = 8


class PulseLeftPolicy:
    """Run left and generate fresh jumps with explicit fire releases."""

    def reset(self) -> None:
        self.steps = 0

    def act(self, observation) -> str:
        del observation
        action = "LEFTFIRE" if self.steps % PERIOD == 0 else "LEFT"
        self.steps += 1
        return action


def make_policy() -> PulseLeftPolicy:
    policy = PulseLeftPolicy()
    policy.reset()
    return policy
