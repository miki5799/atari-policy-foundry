"""Object-centric Seaquest controller."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.last_oxygen = 0
        self.last_lives = 3
        self.facing = 1
        self.step = 0

    @staticmethod
    def _center(obj):
        return obj["x"] + obj["width"] / 2, obj["y"] + obj["height"] / 2

    def act(self, observation):
        self.step += 1
        groups = {}
        values = {}
        for obj in observation["objects"]:
            if obj["hud"]:
                values[obj["category"]] = obj["value"]
            else:
                groups.setdefault(obj["category"], []).append(obj)

        players = groups.get("Player", ())
        oxygen = values.get("OxygenBar", self.last_oxygen)
        lives = values.get("Lives", self.last_lives)
        carried = values.get("CollectedDivers", 0)

        # At a spawn or after surfacing, movement is locked while the tank fills.
        # Avoid establishing a stale direction through sticky actions.
        if not players:
            self.last_oxygen = oxygen
            self.last_lives = lives
            return 1
        player = players[0]
        px, py = self._center(player)
        # During the destruction animation the semantic player box is parked at
        # x=0 and cannot be controlled.
        if player["x"] == 0:
            self.last_oxygen = oxygen
            return 1
        if lives < self.last_lives:
            self.facing = 1
        self.last_lives = lives

        filling = py <= 52 and oxygen < 64 and oxygen >= self.last_oxygen
        self.last_oxygen = oxygen
        if filling:
            return 1

        # Direction desired in {-1, 0, +1}. Every active movement also fires.
        dx = 0
        dy = 0

        # A full hold must be delivered. Oxygen gets priority before it reaches
        # the genuinely dangerous final few ticks.
        surfacing = carried >= 6 or (oxygen <= 11 and carried > 0)
        if surfacing:
            dy = -1
            # Mild horizontal centering makes the immobile refill less exposed.
            if px < 68:
                dx = 1
            elif px > 100:
                dx = -1
        else:
            divers = groups.get("Diver", ())
            if divers:
                # Prefer distance, with extra cost for large vertical detours.
                target = min(
                    divers,
                    key=lambda o: abs(self._center(o)[0] - px)
                    + 1.35 * abs(self._center(o)[1] - py),
                )
                tx, ty = self._center(target)
                if tx < px - 3:
                    dx = -1
                elif tx > px + 3:
                    dx = 1
                if ty < py - 3:
                    dy = -1
                elif ty > py + 3:
                    dy = 1
            else:
                # Patrol the central enemy lanes until another diver appears.
                if py < 101:
                    dy = 1
                elif py > 117:
                    dy = -1
                if px < 46:
                    dx = 1
                elif px > 116:
                    dx = -1

        # Choose only the vertical component against the whole nearby wave.
        # Keeping the horizontal pursuit intact is important: six fast pickups
        # are worth far more than prolonged passive survival in Seaquest.
        hazards = []
        for category in ("Shark", "Submarine", "SurfaceSubmarine", "EnemyMissile"):
            hazards.extend(groups.get(category, ()))
        nearby = [h for h in hazards
                  if abs(self._center(h)[0] - px) < 38
                  and abs(self._center(h)[1] - py) < 30]
        if nearby:
            best = None
            for my in (-1, 0, 1):
                ny = py + 4 * my
                minimum_y = 51 if surfacing else 57
                if ny < minimum_y or ny > 146:
                    continue
                gaps = [abs(ny - self._center(h)[1]) for h in nearby]
                minimum = min(gaps)
                risk = sum(max(0, 20 - gap) *
                           max(0, 40 - abs(px - self._center(h)[0]))
                           for gap, h in zip(gaps, nearby))
                candidate = (-minimum, risk, abs(my), abs(my - dy), my)
                if best is None or candidate < best:
                    best = candidate
            if best is not None:
                dy = best[4]
                # If no vertical candidate actually clears the local bodies,
                # leave the pinch horizontally instead of pursuing through it.
                if -best[0] < 14:
                    mean_hx = sum(self._center(h)[0] for h in nearby) / len(nearby)
                    if mean_hx < px - 1:
                        dx = 1
                    elif mean_hx > px + 1:
                        dx = -1
                    else:
                        dx = -1 if px > 80 else 1

        # Keep requested coordinates within the legal water rectangle.
        if not surfacing and py <= 58 and dy < 0:
            dy = 0
        elif py <= 51 and dy < 0:
            dy = 0
        if py >= 145 and dy > 0:
            dy = 0
        if px <= 12 and dx < 0:
            dx = 0
        if px >= 137 and dx > 0:
            dx = 0

        if dx:
            self.facing = dx
        if dx > 0 and dy < 0:
            return 14
        if dx < 0 and dy < 0:
            return 15
        if dx > 0 and dy > 0:
            return 16
        if dx < 0 and dy > 0:
            return 17
        if dy < 0:
            return 10
        if dy > 0:
            return 13
        if dx > 0:
            return 11
        if dx < 0:
            return 12
        return 1
