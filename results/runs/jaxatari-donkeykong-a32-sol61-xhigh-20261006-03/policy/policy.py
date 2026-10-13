class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.stage = 0
        self.climbing = False
        self.last_lives = None
        self.last_mode = None
        self.previous = None
        self.wait = 0
        self.note = ''
        self.hazards = []
        self.last_hazards = []
        self.removed = set()

    def act(self, observation):
        current = [o for o in observation['objects'] if o['category'] in ('Barrel', 'Fireball')]
        self.ladders = [o for o in observation['objects'] if o['category'] == 'Ladder']
        self.hazards = []
        for h in current:
            old = [o for o in self.last_hazards if o['category'] == h['category'] and abs(o['y'] - h['y']) < 5]
            match = min(old, key=lambda o: abs(o['x'] - h['x']) + abs(o['y'] - h['y']), default=None)
            vx = h['x'] - match['x'] if match else 2
            vy = h['y'] - match['y'] if match else 0
            self.hazards.append((h, vx, vy))
        self.last_hazards = current
        return self.decide(observation)

    @staticmethod
    def ground(stage, x):
        if stage == 0:
            return 176
        if stage == 1:
            return 148 + (x - 32) / 12
        if stage == 2:
            return 128 - (x - 32) / 12
        if stage == 3:
            return 92 + (x - 32) / 12
        if stage == 4:
            return 72 - (x - 32) / 12
        return 43

    def decide(self, observation):
        objs = observation['objects']
        players = [o for o in objs if o['category'] == 'Player']
        lives = next((o['value'] for o in objs if o['category'] == 'Lives'), 0)
        active = any(o['category'] == 'BonusPoints' for o in objs)
        rivets = [o for o in objs if o['category'] == 'Rivet']
        mode = bool(rivets)
        if lives != self.last_lives or mode != self.last_mode or not active:
            self.stage = 0
            self.climbing = False
            self.removed = set()
        self.last_lives = lives
        self.last_mode = mode
        if not active or not players:
            self.note = 'start'
            return 1
        p = players[0]
        x, y = p['x'], p['y']
        if mode:
            return self.rivets(objs, x, y)
        targets = [106, 78, 86, 66, 106, 76]
        if self.stage >= len(targets):
            return 1
        tx = targets[self.stage]
        next_y = self.ground(self.stage + 1, tx) if self.stage < 5 else 18
        if self.climbing and (tx - 1 <= x <= tx or y < self.ground(self.stage, x) - 1):
            if y <= next_y + 0.6:
                self.stage += 1
                self.climbing = False
                return self.decide(observation)
            self.note = 'climb ' + str(self.stage)
            return 2
        self.climbing = False
        move = 3 if x < tx - 1 else 4 if x > tx else 2
        if move == 2:
            if self.stage == 5:
                self.climbing = True
                return 2
            if y < self.ground(self.stage, x) - 1:
                return 0
            gy = self.ground(self.stage, x)
            evade = self.avoid_drop(x, gy, 0)
            if evade is not None:
                self.note = 'evade at ladder ' + str(self.stage)
                return evade
            if not self.safe_climb(x, gy, next_y):
                self.note = 'wait for barrel ' + str(self.stage)
                return self.danger(x, gy, 0)
            self.climbing = True
            self.note = 'enter ladder ' + str(self.stage)
            return 2
        gy = self.ground(self.stage, x)
        evade = self.avoid_drop(x, gy, 1 if move == 3 else -1)
        if evade is not None:
            self.note = 'avoid drop ' + str(self.stage)
            return evade
        jump = self.danger(x, gy, 1 if move == 3 else -1)
        if jump:
            self.note = 'jump ' + str(self.stage)
            return jump
        self.note = 'move ' + str(self.stage)
        return move

    def explain(self):
        return self.note

    def rivets(self, objs, x, y):
        targets = [40, 116, 40, 116, 40]
        if self.stage >= 5:
            return 1
        tx = targets[self.stage]
        gy = 155 - 28 * self.stage
        if self.climbing and (tx - 1 <= x <= tx or y < gy - 1):
            if y <= gy - 28 + 0.6:
                self.stage += 1
                self.climbing = False
                return self.rivets(objs, x, y)
            self.note = 'rivet climb ' + str(self.stage)
            return 2
        self.climbing = False
        move = 3 if x < tx - 1 else 4 if x > tx else 2
        if move == 2:
            if y < gy - 1:
                return 0
            if not self.safe_rivet_climb(tx, gy):
                self.note = 'rivet wait ' + str(self.stage)
                for h in objs:
                    if h['category'] == 'Fireball' and abs(h['y'] - gy - 9) < 6 and abs(h['x'] - x) < 20:
                        return 12 if tx < 76 else 11
                return 0
            self.climbing = True
            self.note = 'rivet ladder ' + str(self.stage)
            return 2
        for h in objs:
            if h['category'] == 'Fireball' and abs(h['y'] - gy - 9) < 6 and abs(h['x'] - x) < 20:
                self.note = 'rivet jump ' + str(self.stage)
                return 11 if move == 3 else 12
        self.note = 'rivet move ' + str(self.stage)
        return move

    def safe_rivet_climb(self, x, gy):
        for h, vx, vy in self.hazards:
            if h['category'] != 'Fireball' or abs(h['y'] - (gy - 19)) > 4:
                continue
            if vx == 0:
                vx = 2 if h['x'] < 76 else -2
            for t in range(5, 25):
                hx = h['x'] + vx * t
                while hx < 32 or hx > 120:
                    hx = 64 - hx if hx < 32 else 240 - hx
                py = gy - min(28, max(0, t - 1) * 1.35)
                if abs(py - h['y']) < 12 and abs(x - hx) < 14:
                    return False
        return True

    def safe_climb(self, x, gy, upper):
        for h, vx, vy in self.hazards:
            if abs(h['x'] - x) > 70 or h['y'] > gy + 18 or h['y'] < upper - 30:
                continue
            length = int((gy - upper) / 1.35) + 4
            path = self.predict(h, vx, vy, length)
            for t, (hx, hy) in enumerate(path):
                py = gy - min(gy - upper, max(0, t - 1) * 1.35)
                if -18 < py - hy < 11.5 and abs(x - hx) < 11:
                    return False
        return True

    def danger(self, x, gy, direction):
        for h, vx, vy in self.hazards:
            dx = h['x'] - x
            if abs(h['y'] - gy - 9) > 6 or abs(dx) >= 18:
                continue
            if dx * (vx - direction * 1.35) < 0 or abs(dx) < 10:
                return 12 if vx > 0 else 11 if vx < 0 else 11 if dx > 0 else 12
        return 0

    def predict(self, h, vx, vy, length, drop=None):
        x, y = float(h['x']), float(h['y'])
        result = [(x, y)]
        if h['category'] == 'Fireball':
            vx = 2 if vx == 0 and x < 76 else -2 if vx == 0 else vx
            for _ in range(length):
                x += vx
                if x < 32:
                    x, vx = 64 - x, abs(vx)
                if x > 120:
                    x, vx = 240 - x, -abs(vx)
                result.append((x, y))
            return result
        floors = [self.ground(k, x) + 9 for k in range(6)]
        level = min(range(6), key=lambda k: abs(floors[k] - y))
        falling = vy >= 2 or abs(floors[level] - y) > 2
        if falling:
            below = [k for k in range(6) if floors[k] >= y - 1]
            level = min(below, key=lambda k: floors[k] - y) if below else 0
        speed = max(1.8, min(2.4, abs(vx))) / 4
        for _ in range(length):
            for _ in range(4):
                if falling:
                    y += 1
                    floor = self.ground(level, x) + 9
                    if y >= floor:
                        y = floor
                        falling = False
                else:
                    direction = 1 if level % 2 else -1
                    x += direction * speed
                    y = self.ground(level, x) + 9
                    if drop is not None and abs(x - drop) < 0.6 and level > 0:
                        x = drop
                        level -= 1
                        falling = True
                        drop = None
                    if x < 32 or x > 120:
                        x = max(32, min(120, x))
                        if level > 0:
                            level -= 1
                            falling = True
            result.append((x, y))
        return result

    def avoid_drop(self, x, gy, direction):
        threats = []
        for h, vx, vy in self.hazards:
            if h['category'] != 'Barrel' or h['y'] >= gy - 7 or h['y'] < gy - 42 or abs(h['x'] - x) > 45:
                continue
            threats.append(self.predict(h, vx, vy, 14))
            if abs(vy) < 2:
                level = min(range(6), key=lambda k: abs(self.ground(k, h['x']) + 9 - h['y']))
                for l in self.ladders:
                    if 7 <= l['y'] - self.ground(level, l['x']) <= 17:
                        threats.append(self.predict(h, vx, vy, 14, l['x']))
        if not threats:
            return None
        def unsafe(d):
            for path in threats:
                for t, (hx, hy) in enumerate(path):
                    px = x + d * t * 1.35
                    py = self.ground(self.stage, px)
                    if abs(px - hx) < 11 and py - 8 <= hy <= py + 18:
                        return True
            return False
        if not unsafe(direction):
            return None
        if direction == 0:
            if not unsafe(-1):
                return 4
            if not unsafe(1):
                return 3
            return 4 if x > 76 else 3
        if not unsafe(0):
            return 0
        if not unsafe(-direction):
            return 4 if direction == 1 else 3
        return 4 if direction == 1 else 3
