"""Geometry-based King Kong controller, using only public observations."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.tick = 0
        self.previous = None
        self.last_action = 0
        self.last_bombs = []
        self.walk_speed = 3.0
        self.climb_speed = 2.0
        self.foot_offset = 0.0
        self.offset_samples = []
        self.target = None
        self.climbing = False
        self.climb_wait = 0
        self.climb_stall = 0
        self.jump = None
        self.jump_duration = 10.0
        self.entries = {}
        self.missing = 0
        self.stationary = 0
        self.last_bonus = None
        self.floor = None
        self.entry_offset = None
        self.finished = {}
        self.blocked = {}
        self.climb_moved = False
        self.climb_idle = 0
        self.progress_at = 0
        self.progress_feet = None
        self.exit_wait = 0

    @staticmethod
    def _center(obj):
        return obj['x'] + obj['width'] * 0.5

    def _geometry(self, objects):
        platforms = sorted((o for o in objects if o['category'] == 'Platform'
                            and o['width'] > 0 and o['height'] > 0),
                           key=lambda o: (o['y'], o['x']))
        floors = []
        for p in platforms:
            if not floors or p['y'] - floors[-1]['y'] > 8:
                floors.append({'y': p['y'], 'runs': []})
            floors[-1]['runs'].append((p['x'], p['x'] + p['width']))
        for f in floors:
            runs = []
            for a, b in sorted(f['runs']):
                if runs and a <= runs[-1][1] + 1:
                    runs[-1] = (runs[-1][0], max(b, runs[-1][1]))
                else:
                    runs.append((a, b))
            f['runs'] = runs

        links = [[] for _ in floors]
        for ladder in objects:
            if ladder['category'] != 'Ladder' or not floors:
                continue
            x = self._center(ladder)
            top, bottom = ladder['y'], ladder['y'] + ladder['height']
            connected = False
            for lower in range(1, len(floors)):
                upper = lower - 1
                uy, ly = floors[upper]['y'], floors[lower]['y']
                if top <= uy + 8 and bottom >= ly - 8 and bottom - top >= ly - uy - 14:
                    key = (ly, uy, round(x))
                    links[lower].append((upper, self.entries.get(key, x),
                                         ladder['width'], key))
                    connected = True
            if not connected and len(floors) > 1:
                upper = min(range(len(floors)), key=lambda i: abs(floors[i]['y'] - top))
                lower = min(range(len(floors)), key=lambda i: abs(floors[i]['y'] - bottom))
                if upper < lower:
                    key = (floors[lower]['y'], floors[upper]['y'], round(x))
                    links[lower].append((upper, self.entries.get(key, x),
                                         ladder['width'], key))
        return floors, links

    @staticmethod
    def _gaps(floor, a, b):
        lo, hi = min(a, b), max(a, b)
        return sum(1 for left, right in zip(floor['runs'], floor['runs'][1:])
                   if left[1] < hi and right[0] > lo)

    def _choose_ladder(self, floors, links, current, x, goal):
        memo = {}

        def route(i, at):
            key = (i, at)
            if key in memo:
                return memo[key]
            if not links[i]:
                value = (abs(at - goal) / self.walk_speed if i == 0 else 1000.0, None)
            else:
                choices = []
                for link in links[i]:
                    upper, lx, width, ident = link
                    future = route(upper, lx)[0]
                    travel = abs(at - lx) / self.walk_speed
                    travel += 8.0 * self._gaps(floors[i], at, lx)
                    travel += (floors[i]['y'] - floors[upper]['y']) / self.climb_speed
                    choices.append((travel + future, link))
                value = min(choices, key=lambda c: c[0])
            memo[key] = value
            return value

        return route(current, x)[1]

    def _bombs(self, objects):
        result = []
        used = set()
        for b in objects:
            if b['category'] not in ('Bomb', 'MagicBomb'):
                continue
            x, y = self._center(b), b['y'] + b['height']
            candidates = [(abs(x - old[0]) + 1.5 * abs(y - old[1]), k, old)
                          for k, old in enumerate(self.last_bombs)
                          if k not in used and old[4] == b['category']]
            dx, dy = 0.0, 0.0
            if candidates:
                distance, k, old = min(candidates)
                if distance <= 24:
                    used.add(k)
                    dx, dy = x - old[0], y - old[1]
                    if abs(dx) > 12:
                        dx = 0.0
            result.append((x, y, dx, dy, b['category'], b['width'], b['height']))
        self.last_bombs = result
        return result

    def _threat(self, bombs, x, feet, height, direction):
        soonest = 1000.0
        for bx, by, vx, vy, category, bw, bh in bombs:
            # Bombs on this floor, or falling into the player's body.
            if by < feet - height - 3 or by - bh > feet + 6:
                continue
            if by < feet - 10 and vy <= 0:
                continue
            distance = bx - x
            velocity = direction * self.walk_speed - vx
            if abs(distance) < 9:
                soonest = min(soonest, 0.0)
            elif distance * velocity > 0:
                soonest = min(soonest, max(0.0, (abs(distance) - 7.0) / abs(velocity)))
            elif vx == 0 and abs(distance) < 19:
                soonest = min(soonest, (abs(distance) - 7.0) / 3.0)
        return soonest

    def _return(self, action):
        self.last_action = int(action)
        return self.last_action

    def _start_jump(self, x, feet, direction, floor):
        self.jump = {'time': self.tick, 'feet': feet, 'x': x,
                     'dir': direction, 'floor': floor, 'air': False}
        return self._return(1)

    def _select_visible_ladder(self, objects, x, feet, floors):
        candidates = []
        for o in objects:
            if o['category'] != 'Ladder' or o['height'] <= 0:
                continue
            key = (o['x'], o['y'], o['width'], o['height'])
            if self.blocked.get(key, 0) > self.tick:
                continue
            if key in self.finished and abs(feet - self.finished[key]) < 12:
                continue
            top, bottom = o['y'], o['y'] + o['height']
            offset = self.entry_offset if self.entry_offset is not None else 4.0
            error = bottom + offset - feet
            if top > feet - 4 or error > 36:
                continue
            cx = self._center(o)
            floor = min(floors, key=lambda f: abs(f['y'] - feet - self.foot_offset))
            cost = abs(x - cx) + 4.0 * abs(error)
            cost += 80.0 * self._gaps(floor, x, cx)
            # Favor a ladder that actually extends well above the player.
            if top > feet - 14:
                cost += 70
            candidates.append((abs(error), cost, key, cx, top, bottom, o['width']))
        if not candidates:
            return None
        best_height = min(c[0] for c in candidates)
        _, _, key, cx, top, bottom, width = min(
            (c for c in candidates if c[0] <= best_height + 9), key=lambda c: c[1])
        return {'key': key, 'x': cx, 'center': cx, 'upper': top,
                'bottom': bottom, 'width': width, 'tries': 0,
                'entry_feet': feet, 'created': self.tick}

    def act(self, observation):
        self.tick += 1
        objects = observation.get('objects', [])
        players = [o for o in objects if o['category'] == 'Player']
        bombs = self._bombs(objects)
        if not players:
            self.missing += 1
            self.previous = None
            self.target = None
            self.climbing = False
            self.jump = None
            self.finished = {}
            self.blocked = {}
            return self._return(0)
        self.missing = 0
        p = players[0]
        x, feet = self._center(p), p['y'] + p['height']
        dx, dy = 0.0, 0.0
        if self.previous is not None:
            dx, dy = x - self.previous[0], feet - self.previous[1]
            if abs(dx) < 0.1 and abs(dy) < 0.1:
                self.stationary += 1
            else:
                self.stationary = 0
            if dy > 25 or abs(dx) > 55:
                self.target = None
                self.climbing = False
                self.jump = None
                self.finished = {}
                self.blocked = {}
            if self.last_action in (3, 4) and 0.2 < abs(dx) < 9 and abs(dy) < 0.2 and not self.jump:
                self.walk_speed = 0.8 * self.walk_speed + 0.2 * abs(dx)
            if self.last_action == 2 and -8 < dy < -0.2 and not self.jump:
                self.climb_speed = 0.8 * self.climb_speed + 0.2 * abs(dy)
        self.previous = (x, feet)

        for o in objects:
            if o['category'] == 'BonusPoints':
                bonus = o.get('value')
                if isinstance(bonus, int):
                    if self.last_bonus is not None and bonus > self.last_bonus + 80:
                        self.target = None
                        self.climbing = False
                        self.jump = None
                        self.finished = {}
                        self.blocked = {}
                    self.last_bonus = bonus

        floors, links = self._geometry(objects)
        if not floors:
            return self._return(2)
        adjusted = feet + self.foot_offset
        current = min(range(len(floors)), key=lambda i: abs(floors[i]['y'] - adjusted))
        floor = floors[current]
        fy = floor['y']

        # Learn the renderer's foot-to-platform offset on steady horizontal runs.
        if abs(dy) < 0.2 and abs(dx) > 0.2 and self.last_action in (3, 4) and not self.jump and not self.climbing:
            offset = fy - feet
            if abs(offset) <= 12:
                self.offset_samples.append(offset)
                self.offset_samples = self.offset_samples[-21:]
                self.foot_offset = sorted(self.offset_samples)[len(self.offset_samples) // 2]
                adjusted = feet + self.foot_offset

        if self.jump is not None:
            jump = self.jump
            age = self.tick - jump['time']
            if feet < jump['feet'] - 2:
                jump['air'] = True
            landed = jump['air'] and abs(adjusted - fy) <= 3 and abs(dy) < 0.2 and age >= 3
            if landed or age > 22 or (age >= 4 and not jump['air'] and abs(dy) < 0.2):
                if landed and fy == jump['floor']:
                    self.jump_duration = 0.7 * self.jump_duration + 0.3 * age
                self.jump = None
                self.target = None if fy != jump['floor'] else self.target
            else:
                direction = jump['dir']
                if (direction > 0 and x >= 149) or (direction < 0 and x <= 10):
                    return self._return(0)
                return self._return(3 if direction > 0 else 4 if direction < 0 else 0)

        # Detect ladder entry from actual vertical motion, independent of the
        # mapping between sprite anchors and the platform drawing.
        if self.target and self.last_action == 2 and dy < -0.2:
            if not self.climbing:
                offset = self.target['entry_feet'] - self.target['bottom']
                if abs(offset) < 24:
                    self.entry_offset = offset
            self.climbing = True
            self.climb_moved = True
            self.climb_idle = 0

        if self.climbing and self.target:
            upper_feet = self.target['upper'] + (
                self.entry_offset if self.entry_offset is not None else 4)
            # Wait below a floor rather than emerging into a rolling bomb.
            blocked_exit = False
            if 17 < feet - upper_feet < 36:
                eta = max(0.0, (feet - upper_feet - 14) / max(1.0, self.climb_speed))
                for bx, by, vx, vy, category, bw, bh in bombs:
                    if abs(by - upper_feet) <= 12 and abs(vy) <= 3:
                        if abs(bx + vx * eta - x) < 15:
                            blocked_exit = True
                            break
            if blocked_exit and self.exit_wait < 18:
                self.exit_wait += 1
                self.climb_idle = 0
                return self._return(0)
            self.exit_wait = 0
            self.climb_idle = self.climb_idle + 1 if abs(dy) < 0.2 else 0
            if self.climb_idle < 4:
                return self._return(2)
            self.finished[self.target['key']] = feet
            self.target = None
            self.climbing = False
            self.climb_idle = 0
            self.progress_at = self.tick
            self.progress_feet = feet

        if self.target and abs(feet - self.target['entry_feet']) > 16:
            self.target = None
        if self.target and self.tick - self.target['created'] > 160:
            self.blocked[self.target['key']] = self.tick + 100
            self.target = None
        if self.target is None:
            self.target = self._select_visible_ladder(objects, x, feet, floors)
            self.climb_wait = 0

        princess = next((o for o in objects if o['category'] == 'Princess'), None)
        goal = self._center(princess) if princess else 80.0
        target_x = self.target['x'] if self.target else goal
        error = target_x - x
        direction = 1 if error > 0 else -1 if error < 0 else 0
        tolerance = max(1.0, min(2.5, self.walk_speed * 0.51))
        grounded = abs(adjusted - fy) <= 12 or abs(dy) < 0.2

        if self.target and abs(error) <= tolerance:
            self.climb_wait += 1
            if self.climb_wait <= 4:
                return self._return(2)
            self.climb_wait = 0
            self.target['tries'] += 1
            shifts = (-3, 3, -6, 6, -9, 9, -12, 12, 0)
            attempt = self.target['tries']
            if attempt > 18:
                self.blocked[self.target['key']] = self.tick + 120
                self.target = None
                return self._return(2)
            shift = shifts[(attempt - 1) % len(shifts)]
            self.target['x'] = max(5, min(155, self.target['center'] + shift))
            error = self.target['x'] - x
            direction = 1 if error > 0 else -1

        if not self.target and abs(error) <= tolerance:
            # UP at rest, interleaved with a jump if a bomb approaches.
            if self._threat(bombs, x, adjusted, p['height'], 0) <= 3:
                return self._start_jump(x, feet, 0, fy)
            return self._return(2)

        if grounded and direction:
            threat = self._threat(bombs, x, adjusted, p['height'], direction)
            if threat <= 3.0:
                # Preserve walking direction for the native running jump.
                if self.last_action not in (3, 4) and abs(dx) < 0.2 and threat > 1.2:
                    return self._return(3 if direction > 0 else 4)
                return self._start_jump(x, feet, direction, fy)

            runs = floor['runs']
            support = next(((a, b) for a, b in runs if a - 1 <= x <= b + 1), None)
            if support:
                edge = support[1] if direction > 0 else support[0]
                needs_crossing = direction * (target_x - edge) > 1
                distance = direction * (edge - x)
                # Start on the last safe walking step, preserving jump range.
                takeoff = max(2.5, self.walk_speed + 0.5)
                if needs_crossing and distance <= takeoff:
                    return self._start_jump(x, feet, direction, fy)
            elif abs(adjusted - fy) <= 4:
                return self._start_jump(x, feet, direction, fy)

        if self.stationary > 28 and self.last_action in (3, 4) and grounded:
            self.stationary = 0
            return self._start_jump(x, feet, direction, fy)
        return self._return(3 if direction > 0 else 4 if direction < 0 else 2)
