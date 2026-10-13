"""Reactive object-centric controller for JAXAtari Seaquest."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.horizontal = 1
        self.last_lives = 3
        self.previous = {}
        self.velocities = {}
        self.evade_direction = (0, 0)
        self.evade_left = 0

    @staticmethod
    def _action(dx, dy):
        """Map a signed direction to its fire-button action."""
        if dy < 0:
            return 14 if dx > 0 else (15 if dx < 0 else 10)
        if dy > 0:
            return 16 if dx > 0 else (17 if dx < 0 else 13)
        return 11 if dx > 0 else (12 if dx < 0 else 1)

    @staticmethod
    def _center(o):
        return (o["x"] + o["width"] * 0.5,
                o["y"] + o["height"] * 0.5)

    def _tracked(self, world):
        """Attach a conservative per-decision velocity to each object."""
        grouped = {}
        for o in world:
            if o["category"] != "Player" and not o.get("hud"):
                grouped.setdefault(o["category"], []).append(self._center(o))

        result = []
        used = {}
        for o in world:
            cat = o["category"]
            if cat not in ("Shark", "Submarine", "EnemyMissile",
                           "SurfaceSubmarine"):
                continue
            index = used.get(cat, 0)
            used[cat] = index + 1
            pos = self._center(o)
            old = self.previous.get(cat, ())
            vx, vy = self.velocities.get((cat, index), (0.0, 0.0))
            if index < len(old):
                ddx, ddy = pos[0] - old[index][0], pos[1] - old[index][1]
                if abs(ddx) <= 8 and abs(ddy) <= 5 and (ddx or ddy):
                    vx, vy = ddx, ddy
                    self.velocities[(cat, index)] = (vx, vy)
            result.append((o, pos[0], pos[1], vx, vy))
        self.previous = grouped
        return result

    @staticmethod
    def _clearance(px, py, direction, hazards, horizon=3):
        """Small values mean that a projected path intersects a hazard."""
        dx, dy = direction
        best = 99.0
        for k in range(1, horizon + 1):
            nx, ny = px + 4 * dx * k, py + 4 * dy * k
            if nx < 28 or nx > 143 or ny < 50 or ny > 149:
                best = min(best, 0.15)
            for o, hx, hy, vx, vy in hazards:
                if o["category"] != "EnemyMissile":
                    vx = max(-2.5, min(2.5, vx))
                    vy = max(-1.0, min(1.0, vy))
                qx, qy = hx + vx * k, hy + vy * k
                rx = 8 + o["width"] * 0.5 + 4
                ry = 5.5 + o["height"] * 0.5 + 3
                separation = max(abs(nx - qx) / rx, abs(ny - qy) / ry)
                best = min(best, separation)
        return best

    def act(self, observation):
        objs = observation.get("objects", ())
        world = [o for o in objs if not o.get("hud")]
        hud = {o["category"]: o.get("value", 0)
               for o in objs if o.get("hud")}
        player = next((o for o in world if o["category"] == "Player"), None)
        if player is None:
            return 1

        px, py = self._center(player)
        oxygen = hud.get("OxygenBar", 64)
        held = hud.get("CollectedDivers", 0)
        lives = hud.get("Lives", 3)
        hazards = self._tracked(world)

        if lives != self.last_lives:
            self.horizontal = 1
            self.evade_left = 0
        self.last_lives = lives

        # x == 0 is the public explosion sprite.
        if player["x"] == 0:
            return 1

        # The boat is locked while its tank fills and delivery is counted.
        if player["y"] <= 46 and oxygen < 63:
            return 1

        # Surfacing empty is itself fatal, so an empty boat keeps searching for
        # one last diver even at low oxygen; there is only upside to doing so.
        surfacing = held >= 6 or (held > 0 and oxygen <= 18)

        # Close the final few pixels decisively. The native surface trigger is
        # above y=49; horizontal evasions here can otherwise hold the boat just
        # below it forever because oxygen stops changing in the surface band.
        if (surfacing and player["y"] > 46 and
                (player["y"] <= 55 or
                 (oxygen <= 4 and player["y"] <= 60))):
            dx = self.horizontal
            top = [h for h in hazards if h[0]["category"] == "SurfaceSubmarine"]
            if top:
                h = min(top, key=lambda q: abs(q[1] - px))
                if abs(h[1] - px) < 46:
                    dx = -1 if h[1] > px else 1
            return self._action(dx, -1)

        desired = (self.horizontal, 0)
        divers = [o for o in world if o["category"] == "Diver"]
        if surfacing and player["y"] > 46:
            dx = self.horizontal
            surface_threats = [h for h in hazards
                               if h[0]["category"] == "SurfaceSubmarine"]
            if player["y"] < 76 and surface_threats:
                closest = min(surface_threats, key=lambda h: abs(h[1] - px))
                if abs(closest[1] - px) < 52:
                    dx = -1 if closest[1] > px else 1
            desired = (dx, -1)
        elif divers:
            # Prefer an unguarded diver. Another usually appears soon when all
            # currently visible divers are embedded in an enemy group.
            def target_cost(d):
                tx, ty = self._center(d)
                guard = 0.0
                for h in hazards:
                    if abs(h[1] - tx) < 28 and abs(h[2] - ty) < 17:
                        guard += 90
                return abs(tx - px) + 1.35 * abs(ty - py) + guard

            target = min(divers, key=target_cost)
            tx, ty = self._center(target)
            dx = 1 if tx > px + 3 else (-1 if tx < px - 3 else 0)
            dy = 1 if ty > py + 3 else (-1 if ty < py - 3 else 0)
            if dx:
                self.horizontal = dx
            else:
                dx = self.horizontal
            desired = (dx, dy)
        else:
            # Sweep a gap between enemy lanes and fill it with torpedoes.
            if px <= 30:
                self.horizontal = 1
            elif px >= 140:
                self.horizontal = -1
            dy = 1 if py < 104 else (-1 if py > 110 else 0)
            desired = (self.horizontal, dy)

        dx, dy = desired
        if px <= 30 and dx < 0:
            dx = 1
        elif px >= 140 and dx > 0:
            dx = -1
        if py <= 52 and dy < 0 and not surfacing:
            dy = 1
        elif py >= 146 and dy > 0:
            dy = -1
        desired = (dx, dy)

        # Look several decisions ahead. Retaining a selected escape direction
        # avoids lethal oscillation under stochastic repeated actions.
        danger = self._clearance(px, py, desired, hazards)
        panic = danger < 1.72 or self.evade_left > 0
        if panic and hazards:
            candidates = [(-1, -1), (0, -1), (1, -1),
                          (-1, 0), (1, 0),
                          (-1, 1), (0, 1), (1, 1)]
            scored = []
            for option in candidates:
                ox, oy = option
                if (px <= 30 and ox < 0) or (px >= 140 and ox > 0):
                    continue
                if py <= 52 and oy < 0 and not surfacing:
                    continue
                if py >= 146 and oy > 0:
                    continue
                safe = self._clearance(px, py, option, hazards)
                alignment = ox * desired[0] + oy * desired[1]
                score = 10 * min(safe, 4.0) + 0.35 * alignment
                if option == self.evade_direction:
                    score += 1.8
                if surfacing:
                    score += 8.0 if oy < 0 else (-8.0 if oy > 0 else 0.0)
                scored.append((score, safe, option))
            if scored:
                best = max(scored)
                if self.evade_left <= 0:
                    self.evade_direction = best[2]
                    self.evade_left = 2
                else:
                    old_safe = self._clearance(px, py, self.evade_direction,
                                               hazards)
                    if old_safe + 0.35 < best[1]:
                        self.evade_direction = best[2]
                    self.evade_left -= 1
                dx, dy = self.evade_direction
        else:
            self.evade_left = 0
            dx, dy = desired

        if dx:
            self.horizontal = dx
        return self._action(dx, dy)
