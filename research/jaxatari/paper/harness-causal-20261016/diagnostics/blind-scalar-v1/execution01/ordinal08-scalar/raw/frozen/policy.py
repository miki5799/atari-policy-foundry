"""King Kong policy using public object boxes and episode-local motion estimates."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.tick = 0
        self.previous = None
        self.last_action = 0
        self.speed = 2.0
        self.bombs = []
        self.air = None
        self.climbing = False
        self.climb_still = 0
        self.offset = None
        self.jump_time = 7.0
        self.jump_range = None
        self.calibrated = False
        self.last_fire = -100
        self.cooldown = 0
        self.up_attempt = None
        self.failures = {}
        self.blocked = {}
        self.last_progress = 0
        self.best_height = 1000
        self.sweep = 1
        self.rows = []
        self.rungs = []
        self.signature = None
        self.missing = 0

    @staticmethod
    def box(o):
        return (float(o.get('x', 0)), float(o.get('y', 0)),
                float(o.get('width', 0)), float(o.get('height', 0)))

    def geometry(self, objects):
        platforms = sorted(self.box(o) for o in objects if o['category'] == 'Platform')
        raw_ladders = sorted(self.box(o) for o in objects if o['category'] == 'Ladder')
        signature = (tuple(platforms), tuple(raw_ladders))
        if signature == self.signature:
            return
        self.signature = signature
        self.rows = []
        for x, y, w, h in sorted(platforms, key=lambda b: b[1]):
            if w <= 0:
                continue
            if self.rows and abs(self.rows[-1][0] - y) <= 4:
                self.rows[-1][1].append((x, x + w))
            else:
                self.rows.append([y, [(x, x + w)]])
        for row in self.rows:
            merged = []
            for lo, hi in sorted(row[1]):
                if merged and lo <= merged[-1][1] + 1:
                    merged[-1] = (merged[-1][0], max(hi, merged[-1][1]))
                else:
                    merged.append((lo, hi))
            row[1] = merged
        self.rungs = []
        for x, y, w, h in raw_ladders:
            cx = x + w / 2
            matches = [r for r in self.rungs
                       if abs(r[0] - cx) <= 2 and y <= r[2] + 6 and y + h >= r[1] - 6]
            if matches:
                r = matches[0]
                r[1], r[2] = min(r[1], y), max(r[2], y + h)
            else:
                self.rungs.append([cx, y, y + h, w])

    def track_bombs(self, objects):
        new = []
        used = set()
        for o in objects:
            if o['category'] not in ('Bomb', 'MagicBomb'):
                continue
            x, y, w, h = self.box(o)
            x, y = x + w / 2, y + h / 2
            choices = [(abs(x - b[0]) + 2 * abs(y - b[1]), i)
                       for i, b in enumerate(self.bombs)
                       if i not in used and b[6] == o['category'] and
                       abs(x - b[0]) < 22 and abs(y - b[1]) < 18]
            vx = vy = 0.0
            if choices:
                _, i = min(choices)
                used.add(i)
                vx, vy = x - self.bombs[i][0], y - self.bombs[i][1]
            new.append((x, y, w, h, vx, vy, o['category']))
        self.bombs = new

    def floor(self, feet):
        if not self.rows:
            return None
        off = self.offset or 0
        return min(range(len(self.rows)), key=lambda i: abs(self.rows[i][0] + off - feet))

    def bomb_danger(self, x, py, pw, ph, move):
        center = py + ph / 2
        feet = py + ph
        for bx, by, bw, bh, vx, vy, kind in self.bombs:
            if abs(by - center) > max(24, ph + 7):
                continue
            if by + bh / 2 < py - 7 or by - bh / 2 > feet + 14:
                continue
            delta = bx - x
            radius = max(5, (pw + bw) / 2 - 1)
            gap = abs(delta) - radius
            relative = move - vx
            closing = relative if delta >= 0 else -relative
            if gap < 5:
                return True
            if closing > .1:
                when = gap / closing
                if 0 <= when <= max(2.0, min(5.0, self.jump_time * .45)):
                    return True
            elif abs(vx) < .1 and gap < 14:
                return True
        return False

    def hole(self, feet, x, direction):
        f = self.floor(feet)
        if f is None or not direction:
            return None
        parts = self.rows[f][1]
        for left, right in zip(parts, parts[1:]):
            lo, hi = left[1], right[0]
            if hi - lo < 3:
                continue
            distance = lo - x if direction > 0 else x - hi
            if -hi + lo < distance <= max(15, 4 * self.speed):
                return distance, hi - lo
        return None

    def fire(self, feet, x, direction):
        self.air = {'start': self.tick, 'feet': feet, 'x': x,
                    'direction': direction, 'moved': False, 'peak': feet,
                    'stable': 0}
        self.last_fire = self.tick
        self.up_attempt = None
        return 1

    def act(self, observation):
        self.tick += 1
        objects = observation.get('objects', [])
        self.geometry(objects)
        self.track_bombs(objects)
        player = next((o for o in objects if o['category'] == 'Player'), None)
        if player is None:
            self.previous = None
            self.air = None
            self.climbing = False
            self.up_attempt = None
            self.last_action = 0
            self.missing += 1
            return 0
        px, py, pw, ph = self.box(player)
        x, feet = px + pw / 2, py + ph
        dx = dy = 0.0
        if self.previous is not None:
            dx, dy = x - self.previous[0], feet - self.previous[1]
            if abs(dx) > 40 or abs(dy) > 45:
                self.air = None
                self.climbing = False
                self.up_attempt = None
                self.failures = {}
                self.blocked = {}
                self.best_height = feet
                self.last_progress = self.tick
            elif self.last_action in (3, 4) and abs(dy) < .5 and .2 < abs(dx) < 10:
                self.speed = self.speed * .7 + abs(dx) * .3
        elif self.missing:
            self.best_height = feet
            self.last_progress = self.tick
            self.failures = {}
            self.blocked = {}
        self.missing = 0
        self.previous = (x, feet)
        f = self.floor(feet)
        if self.offset is None and f is not None:
            self.offset = feet - self.rows[f][0]
        self.cooldown = max(0, self.cooldown - 1)
        action = self.decide(objects, x, py, pw, ph, feet, dx, dy)
        self.last_action = int(action)
        return int(action)

    def decide(self, objects, x, py, pw, ph, feet, dx, dy):
        if self.air is None and self.last_action == 2 and dy < -.2:
            self.climbing = True
            self.climb_still = 0
            self.up_attempt = None

        if self.climbing:
            if dy < -.1:
                self.climb_still = 0
                self.last_progress = self.tick
                self.best_height = min(self.best_height, feet)
                return 2
            self.climb_still += 1
            if self.climb_still < 2 and dy < 2:
                return 2
            self.climbing = False
            self.up_attempt = None
            self.failures = {}
            self.last_progress = self.tick
            self.cooldown = 1

        if self.air is not None:
            j = self.air
            age = self.tick - j['start']
            j['moved'] = j['moved'] or abs(feet - j['feet']) > 2
            j['peak'] = min(j['peak'], feet)
            j['stable'] = j['stable'] + 1 if abs(dy) < .1 else 0
            f = self.floor(feet)
            near_floor = f is not None and abs(feet - self.rows[f][0] - (self.offset or 0)) < 4
            landed = age >= 3 and j['moved'] and (
                (dy >= 0 and feet >= j['feet'] - 2) or
                (j['stable'] >= 2 and near_floor))
            if landed or age > 22 or (age >= 3 and not j['moved']):
                if landed and abs(feet - j['feet']) < 5 and 3 <= age <= 18:
                    self.jump_time = float(age)
                    if j['direction'] and abs(x - j['x']) > 5:
                        self.jump_range = abs(x - j['x'])
                self.air = None
                self.cooldown = 2
            else:
                d = j['direction']
                return 3 if d > 0 else 4 if d < 0 else 0

        available = []
        for r in self.rungs:
            key = tuple(r)
            if r[1] < py + 1 and r[2] >= py - 9:
                if self.blocked.get(key, 0) <= self.tick:
                    available.append(r)
        target = None
        if available:
            target = min(available, key=lambda r:
                         abs(r[0] - x) + .6 * abs(r[2] - feet + (self.offset or 0)))
        if target is None and self.rungs:
            above = [r for r in self.rungs if r[1] < py and
                     self.blocked.get(tuple(r), 0) <= self.tick]
            if above:
                target = min(above, key=lambda r:
                             abs(r[2] - feet) * 4 + abs(r[0] - x))

        f = self.floor(feet)
        princess = next((o for o in objects if o['category'] == 'Princess'), None)
        at_top = f == 0 and self.rows and feet < self.rows[0][0] + (self.offset or 0) + 8
        if at_top:
            target = None
            target_x = princess['x'] + princess['width'] / 2 if princess else 80
        elif target is not None:
            key = tuple(target)
            n = self.failures.get(key, 0)
            shifts = (0, -2, 2, -4, 4, -6, 6, -8, 8, -10, 10, -12, 12, -16, 16)
            target_x = target[0] + shifts[n % len(shifts)]
        else:
            if x <= 10:
                self.sweep = 1
            elif x >= 150:
                self.sweep = -1
            target_x = 150 if self.sweep > 0 else 10

        tolerance = max(1.0, min(2.3, self.speed * .52))
        direction = 1 if target_x - x > tolerance else -1 if target_x - x < -tolerance else 0
        move = direction * self.speed
        if self.last_action in (3, 4) and abs(dx) > .1:
            jump_dir = 1 if dx > 0 else -1
        else:
            jump_dir = 0

        if not at_top and self.cooldown == 0 and self.bomb_danger(x, py, pw, ph, move):
            return self.fire(feet, x, jump_dir)

        if not self.calibrated and self.tick > 2 and abs(dy) < .1 and not at_top:
            if self.last_action != 0:
                return 0
            self.calibrated = True
            return self.fire(feet, x, 0)

        if self.up_attempt is not None:
            key, start = self.up_attempt
            if self.tick - start < 2:
                return 2
            n = self.failures.get(key, 0) + 1
            self.failures[key] = n
            self.up_attempt = None
            if n >= 15:
                self.blocked[key] = self.tick + 120
                self.failures[key] = 0
            return 4 if n % 2 else 3

        hole = self.hole(feet, x, direction)
        if hole is not None and self.cooldown == 0 and not at_top:
            distance, width = hole
            reach = self.jump_range or self.speed * self.jump_time
            takeoff = max(self.speed + .5, min(9, (reach - width) * .4))
            if distance <= takeoff and jump_dir == direction:
                return self.fire(feet, x, direction)

        if direction == 0:
            if target is not None:
                self.up_attempt = (tuple(target), self.tick)
                return 2
            return 2 if at_top else 0
        return 3 if direction > 0 else 4
