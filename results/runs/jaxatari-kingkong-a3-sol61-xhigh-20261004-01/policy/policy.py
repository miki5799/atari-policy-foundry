"""King Kong controller using only public object observations."""


class Policy:
    SIDE = 1
    FARM_START = 155
    LEAD = 7
    CLIMB_MARGIN = 10

    def __init__(self):
        self.reset()

    def reset(self):
        self.bombs = []
        self.last_action = 0
        self.pose = 3
        self.floor = None
        self.climb_top = None
        self.jump_base = None
        self.jump_age = 0
        self.jump_dir = 3
        self.prepare_jump = False
        self.prepare_turn = False
        self.score = 0
        self.boost = False
        self.finish_level = False
        self.fire_count = 0
        self.previous_player = None

    def act(self, observation):
        objects = observation['objects']
        current_bombs = [o for o in objects if o['category'] in ('Bomb', 'MagicBomb')]
        tracked = []
        used = set()
        for b in current_bombs:
            choices = [(abs(b['x'] - q[0]) + abs(b['y'] - q[1]) * 2, i, q)
                       for i, q in enumerate(self.bombs) if i not in used]
            closest = min(choices, default=None)
            vx, vy = 0, 0
            if closest is not None and closest[0] <= 16:
                _, i, q = closest
                used.add(i)
                vx, vy = b['x'] - q[0], b['y'] - q[1]
                if vx == 0 and vy == 0:
                    vx, vy = q[2], q[3]
            tracked.append((b['x'], b['y'], vx, vy))
        self.bombs = tracked
        score = next((o['value'] for o in objects if o['category'] == 'PlayerScore'), self.score)
        delta = (score - self.score) % 10000
        self.score = score
        if 100 <= delta <= 200 and self.jump_base is not None:
            self.boost = True
        p = next((o for o in objects if o['category'] == 'Player'), None)
        if p is None:
            self.floor = None
            self.climb_top = None
            self.jump_base = None
            self.prepare_jump = False
            self.prepare_turn = False
            self.boost = False
            self.finish_level = False
            self.pose = 3
            self.previous_player = None
            return self.choose(0)
        x, y = p['x'], p['y']
        floors = sorted(set(o['y'] for o in objects if o['category'] == 'Platform'))
        standing = min(floors, key=lambda f: abs(f - 15 - y))
        self.previous_player = (x, y)

        if self.prepare_turn:
            self.prepare_turn = False
            self.prepare_jump = True
            return self.choose(0)
        if self.prepare_jump:
            self.prepare_jump = False
            self.fire_count = 1
            self.jump_base = y
            self.jump_age = 0
            return self.choose(1)
        if self.jump_base is not None:
            self.jump_age += 1
            if self.fire_count:
                self.fire_count = 0
                return self.choose(1)
            if self.boost and self.jump_age < 33:
                return self.choose(self.jump_dir)
            if self.boost:
                self.boost = False
                self.jump_base = None
            elif y == self.jump_base and self.jump_age > 3:
                self.jump_base = None
            elif y < self.jump_base - 18:
                self.jump_base = None
                self.floor = standing
            elif self.jump_age < 20:
                return self.choose(self.jump_dir)
            else:
                self.jump_base = None
        if self.climb_top is not None:
            if y <= self.climb_top - 15:
                self.climb_top = None
                self.floor = standing
            else:
                return self.choose(2)
        if abs(standing - 15 - y) > 1:
            return self.choose(2)
        self.floor = standing
        bonus = next((o['value'] for o in objects if o['category'] == 'BonusPoints'), 990)
        needed = (standing - min(floors)) / 24 * 60 + 150
        if bonus * 1.56 < needed:
            self.finish_level = True
        if self.FARM_START and standing <= self.FARM_START and not self.finish_level:
            return self.farm(x, y, standing, tracked, objects)
        if standing == min(floors):
            return self.choose(2)
        ladders = [o for o in objects if o['category'] == 'Ladder'
                   and abs(o['y'] + o['height'] - (standing - 2)) <= 2]
        if not ladders:
            return self.choose(2)
        target = max(ladders, key=lambda o: self.SIDE * o['x'])
        tx = target['x']
        cx = x - 1 if self.pose == 3 else x + 2 if self.pose == 4 else x
        aligned = abs(cx - tx) == 0
        direction = 3 if cx < tx else 4
        if aligned:
            direction = self.pose if self.pose in (3,4) else 3
        runs = sorted((o['x'], o['x'] + o['width']) for o in objects
                      if o['category'] == 'Platform' and o['y'] == standing)
        top = max(f for f in floors if f < standing)
        ready = self.safe_climb(tx, standing, top, tracked)
        waiting = not ready and abs(cx - tx) <= 20
        wait_action = None
        if waiting:
            wait_x = tx - 16 if tx > 112 else tx + 16
            wait_action = 0 if abs(cx - wait_x) <= 1 else 3 if cx < wait_x else 4
            if wait_action:
                direction = wait_action
        velocity = 0 if wait_action == 0 or aligned and ready else 1 if direction == 3 else -1
        danger = False
        jump_direction = direction
        for bx, by, vx, vy in tracked:
            if vy:
                arrival = (y - 14 - by) / vy if vy > 0 else (y + 16 - by) / vy
                if -2 <= arrival <= 10 and abs(bx - (cx + velocity * max(0, arrival))) <= 9:
                    if arrival <= 3:
                        return self.direct_jump(y)
                    escape = 4 if bx >= cx else 3
                    return self.start_jump(y, self.safe_direction(cx, escape, runs))
            if abs(by - (standing - 13)) <= 3:
                distance = bx - cx
                candidate = 3 if distance > 0 else 4 if velocity == 0 else direction
                if velocity != 0:
                    candidate = direction
                if cx >= 126 and bx < cx and vx > 0:
                    candidate = 4
                candidate = self.safe_direction(cx, candidate, runs)
                relative = vx - (1 if candidate == 3 else -1)
                if distance * relative < 0:
                    closing = abs(relative)
                    if 4 <= abs(distance) <= closing * self.LEAD + 2:
                        danger = True
                        jump_direction = candidate
            if len(runs) == 1 and abs(by - (standing - 37)) <= 3 and vy == 0:
                distance = bx - cx
                candidate = direction if velocity else 3 if distance > 0 else 4
                relative = vx - (1 if candidate == 3 else -1)
                prep = 2 if self.pose != candidate else 1 if candidate == 4 else 0
                if distance * relative < 0 and 4 <= abs(distance) <= abs(relative) * (5 + prep) + 4:
                    danger = True
                    jump_direction = candidate
        if danger:
            return self.start_jump(y, jump_direction)
        if waiting:
            return self.choose(wait_action)
        if aligned:
            if ready:
                self.climb_top = top
                return self.choose(2)
            return self.choose(0)
        for a, b in zip(runs, runs[1:]):
            if a[1] >= b[0]:
                continue
            if direction == 3 and a[1] - 7 <= cx <= a[1] - 5:
                return self.start_jump(y, direction)
            if direction == 4 and cx == b[0] + 5:
                return self.start_jump(y, direction)
        return self.choose(direction)

    def safe_climb(self, x, floor, top, bombs):
        for bx, by, vx, vy in bombs:
            if abs(by - (top - 13)) <= 3 or abs(by - (floor - 13)) <= 3:
                for t in range(3, 28):
                    xx = bx + vx * t
                    if xx > 144:
                        xx = 288 - xx
                    if xx < 12:
                        xx = 24 - xx
                    if abs(xx - x) <= self.CLIMB_MARGIN:
                        return False
            if top - 37 <= by <= floor + 11 and abs(bx - x) <= 10 and vy != 0:
                return False
        return True

    def safe_direction(self, x, direction, runs):
        landing = x + (13 if direction == 3 else -13)
        unsafe = landing < 10 or landing > 144
        for a, b in zip(runs, runs[1:]):
            if a[1] - 2 < landing < b[0] + 2:
                unsafe = True
        if unsafe:
            other = 4 if direction == 3 else 3
            other_landing = x + (13 if other == 3 else -13)
            if 10 <= other_landing <= 144 and all(not (a[1]-2 < other_landing < b[0]+2) for a,b in zip(runs,runs[1:])):
                return other
        return direction

    def direct_jump(self, y):
        self.jump_dir = self.pose if self.last_action == 0 and self.pose in (3,4) else 3
        self.jump_base = y
        self.jump_age = 0
        self.fire_count = 1
        self.boost = False
        return self.choose(1)

    def start_jump(self, y, direction):
        self.jump_dir = direction
        self.boost = False
        if self.pose != direction:
            self.prepare_turn = True
            return self.choose(direction)
        if direction == 4:
            self.prepare_jump = True
            return self.choose(0)
        self.jump_base = y
        self.jump_age = 0
        self.fire_count = 1
        return self.choose(1)

    def farm(self, x, y, floor, bombs, objects):
        cx = x - 1 if self.pose == 3 else x + 2 if self.pose == 4 else x
        runs = sorted((o['x'], o['x'] + o['width']) for o in objects
                      if o['category'] == 'Platform' and o['y'] == floor)
        goal = 96 if len(runs) == 1 else 80
        for bx, by, vx, vy in bombs:
            if vy and abs(bx - cx) <= 12:
                arrival = (floor - 13 - by) / vy
                if -3 <= arrival <= 12:
                    direction = 3 if cx >= bx else 4
                    return self.start_jump(y, direction)
        for bx, by, vx, vy in bombs:
            if abs(by - (floor - 13)) <= 3:
                distance = bx - cx
                if distance * vx < 0:
                    direction = 3 if distance > 0 else 4
                    closing = abs(vx) + 1
                    if 4 <= abs(distance) <= closing * self.LEAD + 4:
                        return self.start_jump(y, direction)
        if abs(cx - goal) <= 4:
            for bx, by, vx, vy in bombs:
                if abs(by - (floor - 37)) <= 3 and vy == 0:
                    distance = bx - cx
                    if distance * vx < 0:
                        direction = 3 if distance > 0 else 4
                        prep = 2 if self.pose != direction else 1 if direction == 4 else 0
                        closing = abs(vx) + 1
                        if 4 <= abs(distance) <= closing * (5 + prep) + 4:
                            landing = cx + (13 if direction == 3 else -13)
                            safe = all(abs(qx + qvx * 14 - landing) > 10
                                       for qx, qy, qvx, qvy in bombs if abs(qy - (floor - 13)) <= 3)
                            if safe:
                                return self.start_jump(y, direction)
        direction = 3 if cx < goal else 4
        for a, b in zip(runs, runs[1:]):
            if direction == 3 and a[1] - 7 <= cx <= a[1] - 5:
                return self.start_jump(y, direction)
            if direction == 4 and cx == b[0] + 5:
                return self.start_jump(y, direction)
        if cx < goal - 2 or cx > goal + 2:
            return self.choose(direction)
        return self.choose(0)

    def choose(self, action):
        self.last_action = action
        if action in (3,4,2,5):
            self.pose = action
        elif action == 1 and self.jump_dir == 3:
            self.pose = 3
        return action
