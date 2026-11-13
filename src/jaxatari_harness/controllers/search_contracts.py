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


# The one definition of the S/R search experiment; compiler and controller read it.
K = 4                                  # generation opportunities
PANEL_COUNTS = {"A": 2, "V": 3}        # A: feedback panel, V: private selection panel
GENERATION_SECONDS = 900               # wall time per opportunity
PANEL_FRAMES = 100_000                 # scoring horizon of every panel episode
SELECTION = "external-best-V-mean-lowest-slot-tie"


def search_contract(arm):
    """Resolved conditions of one search arm: S (independent) or R (revision)."""
    if arm not in ("S", "R"):
        raise ValueError("search arm must be S or R")
    return {"arm": arm, "k": K, "generation_stop_seconds": GENERATION_SECONDS, **PANEL_COUNTS,
            "opportunity_accounting": "debit-before-generation",
            "revision_input": "own-previous-code-and-A-mean" if arm == "R" else "none",
            "selection": SELECTION,
            "failure_policy": "retain-consumed-opportunities-no-replacement",
            "private_V_before_generation_ends": False}


def limits_for(contract):
    """Check a resolved run against the search definition and return its limits."""
    if not isinstance(contract, dict):
        raise ValueError("explicit search contract required")
    search = contract.get("search_contract", {})
    if search != search_contract(search.get("arm")):
        raise ValueError("search contract differs from the search definition")
    if (contract.get("test_frames") != PANEL_FRAMES or contract.get("action_repeat") != 4
            or contract.get("selection") != SELECTION or contract.get("generation_tools") != []):
        raise ValueError("inconsistent search limits")
    selected = SearchLimits(contract['learning_native_frames'], contract['learning_seconds'],
                            GENERATION_SECONDS, PANEL_FRAMES // 4)
    if any(type(n) is not int or n <= 0 for n in selected.__dict__.values()):
        raise ValueError('positive search budgets required')
    return selected
