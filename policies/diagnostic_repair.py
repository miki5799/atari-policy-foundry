"""Clone-free repair: threat-screened pursuit and explicit goal conversion."""

POLICY_MANIFEST = {"explicit_exceptions": 5}


class RepairPolicy:
    def reset(self):
        self.dodge = 1

    def act(self, belief):
        ts = [t for t in belief["tracks"] if t["missed_steps"] == 0]
        p = next((t for t in ts if t["category"] == "Player"), None)
        if p is None:
            return "FIRE"
        carried = sum(t["category"] == "CollectedDiver" for t in ts)
        oxygen = next((t["value"] for t in ts if t["category"] == "OxygenBar"), 64)
        # Counterexamples had many pickups but almost no deliveries: reserve more
        # oxygen for the sticky ascent and make full loads unconditional.
        if carried >= 6 or (carried > 0 and oxygen < 22):
            return "UPFIRE"
        threats = [t for t in ts if t["category"] in {"Shark", "Submarine", "EnemyMissile"}]
        threat = min(threats, key=lambda t: abs(t["x"]-p["x"])+abs(t["y"]-p["y"]), default=None)
        if threat is not None:
            dx, dy = threat["x"]-p["x"], threat["y"]-p["y"]
            # Clone probes favored spending short windows on combat/survival.
            if abs(dx) < 48 and abs(dy) < 15:
                if abs(dx) < 23:
                    self.dodge = -1 if p["y"] > 88 else 1
                    return ("DOWN" if self.dodge > 0 else "UP") + "FIRE"
                if abs(dy) > 5:
                    return ("DOWN" if dy > 0 else "UP") + "FIRE"
                return ("RIGHT" if dx > 0 else "LEFT") + "FIRE"
        divers = [t for t in ts if t["category"] == "Diver"]
        if divers:
            d = min(divers, key=lambda t: abs(t["x"]-p["x"])+1.5*abs(t["y"]-p["y"]))
            dx, dy = d["x"]-p["x"], d["y"]-p["y"]
            if abs(dy) > 6:
                return ("DOWN" if dy > 0 else "UP") + "FIRE"
            return ("RIGHT" if dx > 0 else "LEFT") + "FIRE"
        phase = (belief["episode_step"] // 45) % 4
        return ("DOWNFIRE", "RIGHTFIRE", "UPFIRE", "LEFTFIRE")[phase]


def make_policy():
    return RepairPolicy()
