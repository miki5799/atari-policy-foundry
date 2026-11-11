"""Stage the selected policy privately before publishing the final snapshot."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .policies.policy_bundle import freeze_policy, freeze_single_source
from .policies.policy_process import PolicyError


def stage_policy(capsule, destination, *, policy_contract, source=None):
    """Capture once; a missing or malformed selection has no fallback."""
    destination = Path(destination)
    with TemporaryDirectory(dir=destination.parent) as staging:
        candidate = Path(staging) / "policy"
        try:
            if source is None:
                freeze_policy(capsule, candidate, policy_contract=policy_contract)
            else:
                freeze_single_source(source, candidate)
        except (FileNotFoundError, ValueError) as error:
            return str(error)
        candidate.rename(destination)
    return None


def validate_staged_policy(destination, policy_factory):
    policy = destination / "policy.py"
    source = policy.read_bytes().decode()
    worker = None
    try:
        worker = policy_factory(source)
        worker.reset()
    except (SyntaxError, ValueError):
        return "selected policy is structurally invalid"
    except PolicyError as error:
        if error.category not in {"syntax", "interface", "initialization", "reset"}:
            raise
        return "selected policy is structurally invalid"
    finally:
        if worker is not None:
            worker.close()
    return json.loads((destination / "policy-manifest.json").read_text())
