"""Bounded policy rollouts and read-only recorded histories."""
from run_conditions import STARTS, FOLDS, MAX_SELECTION_SEEDS, ROLLOUT_DECISIONS
from lab import exchange, local_path

ACTIONS = ("NOOP", "FIRE", "UP", "RIGHT", "LEFT", "DOWN", "UPRIGHT", "UPLEFT",
           "DOWNRIGHT", "DOWNLEFT", "UPFIRE", "RIGHTFIRE", "LEFTFIRE", "DOWNFIRE",
           "UPRIGHTFIRE", "UPLEFTFIRE", "DOWNRIGHTFIRE", "DOWNLEFTFIRE")

def checked(request):
    response=exchange(request)
    if not response.get("ok"):
        raise RuntimeError(response.get("error", "request failed"))
    return response["result"]

def status():
    return checked({"op":"status"})

def evaluate(policy="policy.py", *, seeds=None, fold="exploration"):
    if seeds is None and fold == "exploration": seeds=list(STARTS[:1])
    return checked({"op":"evaluate", "source":local_path(policy).read_bytes().decode("utf-8"),
                    "seeds":seeds, "fold":fold, "max_decisions":ROLLOUT_DECISIONS})

def history(handle, *, start=0, stop=None, fields=None):
    while stop is None or start < stop:
        count=128 if stop is None else min(128,stop-start)
        page=checked({"op":"experiment", "method":"history", "history":handle,
                      "start":start, "count":count, "fields":fields})
        yield from page["rows"]
        if page["next_start"] is None: return
        start=page["next_start"]
