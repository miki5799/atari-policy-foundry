"""A feedback controller using only the supplied semantic observations."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.t = 0
        self.previous = None
        self.action = 0
        self.speed = 4.0
        self.bombs = []
        self.target = None
        self.trials = {}
        self.bias = 0.0
        self.climbing = None
        self.jumping = None
        self.trying = None
        self.stage = None
        self.stage_age = 0
        self.ground = None
        self.ground_known = False
        self.offset = 0.0
        self.jump_peak = 3.0
        self.jump_range = 32.0
        self.last_jump = -100
        self.still = 0
        self.vertical_still = 0
        self.last_progress = 0
        self.best_y = None
        self.missing = 0
        self.score = 0
        self.points = 0
        self.last_lives = None
        self.deaths = 0
        self.layout_key = None
        self.floors = []
        self.ladders = []

    @staticmethod
    def center(o):
        return o.get('x', 0) + o.get('width', 0) * 0.5

    def geometry(self, objects):
        platforms = [o for o in objects if o.get('category') == 'Platform'
                     and o.get('width', 0) > 0]
        ladders = [o for o in objects if o.get('category') == 'Ladder'
                   and o.get('height', 0) > 0]
        key = tuple(sorted((o['x'], o['y'], o['width'], o['height'])
                           for o in platforms + ladders))
        if key == self.layout_key:
            return
        if self.layout_key is not None:
            self.target = None
            self.trying = None
            self.climbing = None
            self.stage = None
            self.ground_known = False
        self.layout_key = key
        rows = []
        for p in sorted(platforms, key=lambda o: o['y']):
            if not rows or p['y'] - rows[-1][0] > 4:
                rows.append([float(p['y']), []])
            rows[-1][1].append((float(p['x']), float(p['x'] + p['width'])))
        self.floors = []
        for y, intervals in rows:
            runs = []
            for a, b in sorted(intervals):
                if runs and a <= runs[-1][1] + 1:
                    runs[-1] = (runs[-1][0], max(b, runs[-1][1]))
                else:
                    runs.append((a, b))
            self.floors.append((y, runs))
        self.ladders = [(self.center(l), float(l['y']),
                         float(l['y'] + l['height']), float(l['width']))
                        for l in ladders]

    def track_bombs(self, objects):
        current = []
        used = set()
        for o in objects:
            if o.get('category') not in ('Bomb', 'MagicBomb'):
                continue
            x = self.center(o)
            bottom = float(o['y'] + o.get('height', 0))
            match = None
            distance = 36
            for i, old in enumerate(self.bombs):
                if i in used or old[4] != o['category']:
                    continue
                d = abs(x - old[0]) + abs(bottom - old[1]) * 1.5
                if d < distance:
                    match, distance = i, d
            if match is None:
                vx, vy = 0.0, 0.0
            else:
                used.add(match)
                old = self.bombs[match]
                vx, vy = x - old[0], bottom - old[1]
            current.append((x, bottom, vx, vy, o['category']))
        self.bombs = current

    def danger(self, x, y, height, direction):
        foot = y + height
        for bx, bottom, vx, vy, kind in self.bombs:
            if bottom < y - 5 or bottom > foot + 16:
                continue
            relative = bx - x
            closing = direction * self.speed - vx
            if abs(relative) <= 11:
                return True
            if relative * closing > 0:
                contact = relative / closing
                if 0 < contact <= max(3.0, self.jump_peak):
                    return True
        return False

    def emit(self, a, x, y):
        self.previous = (x, y)
        self.action = int(a)
        return int(a)

    def begin_jump(self, x, y, direction):
        self.last_jump = self.t
        self.jumping = dict(start=self.t, x=x, y=y, direction=direction,
                            height=0.0, peak=3, air=False)
        self.trying = None
        return self.emit(1, x, y)

    def stage_key(self):
        return int(round((self.stage if self.stage is not None else 0) / 4))

    def trial_key(self, ladder):
        return (self.stage_key(), ladder[0], ladder[1], ladder[2])

    def choose_ladder(self, x, y, height):
        # The lower endpoint is only a ranking hint. Failed trials cause other
        # ladders and alignments to be tried, including alternate height models.
        options = []
        foot = y + height - self.offset
        for ladder in self.ladders:
            lx, top, bottom, width = ladder
            ceiling = self.ground - 5 if self.ground_known and self.ground is not None else y + height * 0.35
            if top >= ceiling:
                continue
            endpoint_distance = abs(bottom - foot)
            if endpoint_distance > 55:
                continue
            count = self.trials.get(self.trial_key(ladder), 0)
            cost = endpoint_distance * 2.5 + abs(lx - x) * 0.65 + count * 55
            if bottom < y - 12:
                cost += 20
            options.append((cost, ladder))
        return min(options, key=lambda p: p[0])[1] if options else None

    def hole_ahead(self, x, foot, direction, target_x):
        if not self.floors:
            return False
        if self.ground_known and self.ground is not None:
            floor = min(self.floors, key=lambda f: abs(f[0] - self.ground))
        else:
            floor = min(self.floors, key=lambda f: abs(f[0] - (foot - self.offset)))
        runs = floor[1]
        candidates = [(runs[i][1], runs[i + 1][0]) for i in range(len(runs) - 1)]
        if direction < 0:
            candidates.reverse()
        for left, right in candidates:
            if direction > 0:
                if right < x - 2 or left > target_x:
                    continue
                distance = left - x
            else:
                if left > x + 2 or right < target_x:
                    continue
                distance = x - right
            width = right - left
            lead = max(self.speed + 1.5, min(11.0, (self.jump_range - width) * 0.5))
            return -4 <= distance <= lead
        return False

    def act(self, observation):
        self.t += 1
        objects = observation.get('objects', [])
        self.geometry(objects)
        self.track_bombs(objects)
        for o in objects:
            value = o.get('value')
            if o.get('category') == 'PlayerScore' and type(value) is int:
                gain = (value - self.score) % 10000
                if gain <= 2000:
                    self.points += gain
                self.score = value
            if o.get('category') == 'Lives' and type(value) is int:
                if self.last_lives is not None and value < self.last_lives:
                    self.deaths += 1
                    self.target = None
                    self.stage = None
                    self.ground_known = False
                    self.best_y = None
                self.last_lives = value
        player = next((o for o in objects if o.get('category') == 'Player'), None)
        if player is None:
            self.missing += 1
            self.previous = None
            self.action = 0
            self.climbing = None
            self.jumping = None
            self.trying = None
            self.target = None
            self.stage = None
            return 1 if self.missing % 16 == 0 else 2

        x, y = self.center(player), float(player['y'])
        height = float(player.get('height', 16))
        foot = y + height
        dx, dy = (0.0, 0.0) if self.previous is None else (
            x - self.previous[0], y - self.previous[1])
        self.missing = 0
        if abs(dx) > 35 or abs(dy) > 45:
            self.target = None
            self.trying = None
            self.climbing = None
            self.jumping = None
            self.stage = None
            self.ground_known = False
            self.best_y = y
        self.still = self.still + 1 if abs(dx) < 0.3 and abs(dy) < 0.3 else 0
        self.vertical_still = self.vertical_still + 1 if abs(dy) < 0.3 else 0
        if self.action in (3, 4) and abs(dy) < 0.3 and 0.4 <= abs(dx) <= 12:
            self.speed = self.speed * 0.5 + abs(dx) * 0.5
        if self.best_y is None or y < self.best_y - 10:
            self.best_y = y
            self.last_progress = self.t

        if self.jumping is not None:
            j = self.jumping
            age = self.t - j['start']
            rise = j['y'] - y
            if rise > j['height']:
                j['height'], j['peak'] = rise, age
            if abs(y - j['y']) > 2:
                j['air'] = True
            normal_landing = abs(y - j['y']) <= 4 and self.vertical_still >= 1
            other_landing = self.vertical_still >= 2
            landed = j['air'] and age >= 3 and (normal_landing or other_landing)
            failed = not j['air'] and age >= 3
            if landed or failed or age > 24:
                if landed and abs(y - j['y']) <= 4 and j['height'] > 4:
                    self.jump_peak = max(2, min(7, j['peak']))
                    travel = abs(x - j['x'])
                    if travel > 10:
                        self.jump_range = min(70, max(18, travel))
                self.jumping = None
                if abs(y - j['y']) > 12:
                    self.stage = y
                    self.stage_age = self.t
                    self.target = None
                    self.ground_known = False
            else:
                d = j['direction']
                return self.emit(3 if d > 0 else 4 if d < 0 else 0, x, y)

        if self.climbing is not None:
            c = self.climbing
            if dy < -0.2:
                c['last'] = self.t
            if self.t - c['last'] < 3:
                return self.emit(2, x, y)
            # A stable pose after upward movement is an observed landing.
            self.stage = y
            self.stage_age = self.t
            self.last_progress = self.t
            self.target = None
            self.trying = None
            self.climbing = None
            if self.floors:
                nearest = min(self.floors, key=lambda f: abs(f[0] - c['ladder'][1]))
                self.ground = nearest[0]
                self.offset = foot - self.ground
                self.ground_known = True

        if self.trying is not None:
            attempt = self.trying
            if y < attempt['y'] - 1.5:
                ladder = attempt['ladder']
                self.bias = max(-16, min(16, x - ladder[0]))
                self.climbing = dict(ladder=ladder, last=self.t)
                self.trying = None
                self.last_progress = self.t
                return self.emit(2, x, y)
            if self.danger(x, y, height, 0) and self.t - self.last_jump > 3:
                return self.begin_jump(x, y, 0)
            if self.t - attempt['start'] < 6:
                return self.emit(2, x, y)
            key = self.trial_key(attempt['ladder'])
            self.trials[key] = self.trials.get(key, 0) + 1
            self.trying = None
            self.target = None

        if self.stage is None:
            self.stage, self.stage_age = y, self.t
        if self.vertical_still >= 2 and abs(y - self.stage) > 10:
            self.stage, self.stage_age = y, self.t
            self.target = None
            self.ground_known = False

        if self.target not in self.ladders:
            self.target = None
        if self.target is None:
            self.target = self.choose_ladder(x, y, height)
        ladder = self.target
        if ladder is not None:
            count = self.trials.get(self.trial_key(ladder), 0)
            offsets = (0, -4, 4, -8, 8, -12, 12, -16, 16, -2, 2)
            target_x = ladder[0] + self.bias + offsets[count % len(offsets)]
            target_x = max(3.0, min(157.0, target_x))
            tolerance = max(1.2, self.speed * 0.52 + 0.1)
            if abs(target_x - x) <= tolerance:
                if self.danger(x, y, height, 0) and self.t - self.last_jump > 3:
                    return self.begin_jump(x, y, 0)
                self.trying = dict(ladder=ladder, y=y, start=self.t)
                return self.emit(2, x, y)
        else:
            princess = next((o for o in objects if o.get('category') == 'Princess'), None)
            target_x = self.center(princess) if princess else 80.0
            if abs(target_x - x) < max(2.0, self.speed * 0.6):
                if self.danger(x, y, height, 0):
                    return self.begin_jump(x, y, 0)
                return self.emit(2, x, y)

        direction = 1 if target_x > x else -1
        action = 3 if direction > 0 else 4
        if abs(dy) < 0.5 and self.t - self.last_jump > 3:
            hole = self.hole_ahead(x, foot, direction, target_x)
            threat = self.danger(x, y, height, direction)
            stuck = self.still >= 6 and self.action == action
            periodic = (self.points == 0 and self.t - self.last_progress > 90
                        and self.t - self.last_jump > 12)
            if hole or threat or stuck or periodic:
                moving = self.action == action or dx * direction > 0.5
                if moving:
                    return self.begin_jump(x, y, direction)
                if threat:
                    return self.begin_jump(x, y, 0)
        return self.emit(action, x, y)
