class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.previous = None
        self.previous_bombs = []
        self.action = 0
        self.offset = 1
        self.target = None
        self.climbing = False
        self.climb_finish = 0
        self.jump_floor = None
        self.jump_age = 0
        self.jump_seen = False
        self.prime = False
        self.prepare = None
        self.last_walk = 3
        self.wait_up = 0
        self.scan = 0
        self.align_shift = 0
        self.floor = None

    def send(self, action, grounded=False):
        if grounded:
            if action == 3:
                self.offset = 0
                self.last_walk = 3
            elif action == 4:
                self.offset = 4
                self.last_walk = 4
        if action == 1 and not self.climbing:
            self.offset = 1
        self.action = int(action)
        return self.action

    def act(self, observation):
        objects = observation.get('objects', [])
        player = next((o for o in objects if o['category'] == 'Player'), None)
        raw_bombs = [o for o in objects if o['category'] in ('Bomb', 'MagicBomb')]
        bombs = []
        used = set()
        for b in raw_bombs:
            best = None
            best_cost = 10000
            for i, old in enumerate(self.previous_bombs):
                if i in used or old[0] != b['category']:
                    continue
                cost = abs(b['x']-old[1]) + abs(b['y']-old[2])
                if cost < best_cost:
                    best, best_cost = i, cost
            vx = vy = 0
            if best is not None and best_cost <= 10:
                old = self.previous_bombs[best]
                used.add(best)
                vx, vy = b['x']-old[1], b['y']-old[2]
                if vx == 0 and vy == 0:
                    vx, vy = old[3], old[4]
            bombs.append((b['category'], b['x'], b['y'], vx, vy))
        self.previous_bombs = bombs
        if player is None:
            self.previous = None
            self.target = None
            self.climbing = False
            self.jump_floor = None
            self.prime = False
            self.prepare = None
            self.floor = None
            self.offset = 1
            self.wait_up = self.scan = 0
            self.align_shift = 0
            return self.send(2)

        px, feet = player['x'], player['y'] + player['height']
        dy = feet-self.previous[1] if self.previous else 0
        if self.previous and abs(dy) > 50:
            self.target = None
            self.climbing = False
            self.jump_floor = None
            self.floor = None
        if self.action == 2 and dy < 0 and self.jump_floor is None:
            if not self.climbing:
                self.climb_finish = 0
            self.climbing = True
            self.offset = 1
        x = px + self.offset
        self.previous = (x, feet)
        platforms = [o for o in objects if o['category'] == 'Platform']
        levels = sorted(set(o['y']+1 for o in platforms))
        nearest = min(levels, key=lambda f: abs(f-feet)) if levels else feet
        grounded = abs(feet-nearest) <= 1 and dy == 0

        if self.jump_floor is not None:
            self.jump_age += 1
            if feet < self.jump_floor-1:
                self.jump_seen = True
            if not self.jump_seen and self.jump_age >= 4 and grounded:
                # The engine may still be releasing its ladder mode.
                self.jump_floor = None
                self.climbing = bool(self.target and feet == self.target[1])
                self.climb_finish = 0
                return self.send(2)
            if self.jump_seen and grounded or self.jump_age > 45:
                self.jump_floor = None
                self.jump_seen = False
                self.target = None
                self.floor = nearest
            else:
                return self.send(0)

        if self.climbing and self.target:
            if feet <= self.target[1]:
                self.climb_finish += 1
                if self.climb_finish >= 5:
                    self.climbing = False
                    self.floor = self.target[1]
                    self.target = None
                    self.wait_up = self.scan = 0
                    self.climb_finish = 0
                else:
                    return self.send(2)
            else:
                return self.send(2)

        if grounded:
            self.floor = nearest
        if self.floor is None:
            self.floor = nearest
        floor = self.floor
        if self.target and (abs(self.target[2]-floor)>3 or feet>floor+8):
            self.target = None
        ladders = [o for o in objects if o['category'] == 'Ladder']
        if self.target is None:
            choices = []
            for l in ladders:
                bottom = min(levels, key=lambda f: abs(f-(l['y']+l['height']+3)))
                top = min(levels, key=lambda f: abs(f-(l['y']-3)))
                if abs(bottom-floor)>3 or top>=bottom:
                    continue
                tx = l['x']+1
                cost = abs(tx-x)
                if tx < x:
                    for a in platforms:
                        edge = a['x']+a['width']
                        if a['y']+1==floor and tx < edge < x and edge < 150:
                            cost += 90
                choices.append((cost, -tx, tx, top, bottom))
            if choices:
                _, _, tx, top, bottom = min(choices)
                self.target = (tx, top, bottom)
                self.wait_up = self.scan = 0
                self.align_shift = 0

        if self.target:
            tx, top, bottom = self.target
        else:
            princess = next((o for o in objects if o['category']=='Princess'), None)
            tx = princess['x'] if princess else 80
            top = floor-20
        alignment = tx + self.align_shift if self.target else tx
        move = 3 if x < alignment else 4 if x > alignment else 2

        # Set the direction on the ground before firing. A running jump
        # then crosses an incoming bomb rather than being caught on landing.
        if self.prepare is not None:
            self.prepare = None
            self.prime = True
            return self.send(0, grounded=grounded)
        if self.prime:
            self.prime = False
            if grounded:
                self.jump_floor = floor
                self.jump_age = 0
                self.jump_seen = False
                return self.send(1)
        danger = None
        urgent = 1000
        for _, bx, by, vx, vy in bombs:
            bf = by+14
            delta = bx-x
            if abs(bf-floor) <= 5:
                relative = vx - (1 if move==3 else -1 if move==4 else 0)
                if delta*relative < 0:
                    arrival = abs(delta)/max(0.5,abs(relative))
                    if arrival <= 7 and abs(delta)<27:
                        if arrival < urgent:
                            danger, urgent = delta, arrival
                elif abs(delta)<=9:
                    danger, urgent = delta, 0
            elif vy>0 and abs(delta)<13 and floor-40<=bf<floor:
                arrival = max(0, (floor-16-bf)/max(1,vy))
                if arrival < urgent:
                    danger, urgent = delta, arrival
            elif floor-28<=bf<=floor-18 and abs(delta)<14 and delta*vx<=0:
                danger, urgent = delta, 1
        if grounded and danger is not None and floor > min(levels):
            if urgent <= 2:
                self.jump_floor = floor
                self.jump_age = 0
                self.jump_seen = False
                return self.send(1)
            direction = 3 if danger > 1 else 4 if danger < -1 else 4 if x>80 else 3
            if self.last_walk != direction or self.action == 2:
                self.prepare = direction
                return self.send(direction, grounded=True)
            self.prime = True
            return self.send(0, grounded=True)

        # A running jump close to the edge clears the narrow holes.
        if grounded and move in (3,4):
            direction = 1 if move==3 else -1
            gap = False
            for a in platforms:
                if a['y']+1 != floor:
                    continue
                edge = a['x']+a['width'] if direction>0 else a['x']
                if 0 <= direction*(edge-x) <= 5:
                    for other in platforms:
                        if other['y'] != a['y']:
                            continue
                        other_edge = other['x'] if direction>0 else other['x']+other['width']
                        if 0 < direction*(other_edge-edge) <= 10:
                            gap = True
            if gap:
                if self.action != move:
                    return self.send(move, grounded=True)
                self.jump_floor = floor
                self.jump_age = 0
                self.jump_seen = False
                return self.send(1)

        if move == 2 and self.target:
            risky = False
            for _, bx, by, vx, vy in bombs:
                for t in range(2, 29, 2):
                    predicted_x = bx+vx*t
                    while predicted_x > 144 or predicted_x < 12:
                        predicted_x = 288-predicted_x if predicted_x>144 else 24-predicted_x
                    predicted_feet = by+14+vy*t
                    player_feet = max(top, floor-t)
                    if abs(predicted_x-x)<12 and -16 < predicted_feet-player_feet < 15:
                        risky = True
            if risky:
                self.wait_up += 1
                return self.send(0, grounded=True)
            self.wait_up += 1
            if self.wait_up > 4 and grounded:
                self.scan += 1
                self.wait_up = 0
                shifts = (1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 0)
                self.align_shift = shifts[(self.scan-1) % len(shifts)]
                direction = 4 if x > tx+self.align_shift else 3
                return self.send(direction, grounded=True)
            return self.send(2)
        return self.send(move, grounded=grounded)
