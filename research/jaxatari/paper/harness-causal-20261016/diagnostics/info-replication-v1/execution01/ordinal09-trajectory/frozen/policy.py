"""Observation-only King Kong controller; all timing is in four-frame decisions."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.tick = 0
        self.previous = None
        self.last_action = 0
        self.pose = 0
        self.jumping = False
        self.jump_tick = -100
        self.jump_floor = 227
        self.rise_seen = False
        self.jump_drift = 1.0
        self.climb = None
        self.climb_ticks = 0
        self.retreat = False
        self.still = 0
        self.bombs = []
        self.bomb_speed = 2.0
        self.last_bonus = 990
        self.route = False

    def output(self, action):
        self.last_action = action
        return int(action)

    def jump(self, floor):
        self.jumping = True
        self.jump_tick = self.tick
        self.jump_floor = floor
        self.rise_seen = False
        self.pose = 0
        self.climb = None
        return self.output(1)

    @staticmethod
    def ladder_choices(floor, ladders):
        return [l for l in ladders
                if abs(l['y']+l['height']-(floor-2)) <= 3
                and l['y'] < floor-10]

    def select_ladder(self, floor, x, rows, ladders):
        choices = self.ladder_choices(floor, ladders)
        if not choices:
            return None
        if len(choices) > 1 and floor < rows[-1]:
            return max(choices, key=lambda l: l['x'])
        return min(choices, key=lambda l: abs(l['x']+l['width']/2-x))

    def travel_time(self, floor, x, rows, ladders):
        cost = 0
        for _ in range(10):
            l = self.select_ladder(floor, x, rows, ladders)
            if l is None:
                break
            tx = l['x']+l['width']/2
            top = min(rows, key=lambda r: abs(r-(l['y']-4)))
            if top >= floor:
                break
            cost += abs(tx-x) + floor-top + 4
            floor, x = top, tx
        return cost

    def track_bombs(self, objects, rows):
        current = []
        threats = []
        used = set()
        speeds = []
        for b in objects:
            kind = b['category']
            if kind not in ('Bomb', 'MagicBomb'):
                continue
            bx, by = b['x']+4, b['y']+13
            possible = [(abs(bx-q[0])+abs(by-q[1]), i, q)
                        for i, q in enumerate(self.bombs)
                        if i not in used and q[2] == kind
                        and abs(bx-q[0]) <= 10 and abs(by-q[1]) <= 10]
            possible.sort(key=lambda q: q[0])
            row = min(rows, key=lambda r: abs(r-by))
            level = len(rows)-1-rows.index(row)
            sign = 1 if level % 2 else -1
            vx = sign*self.bomb_speed if abs(row-by) <= 3 else 0
            vy = 0 if abs(row-by) <= 3 else 4
            if possible:
                _, i, old = possible[0]
                used.add(i)
                vx, vy = bx-old[0], by-old[1]
                if 1 <= abs(vx) <= 8 and vy == 0:
                    speeds.append(abs(vx))
                if vx == vy == 0:
                    vx, vy = old[3], old[4]
            current.append((bx, by, kind, vx, vy))
            threats.append((bx, by, vx, vy, kind))
        self.bombs = current
        if speeds:
            speeds.sort()
            self.bomb_speed = speeds[len(speeds)//2]
        return threats

    @staticmethod
    def ladder_safe(tx, floor, top, threats):
        for bx, by, vx, vy, kind in threats:
            # Bombs can turn downward as they reach a ladder. Wait until the
            # entire column and its approach have cleared before entering it.
            if abs(by-top) <= 4 and vy == 0:
                if min(abs(bx+vx*t-tx) for t in (0, 4, 8, 12, 16, 20, 24, 28, 32)) < 18:
                    return False
            if top-24 <= by <= floor+12 and abs(bx-tx) < 17 and vy > 0:
                return False
            if abs(by-floor) <= 4:
                if min(abs(bx+vx*t-tx) for t in (0, 3, 6, 9, 12)) < 12:
                    return False
        return True

    @staticmethod
    def ascent_risk(x, feet, floor, top, threats, descending):
        for t in range(1, 13, 2):
            pf = min(floor, feet+t) if descending else max(top, feet-t)
            for bx, by, vx, vy, kind in threats:
                qx, qy = bx+vx*t, by+vy*t
                if abs(qx-x) < 9 and pf-16 <= qy <= pf+12:
                    return True
        return False

    def jump_opportunity(self, x, floor, threats, scoring):
        drift = self.jump_drift
        danger = False
        opportunity = False
        later_collision = False
        for bx, by, vx, vy, kind in threats:
            distance = bx-x
            relative = vx-drift
            if abs(by-floor) <= 4 and abs(vy) <= 2:
                if relative*distance < 0:
                    crossing = -distance/relative
                    if relative > 0:
                        danger |= crossing <= 4.5 and distance >= -max(6, 4.5*relative)
                    else:
                        danger |= crossing <= 7 and distance <= max(25, -7*relative)
                    if 10 <= crossing <= 18:
                        later_collision = True
                if abs(distance) <= 6:
                    danger = True
            if vy > 0 and abs(distance) <= 13 and floor-22 <= by <= floor+5:
                danger = True
            if scoring and abs(by-(floor-24)) <= 4 and abs(vy) <= 2:
                future = distance + relative*6
                if abs(future) <= 11 and relative*distance <= 0:
                    opportunity = True
        return danger or (opportunity and not later_collision)

    def act(self, observation):
        self.tick += 1
        objects = observation.get('objects', [])
        player = next((o for o in objects if o['category'] == 'Player'), None)
        bonus = next((o['value'] for o in objects if o['category'] == 'BonusPoints'), self.last_bonus)
        if bonus > self.last_bonus + 100:
            self.route = False
        self.last_bonus = bonus
        if player is None:
            self.previous = None
            self.pose = 0
            self.climb = None
            self.jumping = False
            self.bombs = []
            return self.output(0)

        platforms = [o for o in objects if o['category'] == 'Platform']
        ladders = [o for o in objects if o['category'] == 'Ladder']
        rows = sorted(set(o['y'] for o in platforms))
        if not rows:
            return self.output(0)
        threats = self.track_bombs(objects, rows)
        px, py = player['x'], player['y']
        dx = px-self.previous[0] if self.previous else 0
        dy = py-self.previous[1] if self.previous else 0
        self.still = self.still+1 if self.previous and dx == dy == 0 else 0
        feet = py+15
        floor = min(rows, key=lambda r: abs(r-feet))
        landed = False
        if self.jumping:
            age = self.tick-self.jump_tick
            self.pose = 0
            self.rise_seen |= dy < 0
            if self.last_action != 1 and 0 <= dx <= 1 and 20 < px < 140 and dy != 0:
                self.jump_drift = .8*self.jump_drift + .2*dx
            if age >= 10 and self.rise_seen and abs(feet-floor) <= 1 and dy >= 0:
                self.jumping = False
                landed = True
            elif age > 48 or self.still > 12:
                self.jumping = False
            else:
                self.previous = (px, py)
                return self.output(3)
        elif self.previous:
            if self.climb is not None and dy != 0:
                self.pose = 1
            elif self.last_action == 4 and dx < 0:
                self.pose = 3
            elif self.last_action == 3 and dx > 0:
                self.pose = 0
        x = px+self.pose
        self.previous = (px, py)

        if self.climb is not None:
            tx, top, bottom = self.climb
            self.climb_ticks += 1
            if self.retreat:
                if feet >= bottom:
                    self.climb = None
                    self.retreat = False
                else:
                    return self.output(5)
            elif feet <= top:
                self.climb = None
                self.pose = 1
                x = px+1
                floor = top
                landed = True
            elif self.climb_ticks > 40 or (self.still >= 5 and feet >= bottom-2):
                self.climb = None
                return self.output(4 if x >= tx else 3)
            else:
                if self.ascent_risk(tx, feet, bottom, top, threats, False) and not self.ascent_risk(tx, feet, bottom, top, threats, True):
                    self.retreat = True
                    return self.output(5)
                return self.output(2)

        grounded = abs(feet-floor) <= 1 and (dy == 0 or landed)
        if not grounded:
            if self.still >= 4 and abs(feet-floor) > 1:
                return self.output(2)
            return self.output(0)

        route_cost = self.travel_time(floor, x, rows, ladders)
        if bonus < route_cost*2/3 + 120 or floor <= 59:
            self.route = True
        segments = sorted((o['x'], o['x']+o['width']) for o in platforms if o['y'] == floor)
        scoring = floor > 59
        if scoring and self.tick-self.jump_tick >= 13 and self.jump_opportunity(x, floor, threats, True):
            return self.jump(floor)

        if not self.route:
            # Full floors leave room for a magic jump's longer arc. On a
            # holed floor, stay within its middle solid segment.
            target_x = 68 if len(segments) > 1 else 54
            if abs(x-target_x) < .5:
                return self.output(0)
            return self.output(3 if target_x > x else 4)

        ladder = self.select_ladder(floor, x, rows, ladders)
        if ladder is None:
            princess = next((o for o in objects if o['category'] == 'Princess'), None)
            tx = princess['x']+princess['width']/2 if princess else 100
            if abs(tx-x) <= 2:
                return self.output(0)
            return self.output(3 if tx > x else 4)
        tx = ladder['x']+ladder['width']/2
        top = min(rows, key=lambda r: abs(r-(ladder['y']-4)))
        safe = self.ladder_safe(tx, floor, top, threats)
        target_x = tx
        if not safe and bonus > 60:
            target_x = tx-17 if tx >= 80 else tx+17
            if abs(x-target_x) < .5:
                return self.output(0)
        elif abs(tx-x) < .5:
            self.climb = (tx, top, floor)
            self.climb_ticks = 0
            self.retreat = False
            return self.output(2)
        direction = 1 if target_x > x else -1
        if direction > 0 and floor > 59:
            for left, right in zip(segments, segments[1:]):
                middle = (left[1]+right[0])/2
                if 5 <= middle-x <= 8 and self.tick-self.jump_tick >= 13:
                    return self.jump(floor)
        return self.output(3 if direction > 0 else 4)
