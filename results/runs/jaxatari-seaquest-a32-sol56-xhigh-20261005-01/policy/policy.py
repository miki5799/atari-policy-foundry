"""Object-driven Seaquest policy."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.last_lives = 3
        self.last_player = None
        self.last_objects = []
        self.facing = 1
        self.age = 0
        self.was_underwater = False
        self.surface_mode = False
        self.last_surface_x = None
        self.surface_v = 0

    @staticmethod
    def _groups(observation):
        groups = {}
        for obj in observation.get("objects", ()):
            groups.setdefault(obj["category"], []).append(obj)
        return groups

    @staticmethod
    def _value(groups, name, default=0):
        values = groups.get(name)
        return values[0].get("value", default) if values else default

    def act(self, observation):
        self.age += 1
        g = self._groups(observation)
        players = g.get("Player", ())
        if not players:
            return 1
        p = players[0]
        px = p["x"] + p["width"] * 0.5
        py = p["y"] + p["height"] * 0.5
        oxygen = self._value(g, "OxygenBar")
        divers_held = self._value(g, "CollectedDivers")
        lives = self._value(g, "Lives", self.last_lives)

        surface_objects = g.get("SurfaceSubmarine", [])
        if surface_objects:
            sx = surface_objects[0]["x"] + surface_objects[0]["width"] * .5
            if self.last_surface_x is not None and abs(sx - self.last_surface_x) < 12:
                delta = sx - self.last_surface_x
                if delta:
                    self.surface_v = delta
            self.last_surface_x = sx
        else:
            self.last_surface_x = None

        if lives < self.last_lives:
            self.surface_mode = False
            self.was_underwater = False
        self.last_lives = lives

        hazards = (g.get("Shark", []) + g.get("Submarine", []) +
                   g.get("SurfaceSubmarine", []) + g.get("EnemyMissile", []))

        # The opening screen and every new boat first fill the oxygen tank.
        # Moving does nothing during refill, but firing starts the game and
        # remains useful once later surface enemies appear.
        if p["y"] <= 47 and oxygen < 64:
            self.last_player = (px, py)
            surface = g.get("SurfaceSubmarine", [])
            if surface:
                h = min(surface, key=lambda o: abs(o["x"] + o["width"] * .5 - px))
                hx = h["x"] + h["width"] * .5
                desired = 1 if hx > px else -1
                if desired != self.facing:
                    self.facing = desired
                    return 11 if desired > 0 else 12
            return 1

        if p["y"] > 49:
            self.was_underwater = True

        low_oxygen = 20 if surface_objects else 10
        if divers_held >= 6 or (self.was_underwater and oxygen <= low_oxygen):
            self.surface_mode = True
        if self.surface_mode:
            # Once the patrol submarine exists, cross the surface just after
            # it passes our column. That leaves almost a full screen traversal
            # before it can threaten the immobile refill/bonus sequence.
            if surface_objects and p["y"] <= 58 and self.surface_v and oxygen > 8:
                hx = surface_objects[0]["x"] + surface_objects[0]["width"] * .5
                approaching = ((self.surface_v > 0 and hx < px + 22) or
                               (self.surface_v < 0 and hx > px - 22))
                if approaching:
                    self.last_player = (px, py)
                    return 1
            if p["y"] <= 47:
                self.surface_mode = False
                self.was_underwater = False
                self.last_player = (px, py)
                return 1
            surface = surface_objects
            if surface and p["y"] <= 58:
                h = min(surface, key=lambda o: abs(o["x"] + o["width"] * .5 - px))
                hx = h["x"] + h["width"] * .5
                desired = 1 if hx > px else -1
                if desired != self.facing:
                    self.facing = desired
                    self.last_player = (px, py)
                    return 11 if desired > 0 else 12
            # Do not blindly cross an occupied lane. Slide away until a
            # vertically approaching hazard no longer overlaps our column.
            crossing = []
            for h in hazards:
                hx = h["x"] + h["width"] * 0.5
                hy = h["y"] + h["height"] * 0.5
                if abs(hx - px) < 20 and -29 < hy - py < 8:
                    crossing.append((abs(hy - py), hx - px))
            if crossing:
                _, dx = min(crossing)
                self.last_player = (px, py)
                if dx <= 0 and px < 139:
                    self.facing = 1
                    return 11
                self.facing = -1
                return 12
            self.last_player = (px, py)
            return 10                         # UP + FIRE

        # Do not loiter at the surface once the tank is full.
        if p["y"] <= 49:
            self.last_player = (px, py)
            # Pick a clear column before entering the first underwater lane.
            below = []
            for h in hazards:
                if h["category"] == "SurfaceSubmarine":
                    continue
                hx = h["x"] + h["width"] * .5
                hy = h["y"] + h["height"] * .5
                if abs(hx - px) < 42 and 0 < hy - py < 46:
                    below.append((abs(hx - px), hx - px))
            if below:
                _, dx = min(below)
                if dx <= 0 and px < 139:
                    self.facing = 1
                    return 11
                if dx > 0 and px > 25:
                    self.facing = -1
                    return 12
                return 1
            return 13                         # DOWN + FIRE

        divers = g.get("Diver", ())

        # Emergency dodge. Most hazards travel horizontally in fixed lanes;
        # leave their vertical collision band while still firing.
        close = []
        for h in hazards:
            hx = h["x"] + h["width"] * 0.5
            hy = h["y"] + h["height"] * 0.5
            dx, dy = hx - px, hy - py
            if abs(dx) < 34 and abs(dy) < 28:
                close.append((abs(dx), dx, dy, h))
        if close:
            _, dx, dy, _ = min(close)
            # Fire into the threat. Vertical movement has priority over
            # chasing a diver, with the screen edge deciding dodge direction.
            vertical = -1 if dy >= 0 else 1
            if py <= 53:
                vertical = 1
            elif py >= 140:
                vertical = -1
            self.last_player = (px, py)
            return 10 if vertical < 0 else 13

        # Intercept the closest diver, shooting in the direction of travel.
        if divers:
            def merit(d):
                dx = (d["x"] + d["width"] * 0.5) - px
                dy = (d["y"] + d["height"] * 0.5) - py
                return abs(dy) * 1.55 + abs(dx)

            target = min(divers, key=merit)
            tx = target["x"] + target["width"] * 0.5
            ty = target["y"] + target["height"] * 0.5
            dx, dy = tx - px, ty - py
            horiz = 1 if dx > 2 else -1 if dx < -2 else 0
            vert = 1 if dy > 2 else -1 if dy < -2 else 0
            if horiz:
                self.facing = horiz
            self.last_player = (px, py)
            if vert < 0 and horiz > 0:
                return 14
            if vert < 0 and horiz < 0:
                return 15
            if vert > 0 and horiz > 0:
                return 16
            if vert > 0 and horiz < 0:
                return 17
            if vert < 0:
                return 10
            if vert > 0:
                return 13
            if horiz > 0:
                return 11
            if horiz < 0:
                return 12
            return 1

        # Between diver waves, patrol the middle lanes and keep shooting.
        target_y = 94
        dy = target_y - py
        self.last_player = (px, py)
        if abs(dy) > 5:
            return 13 if dy > 0 else 10
        return 1
