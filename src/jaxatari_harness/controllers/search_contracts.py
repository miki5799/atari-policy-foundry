"""Fixed scientific S/R contracts and their two named technical derivatives.

These declarations are not runtime budget overrides. Technical profiles exercise
lifecycle wiring only; their policies and scores are not research findings.
"""
import copy
from dataclasses import dataclass


@dataclass(frozen=True)
class SearchLimits:
    learning_frames: int
    learning_seconds: int
    generation_seconds: int
    panel_decisions: int
    final_decisions: int
    final_timeout_seconds: int

    @property
    def panel_frames(self): return self.panel_decisions * 4

    @property
    def final_frames(self): return self.final_decisions * 4


SCIENTIFIC = SearchLimits(200_000,7200,900,2500,50_000,600)


def limits_for(profile=None):
    """Resolve the selected search conditions; None retains kernel defaults.

    Full profile/asset admission remains SearchRun.validate_profile's duty. The
    broker substitutes its private assigned panels after that admission, while
    every fixed limit and S/R information/selection rule remains checked here.
    """
    if profile is None:
        return SCIENTIFIC
    if not isinstance(profile, dict):
        raise ValueError("explicit search profile required")
    arm = profile.get("search_contract", {}).get("arm")
    if arm not in ('S', 'R'):
        raise ValueError('search arm must be S or R')
    contract = profile['search_contract']
    selected = SearchLimits(profile['learning_native_frames'], profile['learning_seconds'],
        contract['generation_stop_seconds'], contract['panel_max_decisions'],
        profile['final_max_decisions'], profile['final_timeout_seconds'])
    if any(type(n) is not int or n <= 0 for n in selected.__dict__.values()):
        raise ValueError('positive search budgets required')
    search = profile.get("search_contract",{})
    expected = {"learning_native_frames":selected.learning_frames,
                "learning_seconds":selected.learning_seconds,
                "final_panel_size":2, "final_max_decisions":selected.final_decisions,
                "final_episode_native_frames":selected.final_frames, "action_repeat":4,
                "final_timeout_seconds":selected.final_timeout_seconds}
    if (any(type(profile.get(key)) is not int or profile[key] != value for key,value in expected.items())
            or any(type(search.get(key)) is not int or search[key] != value for key,value in {
                "k":4, "generation_stop_seconds":selected.generation_seconds,
                "panel_max_decisions":selected.panel_decisions,
                "panel_native_frames":selected.panel_frames, "A":2, "V":3, "F":2}.items())):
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
