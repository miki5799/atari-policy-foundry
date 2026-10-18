"""Observation-driven climbing and hazard avoidance for King Kong."""

class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.tick = 0
        self.previous = None
        self.last_action = 0
        self.walk_speed = 3.5
        self.climb_speed = 2.0
        self.foot_offset = 0.0
        self.have_offset = False
        self.offset_samples = []
        self.old_bombs = []
        self.jump = None
        self.climb = None
        self.jump_time = 6.0
        self.jump_range = 24.0
        self.jump_apex = 2.0
        self.calibrated_jump = False
        self.walk_ticks = 0
        self.jump_trials = 0
        self.last_ascent = 0
        self.still = 0
        self.last_target = None
        self.align_failures = {}
        self.blocked_links = {}
        self.geometry = None
        self.floors = []
        self.links = []

    def _map(self, objects):
        platforms = [o for o in objects if o.get('category') == 'Platform'
                     and o.get('width', 0) > 0]
        ladders = [o for o in objects if o.get('category') == 'Ladder'
                   and o.get('height', 0) > 0]
        signature = tuple((o['x'], o['y'], o['width'], o['height'])
                          for o in platforms + ladders)
        if signature == self.geometry:
            return
        self.geometry = signature
        rows = []
        for o in sorted(platforms, key=lambda a: (a['y'], a['x'])):
            y = float(o['y'])
            if rows and abs(rows[-1]['y'] - y) <= 2:
                rows[-1]['segments'].append((float(o['x']), float(o['x'] + o['width'])))
            else:
                rows.append({'y': y, 'segments': [(float(o['x']), float(o['x'] + o['width']))]})
        for row in rows:
            merged = []
            for lo, hi in sorted(row['segments']):
                if merged and lo <= merged[-1][1] + 1:
                    merged[-1] = (merged[-1][0], max(hi, merged[-1][1]))
                else:
                    merged.append((lo, hi))
            row['segments'] = merged
        links = []
        for o in ladders:
            x = o['x'] + o['width'] / 2.0
            mid = o['y'] + o['height'] / 2.0
            above = [i for i, row in enumerate(rows) if row['y'] < mid]
            below = [i for i, row in enumerate(rows) if row['y'] > mid]
            if not above or not below:
                continue
            upper, lower = above[-1], below[0]
            # Rungs stop a few pixels short of the solid floors.
            links.append((upper, lower, x))
        self.floors, self.links = rows, links
        self.climb = None
        self.last_target = None

    def _bombs(self, objects):
        result = []
        used = set()
        for o in objects:
            if o.get('category') not in ('Bomb', 'MagicBomb'):
                continue
            x = o['x'] + o['width'] / 2.0
            y = o['y'] + o['height'] / 2.0
            best, distance = None, 28.0
            for i, old in enumerate(self.old_bombs):
                if i in used or old['kind'] != o['category']:
                    continue
                d = abs(x - old['x'] - old['vx']) + 1.5 * abs(y - old['y'] - old['vy'])
                if d < distance:
                    distance, best = d, i
            vx = vy = 0.0
            known = False
            if best is not None:
                old = self.old_bombs[best]
                used.add(best)
                vx, vy = x - old['x'], y - old['y']
                if abs(vx) < 14 and abs(vy) < 16:
                    known = True
                else:
                    vx = vy = 0.0
            result.append({'x': x, 'y': y, 'vx': vx, 'vy': vy,
                           'bottom': o['y'] + o['height'], 'width': o['width'],
                           'height': o['height'], 'kind': o['category'], 'known': known})
        self.old_bombs = result
        return result

    def _travel_cost(self, floor, start, end):
        lo, hi = sorted((start, end))
        cost = abs(end - start)
        segments = self.floors[floor]['segments']
        for a, b in zip(segments, segments[1:]):
            if a[1] < hi and b[0] > lo:
                width = b[0] - a[1]
                cost += 8 + width * 0.4
                if width > self.jump_range - 5:
                    cost += 120
        return cost

    def _target(self, floor, x, goal):
        cache = {}

        def route(f, pos):
            key = (f, pos)
            if key in cache:
                return cache[key]
            options = [link for link in self.links if link[1] == f]
            if not options:
                result = (self._travel_cost(f, pos, goal) + f * 1000, None)
            else:
                candidates = []
                for link in options:
                    upper, lower, lx = link
                    further, _ = route(upper, lx)
                    climb = (self.floors[lower]['y'] - self.floors[upper]['y'])
                    cost = self._travel_cost(f, pos, lx) + climb * 1.3 + further
                    ladder_key = (round(lx), round(self.floors[lower]['y']))
                    cost += self.blocked_links.get(ladder_key, 0) * 80
                    candidates.append((cost, link))
                result = min(candidates, key=lambda item: item[0])
            cache[key] = result
            return result

        return route(floor, x)[1]

    def _gap(self, floor, x, direction):
        segments = self.floors[floor]['segments']
        for i, (lo, hi) in enumerate(segments):
            if lo - 2 <= x <= hi + 2:
                if direction > 0 and i + 1 < len(segments):
                    return hi - x, segments[i + 1][0] - hi
                if direction < 0 and i:
                    return x - lo, lo - segments[i - 1][1]
                return None
        # A semantic foot can sit just beyond a platform edge at takeoff.
        for (a, b), (c, d) in zip(segments, segments[1:]):
            if b < x < c:
                return (-1.0, c - b)
        return None

    def _threat(self, bombs, x, feet, height, direction):
        speed = direction * self.walk_speed
        closest = None
        for b in bombs:
            if not feet - height - 10 <= b['y'] <= feet + 6:
                continue
            delta = b['x'] - x
            closing = -(b['vx'] - speed) * (1 if delta >= 0 else -1)
            if not b['known']:
                closing = max(closing, 2.0 + self.walk_speed * abs(direction))
            radius = 4.0 + b['width'] / 2.0
            ttc = (abs(delta) - radius) / max(0.5, closing)
            window = max(1.0, min(3.0, self.jump_apex - 0.3))
            if closing > 0.2 and -1.5 <= ttc <= window:
                if closest is None or ttc < closest[0]:
                    closest = (ttc, b)
            elif abs(delta) <= radius + 2:
                closest = (-1.0, b)
        return closest

    def _start_jump(self, x, feet, direction, floor):
        self.jump_trials += 1
        self.jump = {'tick': self.tick, 'x': x, 'feet': feet, 'direction': direction,
                     'floor': floor, 'rose': False, 'minfeet': feet, 'apex': 0}
        return 1

    def _act(self, observation):
        self.tick += 1
        objects = observation.get('objects', [])
        self._map(objects)
        bombs = self._bombs(objects)
        players = [o for o in objects if o.get('category') == 'Player']
        if not players:
            self.previous = None
            self.jump = None
            self.climb = None
            self.still = 0
            self.have_offset = False
            return 1 if self.tick % 16 == 1 else 2
        p = players[0]
        x = p['x'] + p['width'] / 2.0
        feet = float(p['y'] + p['height'])
        height = p['height']
        dx = dy = 0.0
        if self.previous is not None:
            dx, dy = x - self.previous[0], feet - self.previous[1]
            if abs(dx) > 35 or abs(dy) > 45:
                self.jump = None
                self.climb = None
                self.still = 0
                dx = dy = 0.0
            if (self.last_action in (3, 4) and abs(dy) < 0.1 and
                    0.4 <= abs(dx) <= 10 and self.jump is None):
                self.walk_speed = 0.8 * self.walk_speed + 0.2 * abs(dx)
                self.walk_ticks += 1
            if self.last_action == 2 and 0.25 < -dy < 8 and self.jump is None:
                self.climb_speed = 0.8 * self.climb_speed + 0.2 * -dy
                self.last_ascent = self.tick
            self.still = self.still + 1 if abs(dx) + abs(dy) < 0.1 else 0
        self.previous = (x, feet)
        if not self.floors:
            ladders = [o for o in objects if o.get('category') == 'Ladder']
            if not ladders:
                return 2
            ladder = min(ladders, key=lambda o: abs(o['y'] + o['height'] - feet))
            target = ladder['x'] + ladder['width'] / 2.0
            return 2 if abs(x - target) <= 3 else (3 if target > x else 4)

        # The displayed sprite's nominal foot need not coincide with the solid
        # platform. A fresh life starts on the bottom floor; learn that offset
        # before interpreting ladder endpoints or requiring a grounded jump.
        if not self.have_offset and abs(dy) < 0.1:
            bottom = self.floors[-1]['y']
            if abs(feet - bottom) <= 35:
                self.foot_offset = feet - bottom
                self.offset_samples = [self.foot_offset]
                self.have_offset = True

        floor = min(range(len(self.floors)),
                    key=lambda i: abs(self.floors[i]['y'] - (feet - self.foot_offset)))
        ground = self.floors[floor]['y']
        if (abs(dy) < 0.1 and self.jump is None and self.climb is None and
                self.last_action in (0, 3, 4) and
                abs(feet - self.foot_offset - ground) <= 6):
            self.offset_samples.append(feet - ground)
            self.offset_samples = self.offset_samples[-25:]
            ordered = sorted(self.offset_samples)
            self.foot_offset = ordered[len(ordered) // 2]
        corrected = feet - self.foot_offset

        if self.jump is not None:
            j = self.jump
            age = self.tick - j['tick']
            if feet < j['minfeet']:
                j['minfeet'] = feet
                j['apex'] = age
            if feet < j['feet'] - 2:
                j['rose'] = True
            landed = j['rose'] and age >= 2 and dy >= 0 and abs(feet - j['feet']) <= 1
            boosted = (j['rose'] and age >= 3 and abs(dy) < 0.1 and
                       abs(corrected - ground) <= 3 and feet < j['feet'] - 8)
            failed = age >= 4 and not j['rose']
            if landed or boosted or failed or age > 25:
                if landed and age <= 22:
                    if self.calibrated_jump:
                        self.jump_time = 0.65 * self.jump_time + 0.35 * age
                        self.jump_apex = 0.65 * self.jump_apex + 0.35 * max(1, j['apex'])
                    else:
                        self.jump_time = float(age)
                        self.jump_apex = float(max(1, j['apex']))
                    if j['direction'] and abs(x - j['x']) > 8:
                        distance = abs(x - j['x'])
                        self.jump_range = (0.65 * self.jump_range + 0.35 * distance
                                           if self.calibrated_jump else distance)
                    self.calibrated_jump = True
                self.jump = None
            else:
                direction = j['direction']
                if not j['rose'] and age <= 2:
                    return 1
                return 3 if direction > 0 else (4 if direction < 0 else 0)

        if self.climb is not None:
            c = self.climb
            target_y = c['y']
            if dy < -0.2:
                c['moved'] = True
            if c['moved'] and self.still >= 2 and c['feet'] - feet >= c['height'] * 0.55:
                self.foot_offset = feet - target_y
                self.offset_samples = [self.foot_offset]
                self.have_offset = True
                corrected = target_y
                floor = c['upper']
                ground = target_y
                self.climb = None
                self.still = 0
            elif corrected <= target_y + 2 and abs(dy) < 0.1:
                self.climb = None
                self.still = 0
            elif self.still >= 6:
                key = c['key']
                self.align_failures[key] = self.align_failures.get(key, 0) + 1
                self.blocked_links[key] = self.blocked_links.get(key, 0) + 1
                self.climb = None
                self.still = 0
            else:
                # Pause below an emerging head's path until a crossing bomb clears.
                if target_y + height - 1 <= corrected <= target_y + height + 7:
                    remaining = max(1.0, (corrected - target_y - height) / max(1.0, self.climb_speed))
                    for b in bombs:
                        if abs(b['bottom'] - target_y) <= 8 and b['known']:
                            if abs(b['x'] + b['vx'] * remaining - x) < 13:
                                return 0
                return 2

        princess = next((o for o in objects if o.get('category') == 'Princess'), None)
        goal = princess['x'] + princess['width'] / 2.0 if princess else 80.0
        link = self._target(floor, x, goal)
        # A failed capture is evidence against the planned endpoint. Search the
        # visible ladder bases directly as well, so nominal boxes cannot trap
        # the controller indefinitely on one inferred floor.
        if self.tick - self.last_ascent > 120:
            candidates = []
            for o in objects:
                if o.get('category') != 'Ladder':
                    continue
                lx = o['x'] + o['width'] / 2.0
                mid = o['y'] + o['height'] / 2.0
                if mid >= corrected + 4:
                    continue
                above = [i for i, row in enumerate(self.floors) if row['y'] < mid]
                below = [i for i, row in enumerate(self.floors) if row['y'] > mid]
                if not above or not below:
                    continue
                alternative = (above[-1], below[0], lx)
                alt_key = (round(lx), round(self.floors[below[0]]['y']))
                cost = (abs(o['y'] + o['height'] - corrected) * 4 + abs(lx - x)
                        + 50 * self.blocked_links.get(alt_key, 0))
                candidates.append((cost, alternative))
            if candidates:
                link = min(candidates, key=lambda item: item[0])[1]
        if link is None:
            target = goal
            key = None
        else:
            upper, lower, target = link
            key = (round(target), round(self.floors[lower]['y']))
            failures = self.align_failures.get(key, 0)
            offsets = (0, 2, -2, 4, -4, 6, -6, 8, -8, 1, -1)
            target += offsets[failures % len(offsets)]

        delta = target - x
        tolerance = max(1.5, min(3.0, self.walk_speed * 0.6))
        direction = 1 if delta > tolerance else (-1 if delta < -tolerance else 0)
        grounded = abs(dy) <= 0.2 and self.jump is None

        if direction == 0 and link is not None:
            # A bomb on the present floor is safest to clear before grabbing a ladder.
            danger = self._threat(bombs, x, feet, height, 0)
            if danger is not None and grounded and danger[0] < 2.5:
                inherited = 1 if self.last_action == 3 else (-1 if self.last_action == 4 else 0)
                if not inherited and danger[0] > 0.8:
                    return 3 if danger[1]['x'] > x else 4
                return self._start_jump(x, feet, inherited, floor)
            if (not self.calibrated_jump and self.jump_trials < 2 and
                    self.walk_ticks >= 3 and self.last_action in (3, 4)):
                inherited = 1 if self.last_action == 3 else -1
                return self._start_jump(x, feet, inherited, floor)
            self.climb = {'y': self.floors[link[0]]['y'], 'key': key, 'x': target,
                          'feet': feet, 'height': self.floors[link[1]]['y'] - self.floors[link[0]]['y'],
                          'upper': link[0], 'moved': False}
            self.still = 0
            return 2

        if grounded and direction:
            gap = self._gap(floor, x, direction)
            # A short test on a safe solid run measures the actual arc instead
            # of assuming how many native frames a fire-only running jump lasts.
            if (not self.calibrated_jump and self.jump_trials < 2 and self.walk_ticks >= 3 and
                    self.last_action == (3 if direction > 0 else 4) and
                    abs(delta) > 16 and (gap is None or gap[0] > 40) and
                    not any(abs(b['x'] - x) < 35 and abs(b['y'] - feet) < height + 12
                            for b in bombs)):
                return self._start_jump(x, feet, direction, floor)
            if gap is not None:
                distance, width = gap
                margin = max(2.5, min(8.0, (self.jump_range - width - 5) * 0.5))
                if distance <= margin + self.walk_speed * 0.4:
                    if self.last_action == (3 if direction > 0 else 4):
                        return self._start_jump(x, feet, direction, floor)
                    # Establish horizontal momentum before the fire-only action.
                    if distance > self.walk_speed + 1:
                        return 3 if direction > 0 else 4
                    return self._start_jump(x, feet, direction, floor)

        danger = self._threat(bombs, x, feet, height, direction)
        if danger is not None and grounded:
            inherited = 1 if self.last_action == 3 else (-1 if self.last_action == 4 else 0)
            if direction and inherited != direction and danger[0] > 1.8:
                return 3 if direction > 0 else 4
            return self._start_jump(x, feet, inherited, floor)

        # If a nominal goal is not a native completion trigger, sweep its small
        # neighbourhood rather than spending the entire bonus clock motionless.
        if not direction and link is None and self.still > 12:
            return 3 if (self.tick // 12) % 2 == 0 else 4

        if direction:
            return 3 if direction > 0 else 4
        return 2

    def act(self, observation):
        action = int(self._act(observation))
        self.last_action = action
        return action
