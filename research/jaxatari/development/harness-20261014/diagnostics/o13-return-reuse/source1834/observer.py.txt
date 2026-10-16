"""Public-only source reconstruction; no policy import, execution or call telemetry."""
import copy


def player(observation):
    return next((o for o in observation["objects"] if o["category"] == "Player"), None)


def hud(observation):
    return {o["category"]: o["value"] for o in observation["objects"] if o["hud"]}


class ReturnObserver:
    def __init__(self):
        # These are the original policy's initial values, not native state.
        self.surface = False
        self.cache_set = False
        self.last_lives = 3
        self.events = []
        self.next_overlap_group = 0

    def before(self, observation, decision):
        p = player(observation)
        if p is None:
            return None  # Original act returns before even updating Lives.
        h = hud(observation)
        if h["Lives"] != self.last_lives:
            self.surface = False
            self.cache_set = False
        self.last_lives = h["Lives"]
        if h["CollectedDivers"] == 6 or (h["OxygenBar"] < 10 and p["y"] > 46):
            self.surface = True
        if p["y"] <= 46 and h["OxygenBar"] >= 63:
            self.surface = False
        if not self.surface or p["y"] <= 46:
            self.cache_set = False
        if not self.surface or self.cache_set or p["y"] <= 46:
            return None
        self.cache_set = True  # Both exact methods return an integer x.
        open_events = [e for e in self.events if e["outcome"] == "open"]
        if open_events:
            group = open_events[0]["overlap_group"]
        else:
            group = self.next_overlap_group
            self.next_overlap_group += 1
        event = {
            "activation": len(self.events), "decision": decision,
            "overlap_group": group, "outcome": "open", "transitions": 0,
            "x": p["x"], "y": p["y"], "oxygen": h["OxygenBar"],
            "carried": h["CollectedDivers"], "lives": h["Lives"],
            "six_divers_trigger": h["CollectedDivers"] == 6,
            "low_oxygen_trigger": h["OxygenBar"] < 10,
            "patrol_present": any(o["category"] == "SurfaceSubmarine" for o in observation["objects"]),
            "player_absent_samples": 0, "player_hidden_x0_samples": 0,
            "surface_patrol_absent_samples": 0, "surface_patrol_visible_samples": 0,
            "minimum_public_refill_patrol_gap": None,
        }
        self.events.append(event)
        return copy.deepcopy(event)

    def after(self, before, after, decision):
        """One actually returned transition; no future query or extra step."""
        previous_hud, current_hud = hud(before), hud(after)
        loss = max(0, previous_hud["Lives"] - current_hud["Lives"])
        p = player(after)
        patrol = next((o for o in after["objects"] if o["category"] == "SurfaceSubmarine"), None)
        for event in self.events:
            if event["outcome"] != "open":
                continue
            event["transitions"] += 1
            if p is None:
                event["player_absent_samples"] += 1
            elif p["x"] == 0:
                event["player_hidden_x0_samples"] += 1
            # Agreed secondary: after-States with y<=46, including success;
            # no extra Surface-cache or oxygen predicate and no hidden geometry.
            if p is not None and p["y"] <= 46:
                if patrol is None:
                    event["surface_patrol_absent_samples"] += 1
                else:
                    gap = max(0, patrol["x"] - (p["x"] + p["width"]),
                              p["x"] - (patrol["x"] + patrol["width"]))
                    event["surface_patrol_visible_samples"] += 1
                    previous = event["minimum_public_refill_patrol_gap"]
                    event["minimum_public_refill_patrol_gap"] = gap if previous is None else min(previous, gap)
            success = (p is not None and p["y"] <= 46
                       and current_hud["OxygenBar"] >= 63 and current_hud["CollectedDivers"] == 0)
            if loss:
                event.update(outcome="life_loss", end_decision=decision, life_loss=loss)
            elif success:
                event.update(outcome="refill_success", end_decision=decision)
            elif event["transitions"] == 256:
                event.update(outcome="window_expired", end_decision=decision)

    def finish(self, reason):
        for event in self.events:
            if event["outcome"] == "open":
                event.update(outcome="right_censored", censor=reason)
        return self.result()

    def result(self):
        return {"activations_reconstructed_not_method_calls": True,
                "events": copy.deepcopy(self.events),
                "activation_count": len(self.events),
                "overlap_groups_not_independent_replicates": self.next_overlap_group,
                "scope": "Nested public trajectory observations, not learner replications or paired post-divergence states"}
