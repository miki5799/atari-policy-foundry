"""Clone-free temporal pursuit baseline with velocity-based collision avoidance."""

POLICY_MANIFEST = {"explicit_exceptions": 3}


class TemporalPolicy:
    def reset(self):
        self.dodge = 1

    def act(self, belief):
        tracks = [t for t in belief["tracks"] if t["missed_steps"] == 0]
        p = next((t for t in tracks if t["category"] == "Player"), None)
        if p is None:
            return "FIRE"
        carried = sum(t["category"] == "CollectedDiver" for t in tracks)
        oxygen = next((t["value"] for t in tracks if t["category"] == "OxygenBar"), 64)
        if carried >= 6 or oxygen < 12:
            return "UPFIRE"
        threats = [t for t in tracks if t["category"] in {"Shark", "Submarine", "EnemyMissile"}]
        for t in threats:
            dx, dy = t["x"]-p["x"], t["y"]-p["y"]
            approaching = dx * t["vx"] < 0 or abs(t["vx"]) < 0.5
            if approaching and abs(dx) < 28 and abs(dy) < 12:
                self.dodge = -1 if p["y"] > 90 else 1
                return ("DOWN" if self.dodge > 0 else "UP") + "FIRE"
        divers = [t for t in tracks if t["category"] == "Diver"]
        if divers:
            target = min(divers, key=lambda t: abs(t["x"]-p["x"]) + 1.5*abs(t["y"]-p["y"]))
            dx, dy = target["x"]-p["x"], target["y"]-p["y"]
            if abs(dy) > 6:
                return ("DOWN" if dy > 0 else "UP") + "FIRE"
            return ("RIGHT" if dx > 0 else "LEFT") + "FIRE"
        phase = (belief["episode_step"] // 45) % 4
        return ("DOWNFIRE", "RIGHTFIRE", "UPFIRE", "LEFTFIRE")[phase]


def make_policy():
    return TemporalPolicy()
