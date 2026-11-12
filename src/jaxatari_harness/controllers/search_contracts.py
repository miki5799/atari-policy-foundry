"""Limits for the four-opportunity S/R search experiment."""
from dataclasses import dataclass


@dataclass(frozen=True)
class SearchLimits:
    learning_frames: int
    learning_seconds: int
    generation_seconds: int
    panel_decisions: int

    @property
    def panel_frames(self):
        return self.panel_decisions * 4


PANEL_FRAMES = 100_000


def limits_for(profile):
    """Use the same run budget and test horizon that the broker uses."""
    if not isinstance(profile, dict):
        raise ValueError("explicit search profile required")
    arm = profile.get("search_contract", {}).get("arm")
    if arm not in ('S', 'R'):
        raise ValueError('search arm must be S or R')
    contract = profile['search_contract']
    selected = SearchLimits(profile['learning_native_frames'], profile['learning_seconds'],
        contract['generation_stop_seconds'], PANEL_FRAMES // 4)
    if any(type(n) is not int or n <= 0 for n in selected.__dict__.values()):
        raise ValueError('positive search budgets required')
    search = profile.get("search_contract",{})
    if (profile.get("test_frames") != PANEL_FRAMES or profile.get("action_repeat") != 4
            or any(search.get(key) != value for key, value in {"k": 4, "A": 2, "V": 3}.items())):
        raise ValueError("inconsistent search limits")
    if (profile.get("selection") != "external-best-V-mean-lowest-slot-tie"
            or profile.get("generation_tools") != []
            or search.get("revision_input") != ("none" if arm == "S" else "own-previous-code-and-A-mean")
            or search.get("opportunity_accounting") != "debit-before-generation"
            or search.get("selection") != "external-best-V-mean-lowest-slot-tie"
            or search.get("failure_policy") != "retain-consumed-opportunities-no-replacement"
            or search.get("private_V_before_generation_ends") is not False):
        raise ValueError("named search information, opportunity or selection contract changed")
    return selected
