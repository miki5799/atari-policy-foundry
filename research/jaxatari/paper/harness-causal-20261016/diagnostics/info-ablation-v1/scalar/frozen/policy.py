"""Geometry based climbing and jump control for the public King Kong screen."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.previous = None
        self.previous_bombs = []
        self.last_action = 0
        self.last_direction = 1
        self.speed = 3.0
        self.offset = 0.0
        self.floor = None
        self.target = None
        self.climbing = False
        self.climb_ticks = 0
        self.climb_still = 0
        self.climb_start = 0
        self.failed_ladders = {}
        self.raw_ladders = []
        self.progress_feet = None
        self.progress_age = 0
        self.jump = None
        self.tick = 0
        self.still = 0
        self.map_key = None
        self.floors = []
        self.links = []
        self.age = 0
        self.last_bonus = None
        self.score = None
        self.boost_until = -1

    @staticmethod
    def center(o):
        return o['x'] + o['width'] * 0.5

    def build_map(self, objects):
        platforms = sorted((o for o in objects if o['category'] == 'Platform'),
                           key=lambda o: (o['y'], o['x']))
        ladders = [o for o in objects if o['category'] == 'Ladder']
        self.raw_ladders = ladders
        key = tuple((o['x'], o['y'], o['width'], o['height'])
                    for o in platforms + ladders)
        if key == self.map_key:
            return
        self.map_key = key
        groups = []
        for p in platforms:
            if not groups or p['y'] - groups[-1][0] > 5:
                groups.append([float(p['y']), []])
            groups[-1][1].append((p['x'], p['x'] + p['width']))
        floors = []
        for y, intervals in groups:
            merged = []
            for lo, hi in sorted(intervals):
                if merged and lo <= merged[-1][1] + 1:
                    merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
                else:
                    merged.append((lo, hi))
            floors.append((y, merged))
        self.floors = floors
        self.links = [[] for _ in floors]
        if not floors:
            return
        for l in ladders:
            upper = min(range(len(floors)), key=lambda i: abs(floors[i][0] - l['y']))
            lower = min(range(len(floors)),
                        key=lambda i: abs(floors[i][0] - l['y'] - l['height']))
            if upper == lower:
                middle = l['y'] + l['height'] * .5
                above = [i for i, f in enumerate(floors) if f[0] < middle]
                below = [i for i, f in enumerate(floors) if f[0] > middle]
                if above and below:
                    upper, lower = above[-1], below[0]
            if upper < lower:
                self.links[lower].append((self.center(l), upper, lower))
        self.target = None

    def gaps(self, floor, x, target):
        intervals = self.floors[floor][1]
        lo, hi = sorted((x, target))
        return [(a[1], b[0]) for a, b in zip(intervals, intervals[1:])
                if a[1] < hi and b[0] > lo and b[0] - a[1] > 1]

    def choose_ladder(self, floor, x):
        memo = {}

        def remaining(i, pos):
            k = (i, pos)
            if k in memo:
                return memo[k]
            options = self.links[i]
            if not options:
                result = (i * 500.0, None)
            else:
                best = (1e9, None)
                for link in options:
                    lx, upper, _ = link
                    cost = abs(pos - lx) + len(self.gaps(i, pos, lx)) * 18
                    cost += (self.floors[i][0] - self.floors[upper][0]) * 1.5
                    cost += remaining(upper, lx)[0]
                    cost += self.failed_ladders.get((floor, lx), 0) * 160
                    if cost < best[0]:
                        best = (cost, link)
                result = best
            memo[k] = result
            return result

        result = remaining(floor, x)[1]
        if result is not None and not self.failed_ladders.get((floor, result[0]), 0):
            return result
        # Endpoint matching is only an estimate: use visible ladder geometry
        # directly when the platform graph has no edge on this floor.
        y = self.floors[floor][0]
        choices = []
        for ladder in self.raw_ladders:
            top = ladder['y']
            bottom = top + ladder['height']
            if top >= y - 5:
                continue
            upper = min(range(len(self.floors)),
                        key=lambda i: abs(self.floors[i][0] - top))
            if upper >= floor:
                upper = max(0, floor - 1)
            lx = self.center(ladder)
            cost = abs(bottom - y) * 8 + abs(x - lx)
            cost += self.failed_ladders.get((floor, lx), 0) * 160
            choices.append((cost, (lx, upper, floor)))
        return min(choices, key=lambda item: item[0])[1] if choices else None

    def act(self, observation):
        self.tick += 1
        self.age += 1
        objects = observation.get('objects', [])
        players = [o for o in objects if o['category'] == 'Player']
        bombs = [o for o in objects if o['category'] in ('Bomb', 'MagicBomb')]
        score = next((o.get('value') for o in objects if o['category'] == 'PlayerScore'), None)
        if score is not None:
            gain = (score - self.score) % 10000 if self.score is not None else 0
            if gain == 125:
                self.boost_until = self.tick + 8
            self.score = score
        self.build_map(objects)
        if not players or not self.floors:
            self.previous = None
            self.jump = None
            self.climbing = False
            self.target = None
            self.previous_bombs = []
            self.last_action = 0
            return 0
        p = players[0]
        x = self.center(p)
        feet = p['y'] + p['height']
        prev = self.previous
        dx = x - prev[0] if prev else 0
        dy = feet - prev[1] if prev else 0
        self.still = self.still + 1 if prev and abs(dx) < .1 and abs(dy) < .1 else 0
        if prev and abs(dy) < .1 and .5 <= abs(dx) <= 8 and self.last_action in (3, 4):
            self.speed = self.speed * .8 + abs(dx) * .2
        teleported = prev and (abs(dx) > 35 or abs(dy) > 36)
        if teleported:
            self.floor = None
            self.target = None
            self.climbing = False
            self.jump = None
            self.age = 0
            self.failed_ladders = {}
        nearest = min(range(len(self.floors)),
                      key=lambda i: abs(feet - self.floors[i][0] - self.offset))
        if self.floor is None or self.floor >= len(self.floors):
            self.floor = nearest
        if self.jump is None and not self.climbing:
            if not prev or abs(dy) < .1 or teleported:
                self.floor = nearest
                error = feet - self.floors[nearest][0]
                spacing = min((abs(f[0] - self.floors[nearest][0])
                               for i, f in enumerate(self.floors) if i != nearest), default=30)
                if abs(error) <= spacing * .49 and (not prev or abs(dy) < .1):
                    self.offset = self.offset * .75 + error * .25

        def emit(action):
            self.previous = (x, feet)
            self.previous_bombs = [(b['category'], self.center(b),
                                    b['y'] + b['height']) for b in bombs]
            self.last_action = int(action)
            if action in (3, 4):
                self.last_direction = 1 if action == 3 else -1
            return int(action)

        # A jump is committed until the player returns to a supporting floor.
        if self.jump is not None:
            j = self.jump
            j['ticks'] += 1
            if feet < j['feet'] - 2:
                j['air'] = True
            # A normal jump returns to its launch floor. The apex can be
            # close to the floor above, but does not constitute a landing.
            supported = abs(feet - j['feet']) <= 3
            boosted = (self.tick <= self.boost_until and nearest < j['floor']
                       and abs(feet - self.floors[nearest][0] - self.offset) <= 4)
            landed = supported and abs(dy) < .1 and j['ticks'] >= 3
            if landed or boosted or j['ticks'] > 23:
                self.floor = nearest
                self.jump = None
                self.target = None
            elif not j['air'] and j['ticks'] >= 3 and abs(dy) < .1:
                self.jump = None
            else:
                return emit(3 if j['direction'] > 0 else 4)

        if self.climbing and self.target is not None:
            lx, upper, lower = self.target
            self.climb_ticks += 1
            self.climb_still = self.climb_still + 1 if abs(dy) < .1 else 0
            rise = self.climb_start - feet
            if rise >= 7 and self.climb_still >= 3:
                self.floor = nearest
                self.climbing = False
                self.target = None
                self.offset = feet - self.floors[nearest][0]
                self.progress_age = 0
            elif self.climb_still > 3 and self.climb_ticks > 4 and rise < 7:
                # Ladder alignment can differ slightly from visible boxes.
                shifts = (0, -3, 3, -6, 6, -9, 9)
                phase = (self.climb_ticks // 8) % len(shifts)
                aim = lx + shifts[phase]
                if abs(x - aim) > max(1.0, self.speed * .5):
                    return emit(3 if aim > x else 4)
                if self.climb_ticks > 60:
                    key = (lower, lx)
                    self.failed_ladders[key] = self.failed_ladders.get(key, 0) + 1
                    self.climbing = False
                    self.target = None
                else:
                    return emit(2)
            else:
                return emit(2)

        floor = self.floor
        if self.target is None or self.target[2] != floor:
            self.target = self.choose_ladder(floor, x)
        if self.target is not None:
            destination = self.target[0]
        else:
            princess = next((o for o in objects if o['category'] == 'Princess'), None)
            destination = self.center(princess) if princess else 80.0
        delta = destination - x
        tolerance = max(1.0, min(3.0, self.speed * .52))
        direction = 1 if delta > 0 else -1
        at_ladder = self.target is not None and abs(delta) <= tolerance

        # Match nearby bombs over consecutive public screens to estimate closing time.
        danger = False
        for b in bombs:
            bx, by = self.center(b), b['y'] + b['height']
            if by < p['y'] - 3 or b['y'] > feet + 8:
                continue
            matches = [old for old in self.previous_bombs
                       if old[0] == b['category'] and abs(old[2] - by) <= 7
                       and abs(old[1] - bx) <= 12]
            if matches:
                old = min(matches, key=lambda old: abs(old[1] - bx) + abs(old[2] - by))
                bvx = bx - old[1]
            else:
                bvx = -1.5 if bx > x else 1.5
            distance = bx - x
            pvx = 0 if at_ladder else direction * self.speed
            closure = (pvx - bvx) * (1 if distance >= 0 else -1)
            if closure > .1 and abs(distance) <= max(12, closure * 3.5 + 4):
                if abs(distance) >= 3:
                    danger = True

        if at_ladder or (self.still >= 6 and self.target is not None):
            self.climbing = True
            self.climb_ticks = 0
            self.climb_still = 0
            self.climb_start = feet
            return emit(2)

        gap_jump = False
        for left, right in self.gaps(floor, x, destination):
            edge_distance = left - x if direction > 0 else x - right
            if -3 <= edge_distance <= 6 + self.speed * .5:
                gap_jump = True
                break

        if danger or gap_jump:
            # FIRE inherits the walking direction; direction and FIRE are separate.
            intended_action = 3 if direction > 0 else 4
            if abs(delta) > tolerance and self.last_action != intended_action:
                return emit(3 if direction > 0 else 4)
            jump_direction = self.last_direction
            self.jump = {'feet': feet, 'floor': floor, 'ticks': 0, 'air': False,
                         'direction': jump_direction}
            return emit(1)

        if abs(delta) <= tolerance:
            return emit(2)
        return emit(3 if direction > 0 else 4)
