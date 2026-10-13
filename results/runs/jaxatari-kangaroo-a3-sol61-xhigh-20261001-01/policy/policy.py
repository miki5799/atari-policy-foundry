class Policy:
    ROOM3_DELAY = 23
    def __init__(self):
        self.reset()

    def reset(self):
        self.floor = 172
        self.climb = None
        self.signature = None
        self.dead = False
        self.lives = 2
        self.prev = {}
        self.jump = False
        self.coco = None
        self.evade = None
        self.gate = False
        self.gate_done = False
        self.route = 0
        self.arrived = 0
        self.last_y = None
        self.release_jump = False
        self.ground_level = 172
        self.room_age = 0

    def act(self, observation):
        objs = observation['objects']
        groups = {}
        for o in objs:
            groups.setdefault(o['category'], []).append(o)
        p = groups.get('Player', [None])[0]
        if p is None:
            return 1
        x, y = p['x'], p['y']
        coconut = groups.get('FallingCoconut', [None])[0]
        falling = coconut is not None and self.coco is not None and coconut['y'] >= self.coco[1] and coconut['y'] >= 29
        self.coco = (coconut['x'], coconut['y']) if coconut else None
        platforms = groups.get('Platform', [])
        floors = sorted(set(o['y'] for o in platforms), reverse=True)
        sig = tuple((o['x'], o['y'], o['width']) for o in platforms)
        lives = groups.get('Lives', [{'value': self.lives}])[0]['value']
        if self.signature != sig:
            self.floor = max(floors) if floors else 172
            self.climb = None
            self.signature = sig
            self.gate_done = False
            self.route = 0
            self.room_age = 0
        if lives < self.lives:
            self.dead = True
            self.climb = None
        self.lives = lives
        if self.dead:
            if x <= 26 and 130 <= y <= 150:
                self.dead = False
                self.floor = max(floors)
                self.gate_done = False
                self.route = 0
                self.room_age = 0
            else:
                return 1
        if len(platforms) > 10:
            if len(groups.get('Ladder', [])) > 3 and self.room_age < self.ROOM3_DELAY:
                self.room_age += 1
                return 0
            return self.room_two(observation, groups, p)
        if coconut and falling and abs(coconut['x'] - x) < 10 and y-40 <= coconut['y'] <= y+24:
            self.climb = None
            self.evade = 1 if x < 80 else -1
        if self.evade:
            if not coconut or abs(coconut['x'] - x) >= 13 or coconut['y'] > y+24:
                self.evade = None
            else:
                return 11 if self.evade > 0 else 12
        if self.climb is not None:
            if y <= self.climb - 24:
                self.floor = self.climb
                self.climb = None
            else:
                return 10
        if y > self.floor:
            return 1
        above = [f for f in floors if f < self.floor]
        waiting = False
        if above:
            nxt = max(above)
            ladders = [o for o in groups.get('Ladder', []) if abs(o['y'] + o['height'] + 4 - self.floor) < 10]
            if ladders:
                ladder = min(ladders, key=lambda a: abs(a['x'] - x))
                target = ladder['x']
                if self.floor == 124 and target < 40 and not self.gate_done and x <= 43:
                    if coconut and coconut['y'] > 28 and abs(coconut['x']-x) < 8:
                        self.gate_done = True
                    else:
                        waiting = True
                        target = x
                if abs(x-target) <= 2 and not waiting:
                    self.climb = nxt
                    return 10
            else:
                target = 132
        else:
            target = groups.get('Child', [{'x': 125}])[0]['x']
        direction = 1 if target > x else -1
        action = 3 if direction > 0 else 4
        if waiting:
            action = 1 if p['orientation'] == 90 else 11
        for m in groups.get('Monkey', []):
            if abs(m['y'] + m['height'] - self.floor) < 8 and abs(m['x'] - x) < 22:
                face = 90 if m['x'] > x else 270
                action = (1 if observation['episode_step'] % 2 == 0 else 0) if p['orientation'] == face else (11 if m['x'] > x else 12)
        for c in groups.get('ThrownCoconut', []):
            if y-2 <= c['y'] <= self.floor and abs(c['x']-x) < 28:
                if c['y'] >= self.floor-10:
                    action = 10 if waiting else (14 if direction > 0 else 15)
                elif c['y'] <= self.floor-20:
                    action = 16 if direction > 0 else 17
                else:
                    action = 11 if c['x'] > x else 12
        for f in groups.get('Fruit', []):
            if not waiting and self.floor-48 <= f['y'] < self.floor-24 and abs(f['x']-x) < 8:
                action = 14 if direction > 0 else 15
        return action

    def room_two(self, observation, groups, p):
        waypoints = [(120, 100), (24, 84), (132, 52), (40, 44), (128, 4)]
        if len(groups.get('Ladder', [])) > 3:
            waypoints = [(120, 140), (70, 124), (132, 100), (36, 84), (60, 60), (132, 52), (120, 36), (104, 4)]
        x, y = p['x'], p['y']
        dy = y - self.last_y if self.last_y is not None else 0
        self.last_y = y
        grounded = p['height'] == 24 and any(abs(o['y']-y-24) <= 1 and o['x']-4 <= x <= o['x']+o['width']-4 for o in groups.get('Platform', []))
        if grounded:
            self.ground_level = y+24
        if dy > 0:
            self.release_jump = True
        if grounded and dy == 0:
            self.release_jump = False
        pulse = observation['episode_step'] % 2 == 0
        if self.route >= len(waypoints):
            target = groups.get('Child', [{'x': 125}])[0]['x']
            direction = 1 if target > x else -1
            action = 3 if direction > 0 else 4
        else:
            target, goal_y = waypoints[self.route]
            direction = 1 if target > x else -1
            if abs(x - target) <= 2:
                self.arrived = self.arrived + 1 if y <= goal_y and grounded and dy == 0 else 0
                if self.arrived >= 1:
                    self.route += 1
                    self.arrived = 0
                    return 0
                action = 0 if y <= goal_y else 2
            else:
                action = 6 if direction > 0 else 7
        for m in groups.get('Monkey', []):
            if abs(m['y']+m['height']-self.ground_level) < 5 and abs(m['x']-x) < 26:
                face = 90 if m['x'] > x else 270
                action = (1 if pulse else 0) if p['orientation'] == face else (11 if m['x'] > x else 12)
        c = groups.get('FallingCoconut', [None])[0]
        on_ladder = any(abs(o['x']-x) <= 3 and o['y']-8 <= y+24 <= o['y']+o['height']+4 for o in groups.get('Ladder', []))
        if self.release_jump and action == 2 and not on_ladder:
            action = 0
        if c and c['y'] > 28 and abs(c['x'] - x) < 18 and y-50 <= c['y'] <= y+24:
            action = 6 if direction > 0 else 7
        if pulse:
            action = {0:1,2:10,3:11,4:12,5:13,6:14,7:15,8:16,9:17}.get(action, action)
        return action
