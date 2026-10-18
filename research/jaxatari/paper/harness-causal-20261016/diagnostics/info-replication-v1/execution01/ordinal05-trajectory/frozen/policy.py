"""Navigate the public building geometry and time crossings of moving bombs."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.tick = 0
        self.previous = None
        self.last_action = 0
        self.facing = 3
        self.pose = 'walk'
        self.ladder = None
        self.climbing = False
        self.retreat = False
        self.up_wait = 0
        self.align_attempt = 0
        self.jump_floor = None
        self.jump_age = 0
        self.jump_seen = False
        self.jump_stable = 0
        self.bombs = []
        self.bomb_speed = 2

    def emit(self, action):
        self.last_action = action
        if action in (3, 4):
            self.facing = action
            self.pose = 'walk'
        elif action == 1:
            self.facing = 3
            self.pose = 'walk'
        return int(action)

    def track_bombs(self, objects):
        remaining = list(self.bombs)
        current = []
        for o in objects:
            if o['category'] not in ('Bomb', 'MagicBomb'):
                continue
            bx = o['x'] + o['width'] / 2
            by = o['y'] + o['height']
            candidates = [(abs(bx - b[0]) + 2 * abs(by - b[1]), i, b)
                          for i, b in enumerate(remaining)
                          if b[4] == o['category'] and abs(bx - b[0]) <= 9
                          and abs(by - b[1]) <= 9]
            vx, vy = (2 if bx < 80 else -2), 0
            if candidates:
                _, i, old = min(candidates)
                remaining.pop(i)
                vx, vy = bx - old[0], by - old[1]
                if vx == 0 and vy == 0:
                    vx = old[2]
            current.append((bx, by, vx, vy, o['category']))
        self.bombs = current
        speeds = [abs(b[2]) for b in current if abs(b[3]) < .5 and abs(b[2]) >= 3.5]
        if speeds:
            self.bomb_speed = max(self.bomb_speed, max(speeds))

    @staticmethod
    def future_x(bomb, time, floor):
        x = bomb[0] + bomb[2] * time
        low, high = (24, 136) if floor <= 59 else (12, 148)
        span = high - low
        phase = (x - low) % (2 * span)
        return low + (phase if phase <= span else 2 * span - phase)

    def climb_safe(self, target, feet, delay=0):
        tx, top, bottom, key = target
        distance = max(0, feet - top - 1)
        for bomb in self.bombs:
            bx, by, vx, vy, category = bomb
            times = range(max(0, int(delay - 4)), int(delay + distance + 5))
            if vy > 0 and top - 24 <= by <= top + 4:
                if abs(bx - tx) < 12:
                    return False
                # A falling bomb is about to start rolling on the exit floor.
                landing = max(0, (top + 1 - by) / vy)
                directions = (-1,) if bx > 128 else (1,) if bx < 32 else (-1, 1)
                for direction in directions:
                    projected = (bx, by, direction * self.bomb_speed, 0, category)
                    for time in times:
                        if abs(self.future_x(projected, max(0, time - landing), top) - tx) < 13:
                            return False
            elif abs(by - top - 1) <= 5:
                # A bomb reaching the ladder can descend onto the climber.
                # Reserve the whole climb, including the initial rungs.
                for time in times:
                    if abs(self.future_x(bomb, time, top) - tx) < 13:
                        return False
            elif top - 24 <= by <= bottom + 4 and abs(bx - tx) < 12 and vy > 0:
                return False
        return True

    def jump(self, floor):
        self.jump_floor = floor
        self.jump_age = 0
        self.jump_seen = False
        self.jump_stable = 0
        self.ladder = None
        self.climbing = False
        return self.emit(1)

    def act(self, observation):
        self.tick += 1
        objects = observation.get('objects', [])
        self.track_bombs(objects)
        player = next((o for o in objects if o['category'] == 'Player'), None)
        if player is None:
            self.previous = None
            self.ladder = None
            self.climbing = False
            self.retreat = False
            self.jump_floor = None
            self.up_wait = 0
            self.facing = 3
            self.pose = 'walk'
            return self.emit(0)

        px = player['x']
        feet = player['y'] + player['height']
        old = self.previous
        self.previous = (px, feet)
        dy = 0 if old is None else feet - old[1]
        platforms = [o for o in objects if o['category'] == 'Platform']
        ladders = [o for o in objects if o['category'] == 'Ladder']
        rows = sorted(set(o['y'] for o in platforms))
        if not rows:
            return self.emit(2)
        floor = min(rows, key=lambda y: abs(y + 1 - feet))
        grounded = abs(feet - floor - 1) <= 1

        if self.jump_floor is not None:
            self.jump_age += 1
            if feet < self.jump_floor - 2:
                self.jump_seen = True
            if grounded and dy == 0:
                self.jump_stable += 1
            else:
                self.jump_stable = 0
            if (self.jump_age > 5 and self.jump_seen and grounded
                    and (dy > 0 or self.jump_stable >= 2)):
                self.jump_floor = None
                self.ladder = None
            elif self.jump_age < 38:
                return self.emit(0)
            else:
                self.jump_floor = None

        if self.ladder is not None:
            tx, top, bottom, key = self.ladder
            if self.last_action in (2, 5) and dy < 0:
                self.climbing = True
                self.pose = 'climb'
                self.up_wait = 0
            if self.retreat:
                if feet >= bottom + 1:
                    self.retreat = False
                    self.climbing = False
                    self.ladder = None
                else:
                    return self.emit(5)
            elif feet <= top + 1:
                self.ladder = None
                self.climbing = False
                self.up_wait = 0
            elif feet > bottom + 5:
                self.ladder = None
                self.climbing = False
            elif self.climbing:
                if feet > top + 7 and not self.climb_safe(self.ladder, feet):
                    self.retreat = True
                    return self.emit(5)
                return self.emit(2)

        # Sprite mirroring shifts the public walking box by three pixels.
        body = px + (1 if self.pose == 'climb' else 3 if self.facing == 4 else 0)
        center = body + player['width'] / 2

        # The observed running jump travels right. Its flight lasts about
        # fourteen decisions; time a bomb's crossing for the middle of it.
        danger = False
        if grounded and floor > rows[0]:
            for bomb in self.bombs:
                bx, by, vx, vy, category = bomb
                if vy > 0 and -28 <= by - feet <= 4 and abs(bx - center) < 10:
                    danger = True
                if abs(by - feet) > 7:
                    continue
                distance = bx - center
                relative = vx - 1
                crossing = -distance / relative if abs(relative) > .1 else 100
                if .5 <= crossing <= 7 and abs(distance) <= 23:
                    danger = True
                if abs(distance) < 5 and abs(by - feet) < 4:
                    danger = True
        if danger:
            return self.jump(floor)

        if self.ladder is None:
            candidates = []
            segments = sorted((o['x'], o['x'] + o['width'])
                              for o in platforms if o['y'] == floor)
            for ladder in ladders:
                top = min(rows, key=lambda y: abs(y - ladder['y']))
                bottom = min(rows, key=lambda y: abs(y - ladder['y'] - ladder['height']))
                if bottom != floor or top >= floor:
                    continue
                target = ladder['x'] + 3
                cost = abs(target - body)
                for left_segment, right_segment in zip(segments, segments[1:]):
                    gap_center = (left_segment[1] + right_segment[0]) / 2
                    if target < gap_center < body:
                        cost += 150
                    elif body < gap_center < target:
                        cost += 2
                candidates.append((cost, target, top, bottom, ladder['x']))
            if candidates:
                _, tx, top, bottom, key = min(candidates)
                self.ladder = (tx, top, bottom, key)
                self.align_attempt = 0
                self.up_wait = 0

        if self.ladder is not None:
            tx, top, bottom, key = self.ladder
            if self.last_action == 2 and abs(dy) < 1:
                self.up_wait += 1
                if self.up_wait >= 5:
                    self.up_wait = 0
                    self.align_attempt += 1
            offset = (0, -1, 1, -2, 2)[self.align_attempt % 5]
            delta = tx + offset - body
            if abs(delta) <= .6:
                if self.climb_safe(self.ladder, feet):
                    return self.emit(2)
                return self.emit(0)
            if abs(delta) < 18 and not self.climb_safe(self.ladder, feet, int(abs(delta))):
                return self.emit(0)
        else:
            princess = next((o for o in objects if o['category'] == 'Princess'), None)
            target = princess['x'] + princess['width'] / 2 if princess else 80
            delta = target - center
            if abs(delta) <= 2:
                return self.emit(2)
            tx = target

        move = 3 if delta > 0 else 4
        if grounded and move == 3:
            segments = sorted((o['x'], o['x'] + o['width'])
                              for o in platforms if o['y'] == floor)
            for left, right in segments:
                if left <= center <= right:
                    if right < 152 and 0 <= right - center <= 7 and tx > right:
                        if self.last_action != 3:
                            return self.emit(3)
                        return self.jump(floor)
                    break
        return self.emit(move)
