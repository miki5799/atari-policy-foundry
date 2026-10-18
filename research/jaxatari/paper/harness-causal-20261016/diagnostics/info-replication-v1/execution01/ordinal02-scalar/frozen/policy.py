"""A geometry-driven controller for the public King Kong object observations."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.t = 0
        self.previous = None
        self.last_action = 0
        self.walk_speed = 2.0
        self.foot_offset = None
        self.still_y = 0
        self.climb = None
        self.climb_age = 0
        self.climb_stall = 0
        self.mount_tries = 0
        self.jump = None
        self.last_jump = -100
        self.bombs = []
        self.target = None
        self.stuck = 0
        self.layout = None
        self.jump_duration = 10.0
        self.jump_range = 22.0
        self.failures = {}
        self.best_floor = None
        self.progress_at = 0
        self.camping = False
        self.last_lives = None
        self.deaths = 0

    @staticmethod
    def _center(o):
        return o['x'] + o['width'] * 0.5

    @staticmethod
    def _rows(platforms):
        rows = []
        for p in sorted(platforms, key=lambda o: o['y']):
            y = p['y']
            row = next((r for r in rows if abs(r[0] - y) <= 3), None)
            if row is None:
                row = [float(y), []]
                rows.append(row)
            row[1].append((float(p['x']), float(p['x'] + p['width'])))
        for row in rows:
            merged = []
            for a, b in sorted(row[1]):
                if merged and a <= merged[-1][1] + 1:
                    merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
                else:
                    merged.append((a, b))
            row[1] = merged
        return rows

    @staticmethod
    def _links(rows, ladders):
        result = []
        if len(rows) < 2:
            return result
        # Joining vertically adjacent rung boxes also handles ladders whose
        # visible rungs are represented as more than one semantic rectangle.
        joined = []
        for ladder in sorted(ladders, key=lambda l: l['y']):
            cx = ladder['x'] + ladder['width'] * 0.5
            same = next((j for j in joined if abs(j['x'] + j['width'] * 0.5 - cx) <= 3
                         and ladder['y'] <= j['y'] + j['height'] + 7), None)
            if same is None:
                joined.append(dict(ladder))
            else:
                bottom = max(same['y'] + same['height'], ladder['y'] + ladder['height'])
                left = min(same['x'], ladder['x'])
                right = max(same['x'] + same['width'], ladder['x'] + ladder['width'])
                same['x'], same['width'] = left, right - left
                same['height'] = bottom - same['y']
        for ladder in joined:
            top = float(ladder['y'])
            bottom = float(ladder['y'] + ladder['height'])
            upper = min(range(len(rows)), key=lambda i: abs(rows[i][0] - top))
            lower = min(range(len(rows)), key=lambda i: abs(rows[i][0] - bottom))
            if upper == lower:
                candidates = [(abs(rows[i][0] - top) + abs(rows[j][0] - bottom), i, j)
                              for i in range(len(rows)) for j in range(i + 1, len(rows))
                              if rows[i][0] >= top - 12 and rows[j][0] <= bottom + 12]
                if not candidates:
                    continue
                _, upper, lower = min(candidates)
            if upper > lower:
                upper, lower = lower, upper
            x = ladder['x'] + ladder['width'] * 0.5
            for row in range(upper, lower):
                link = (row, row + 1, x, ladder['width'])
                if link not in result:
                    result.append(link)
        return result

    @staticmethod
    def _gaps(row, x, target):
        left, right = sorted((x, target))
        return [(row[1][i][1], row[1][i + 1][0])
                for i in range(len(row[1]) - 1)
                if row[1][i][1] < right and row[1][i + 1][0] > left
                and row[1][i + 1][0] - row[1][i][1] > 1]

    def _choose_ladder(self, rows, links, floor, x):
        memo = {}
        top_floor = min((l[0] for l in links), default=0)

        def cost(row, start, depth):
            if row <= top_floor:
                return 0.0
            key = (row, start)
            if key in memo:
                return memo[key]
            if depth > len(rows):
                return 10000.0
            choices = []
            for upper, lower, lx, width in links:
                if lower == row:
                    walk = abs(lx - start) / max(1.0, self.walk_speed)
                    holes = len(self._gaps(rows[row], start, lx))
                    climb = (rows[lower][0] - rows[upper][0]) / 2.0
                    choices.append(walk + holes * 9 + climb + cost(upper, lx, depth + 1))
            answer = min(choices) if choices else 10000.0
            memo[key] = answer
            return answer

        options = []
        for link in links:
            upper, lower, lx, width = link
            if lower != floor:
                continue
            value = abs(lx - x) / max(1.0, self.walk_speed)
            value += 9 * len(self._gaps(rows[floor], x, lx))
            value += (rows[lower][0] - rows[upper][0]) / 2.0
            value += cost(upper, lx, 0)
            value += self.failures.get((lower, round(lx)), 0) * 8
            if self.target and abs(self.target[2] - lx) < 2 and self.target[1] == floor:
                value -= 2.0
            options.append((value, link))
        return min(options, key=lambda q: q[0])[1] if options else None

    def _track_bombs(self, objects):
        old = self.bombs
        current = []
        used = set()
        for b in objects:
            x = self._center(b)
            y = b['y'] + b['height']
            candidates = [(abs(x - q[0]) + 1.5 * abs(y - q[1]), i, q)
                          for i, q in enumerate(old) if i not in used and q[5] == b['category']
                          and abs(x - q[0]) <= 16 and abs(y - q[1]) <= 18]
            if candidates:
                _, i, q = min(candidates)
                used.add(i)
                vx, vy = x - q[0], y - q[1]
                if abs(vx - q[2]) < 3:
                    vx = 0.7 * vx + 0.3 * q[2]
            else:
                vx, vy = 0.0, 0.0
            current.append((x, y, vx, vy, b['width'], b['category']))
        self.bombs = current
        return current

    def _bomb_danger(self, x, foot, width, move, bombs):
        pv = self.walk_speed * move
        danger = False
        for bx, by, bv, bvy, bw, kind in bombs:
            if abs(by - foot) > 12:
                continue
            dx = bx - x
            relative = bv - pv
            separation = (width + bw) * 0.5 + 1
            if abs(dx) <= separation + 2:
                danger = True
                continue
            if dx * relative < 0:
                closing = max(0.5, abs(relative))
                eta = max(0.0, (abs(dx) - separation) / closing)
                timing = min(5.0, max(1.75, self.jump_duration * 0.5 - separation / closing))
                if eta <= timing and abs(dx) < 40:
                    danger = True
            elif abs(bv) < 0.2 and abs(dx) < 17 and (move == 0 or dx * move > 0):
                danger = True
        return danger

    def _camp_position(self, rows, floor, x, objects):
        row = rows[floor]
        choices = []
        kong = [o for o in objects if o.get('category') == 'Kong']
        kong_x = self._center(kong[0]) if kong else 80.0
        for left, right in row[1]:
            if right - left < 16:
                continue
            for point in (max(left + 8, min(right - 8, x)), (left + right) / 2,
                          left + 9, right - 9):
                if not 9 <= point <= 151:
                    continue
                supported = sum(any(a + 6 <= point <= b - 6 for a, b in r[1]) for r in rows)
                margin = min(point - left, right - point)
                value = abs(point - x) * 0.45 - min(18, margin) * 0.5 - supported * 3
                if abs(point - kong_x) < 13:
                    value += 12
                choices.append((value, point))
        return min(choices)[1] if choices else x

    def _emit(self, action, x, y, foot, floor):
        self.previous = (x, y, foot, floor)
        self.last_action = int(action)
        return int(action)

    def act(self, observation):
        self.t += 1
        objects = observation.get('objects', [])
        lives = [o.get('value') for o in objects if o.get('category') == 'Lives'
                 and isinstance(o.get('value'), int)]
        if lives:
            value = max(lives)
            if self.last_lives is not None and value < self.last_lives:
                self.deaths += self.last_lives - value
            self.last_lives = value
        players = [o for o in objects if o.get('category') == 'Player']
        bombs = self._track_bombs([o for o in objects if o.get('category') in ('Bomb', 'MagicBomb')])
        if not players:
            self.previous = None
            self.climb = None
            self.jump = None
            self.target = None
            self.still_y = 0
            self.last_action = 0
            return 0

        p = players[0]
        x = self._center(p)
        y = float(p['y'])
        feet = float(p['y'] + p['height'])
        rows = self._rows([o for o in objects if o.get('category') == 'Platform' and o['width'] > 1])
        ladders = [o for o in objects if o.get('category') == 'Ladder']
        if not rows:
            return self._emit(2, x, y, feet, 0)

        signature = tuple((r[0], tuple(r[1])) for r in rows)
        if self.layout != signature:
            self.layout = signature
            self.target = None
            self.climb = None
            self.failures = {}
            self.best_floor = None
            self.progress_at = self.t
            self.camping = False
        if self.previous is None:
            self.stuck = 0
            self.foot_offset = None
            self.best_floor = None
            self.progress_at = self.t
            self.camping = False
        dx = x - self.previous[0] if self.previous else 0.0
        dy = y - self.previous[1] if self.previous else 0.0
        self.still_y = self.still_y + 1 if abs(dy) < 0.1 else 0
        if self.previous and abs(dx) < 0.1 and abs(dy) < 0.1:
            self.stuck += 1
        else:
            self.stuck = 0
        if self.last_action in (3, 4) and 0.4 <= abs(dx) <= 8 and abs(dy) < 0.1 and not self.jump:
            self.walk_speed = 0.75 * self.walk_speed + 0.25 * abs(dx)

        if self.foot_offset is None:
            near = min(range(len(rows)), key=lambda i: abs(rows[i][0] - feet))
            self.foot_offset = max(-10.0, min(10.0, rows[near][0] - feet))
        foot = feet + self.foot_offset
        floor = min(range(len(rows)), key=lambda i: abs(rows[i][0] - foot))
        on_floor = abs(rows[floor][0] - foot) <= 3.0
        if not self.jump and self.climb is None and self.still_y >= 3 and abs(rows[floor][0] - feet) <= 10:
            self.foot_offset = rows[floor][0] - feet
            foot = rows[floor][0]
            on_floor = True

        links = self._links(rows, ladders)
        top_floor = min((l[0] for l in links), default=0)
        if on_floor and self.jump is None:
            if self.best_floor is None or floor < self.best_floor:
                self.best_floor = floor
                self.progress_at = self.t
            patience = 180 if self.deaths else 240
            if floor > top_floor and self.t - self.progress_at > patience:
                self.camping = True

        if self.climb is None and not self.jump and self.last_action == 2 and dy < -0.1:
            candidates = [l for l in links if abs(l[2] - x) <= 8
                          and rows[l[0]][0] - 6 <= foot <= rows[l[1]][0] + 6]
            if candidates:
                self.climb = min(candidates, key=lambda l: abs(rows[l[0]][0] - foot))
                self.climb_age = 1
                self.climb_stall = 0

        # Keep climbing until upward movement has actually finished. Merely
        # passing the midpoint between two floors is not a landing.
        if self.climb is not None:
            upper, lower, lx, width = self.climb
            self.climb_age += 1
            self.climb_stall = self.climb_stall + 1 if abs(dy) < 0.1 else 0
            arrived = foot <= rows[upper][0] + 6 and self.climb_age > 1 and self.climb_stall >= 2
            if arrived:
                self.climb = None
                self.mount_tries = 0
                self.target = None
                floor = min(range(len(rows)), key=lambda i: abs(rows[i][0] - foot))
                on_floor = abs(rows[floor][0] - foot) <= 6
                if self.best_floor is None or floor < self.best_floor:
                    self.best_floor = floor
                    self.progress_at = self.t
            elif self.climb_age < 110 and (self.climb_stall < 5 or dy < -0.1):
                return self._emit(2, x, y, foot, floor)
            else:
                if foot > rows[upper][0] + 7:
                    key = (lower, round(lx))
                    self.failures[key] = self.failures.get(key, 0) + 1
                self.climb = None
                self.mount_tries += 1

        # Jump travel retains the walking direction used at takeoff.
        if self.jump is not None:
            age = self.t - self.jump['t']
            self.jump['rose'] = self.jump['rose'] or dy < -0.1
            same_height = abs(feet - self.jump.get('feet', feet - 100)) <= 1
            descending = dy > 0 or same_height or self.still_y >= 2
            landed = age >= 3 and (on_floor or same_height) and descending and dy >= 0 and (self.jump['rose'] or age > 12)
            if landed or age > 35:
                if landed and self.jump['rose'] and 3 <= age <= 30:
                    self.jump_duration = 0.5 * self.jump_duration + 0.5 * age
                    travel = abs(x - self.jump.get('x', x))
                    if travel > 5:
                        self.jump_range = 0.5 * self.jump_range + 0.5 * travel
                self.jump = None
                self.target = None
            elif age <= 2 and on_floor and not self.jump['rose']:
                return self._emit(1, x, y, foot, floor)
            else:
                direction = self.jump['direction']
                action = 3 if direction > 0 else 4 if direction < 0 else 0
                return self._emit(action, x, y, foot, floor)

        target = self._choose_ladder(rows, links, floor, x)
        if self.camping and floor > top_floor:
            target = None
        self.target = target
        if target:
            tx = target[2]
            if self.mount_tries:
                offsets = (0.0, -2.0, 2.0, -4.0, 4.0)
                tx += offsets[self.mount_tries % len(offsets)]
        else:
            girls = [o for o in objects if o.get('category') == 'Princess']
            tx = self._center(girls[0]) if girls else 80.0
            if self.camping and floor > top_floor:
                tx = self._camp_position(rows, floor, x, objects)
            # At an intermediate row, favour the nearest ladder leading up,
            # even if its semantic endpoint is slightly beyond this floor.
            if floor > top_floor and not self.camping:
                above = [l for l in ladders if l['y'] < foot - 5 and l['y'] + l['height'] >= foot - 12]
                if above:
                    l = min(above, key=lambda q: abs(self._center(q) - x))
                    tx = self._center(l)
                    upper = min(range(floor), key=lambda i: abs(rows[i][0] - l['y']))
                    target = (upper, floor, tx, l['width'])
                    self.target = target

        tolerance = max(1.5, self.walk_speed * 0.55)
        error = tx - x
        move = 1 if error > tolerance else -1 if error < -tolerance else 0
        action = 3 if move > 0 else 4 if move < 0 else 0 if self.camping and floor > top_floor else 2

        # UP is the safest way to leave a ladder. A horizontal request cannot
        # finish a climb in native movement modes that lock the player to it.
        if move and self.stuck >= 7 and not self.jump and not self.camping:
            close = [l for l in links if abs(l[2] - x) <= 7
                     and rows[l[0]][0] - 7 <= foot <= rows[l[1]][0] + 7]
            if close:
                self.climb = min(close, key=lambda l: abs(rows[l[0]][0] - foot))
                self.climb_age = 0
                self.climb_stall = 0
                return self._emit(2, x, y, foot, floor)

        # Take off immediately before a hole. The union of platform segments
        # is used explicitly; a row's bounding box would hide its holes.
        gap_jump = False
        if move:
            gaps = self._gaps(rows[floor], x, tx)
            for left, right in gaps:
                edge = left if move > 0 else right
                distance = (edge - x) * move
                margin = min(max(1.0, self.jump_range - (right - left) - 3.0),
                             max(3.0, self.walk_speed * 1.25))
                if -1 <= distance <= margin:
                    gap_jump = True
                    break

        bomb_jump = self._bomb_danger(x, foot, p['width'], move, bombs)
        # Once aligned, climbing gets out of the bomb's lane without spending
        # a full stationary jump at the foot of the ladder.
        if target and move == 0 and not gap_jump:
            bomb_jump = False
        if floor > top_floor and on_floor and self.t - self.last_jump >= 5 and (gap_jump or bomb_jump):
            direction = 1 if self.last_action == 3 else -1 if self.last_action == 4 else 0
            if gap_jump and direction != move:
                # Establish running motion before asking for an arcing jump.
                return self._emit(action, x, y, foot, floor)
            if not gap_jump and move == 0 and direction != 0:
                # Release horizontal motion when the ladder is directly here.
                return self._emit(0, x, y, foot, floor)
            self.jump = {'t': self.t, 'direction': direction, 'rose': False, 'x': x, 'feet': feet}
            self.last_jump = self.t
            return self._emit(1, x, y, foot, floor)

        if target and move == 0:
            # Search offsets above resolve differences between the semantic
            # sprite centre and the native ladder mount coordinate.
            self.climb = target
            self.climb_age = 0
            self.climb_stall = 0
            return self._emit(2, x, y, foot, floor)

        if floor > top_floor and self.stuck > 25 and action in (3, 4) and on_floor:
            self.jump = {'t': self.t, 'direction': move, 'rose': False, 'x': x, 'feet': feet}
            self.last_jump = self.t
            return self._emit(1, x, y, foot, floor)
        return self._emit(action, x, y, foot, floor)
