"""Clone-free object-snapshot Seaquest baseline."""

POLICY_MANIFEST = {"explicit_exceptions": 2}


class SnapshotPolicy:
    def reset(self):
        pass

    def act(self, belief):
        tracks = [t for t in belief["tracks"] if t["missed_steps"] == 0]
        player = next((t for t in tracks if t["category"] == "Player"), None)
        if player is None:
            return "FIRE"
        carried = sum(t["category"] == "CollectedDiver" for t in tracks)
        oxygen = next((t["value"] for t in tracks if t["category"] == "OxygenBar"), 64)
        if carried >= 6 or oxygen < 12:
            return "UPFIRE"
        divers = [t for t in tracks if t["category"] == "Diver"]
        if divers:
            target = min(divers, key=lambda t: abs(t["x"]-player["x"]) + abs(t["y"]-player["y"]))
            dx, dy = target["x"]-player["x"], target["y"]-player["y"]
            if abs(dy) > 7:
                return ("DOWN" if dy > 0 else "UP") + "FIRE"
            return ("RIGHT" if dx > 0 else "LEFT") + "FIRE"
        phase = (belief["episode_step"] // 45) % 4
        return ("DOWNFIRE", "RIGHTFIRE", "UPFIRE", "LEFTFIRE")[phase]


def make_policy():
    return SnapshotPolicy()
