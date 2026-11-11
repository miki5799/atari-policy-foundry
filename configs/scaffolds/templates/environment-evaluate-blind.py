"""Synchronous policy tests and projected history for the selected information arm."""
from finish import finish
from lab import exchange, local_path
from run_conditions import STARTS


class ExperimentError(RuntimeError):
    pass


def _checked(message):
    response = exchange(message)
    if not response.get("ok"):
        raise ExperimentError(response["error"])
    return response["result"]


def evaluate(policy="policy.py", *, fold="exploration", seeds=None, max_decisions=2500):
    source = local_path(policy).read_bytes().decode("utf-8")
    return _checked({"op": "evaluate", "source": source, "fold": fold, "seeds": seeds,
                     "max_decisions": max_decisions})


def request(method, **data):
    return _checked({"op": "experiment", "method": method, **data})


def status():
    return _checked({"op": "status"})
