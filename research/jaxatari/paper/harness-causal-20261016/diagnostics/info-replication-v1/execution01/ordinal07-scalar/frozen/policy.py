"""Geometry-based King Kong controller; all adaptation uses public objects."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.t = 0
        self.previous = None
        self.previous_bombs = []
        self.last_action = 0
        self.offset = None
        self.floor = None
        self.climb = None
        self.jump = None
        self.still_y = 0
        self.align_attempts = {}
        self.geometry_key = None
        self.rows = []
        self.last_progress = 0
        self.highest = 1000
        self.no_player = 0
        self.walk_step = 4.0
        self.ladder_offset = 0.0
        self.ladder_successes = 0
        self.brake_jump = False
        self.jump_range = 22.0
        self.jump_samples = 0
        self.farming = False
        self.last_score = None
        self.total_score = 0
        self.life_score = 0
        self.previous_lives = None
        self.has_played = False
        self.farm_x = None

    @staticmethod
    def _center(o):
        return o['x'] + o['width'] / 2

    def _geometry(self, platforms, ladders):
        key = tuple((o['x'], o['y'], o['width'], o['height'])
                    for o in platforms + ladders)
        if key == self.geometry_key:
            return
        self.geometry_key = key
        groups = []
        for p in sorted(platforms, key=lambda p: (p['y'], p['x'])):
            if p['width'] <= 0:
                continue
            if not groups or abs(groups[-1][0] - p['y']) > 2:
                groups.append([p['y'], []])
            groups[-1][1].append((p['x'], p['x'] + p['width']))
        self.rows = []
        for y, runs in groups:
            merged = []
            for lo, hi in sorted(runs):
                if merged and lo <= merged[-1][1]:
                    merged[-1] = (merged[-1][0], max(hi, merged[-1][1]))
                else:
                    merged.append((lo, hi))
            self.rows.append((y, merged))
        self.floor = None
        self.climb = None
        self.jump = None

    def _supported(self, row, x, margin=0):
        return any(a + margin <= x <= b - margin
                   for a, b in self.rows[row][1])

    def _gap(self, row, x, direction):
        runs = self.rows[row][1]
        if direction > 0:
            for left, right in zip(runs, runs[1:]):
                if left[1] >= x - 3 and right[0] > x:
                    return left[1] - x, right[0] - left[1]
        else:
            for left, right in reversed(list(zip(runs, runs[1:]))):
                if right[0] <= x + 3 and left[1] < x:
                    return x - right[0], right[0] - left[1]
        return None

    def _bombs(self, objects):
        current = []
        used = set()
        for o in objects:
            if o['category'] not in ('Bomb', 'MagicBomb'):
                continue
            x = self._center(o)
            y = o['y'] + o['height']
            match = None
            best = 32
            for j, b in enumerate(self.previous_bombs):
                if j in used or b[4] != o['category']:
                    continue
                distance = abs(x - b[0]) + abs(y - b[1]) * 1.5
                if distance < best:
                    best, match = distance, j
            if match is None:
                vx, vy = 0.0, 0.0
            else:
                used.add(match)
                old = self.previous_bombs[match]
                vx, vy = x - old[0], y - old[1]
            current.append((x, y, vx, vy, o['category'],
                            o['width'], o['height']))
        self.previous_bombs = current
        return current

    def _hazard(self, p, bombs, vx, direction):
        x, foot = self._center(p), p['y'] + p['height']
        walk = direction * max(2.0, min(12.0, self.walk_step))
        for bx, by, bvx, bvy, category, bw, bh in bombs:
            delta = bx - x
            radius = (p['width'] + bw) / 2
            # Jump only over threats on this floor, rather than into a bomb
            # that is still well above the character.
            if -p['height'] + 3 <= by - foot <= 8:
                closing = -(bvx - walk) * (1 if delta >= 0 else -1)
                if closing > 0.2:
                    until_contact = (abs(delta) - radius) / closing
                    if -0.7 <= until_contact <= 2.25:
                        return True
                elif abs(delta) <= radius + 3:
                    return True
            elif (bvy > 0 and p['y'] - 5 <= by <= foot - 10 and
                  abs(delta) <= radius + 4):
                return True
        return False

    def _send(self, action):
        self.last_action = action
        return int(action)

    def _start_jump(self, row, direction, foot):
        self.jump = {'start': self.t, 'row': row, 'foot': foot,
                     'direction': direction, 'moved': False,
                     'x': self.previous[0]}
        self.climb = None
        return self._send(1)

    def _direct_ladder(self, ladders, x, foot):
        candidates = []
        for l in ladders:
            top, bottom = l['y'], l['y'] + l['height']
            if top > foot + 2:
                continue
            lx = self._center(l)
            key = (lx, top, bottom)
            signed = foot - bottom - self.ladder_offset
            if self.ladder_successes and signed < -12:
                continue
            if not self.ladder_successes and bottom > foot + 32:
                continue
            vertical = abs(signed)
            attempts = self.align_attempts.get(key, 0)
            candidates.append((vertical, abs(lx - x), attempts, key, l))
        if not candidates:
            return None
        selected = min(candidates, key=lambda c: c[1] + c[0] * 7 + c[2] * 35)
        if selected[0] > 44:
            return None
        return selected[4], selected[3]

    def _farm_position(self, row, x):
        # Prefer a column with solid landings on the floors above as well.
        best = None
        target = x
        for candidate in range(12, 149, 2):
            if not self._supported(row, candidate, 7):
                continue
            future = range(row + 1)
            solid = sum(self._supported(i, candidate, 6) for i in future)
            clearance = min((min(candidate - a, b - candidate)
                             for a, b in self.rows[row][1]
                             if a <= candidate <= b), default=0)
            value = (solid, min(clearance, 18), -abs(candidate - x))
            if best is None or value > best:
                best, target = value, candidate
        return target

    def _safe_bomb_jump(self, row, x, foot, direction):
        if self.last_action in (3, 4):
            d = 1 if self.last_action == 3 else -1
            landing = x + d * self.jump_range
            if not self._supported(row, landing, 5) or not 8 <= landing <= 152:
                self.brake_jump = True
                return self._send(0)
            return self._start_jump(row, d, foot)
        return self._start_jump(row, 0, foot)

    def act(self, observation):
        self.t += 1
        objects = observation.get('objects', [])
        for o in objects:
            if o['category'] == 'PlayerScore' and isinstance(o.get('value'), int):
                score = o['value']
                if self.last_score is not None:
                    change = (score - self.last_score) % 10000
                    if change < 3000:
                        self.total_score += change
                self.last_score = score
            elif o['category'] == 'Lives' and isinstance(o.get('value'), int):
                lives = o['value']
                if self.previous_lives is not None and lives < self.previous_lives:
                    if self.total_score - self.life_score < 300:
                        self.farming = True
                    self.life_score = self.total_score
                    self.align_attempts = {}
                self.previous_lives = lives
        players = [o for o in objects if o['category'] == 'Player']
        bombs = self._bombs(objects)
        platforms = [o for o in objects if o['category'] == 'Platform']
        ladders = [o for o in objects if o['category'] == 'Ladder']
        self._geometry(platforms, ladders)
        if not players:
            self.no_player += 1
            self.previous = None
            self.climb = None
            self.jump = None
            self.still_y = 0
            self.brake_jump = False
            return self._send(0 if self.no_player < 100 else 1)
        if self.no_player > 12 and self.has_played:
            if self.total_score - self.life_score < 300:
                self.farming = True
            self.life_score = self.total_score
            self.align_attempts = {}
        self.has_played = True
        self.no_player = 0
        p = max(players, key=lambda o: o['width'] * o['height'])
        x, foot = self._center(p), p['y'] + p['height']
        if self.previous is None:
            vx = vy = 0.0
        else:
            vx, vy = x - self.previous[0], foot - self.previous[1]
        self.previous = (x, foot)
        if self.last_action in (3, 4) and 0.5 <= abs(vx) <= 12 and abs(vy) < 1:
            self.walk_step = self.walk_step * 0.65 + abs(vx) * 0.35
        self.still_y = self.still_y + 1 if abs(vy) < 0.7 else 0
        if not self.rows:
            return self._send(2)
        if abs(vx) > 40 or abs(vy) > 45:
            self.climb = None
            self.jump = None
            self.floor = None
        if self.offset is None:
            nearest = min(range(len(self.rows)),
                          key=lambda i: abs(self.rows[i][0] - foot))
            error = foot - self.rows[nearest][0]
            self.offset = error if abs(error) <= 12 else 0.0
        elif (self.still_y >= 3 and self.climb is None and self.jump is None
              and not self.ladder_successes):
            raw_nearest = min(range(len(self.rows)),
                              key=lambda i: abs(self.rows[i][0] - foot))
            error = foot - self.rows[raw_nearest][0]
            if abs(error) <= 12:
                self.offset = self.offset * 0.6 + error * 0.4
        floor_y = foot - self.offset
        nearest = min(range(len(self.rows)),
                      key=lambda i: abs(self.rows[i][0] - floor_y))
        near = abs(self.rows[nearest][0] - floor_y) <= 4.5
        supported = self._supported(nearest, x, -2)
        if self.floor is None:
            self.floor = nearest
        if self.still_y >= 1 and near and supported:
            self.floor = nearest
            if self.still_y >= 3 and self.climb is None and self.jump is None:
                error = foot - self.rows[nearest][0]
                if abs(error) <= 12:
                    self.offset = self.offset * 0.85 + error * 0.15
        row = self.floor
        if self.rows[row][0] < self.highest - 5:
            self.highest = self.rows[row][0]
            self.last_progress = self.t

        if self.jump is not None:
            age = self.t - self.jump['start']
            if abs(foot - self.jump['foot']) > 3:
                self.jump['moved'] = True
            landed = (age >= 3 and self.still_y >= 1 and
                      foot >= self.jump['foot'] - 4)
            boosted = age >= 3 and self.still_y >= 2 and near and supported
            failed = age >= 2 and self.still_y >= 2 and not self.jump['moved']
            if landed or boosted or failed or age > 32:
                travel = abs(x - self.jump['x'])
                if (landed and self.jump['direction'] and 5 <= travel <= 70
                        and abs(foot - self.jump['foot']) <= 5):
                    if not self.jump_samples:
                        self.jump_range = travel
                    else:
                        self.jump_range = self.jump_range * 0.6 + travel * 0.4
                    self.jump_samples += 1
                self.jump = None
                row = self.floor = nearest
            else:
                # Native running jumps latch their horizontal motion. Leave
                # the joystick neutral, retaining FIRE through the ascent.
                return self._send(1 if vy <= 0 else 0)

        if self.climb is not None:
            c = self.climb
            if not c['moving'] and abs(vy) < 0.5 and self._hazard(p, bombs, vx, 0):
                self.climb = None
                return self._safe_bomb_jump(row, x, foot, 0)
            if vy < -0.5:
                if not c['moving']:
                    measured = c['start_foot'] - c['bottom']
                    if abs(measured) <= 40:
                        self.ladder_offset = (self.ladder_offset * self.ladder_successes +
                                              measured) / (self.ladder_successes + 1)
                        self.ladder_successes += 1
                        lower = min(range(len(self.rows)),
                                    key=lambda i: abs(self.rows[i][0] - c['bottom']))
                        alignment = c['start_foot'] - self.rows[lower][0]
                        if abs(alignment) <= 32:
                            self.offset = alignment
                c['moving'] = True
                c['stalled'] = 0
            else:
                c['stalled'] += 1
            if c['moving'] and c['stalled'] >= 2:
                row = self.floor = nearest
                self.climb = None
                self.last_progress = self.t
            elif c['moving'] and c['stalled'] < 8:
                return self._send(2)
            elif not c['moving'] and c['stalled'] < 4:
                return self._send(2)
            else:
                key = c['key']
                self.align_attempts[key] = self.align_attempts.get(key, 0) + 1
                self.climb = None
                row = self.floor = nearest

        # Outside a deliberate jump, continue an observed ladder ascent.
        if vy < -0.5 and self.last_action == 2:
            return self._send(2)
        if not near and abs(vy) > 0.5:
            return self._send(self.last_action if self.last_action in (2, 3, 4) else 0)
        if near and self.still_y >= 1:
            row = self.floor = nearest

        if self.brake_jump:
            self.brake_jump = False
            return self._start_jump(row, 0, foot)

        # If the first route made no upward progress for a substantial part
        # of the bonus timer, let magic bombs provide the ascent instead.
        if self.t - self.last_progress > 650 and self.total_score - self.life_score < 300:
            self.farming = True

        direct = self._direct_ladder(ladders, x, foot)
        if self.farming and direct is not None:
            if self.farm_x is None or not self._supported(row, self.farm_x, 6):
                self.farm_x = self._farm_position(row, x)
            if abs(self.farm_x - x) <= max(2.5, self.walk_step / 2):
                if self._hazard(p, bombs, vx, 0):
                    return self._safe_bomb_jump(row, x, foot, 0)
                return self._send(0)
            target = self.farm_x
            direction = 1 if target > x else -1
            direct = None
            farming_move = True
        else:
            farming_move = False
        if direct is None and not farming_move:
            princess = [o for o in objects if o['category'] == 'Princess']
            goal = self._center(princess[0]) if princess else 80.0
            if abs(goal - x) <= 3:
                return self._send(2)
            direction = 1 if goal > x else -1
            target = goal
        elif direct is not None:
            ladder, key = direct
            target = self._center(ladder)
            tries = self.align_attempts.get(key, 0)
            biases = (0, -2, 2, -4, 4, -6, 6, 0)
            aim = target + biases[tries % len(biases)]
            difference = aim - x
            direction = 1 if difference > 0 else -1
            if abs(difference) <= max(2.5, self.walk_step / 2 + 0.5):
                # At a ladder, climb immediately unless a bomb is already
                # close enough that an initial jump is the faster escape.
                if (self._hazard(p, bombs, vx, 0) and
                        self.last_action in (3, 4)):
                    return self._safe_bomb_jump(row, x, foot, 0)
                self.climb = {'key': key, 'x': target,
                              'bottom': ladder['y'] + ladder['height'],
                              'start_foot': foot, 'moving': False, 'stalled': 0}
                return self._send(2)

        gap = self._gap(row, x, direction)
        if gap is not None and abs(target - x) > gap[0] + 1:
            distance, width = gap
            takeoff = max(self.walk_step * 0.75,
                          min(6.0, (self.jump_range - width - 3) / 2))
            if -3 <= distance <= takeoff:
                walk_action = 3 if direction > 0 else 4
                if self.last_action == walk_action or vx * direction > 1:
                    return self._start_jump(row, direction, foot)
                if distance < 3:
                    # Establish the running direction on solid ground first.
                    return self._send(4 if direction > 0 else 3)
        if self._hazard(p, bombs, vx, direction):
            return self._safe_bomb_jump(row, x, foot, direction)
        return self._send(3 if direction > 0 else 4)
