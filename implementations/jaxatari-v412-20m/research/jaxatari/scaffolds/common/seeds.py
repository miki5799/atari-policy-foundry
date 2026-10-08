"""One reusable development pool; evaluation batches remain bounded."""
import json
from pathlib import Path

DEFAULT_DEVELOPMENT_SEEDS = json.loads(
    (Path(__file__).resolve().parents[1] / "EXPERIMENT.json").read_text()
)["development_seeds"]


def validate_seeds(values, *, allowed=None):
    if not isinstance(values, list) or not values:
        raise ValueError("explicit nonempty seed list required")
    if any(type(seed) is not int or seed < 0 for seed in values) or len(set(values)) != len(values):
        raise ValueError("seeds must be distinct nonnegative integers")
    if allowed is not None and (len(values) > 8 or not set(values).issubset(allowed)):
        raise ValueError("choose one to eight seeds from the development pool")
    return tuple(values)
