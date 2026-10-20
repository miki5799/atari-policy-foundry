"""Fixed scientific S/R contracts and their two named technical derivatives.

These declarations are not runtime budget overrides. Technical profiles exercise
lifecycle wiring only; their policies and scores are not research findings.
"""
import copy
from dataclasses import dataclass


PROFILE_IDS = {"S":"current-search-independent-kingkong-v1", "R":"current-search-revision-kingkong-v1"}
QUALIFICATION_IDS = {"S":"qualification-search-independent-kingkong-v1",
                     "R":"qualification-search-revision-kingkong-v1"}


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
TECHNICAL = SearchLimits(4000,900,180,25,25,180)


def limits_for(profile=None):
    """Resolve only a named contract; None retains pure source-kernel defaults.

    Full profile/asset admission remains SearchRun.validate_profile's duty. The
    broker substitutes its private assigned panels after that admission, while
    every fixed limit and S/R information/selection rule remains checked here.
    """
    if profile is None:
        return SCIENTIFIC
    if not isinstance(profile, dict):
        raise ValueError("explicit named search profile required")
    arm = profile.get("search_contract",{}).get("arm")
    name = profile.get("id")
    if arm in PROFILE_IDS and name == PROFILE_IDS[arm]:
        selected = SCIENTIFIC
        if profile.get("technical_only",False) or profile.get("parent_profile") is not None:
            raise ValueError("scientific search cannot be relabelled as a qualification")
    elif arm in QUALIFICATION_IDS and name == QUALIFICATION_IDS[arm]:
        selected = TECHNICAL
        if (profile.get("technical_only") is not True
                or profile.get("parent_profile") != PROFILE_IDS[arm]):
            raise ValueError("named technical search requires its scientific parent")
    else:
        raise ValueError("unknown named current controlled-search profile")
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
        raise ValueError("named search limits cannot be changed by runtime overrides")
    if (profile.get("selection") != "external-best-V-mean-lowest-slot-tie"
            or profile.get("generation_tools") != []
            or search.get("revision_input") != ("none" if arm == "S" else "own-previous-code-and-A-mean")
            or search.get("opportunity_accounting") != "debit-before-generation"
            or search.get("selection") != "external-best-V-mean-lowest-slot-tie"
            or search.get("failure_policy") != "retain-consumed-opportunities-no-replacement"
            or search.get("private_V_before_generation_ends") is not False):
        raise ValueError("named search information, opportunity or selection contract changed")
    return selected


def qualification_profile(parent):
    """Derive the one fixed technical declaration for an unchanged S/R parent."""
    from ..evaluation_foundation import contract
    from ..foundation_storage import storage_contract
    from ..foundation_telemetry import telemetry_contract
    if limits_for(parent) != SCIENTIFIC:
        raise ValueError("technical search derives only from its scientific parent")
    arm = parent["search_contract"]["arm"]
    derived = copy.deepcopy(parent)
    derived.update(id=QUALIFICATION_IDS[arm], technical_only=True, parent_profile=parent["id"],
                   readiness="technical-lifecycle-qualification-only",
                   learning_native_frames=TECHNICAL.learning_frames,
                   learning_seconds=TECHNICAL.learning_seconds,
                   final_max_decisions=TECHNICAL.final_decisions,
                   final_episode_native_frames=TECHNICAL.final_frames,
                   final_timeout_seconds=TECHNICAL.final_timeout_seconds)
    derived["capsule"]["assets"] = QUALIFICATION_IDS[arm]
    derived["search_contract"].update(generation_stop_seconds=TECHNICAL.generation_seconds,
        panel_max_decisions=TECHNICAL.panel_decisions, panel_native_frames=TECHNICAL.panel_frames)
    derived["paper_profile"].update(profile=parent["paper_profile"]["profile"].replace("search-","qualification-search-",1),
        technical_only=True, parent_profile=parent["id"],
        development_frames=TECHNICAL.learning_frames, prefinal_seconds=TECHNICAL.learning_seconds,
        final_episode_frames=TECHNICAL.final_frames, generation_stop_seconds=TECHNICAL.generation_seconds)
    derived["scoring_contract"] = contract(TECHNICAL.final_frames,TECHNICAL.final_decisions)
    derived["storage_contract"] = storage_contract.profile(TECHNICAL.learning_frames)
    derived["storage_contract_sha256"] = storage_contract.identity(derived["storage_contract"])
    derived["telemetry_contract"] = telemetry_contract.profile(TECHNICAL.learning_frames)
    derived["telemetry_contract_sha256"] = telemetry_contract.identity(derived["telemetry_contract"])
    return derived
