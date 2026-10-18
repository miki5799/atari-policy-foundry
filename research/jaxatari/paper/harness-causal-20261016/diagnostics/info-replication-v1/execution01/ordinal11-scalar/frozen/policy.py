"""Observation-only platform and ladder controller for King Kong."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.tick = 0
        self.previous = None
        self.previous_bombs = []
        self.last_action = 0
        self.speed = 4.0
        self.foot_offset = 0.0
        self.offset_samples = []
        self.climb = None
        self.up_fail = 0
        self.jump = None
        self.jump_range = 30.0
        self.jump_duration = 9.0
        self.jump_cooldown = 0
        self.goal = None
        self.goal_floor = None
        self.still = 0
        self.no_player = 0
        self.ground_still = 0
        self.runup = None
        self.pending_fire = None
        self.alignment = 0.0
        self.danger_lead = 2.6
        self.calibration_done = False
        self.calibration_attempts = 0
        self.airtime_known = False
        self.air_ratio = 1.0
        self.height_anchor = None
        self.progress_tick = 0
        self.ladder_failures = {}
        self.last_score = None
        self.life_reward = 0
        self.life_returns = []
        self.strategy = 'route'
        self.last_life_end = 0
        self.lives = None

    def _life_ended(self):
        self.life_returns.append(self.life_reward)
        if len(self.life_returns) == 1 and self.life_reward < 500:
            self.strategy = 'bombs'
        elif len(self.life_returns) == 2 and self.strategy == 'bombs':
            if self.life_returns[1] < self.life_returns[0] * .8:
                self.strategy = 'route'
        self.life_reward = 0
        self.last_life_end = self.tick
        self.height_anchor = None
        self.progress_tick = self.tick
        self.ladder_failures.clear()

    @staticmethod
    def _center(o):
        return o['x'] + o['width'] * 0.5

    @staticmethod
    def _floors(platforms):
        groups = []
        for p in sorted(platforms, key=lambda o: (o['y'], o['x'])):
            y = float(p['y'])
            if not groups or abs(y - groups[-1][0]) > 7:
                groups.append([y, []])
            groups[-1][1].append((float(p['x']), float(p['x'] + p['width'])))
        for _, segments in groups:
            segments.sort()
            merged = []
            for a, b in segments:
                if merged and a <= merged[-1][1] + 1:
                    merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
                else:
                    merged.append((a, b))
            segments[:] = merged
        return groups

    @staticmethod
    def _gaps(segments, a, b):
        lo, hi = sorted((a, b))
        return [(segments[i][1], segments[i + 1][0])
                for i in range(len(segments) - 1)
                if segments[i][1] < hi and segments[i + 1][0] > lo]

    def _ladders(self, ladders, floors):
        links = []
        for ladder in ladders:
            top = ladder['y']
            bottom = top + ladder['height']
            upper = min(range(len(floors)), key=lambda i: abs(floors[i][0] - top))
            lower = min(range(len(floors)), key=lambda i: abs(floors[i][0] - bottom))
            if upper == lower:
                mid = (top + bottom) * .5
                above = [i for i in range(len(floors)) if floors[i][0] < mid]
                below = [i for i in range(len(floors)) if floors[i][0] > mid]
                if not above or not below:
                    continue
                upper, lower = above[-1], below[0]
            if upper < lower:
                links.append((self._center(ladder), upper, lower))
        return links

    def _route(self, floor, x, floors, links, princess_x):
        memo = {}

        def walking(i, a, b):
            cost = abs(a - b)
            for lo, hi in self._gaps(floors[i][1], a, b):
                cost += 20 + (hi - lo) * .6
                if hi - lo > self.jump_range - 6:
                    cost += 100
            return cost

        def solve(i, start):
            key = (i, start)
            if key in memo:
                return memo[key]
            candidates = [link for link in links if link[2] == i]
            if not candidates:
                result = (walking(i, start, princess_x) + i * 400, None)
            else:
                choices = []
                for link in candidates:
                    lx, upper, _ = link
                    rest, _ = solve(upper, lx)
                    cost = walking(i, start, lx) + (floors[i][0] - floors[upper][0]) * 1.2 + rest
                    choices.append((cost, link))
                result = min(choices, key=lambda item: item[0])
            memo[key] = result
            return result

        return solve(floor, x)[1]

    def _bombs(self, objects):
        result = []
        unused = set(range(len(self.previous_bombs)))
        for bomb in objects:
            bx = self._center(bomb)
            by = bomb['y'] + bomb['height'] * .5
            best, distance = None, 1000.0
            for i in unused:
                old = self.previous_bombs[i]
                if old[4] != bomb['category']:
                    continue
                d = abs(bx - old[0]) + 1.6 * abs(by - old[1])
                if d < distance:
                    best, distance = i, d
            vx, vy = 0.0, 0.0
            if best is not None and distance <= 22:
                old = self.previous_bombs[best]
                vx, vy = bx - old[0], by - old[1]
                unused.remove(best)
            result.append((bx, by, vx, vy, bomb['category'], bomb['width'], bomb['height']))
        self.previous_bombs = result
        return result

    def _danger(self, p, bombs, move, climbing=False):
        px = self._center(p)
        py, feet = p['y'], p['y'] + p['height']
        player_v = self.speed * move
        for bx, by, vx, vy, kind, bw, bh in bombs:
            # Only bombs on this floor, or about to fall into it, need a jump.
            if by + bh * .5 < py - 3 or by - bh * .5 > feet + 3:
                continue
            delta = bx - px
            relative = vx - player_v
            radius = (p['width'] + bw) * .5 + 2
            approach = delta * relative < -.1
            if abs(delta) < radius + 5:
                return True
            if approach:
                arrival = max(0.0, (abs(delta) - radius) / max(.1, abs(relative)))
                if arrival <= self.danger_lead:
                    return True
            elif abs(vx) < .1 and abs(delta) < radius + 12:
                return True
        return False

    def _emit(self, action, p):
        self.last_action = int(action)
        if p is not None:
            self.previous = (self._center(p), p['y'] + p['height'], p['y'])
        else:
            self.previous = None
        return int(action)

    def _fire(self, p, floor, direction):
        self.jump = {'floor': floor, 'x': self._center(p),
                     'feet': p['y'] + p['height'], 'age': 0,
                     'air': False, 'direction': direction, 'stable': 0,
                     'boost': False}
        self.jump_cooldown = 3
        return self._emit(1, p)

    def act(self, observation):
        self.tick += 1
        self.jump_cooldown = max(0, self.jump_cooldown - 1)
        objects = observation.get('objects', [])
        for o in objects:
            if o['category'] == 'PlayerScore' and type(o.get('value')) is int:
                score = o['value']
                if self.last_score is not None:
                    gain = (score - self.last_score) % 10000
                    if gain <= 2000:
                        self.life_reward += gain
                self.last_score = score
            elif o['category'] == 'Lives' and type(o.get('value')) is int:
                lives = o['value']
                if self.lives is not None and lives < self.lives and self.tick - self.last_life_end > 60:
                    self._life_ended()
                self.lives = lives
        players = [o for o in objects if o['category'] == 'Player']
        bombs = self._bombs([o for o in objects if o['category'] in ('Bomb', 'MagicBomb')])
        if not players:
            if self.previous is not None and self.tick - self.last_life_end > 60:
                self._life_ended()
            self.no_player += 1
            self.climb = self.jump = self.goal = None
            self.runup = self.pending_fire = None
            self.up_fail = 0
            self.ground_still = 0
            return self._emit(0 if self.no_player < 180 else 1, None)
        self.no_player = 0
        p = players[0]
        x, feet = self._center(p), p['y'] + p['height']
        dx = x - self.previous[0] if self.previous else 0.0
        dy = feet - self.previous[1] if self.previous else 0.0
        self.ground_still = self.ground_still + 1 if abs(dy) < .1 else 0
        floors = self._floors([o for o in objects if o['category'] == 'Platform'])
        if not floors:
            return self._emit(2, p)
        links = self._ladders([o for o in objects if o['category'] == 'Ladder'], floors)
        nearest = min(range(len(floors)), key=lambda i: abs(floors[i][0] - (feet - self.foot_offset)))

        if abs(dx) > .2 and abs(dx) <= 10 and abs(dy) < .1 and self.last_action in (3, 4) and not self.jump:
            self.speed = self.speed * .75 + abs(dx) * .25
            if self.airtime_known:
                self.jump_range = self.speed * self.jump_duration * self.air_ratio
        if self.ground_still >= 2 and self.jump is None and self.climb is None:
            self.offset_samples.append(feet - floors[nearest][0])
            self.offset_samples = self.offset_samples[-17:]
            values = sorted(self.offset_samples)
            self.foot_offset = values[len(values) // 2]
        level_feet = feet - self.foot_offset
        floor_distance = abs(level_feet - floors[nearest][0])
        self.still = self.still + 1 if abs(dx) < .1 and abs(dy) < .1 else 0

        # A large downward discontinuity is a respawn or a fall. Replan immediately.
        if self.previous and dy > 18:
            self.climb = self.jump = self.goal = None
            self.runup = self.pending_fire = None
            self.up_fail = 0

        if self.jump is not None:
            jump = self.jump
            jump['age'] += 1
            age = jump['age']
            if feet < jump['feet'] - 2:
                jump['air'] = True
            jump['stable'] = jump['stable'] + 1 if abs(dy) < .1 else 0
            if dy < -12:
                jump['boost'] = True
            landed = (age >= 3 and jump['stable'] >= 2
                      and (abs(feet - jump['feet']) <= 4 or jump['boost']))
            failed = age >= 3 and not jump['air'] and abs(dy) < .1
            if landed or failed or age > 24:
                if landed and jump['air'] and not jump['boost'] and abs(feet - jump['feet']) < 5:
                    distance = abs(x - jump['x'])
                    duration = max(3, age - 2)
                    self.jump_duration = duration if not self.airtime_known else self.jump_duration * .6 + duration * .4
                    self.airtime_known = True
                    if distance > 8 and jump['direction']:
                        self.air_ratio = max(.3, min(1.8, distance / (self.jump_duration * self.speed)))
                    self.jump_range = self.speed * self.jump_duration * self.air_ratio
                if failed and jump.get('calibration') and self.calibration_attempts < 2:
                    self.calibration_done = False
                self.jump = None
                self.goal = None
            else:
                # Native jumps retain their initial direction. Requesting that
                # direction also works when the native game permits air control.
                direction = jump['direction']
                solid = any(a + 1 <= x <= b - 1 for a, b in floors[nearest][1])
                if jump['boost'] or (age > 3 and dy >= 0 and floor_distance <= 3 and solid):
                    direction = 0
                return self._emit(3 if direction > 0 else 4 if direction < 0 else 0, p)

        if self.pending_fire is not None:
            calibration = self.pending_fire == 'calibration'
            self.pending_fire = None
            action = self._fire(p, nearest, 0)
            self.jump['calibration'] = calibration
            return action

        if self.runup is not None:
            move, stage = self.runup
            if stage == 1:
                self.runup = (move, 2)
                return self._emit(3 if move > 0 else 4, p)
            self.runup = None
            return self._fire(p, nearest, move)

        if self.climb is not None:
            target = self.climb
            if dy < -.2:
                if not target['started']:
                    self.alignment = max(-10.0, min(10.0, x - target['x']))
                target['started'] = True
                target['stopped'] = 0
            else:
                target['stopped'] += 1
            if target['started']:
                if target['stopped'] < 2:
                    return self._emit(2, p)
                self.climb = None
                self.goal = None
                self.up_fail = 0
            elif target['stopped'] < 2:
                return self._emit(2, p)
            else:
                self.climb = None
                self.up_fail += 1
                key = (round(feet / 8), round(target['x']))
                self.ladder_failures[key] = self.ladder_failures.get(key, 0) + 1

        # Finish an ascent or a magic-bomb boost before choosing a horizontal path.
        if floor_distance > 6 and self.ground_still < 2:
            if dy < -.2 and self.last_action == 2:
                return self._emit(2, p)
            return self._emit(0, p)

        if not self.calibration_done:
            if self.ground_still < 2:
                return self._emit(0, p)
            self.calibration_done = True
            self.calibration_attempts += 1
            if self.last_action in (3, 4):
                self.pending_fire = 'calibration'
                return self._emit(0, p)
            action = self._fire(p, nearest, 0)
            self.jump['calibration'] = True
            return action

        if self.ground_still >= 2:
            if self.height_anchor is None or abs(feet - self.height_anchor) > 10:
                self.height_anchor = feet
                self.progress_tick = self.tick
        if self.tick - self.progress_tick > 160 and self.life_reward < 300 and nearest > 0:
            self.strategy = 'bombs'

        princesses = [o for o in objects if o['category'] == 'Princess']
        princess_x = self._center(princesses[0]) if princesses else 80.0
        link = self._route(nearest, x, floors, links, princess_x)
        # Ladder endpoints are a second, independent estimate of the current
        # floor. This remains usable when a decorative platform row or sprite
        # anchor puts the feet between the platform groups.
        ladder_objects = [o for o in objects if o['category'] == 'Ladder']
        candidates = []
        for ladder in ladder_objects:
            top = ladder['y']
            bottom = top + ladder['height']
            if top >= feet - 5:
                continue
            difference = abs(bottom - feet)
            if difference <= 18:
                upper = min(range(len(floors)), key=lambda i: abs(floors[i][0] - top))
                lower = min(range(len(floors)), key=lambda i: abs(floors[i][0] - bottom))
                candidates.append((difference, (self._center(ladder), upper, lower)))
        if candidates:
            vertical_error = min(item[0] for item in candidates)
            accessible = [item[1] for item in candidates if item[0] <= vertical_error + 5]
            if link not in accessible:
                link = min(accessible, key=lambda item: abs(item[0] - x))
        else:
            accessible = []
            if nearest > 0 or self.tick - self.progress_tick > 90:
                # If no endpoint matches the nominal feet, try the closest
                # ladder rising above the player's head instead of waiting.
                for ladder in ladder_objects:
                    if ladder['y'] >= p['y'] + 3:
                        continue
                    bottom = ladder['y'] + ladder['height']
                    if abs(bottom - feet) > 38:
                        continue
                    upper = min(range(len(floors)), key=lambda i: abs(floors[i][0] - ladder['y']))
                    lower = min(range(len(floors)), key=lambda i: abs(floors[i][0] - bottom))
                    accessible.append((self._center(ladder), upper, lower))
                if accessible:
                    link = min(accessible, key=lambda item: abs(item[0] - x))

        if accessible:
            def effort(item):
                failures = self.ladder_failures.get((round(feet / 8), round(item[0])), 0)
                return abs(item[0] - x) + 14 * failures
            preferred = min(accessible, key=effort)
            if self.goal in accessible and self.up_fail < 3:
                preferred = self.goal
            link = preferred
        if self.strategy == 'bombs' and nearest > 0:
            # When a life has made little progress, use the next life to wait
            # on solid ground and jump incoming bombs. Magic bombs provide an
            # independent way to reach higher floors. Compare the two lives'
            # actual score gains before choosing the remaining-life strategy.
            link = None
            accessible = []
            self.goal = None
        if self.goal_floor != nearest or self.goal is None:
            self.goal = link
            self.goal_floor = nearest
            self.up_fail = 0
        elif self.goal not in accessible and accessible:
            self.goal = link
            self.up_fail = 0
        elif accessible and self.up_fail >= 3 and link != self.goal:
            self.goal = link
            self.up_fail = 0
        if self.up_fail >= 6 and len(accessible) > 1:
            alternatives = [item for item in accessible if item != self.goal]
            if alternatives:
                self.goal = min(alternatives, key=lambda item: abs(item[0] - x))
                self.up_fail = 0
        if self.goal is not None:
            target_x, upper, lower = self.goal
            # If the sprite and ladder anchors differ slightly, search nearby
            # alignments after observing an unsuccessful climb request.
            offsets = (0, -4, 4, -8, 8, -12, 12, 0)
            target_x += self.alignment + offsets[(self.up_fail // 2) % len(offsets)]
        else:
            target_x, upper = princess_x, nearest
            if self.strategy == 'bombs' and nearest > 0:
                segments = floors[nearest][1]
                if segments:
                    containing = [segment for segment in segments if segment[0] <= x <= segment[1]]
                    if containing:
                        a, b = max(containing, key=lambda segment: segment[1] - segment[0])
                    else:
                        a, b = min(segments, key=lambda segment: min(abs(x-segment[0]), abs(x-segment[1])))
                    inset = min(12, (b - a) * .3)
                    target_x = max(a + inset, min(b - inset, 80.0))
                    # Prefer a column with solid floors overhead, so a magic
                    # bomb does not deposit the player into an upper-floor gap.
                    safe = [(a + min(7, (b-a)*.2), b - min(7, (b-a)*.2))]
                    for upper_floor in range(nearest - 1, -1, -1):
                        intersections = []
                        for lo, hi in safe:
                            for left, right in floors[upper_floor][1]:
                                lo2, hi2 = max(lo, left + 6), min(hi, right - 6)
                                if hi2 >= lo2:
                                    intersections.append((lo2, hi2))
                        if not intersections:
                            break
                        safe = intersections
                    choices = [max(lo, min(hi, target_x)) for lo, hi in safe]
                    if choices:
                        target_x = min(choices, key=lambda location: abs(location - target_x))

        tolerance = max(2.0, self.speed * .55)
        delta = target_x - x
        move = 1 if delta > tolerance else -1 if delta < -tolerance else 0

        for bx, by, vx, vy, kind, bw, bh in bombs:
            if vy <= 3 or by + bh * .5 > p['y'] + 3:
                continue
            arrival = (p['y'] - by - bh * .5) / vy
            if not 0 <= arrival <= 2.5:
                continue
            predicted_x = bx + vx * arrival
            if abs(predicted_x - x) > (p['width'] + bw) * .5 + 3:
                continue
            escape = -1 if predicted_x >= x else 1
            destination = x + escape * self.speed * 2
            if any(a + 3 <= destination <= b - 3 for a, b in floors[nearest][1]):
                return self._emit(4 if escape < 0 else 3, p)

        if self.goal is not None and move == 0:
            # Moving onto a ladder often evades a bomb faster than jumping.
            self.climb = {'started': False, 'stopped': 0, 'top': floors[upper][0], 'x': self.goal[0]}
            return self._emit(2, p)

        gaps = self._gaps(floors[nearest][1], x, target_x)
        if move and gaps:
            gap = min(gaps, key=lambda g: abs((g[0] if move > 0 else g[1]) - x))
            edge = gap[0] if move > 0 else gap[1]
            edge_distance = (edge - x) * move
            width = gap[1] - gap[0]
            launch = max(self.speed + 2, min(10.0, (self.jump_range - width) * .42))
            if edge_distance <= launch:
                if self.last_action != (3 if move > 0 else 4) and edge_distance > self.speed + 1:
                    return self._emit(3 if move > 0 else 4, p)
                if self.jump_cooldown == 0:
                    if self.last_action != (3 if move > 0 else 4):
                        self.runup = (move, 1)
                        return self._emit(4 if move > 0 else 3, p)
                    return self._fire(p, nearest, move)

        if self.jump_cooldown == 0 and nearest > 0 and self._danger(p, bombs, move):
            direction = 1 if self.last_action == 3 else -1 if self.last_action == 4 else 0
            landing_x = x + direction * self.jump_range
            landing_solid = any(a + 2 <= landing_x <= b - 2 for a, b in floors[nearest][1])
            if direction and not landing_solid:
                self.pending_fire = True
                return self._emit(0, p)
            return self._fire(p, nearest, direction)

        if move:
            if self.still > 10 and self.jump_cooldown == 0:
                return self._fire(p, nearest, move)
            return self._emit(3 if move > 0 else 4, p)
        if self.goal is None:
            if self.strategy == 'bombs' and nearest > 0:
                return self._emit(0, p)
            # The last ascent usually completes the stage automatically. If the
            # girl remains above the player, allow an upward rescue input.
            return self._emit(2, p)
        return self._emit(0, p)
