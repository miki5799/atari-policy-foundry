"""Pi selects a transport and the caller's declared public Broker contract."""
from . import event_contract


V1 = "foundry-pi-adapter-v1"
V2 = event_contract.ADAPTER_REVISION
OPTION_FIELDS = {"provider", "pi_adapter_revision", "pi_event_revision", "pi_event_contract",
                 "pi_event_contract_sha256", "pi_pre_reservation_identity", "broker_contract"}


def options(profile, *, require_identity=True):
    selected = profile.get("backend_options")
    if not isinstance(selected, dict) or set(selected) - OPTION_FIELDS:
        raise ValueError("explicit supported Pi backend options required")
    if (not isinstance(selected.get("provider"), str) or not selected["provider"].strip()
            or selected.get("pi_adapter_revision") not in (V1, V2)):
        raise ValueError("declare exact Pi provider and adapter revision")
    if require_identity and not isinstance(selected.get("pi_pre_reservation_identity"), dict):
        raise ValueError("Pi requires an inspected pre-reservation runtime/model identity")
    expected = {"public_api": profile["public_api"], "policy_format": profile["policy_format"],
                "capabilities": profile["capabilities"]}
    contract = selected.get("broker_contract")
    if (not isinstance(contract, dict) or set(contract) != set(expected)
            or contract.get("public_api") != expected["public_api"]
            or contract.get("policy_format") != expected["policy_format"]
            or not isinstance(contract.get("capabilities"), list)
            or sorted(contract["capabilities"]) != sorted(expected["capabilities"])):
        raise ValueError("Pi Broker contract must match the declared profile")
    event_contract.validate({"learner_backend": "pi", **selected})
    return selected


def validate_broker(contract, broker):
    profile = getattr(broker, "profile", {})
    if (profile.get("public_api") != contract["public_api"]
            or profile.get("policy_format") != contract["policy_format"]
            or sorted(profile.get("capabilities", [])) != sorted(contract["capabilities"])):
        raise ValueError("active Pi Broker differs from its declared public contract")
    required = [(broker, "poll_once"), (broker, "status"), (broker, "public_dispatch")]
    capabilities = set(contract["capabilities"])
    if "evaluation" in capabilities:
        required.append((getattr(broker, "evaluations", None), "dispatch"))
    if "sessions" in capabilities:
        required.append((getattr(broker, "experiments", None), "dispatch"))
    if "public-history" in capabilities:
        required.append((getattr(broker, "experiments", None), "history"))
    if "checkpoints" in capabilities:
        required.extend((getattr(broker, "experiments", None), name) for name in ("clone", "restore"))
    if any(not callable(getattr(owner, name, None)) for owner, name in required):
        raise ValueError("declared Pi Broker hook is unavailable")
