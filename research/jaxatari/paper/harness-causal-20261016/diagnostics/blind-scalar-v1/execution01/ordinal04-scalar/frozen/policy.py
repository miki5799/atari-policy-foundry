"""Observation-only King Kong controller: climb, cross gaps and jump bombs."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.t = 0
        self.prev = None
        self.last_action = 0
        self.speed = 4.0
        self.rows = []
        self.segments = {}
        self.ladders = []
        self.geometry = None
        self.floor = None
        self.ground_offset = 0.0
        self.ground_calibrated = False
        self.climb = None
        self.climb_age = 0
        self.climb_start = 0
        self.align_key = None
        self.align_fail = 0
        self.air = None
        self.jump_span = 27.0
        self.bombs = []
        self.missing = 0
        self.still = 0
        self.climb_still = 0
        self.last_lives = None
        self.princess_x = 80
        self.top_y = 0

    @staticmethod
    def _center(o):
        return o['x'] + o['width'] * 0.5

    def _build(self, objects):
        plats = [o for o in objects if o['category'] == 'Platform' and o['width'] > 0]
        ladders = [o for o in objects if o['category'] == 'Ladder']
        signature = tuple((o['x'], o['y'], o['width'], o['height']) for o in plats + ladders)
        if signature == self.geometry:
            return
        self.geometry = signature
        groups = {}
        for o in sorted(plats, key=lambda p: p['y']):
            y = o['y']
            key = next((k for k in groups if abs(k - y) <= 2), y)
            groups.setdefault(key, []).append((o['x'], o['x'] + o['width']))
        self.rows = sorted(groups)
        self.segments = {}
        for y, pieces in groups.items():
            merged = []
            for left, right in sorted(pieces):
                if merged and left <= merged[-1][1] + 1:
                    merged[-1] = (merged[-1][0], max(right, merged[-1][1]))
                else:
                    merged.append((left, right))
            self.segments[y] = merged
        self.ladders = []
        for o in ladders:
            middle = o['y'] + o['height'] * 0.5
            upper = [y for y in self.rows if y < middle]
            lower = [y for y in self.rows if y > middle]
            if not upper or not lower:
                continue
            hi, lo = max(upper), min(lower)
            if o['y'] > lo + 4 or o['y'] + o['height'] < hi - 4:
                continue
            self.ladders.append((lo, hi, self._center(o), o['width']))
        self.floor = None
        self.climb = None
        self.air = None

    def _gaps(self, floor, a, b):
        if floor not in self.segments:
            return []
        lo, hi = sorted((a, b))
        pieces = self.segments[floor]
        return [(p[1], q[0]) for p, q in zip(pieces, pieces[1:])
                if q[0] - p[1] > 1 and p[1] < hi and q[0] > lo]

    def _travel(self, floor, a, b):
        cost = abs(a - b)
        for left, right in self._gaps(floor, a, b):
            width = right - left
            cost += 24 + max(0, width - self.jump_span + 9) * 12
        return cost

    def _route(self, floor, x):
        memo = {}

        def future(row, pos, depth=0):
            key = (row, pos)
            if key in memo:
                return memo[key]
            options = [l for l in self.ladders if l[0] == row]
            if not options or depth > 12:
                return abs(pos - self.princess_x) * 0.35
            result = min(self._travel(row, pos, l[2]) +
                         (l[0] - l[1]) * 0.6 + future(l[1], l[2], depth + 1)
                         for l in options)
            memo[key] = result
            return result

        options = [l for l in self.ladders if l[0] == floor]
        if not options:
            return None
        def cost(l):
            danger = 0
            for bx, by, bw, bh, vx, vy, magic in self.bombs:
                if abs(by + bh - floor) < 14 and abs(bx - l[2]) < 16:
                    danger += 12
            return (self._travel(floor, x, l[2]) + danger +
                    0.8 * future(l[1], l[2]))
        return min(options, key=cost)

    def _track_bombs(self, objects):
        old = self.bombs
        used = set()
        new = []
        for o in objects:
            cat = o['category']
            if cat not in ('Bomb', 'MagicBomb'):
                continue
            x, y = self._center(o), o['y']
            magic = cat == 'MagicBomb'
            best, distance = None, 10000
            for i, b in enumerate(old):
                if i in used or magic != b[6]:
                    continue
                dx, dy = x - b[0], y - b[1]
                d = abs(dx - b[4]) + abs(dy - b[5]) * 1.3
                if abs(dx) <= 24 and abs(dy) <= 24 and d < distance:
                    best, distance = i, d
            if best is not None:
                used.add(best)
                b = old[best]
                vx, vy = x - b[0], y - b[1]
            else:
                vx, vy = 0.0, 0.0
            new.append((x, y, o['width'], o['height'], vx, vy, magic))
        self.bombs = new

    def _threat(self, x, feet, floor, direction):
        danger = False
        urgency = 1000
        for bx, by, bw, bh, vx, vy, magic in self.bombs:
            bottom = by + bh
            # A bomb on another floor cannot collide with a grounded player.
            if bottom > feet + 11 or bottom < feet - 20:
                continue
            if bottom < feet - 11 and vy <= 0:
                continue
            dx = bx - x
            relative = self.speed * direction - vx
            time = dx / relative if abs(relative) > 0.2 else 1000
            # Allow for the widths of both sprites when estimating contact.
            contact = max(0, (abs(dx) - 8) / abs(relative)) if abs(relative) > 0.2 else 1000
            if abs(dx) < 10 or (time >= 0 and contact <= 2.3 and abs(dx) < 42):
                danger = True
                urgency = min(urgency, contact)
            elif vx == 0 and abs(dx) < 17:
                danger = True
                urgency = min(urgency, 1.5)
        return danger, urgency

    def _send(self, action, x, feet):
        self.prev = (x, feet)
        self.last_action = action
        return int(action)

    def _start_jump(self, x, feet, direction):
        self.air = {'floor': self.floor, 'x': x, 'age': 0,
                    'direction': direction, 'rose': False}
        return self._send(1, x, feet)

    def act(self, observation):
        self.t += 1
        objects = observation.get('objects', [])
        self._build(objects)
        self._track_bombs(objects)
        players = [o for o in objects if o['category'] == 'Player']
        for o in objects:
            if o['category'] == 'Princess':
                self.princess_x = self._center(o)
                self.top_y = o['y']
            elif o['category'] == 'Lives':
                lives = o.get('value')
                if self.last_lives is not None and lives != self.last_lives:
                    self.floor = None
                    self.climb = None
                    self.air = None
                    self.prev = None
                    self.align_fail = 0
                self.last_lives = lives
        if not players:
            self.missing += 1
            if self.missing > 2:
                self.prev = None
                self.floor = None
                self.climb = None
                self.air = None
            self.last_action = 0
            return 0
        self.missing = 0
        p = players[0]
        x = self._center(p)
        feet = p['y'] + p['height']
        dx, dy = (x - self.prev[0], feet - self.prev[1]) if self.prev else (0, 0)
        if (self.air is None and self.climb is None and self.last_action in (3, 4)
                and abs(dy) <= 1 and 0.5 <= abs(dx) <= 12):
            self.speed = 0.75 * self.speed + 0.25 * abs(dx)
        if self.prev and (abs(dx) > 35 or abs(dy) > 65):
            self.floor = None
            self.climb = None
            self.air = None
        self.still = self.still + 1 if abs(dx) + abs(dy) < 0.3 else 0
        if not self.rows:
            return self._send(2, x, feet)
        nearest = min(self.rows, key=lambda y: abs(y + self.ground_offset - feet))
        if self.floor is None or self.floor not in self.rows:
            self.floor = nearest
        if self.air is None and self.climb is None and abs(dy) < 0.5:
            spacing = min((b - a for a, b in zip(self.rows, self.rows[1:])), default=28)
            if abs(feet - nearest) < spacing * 0.48:
                if not self.ground_calibrated:
                    self.ground_offset = feet - nearest
                    self.ground_calibrated = True
                elif self.last_action in (3, 4) and abs(dx) > 0.3:
                    self.ground_offset = 0.8 * self.ground_offset + 0.2 * (feet - nearest)

        if self.climb is not None:
            lo, hi, tx, width = self.climb
            self.climb_age += 1
            self.climb_still = self.climb_still + 1 if abs(dy) < 0.5 else 0
            if feet < self.climb_start - 2:
                self.align_fail = 0
                risen = self.climb_start - feet
                completed = feet <= hi + self.ground_offset + 2
                stopped_at_top = self.climb_still >= 2 and risen >= (lo - hi) * 0.55
                if completed or stopped_at_top or self.climb_age > 35:
                    self.floor = hi
                    self.climb = None
                    if stopped_at_top and abs(feet - hi) < (lo - hi) * 0.48:
                        self.ground_offset = feet - hi
                        self.ground_calibrated = True
                    return self._send(2, x, feet)
                return self._send(2, x, feet)
            if self.climb_age <= 2:
                return self._send(2, x, feet)
            self.climb = None
            self.align_fail += 1

        if self.air is not None:
            a = self.air
            a['age'] += 1
            origin = a['floor']
            if feet < origin + self.ground_offset - 3:
                a['rose'] = True
            standing = abs(feet - nearest - self.ground_offset) <= 4
            higher = nearest < origin and standing and abs(dy) <= 2
            landed = (a['age'] >= 3 and a['rose'] and standing and dy >= 0 and
                      nearest >= origin)
            failed = a['age'] >= 3 and not a['rose'] and abs(dy) <= 1
            if higher or landed or failed or a['age'] > 24:
                if landed and abs(x - a['x']) > 12:
                    self.jump_span = 0.8 * self.jump_span + 0.2 * abs(x - a['x'])
                self.floor = nearest
                self.air = None
            else:
                direction = a['direction']
                if x <= 7:
                    direction = 1
                elif x >= 153:
                    direction = -1
                return self._send(3 if direction > 0 else 4 if direction < 0 else 0, x, feet)

        # A magic bomb or a respawn can change floors in a single decision.
        if abs(feet - nearest - self.ground_offset) <= 5 and abs(dy) <= 2:
            self.floor = nearest
            if abs(dy) < 0.5 and abs(feet - nearest) <= 5:
                self.ground_offset = self.ground_offset * 0.9 + (feet - nearest) * 0.1
        elif dy < -1 and self.last_action == 2:
            # Continue a native climb even if its first displacement was delayed.
            return self._send(2, x, feet)

        floor = self.floor
        if floor != min(self.rows) and not any(l[0] == floor for l in self.ladders):
            # Thin decorative platform rows must not hide a usable ladder base.
            bases = sorted(set(l[0] for l in self.ladders))
            if bases:
                base = min(bases, key=lambda y: abs(y + self.ground_offset - feet))
                spacing = max((b - a for a, b in zip(self.rows, self.rows[1:])), default=28)
                if abs(base + self.ground_offset - feet) < spacing * 0.8:
                    floor = self.floor = base
        ladder = self._route(floor, x)
        if ladder is not None:
            target = ladder[2]
            if self.align_key != ladder[:3]:
                self.align_key = ladder[:3]
                self.align_fail = 0
            if self.align_fail:
                offsets = (0, -3, 3, -6, 6, -1, 1, -9, 9)
                target += offsets[self.align_fail % len(offsets)]
        else:
            target = self.princess_x
            # A player below the uppermost platform may still be in a ladder.
            if floor != min(self.rows) and abs(dy) > 0:
                return self._send(2, x, feet)
        difference = target - x
        tolerance = max(1.6, self.speed * 0.51)
        direction = 1 if difference > tolerance else -1 if difference < -tolerance else 0

        danger, urgency = self._threat(x, feet, floor, direction)
        if danger and urgency < 1.2 and floor != min(self.rows):
            old_direction = 1 if self.last_action == 3 else -1 if self.last_action == 4 else 0
            return self._start_jump(x, feet, old_direction)

        if direction == 0 and ladder is not None:
            self.climb = ladder
            self.climb_age = 0
            self.climb_still = 0
            self.climb_start = feet
            return self._send(2, x, feet)

        # When a ladder is very close, climbing is quicker than jumping a bomb.
        if danger and floor != min(self.rows):
            old_direction = 1 if self.last_action == 3 else -1 if self.last_action == 4 else 0
            return self._start_jump(x, feet, old_direction)

        if direction:
            gaps = self._gaps(floor, x, target)
            if direction < 0:
                gaps.reverse()
            if gaps:
                left, right = gaps[0]
                distance = left - x if direction > 0 else x - right
                margin = max(2, (self.jump_span - (right - left)) * 0.45)
                takeoff = max(2, min(self.speed * 1.8, margin))
                if -2 <= distance <= takeoff:
                    walking = (self.last_action == (3 if direction > 0 else 4) and abs(dx) > 0.2)
                    if walking:
                        return self._start_jump(x, feet, direction)
                    # Back up to make a running jump when starting at an edge.
                    if distance < self.speed + 2:
                        return self._send(4 if direction > 0 else 3, x, feet)
            return self._send(3 if direction > 0 else 4, x, feet)

        if ladder is None:
            return self._send(2, x, feet)
        return self._send(0, x, feet)
