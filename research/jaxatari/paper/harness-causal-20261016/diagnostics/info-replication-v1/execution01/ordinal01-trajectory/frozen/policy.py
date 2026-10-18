"""Observation-driven ladder routing and bomb avoidance for King Kong."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.floor = None
        self.mode = 'walk'
        self.previous = None
        self.previous_bombs = []
        self.goal = None
        self.ladder = None
        self.route_floor = None
        self.age = 0
        self.align = 0
        self.last_action = 0
        self.jump_floor = None
        self.jump_action = 0
        self.airborne = False
        self.wait_side = 1

    def emit(self, action):
        self.last_action = action
        return int(action)

    def act(self, observation):
        objects = observation.get('objects', [])
        player = next((o for o in objects if o['category'] == 'Player'), None)
        if player is None:
            self.reset()
            return 0
        x = player['x']
        cx = x + player['width'] / 2
        foot = player['y'] + player['height']
        platforms = [o for o in objects if o['category'] == 'Platform']
        ladders = [o for o in objects if o['category'] == 'Ladder']
        floors = sorted(set(o['y'] + 1 for o in platforms))
        if not floors or not ladders:
            return self.emit(2)
        runs = {f: sorted((o['x'], o['x']+o['width']) for o in platforms
                          if o['y']+1 == f) for f in floors}
        nearest = min(floors, key=lambda f: abs(f-foot))
        previous = self.previous
        self.previous = (x, foot)

        bombs = []
        unused = list(self.previous_bombs)
        for o in objects:
            if o['category'] not in ('Bomb', 'MagicBomb'):
                continue
            bx = o['x'] + o['width']/2
            by = o['y'] + o['height']
            matches = [b for b in unused if b[4] == o['category']
                       and abs(b[0]-bx) <= 10 and abs(b[1]-by) <= 10]
            vx = vy = 0
            if matches:
                old = min(matches, key=lambda b: abs(b[0]-bx)+abs(b[1]-by))
                unused.remove(old)
                vx, vy = bx-old[0], by-old[1]
            bombs.append((bx, by, vx, vy, o['category']))
        self.previous_bombs = bombs
        if self.floor is None:
            self.floor = nearest

        if self.mode == 'retreat':
            self.age += 1
            if foot >= self.floor or self.age > 40:
                self.mode = 'walk'
                self.age = 0
            else:
                return self.emit(5)

        if self.mode == 'climb':
            self.age += 1
            if foot <= self.goal:
                self.floor = self.goal
                self.mode = 'walk'
                self.age = 0
                self.align = 0
            elif self.age < 60:
                # Retreat early if a new bomb arrives above the ladder.
                if foot > self.goal + 16:
                    for bx, by, vx, vy, kind in bombs:
                        if abs(by-self.goal) <= 3:
                            crossing = ((cx-bx)/vx) if vx else 100
                            if 0 <= crossing <= 12 or abs(bx-cx) < 12:
                                self.mode = 'retreat'
                                self.age = 0
                                return self.emit(5)
                return self.emit(2)
            else:
                self.mode = 'walk'
                self.floor = nearest
                self.route_floor = None

        if self.mode == 'jump':
            self.age += 1
            if foot < self.jump_floor - 1:
                self.airborne = True
            descending = previous is not None and foot > previous[1]
            landed = (self.airborne and self.age > 5 and abs(foot-nearest) <= 1
                      and (descending or (previous and foot == previous[1])))
            if landed:
                self.mode = 'walk'
                self.floor = nearest
                self.age = 0
            elif (not self.airborne and self.age >= 5) or self.age > 45:
                self.mode = 'walk'
                self.floor = nearest
            else:
                return self.emit(1)

        if abs(foot-nearest) <= 1:
            self.floor = nearest
        if (self.last_action == 2 and previous and foot < previous[1]
                and self.ladder is not None and self.goal is not None
                and foot > self.goal):
            self.mode = 'climb'
            self.age = 0
            return self.emit(2)

        if self.route_floor != self.floor:
            choices = []
            for l in ladders:
                bottom = min(floors, key=lambda f: abs(f-l['y']-l['height']))
                top = min(floors, key=lambda f: abs(f-l['y']))
                if bottom == self.floor and top < bottom:
                    choices.append((l['x'], top, l))
            if not choices:
                return self.emit(2)
            # The floors with holes are traversed to the right. This also
            # keeps a consistent route when a bomb changes its direction.
            if self.floor == max(floors):
                chosen = min(choices, key=lambda c: abs(c[0]+1-x))
            else:
                chosen = max(choices, key=lambda c: c[0])
            _, self.goal, self.ladder = chosen
            self.route_floor = self.floor
            self.wait_side = 1 if x >= self.ladder['x']+1 else -1
            self.align = 0
        target = self.ladder['x'] + 1
        delta = target-x
        direction = 1 if delta > 0 else -1
        action = 3 if direction > 0 else 4
        if abs(delta) < .5:
            action = 2

        # A bomb on the upper floor can meet the climber's head long before
        # the climber reaches the exit. Wait off to the side until it passes.
        unsafe_ladder = False
        roll_speed = max([abs(b[2]) for b in bombs if b[2]] or [2])
        for bx, by, vx, vy, kind in bombs:
            if abs(by-self.goal) <= 3:
                crossing = ((target+3-bx)/vx) if vx else 100
                if (-4 <= crossing <= 31) or abs(bx-(target+3)) < 14:
                    unsafe_ladder = True
            if self.goal-2 < by < self.floor+2 and vy > 0:
                if abs(bx-(target+3)) < 13:
                    unsafe_ladder = True
            # Include bombs about to land on the exit floor from above it.
            if self.goal-26 < by < self.goal and vy > 0:
                arrival = (self.goal-by)/vy
                crossing = arrival + abs(bx-(target+3))/roll_speed
                if crossing <= 31:
                    unsafe_ladder = True
            if abs(by-(self.goal-24)) <= 3 and vx:
                columns = []
                for higher_ladder in ladders:
                    bottom = higher_ladder['y'] + higher_ladder['height']
                    if abs(bottom-self.goal) < 7:
                        columns.append(higher_ladder['x']+higher_ladder['width']/2)
                for a, b in zip(runs.get(self.goal-24, []), runs.get(self.goal-24, [])[1:]):
                    columns.append((a[1]+b[0])/2)
                for column in columns:
                    arrival = (column-bx)/vx
                    crossing = (max(0, arrival) + 12/abs(vx)
                                + abs(column-(target+3))/abs(vx))
                    if -1 <= arrival <= 3 and crossing <= 31:
                        unsafe_ladder = True
        if unsafe_ladder and abs(delta) < 21:
            staging = target + self.wait_side * 19
            staging = max(10, min(143, staging))
            if abs(x-staging) <= 1:
                action = 0
            else:
                action = 3 if staging > x else 4

        # Dodge a descending bomb before its lower edge reaches head height.
        falling_threat = None
        for bx, by, vx, vy, kind in bombs:
            if self.floor-34 <= by < self.floor-4 and vy > 0:
                arrival = max(0, (self.floor-16-by)/max(1, vy))
                if arrival <= 5 and abs(bx-cx) < 15:
                    falling_threat = bx
            # Holes and ladder columns can begin a descent on the next frame.
            if abs(by-(self.floor-24)) <= 2 and abs(bx-cx) < 18:
                upper = self.floor-24
                columns = [(a[1]+b[0])/2 for a, b in zip(runs.get(upper, []),
                                                        runs.get(upper, [])[1:])]
                columns += [l['x']+l['width']/2 for l in ladders
                            if abs(l['y']-upper) < 8]
                for column in columns:
                    crossing = ((column-bx)/vx) if vx else 100
                    if abs(column-bx) <= 2 or 0 <= crossing <= 2:
                        if abs(column-cx) < 13:
                            falling_threat = column
        if falling_threat is not None:
            action = 4 if cx < falling_threat else 3
            if x < 12:
                action = 3
            elif x > 141:
                action = 4
            ahead = cx + (4 if action == 3 else -4)
            if not any(left <= ahead <= right for left, right in runs.get(self.floor, [])):
                action = 4 if action == 3 else 3

        # The observed running arc moves right, including after a leftward
        # approach. Face right before timing a jump over a pursuing bomb.
        prepare = False
        if falling_threat is None and action == 4:
            for bx, by, vx, vy, kind in bombs:
                if abs(by-self.floor) <= 3 and vy == 0 and vx > 1:
                    if -30 < bx-cx < 0:
                        action = 3
                        prepare = self.last_action == 4
                        break
        jump = False
        for bx, by, vx, vy, kind in bombs:
            if abs(by-self.floor) <= 3 and vy == 0:
                distance = bx-cx
                relative = vx-1
                if distance*relative < 0:
                    threshold = max(8, abs(relative)*6 + (2 if vx > 1 else 0))
                    if abs(distance) <= threshold:
                        jump = True
                elif abs(distance) < 6:
                    jump = True
        gap_jump = False
        near_gap = False
        if action in (3, 4) and falling_threat is None:
            moving = 1 if action == 3 else -1
            for left, right in runs.get(self.floor, []):
                if left <= cx <= right:
                    edge = right if moving > 0 else left
                    if 0 < (edge-cx)*moving <= 6 and 9 < edge < 151:
                        near_gap = True
                        gap_jump = self.last_action in (3, 4)
        if near_gap and not jump:
            for bx, by, vx, vy, kind in bombs:
                if abs(by-self.floor) <= 3 and vy == 0:
                    distance, relative = bx-cx, vx-1
                    if distance*relative < 0:
                        contact = abs(distance/relative)
                        if 8 < contact < 20:
                            gap_jump = False
                            action = 0
                            break
        if (jump or gap_jump) and not prepare and falling_threat is None:
            self.mode = 'jump'
            self.jump_floor = self.floor
            self.jump_action = action if action in (3, 4) else 0
            self.airborne = False
            self.age = 0
            self.align = 0
            return self.emit(1)

        if action == 2:
            self.align += 1
            if self.align > 5:
                action = 4 if x >= target else 3
                self.align = 0
        else:
            self.align = 0
        return self.emit(action)
