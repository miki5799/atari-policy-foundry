"""Observation-driven climbing, running jumps, and bomb avoidance."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.time = 0
        self.previous = None
        self.previous_action = 0
        self.bombs = []
        self.geometry = None
        self.floors = []
        self.ladders = []
        self.speed = 3.0
        self.climb_speed = 2.0
        self.foot_offset = 0.0
        self.offset_samples = 0
        self.ladder_offset = 0.0
        self.jump_time = 8.0
        self.jump_range = 24.0
        self.jump_height = 16.0
        self.jump_samples = 0
        self.bomb_lead = 2.1
        self.jump = None
        self.climb = None
        self.target = None
        self.target_floor = None
        self.alignment = {}
        self.blocked = {}
        self.hidden = 0
        self.still = 0
        self.last_score = None
        self.last_bonus = None
        self.last_lives = None
        self.recent_threat = None
        self.last_fire = -100

    @staticmethod
    def _center(obj):
        return obj['x'] + obj['width'] * 0.5

    @staticmethod
    def _direction(distance):
        return 1 if distance > 0 else -1 if distance < 0 else 0

    @staticmethod
    def _move(direction):
        return 3 if direction > 0 else 4 if direction < 0 else 0

    def _read_geometry(self, objects):
        boxes = sorted((o['category'], o['x'], o['y'], o['width'], o['height'])
                       for o in objects if o['category'] in ('Platform', 'Ladder'))
        key = tuple(boxes)
        if key == self.geometry:
            return
        self.geometry = key
        platforms = sorted((y, x, w, h) for c, x, y, w, h in boxes
                           if c == 'Platform' and w > 0 and h > 0)
        rows = []
        for y, x, w, h in platforms:
            if not rows or y - rows[-1][0] > 4:
                rows.append([float(y), [(float(x), float(x + w))]])
            else:
                rows[-1][1].append((float(x), float(x + w)))
        self.floors = []
        for y, intervals in rows:
            merged = []
            for left, right in sorted(intervals):
                if merged and left <= merged[-1][1]:
                    merged[-1] = (merged[-1][0], max(merged[-1][1], right))
                else:
                    merged.append((left, right))
            self.floors.append({'y': y, 'runs': merged})

        # Also accept a ladder supplied as separate, vertically adjacent rungs.
        rungs = sorted((x + w * 0.5, y, y + h, w)
                       for c, x, y, w, h in boxes
                       if c == 'Ladder' and w > 0 and h > 0)
        shafts = []
        for x, top, bottom, width in rungs:
            match = None
            for shaft in shafts:
                if (abs(x - shaft[0]) <= 2.5 and
                        top <= shaft[2] + 5 and bottom >= shaft[1] - 5):
                    match = shaft
                    break
            if match is None:
                shafts.append([x, float(top), float(bottom), float(width)])
            else:
                match[1] = min(match[1], top)
                match[2] = max(match[2], bottom)
                match[3] = max(match[3], width)

        self.ladders = []
        for x, top, bottom, width in shafts:
            best = None
            for upper in range(len(self.floors)):
                uy = self.floors[upper]['y']
                for lower in range(upper + 1, len(self.floors)):
                    ly = self.floors[lower]['y']
                    if uy > top + 12 or ly < bottom - 12:
                        continue
                    error = abs(uy - top) + abs(ly - bottom)
                    if best is None or error < best[0]:
                        best = (error, upper, lower)
            if best is None or best[0] > max(28, (bottom - top) * 0.8):
                continue
            _, upper, lower = best
            for low in range(upper + 1, lower + 1):
                link = {'x': float(x), 'upper': low - 1, 'lower': low,
                        'width': width, 'key': (low, round(x, 1))}
                if not any(l['key'] == link['key'] and l['upper'] == link['upper']
                           for l in self.ladders):
                    self.ladders.append(link)
        self.target = None
        self.target_floor = None
        self.climb = None

    def _nearest_floor(self, feet):
        if not self.floors:
            return None
        return min(range(len(self.floors)),
                   key=lambda i: abs(feet - self.foot_offset - self.floors[i]['y']))

    def _track_bombs(self, objects):
        current = []
        used = set()
        for obj in objects:
            if obj['category'] not in ('Bomb', 'MagicBomb'):
                continue
            bx = self._center(obj)
            by = obj['y'] + obj['height'] * 0.5
            candidates = []
            for i, old in enumerate(self.bombs):
                if i in used or old['kind'] != obj['category']:
                    continue
                distance = (bx - old['x']) ** 2 + 1.3 * (by - old['y']) ** 2
                if distance < 1100:
                    candidates.append((distance, i, old))
            vx = vy = 0.0
            seen = 1
            if candidates:
                _, i, old = min(candidates, key=lambda item: item[0])
                used.add(i)
                vx = bx - old['x']
                vy = by - old['y']
                seen = old['seen'] + 1
                if seen > 2 and abs(vy) < 5 and abs(old['vy']) < 5:
                    vx = 0.7 * vx + 0.3 * old['vx']
                    vy = 0.7 * vy + 0.3 * old['vy']
            current.append({'x': bx, 'y': by, 'w': obj['width'],
                            'h': obj['height'], 'vx': vx, 'vy': vy,
                            'seen': seen, 'kind': obj['category']})
        return current

    def _horizontal_cost(self, floor, start, end):
        cost = abs(end - start)
        low, high = sorted((start, end))
        runs = self.floors[floor]['runs']
        for first, second in zip(runs, runs[1:]):
            left, right = first[1], second[0]
            if left < high and right > low:
                width = right - left
                cost += 12 + width * 1.5
                if width > max(18.0, self.jump_range * 0.9):
                    cost += 1500 + width * 10
        return cost

    def _choose_ladder(self, floor, x, princess_x):
        memo = {}

        def solve(level, position):
            key = (level, position)
            if key in memo:
                return memo[key]
            choices = [l for l in self.ladders if l['lower'] == level]
            available = [l for l in choices if self.blocked.get(l['key'], 0) <= self.time]
            if available:
                choices = available
            best = (level, abs(position - princess_x), None)
            for ladder in choices:
                upper = ladder['upper']
                reach, future, _ = solve(upper, ladder['x'])
                height = self.floors[level]['y'] - self.floors[upper]['y']
                cost = (self._horizontal_cost(level, position, ladder['x']) +
                        height * self.speed / max(0.6, self.climb_speed) + future)
                if reach < best[0] or (reach == best[0] and cost < best[1]):
                    best = (reach, cost, ladder)
            memo[key] = best
            return best

        return solve(floor, x)[2]

    def _gap_ahead(self, floor, x, goal, direction):
        runs = self.floors[floor]['runs']
        gaps = []
        for first, second in zip(runs, runs[1:]):
            left, right = first[1], second[0]
            if direction > 0 and right > x and left < goal and right <= goal + 1:
                gaps.append((left - x, right - left, right))
            elif direction < 0 and left < x and right > goal and left >= goal - 1:
                gaps.append((x - right, right - left, left))
        if not gaps:
            return None
        return min(gaps, key=lambda gap: max(-1, gap[0]))

    def _threat(self, x, feet, width, height, direction):
        player_vx = direction * self.speed
        danger = None
        for bomb in self._current_bombs:
            dx = bomb['x'] - x
            radius = (width + bomb['w']) * 0.5 + 1.5
            closing = -self._direction(dx) * (bomb['vx'] - player_vx)

            def overlaps_vertically(t):
                by = bomb['y'] + bomb['vy'] * t
                return by + bomb['h'] * 0.5 >= feet - height + 1 and by - bomb['h'] * 0.5 <= feet + 1

            time = None
            if abs(dx) <= radius + 1 and overlaps_vertically(0):
                time = 0.0
            elif closing > 0.2:
                arrival = (abs(dx) - radius) / closing
                lead = self.bomb_lead
                if self.jump_samples:
                    # Center the crossing in the observed flight. A short jump
                    # needs a later launch, especially against a slow bomb.
                    lead = min(lead, max(0.4, self.jump_time * 0.5 - radius / closing + 0.3))
                if -0.5 <= arrival <= lead and overlaps_vertically(max(0, arrival)):
                    time = max(0.0, arrival)
            elif bomb['seen'] == 1 and abs(dx) < radius + 12 and overlaps_vertically(0):
                time = 1.0
            if time is not None and (danger is None or time < danger[0]):
                danger = (time, bomb)
        return danger

    def _falling_bomb_escape(self, floor, x, feet, width, height, direction):
        for bomb in self._current_bombs:
            if bomb['vy'] <= 0.7:
                continue
            distance = feet - height - (bomb['y'] + bomb['h'] * 0.5)
            arrival = distance / bomb['vy']
            if not -0.3 <= arrival <= 3.0:
                continue
            intercept = bomb['x'] + bomb['vx'] * max(0, arrival)
            intended_x = x + direction * self.speed * max(0, arrival)
            radius = (width + bomb['w']) * 0.5 + 2
            if abs(intercept - intended_x) > radius:
                continue
            preferred = self._direction(x - intercept) or direction or 1
            for escape in (preferred, -preferred):
                end = x + escape * self.speed * 2
                if any(a + 1 <= min(x, end) and max(x, end) <= b - 1
                       for a, b in self.floors[floor]['runs']):
                    return escape
        return 0

    def _launch(self, direction, floor, reason):
        # FIRE inherits the previous walking direction in the native controls.
        actual_direction = (1 if self.previous_action == 3 else
                            -1 if self.previous_action == 4 else 0)
        if abs(self._dx) > 0.5 and self.previous_action in (0, 1):
            actual_direction = self._direction(self._dx)
        self.jump = {'age': 0, 'x': self._x, 'feet': self._feet,
                     'minimum': self._feet, 'floor': floor,
                     'direction': actual_direction, 'wanted': direction,
                     'reason': reason, 'descending': False, 'started': False,
                     'contact_age': None, 'contact_x': None}
        self.last_fire = self.time
        return self._emit(1)

    def _emit(self, action):
        self.previous = (self._x, self._feet)
        self.previous_action = int(action)
        self.bombs = self._current_bombs
        return int(action)

    def act(self, observation):
        self.time += 1
        objects = observation.get('objects', [])
        self._read_geometry(objects)
        self._current_bombs = self._track_bombs(objects)
        player = next((o for o in objects if o['category'] == 'Player'), None)
        score = next((o.get('value') for o in objects if o['category'] == 'PlayerScore'), None)
        bonus = next((o.get('value') for o in objects if o['category'] == 'BonusPoints'), None)
        lives = next((o.get('value') for o in objects if o['category'] == 'Lives'), None)
        if player is None:
            self.hidden += 1
            self.previous = None
            self.previous_action = 0
            self.bombs = self._current_bombs
            return 0

        self._x = self._center(player)
        self._feet = float(player['y'] + player['height'])
        self._dx = self._x - self.previous[0] if self.previous is not None else 0.0
        dy = self._feet - self.previous[1] if self.previous is not None else 0.0
        respawn = (self.hidden > 0 or
                   (self.previous is not None and dy > 45) or
                   (lives is not None and self.last_lives is not None and lives < self.last_lives))
        if respawn:
            scored = ((score - self.last_score) % 10000
                      if score is not None and self.last_score is not None else 0)
            if scored < 200 and self.recent_threat is not None:
                age, descending = self.recent_threat
                if self.time - age < 12:
                    adjustment = -0.25 if descending else 0.3
                    self.bomb_lead = max(1.0, min(3.2, self.bomb_lead + adjustment))
            self.climb = self.jump = self.target = None
            self.target_floor = None
            self._dx = dy = 0.0
            self.still = 0
        self.hidden = 0
        if score is not None:
            self.last_score = score
        if bonus is not None:
            self.last_bonus = bonus
        if lives is not None:
            self.last_lives = lives
        self.still = self.still + 1 if abs(dy) < 0.4 and abs(self._dx) < 0.4 else 0

        floor = self._nearest_floor(self._feet)
        if floor is None:
            # A transient screen can omit the level geometry.
            return self._emit(2)
        surface = self.floors[floor]['y']
        floor_error = self._feet - self.foot_offset - surface
        if (self.climb is None and self.jump is None and abs(dy) < 0.5 and
                abs(floor_error) <= 8 and
                any(a - 2 <= self._x <= b + 2 for a, b in self.floors[floor]['runs'])):
            measurement = self._feet - surface
            if self.offset_samples == 0:
                self.foot_offset = measurement
            else:
                self.foot_offset = 0.9 * self.foot_offset + 0.1 * measurement
            self.offset_samples += 1
            floor_error = self._feet - self.foot_offset - surface

        if (self.previous_action in (3, 4) and self.jump is None and self.climb is None and
                abs(dy) < 0.6 and 0.4 <= abs(self._dx) <= 9):
            self.speed = 0.8 * self.speed + 0.2 * abs(self._dx)

        if self.jump is not None:
            jump = self.jump
            jump['age'] += 1
            jump['minimum'] = min(jump['minimum'], self._feet)
            if self._feet < jump['feet'] - 1.5:
                jump['started'] = True
            if dy > 0.5 and jump['started']:
                jump['descending'] = True
            near_surface = abs(floor_error) <= 4
            if (jump['started'] and jump['descending'] and near_surface and
                    floor == jump['floor'] and jump['contact_age'] is None):
                jump['contact_age'] = jump['age']
                jump['contact_x'] = self._x
            landed = (jump['age'] >= 2 and jump['started'] and near_surface and
                      abs(dy) < 0.7 and
                      (jump['descending'] or self._feet < jump['feet'] - 10))
            failed = jump['age'] >= 3 and not jump['started'] and abs(dy) < 0.7
            if landed or failed or jump['age'] > 32:
                if landed and floor == jump['floor'] and 3 <= jump['age'] <= 22:
                    duration = jump['contact_age'] or max(3, jump['age'] - 1)
                    weight = 1.0 if not self.jump_samples else 0.3
                    self.jump_time = (1 - weight) * self.jump_time + weight * duration
                    height = jump['feet'] - jump['minimum']
                    self.jump_height = (1 - weight) * self.jump_height + weight * height
                    landing_x = jump['contact_x'] if jump['contact_x'] is not None else self._x
                    distance = abs(landing_x - jump['x'])
                    if jump['direction'] and distance > 4:
                        self.jump_range = (1 - weight) * self.jump_range + weight * distance
                    self.jump_samples += 1
                self.jump = None
                self.target = None
                self.target_floor = None
            else:
                if jump['reason'] == 'bomb':
                    self.recent_threat = (self.time, jump['descending'])
                return self._emit(self._move(jump['direction']))

        if self.climb is not None:
            climb = self.climb
            climb['age'] += 1
            climb['stall'] = climb['stall'] + 1 if abs(dy) < 0.4 else 0
            climb['progress'] = max(climb['progress'], climb['feet'] - self._feet)
            if dy < -0.4 and abs(self._dx) < 1:
                self.climb_speed = 0.85 * self.climb_speed + 0.15 * (-dy)
            upper_y = self.floors[climb['link']['upper']]['y'] + self.foot_offset
            if climb['progress'] > 2:
                if not climb['calibrated']:
                    offset = self._x - climb['link']['x']
                    if abs(offset) <= 10:
                        self.ladder_offset = 0.5 * self.ladder_offset + 0.5 * offset
                    self.alignment[climb['link']['key']] = 0
                    climb['calibrated'] = True
                if (self._feet <= upper_y + 4 and climb['stall'] >= 1) or self._feet < upper_y - 7:
                    self.climb = None
                    self.target = None
                    self.target_floor = None
                    floor = self._nearest_floor(self._feet)
                    surface = self.floors[floor]['y']
                    floor_error = self._feet - self.foot_offset - surface
                elif climb['age'] < 120 and climb['stall'] < 12:
                    return self._emit(2)
                else:
                    self.blocked[climb['link']['key']] = self.time + 100
                    self.climb = None
                    self.target = None
            elif climb['age'] < 4:
                return self._emit(2)
            else:
                key = climb['link']['key']
                self.alignment[key] = self.alignment.get(key, 0) + 1
                if self.alignment[key] >= 8:
                    self.blocked[key] = self.time + 100
                    self.alignment[key] = 0
                    self.target = None
                self.climb = None

        princess = next((o for o in objects if o['category'] == 'Princess'), None)
        princess_x = self._center(princess) if princess is not None else 80.0
        if self.target_floor != floor or self.target is None:
            self.target = self._choose_ladder(floor, self._x, princess_x)
            self.target_floor = floor
        link = self.target
        if link is None:
            goal_x = princess_x
        else:
            trial = self.alignment.get(link['key'], 0)
            offsets = (0, 1, -1, 2, -2, 0, 1, -1)
            shift = offsets[trial % len(offsets)] * max(2.5, self.speed)
            goal_x = link['x'] + self.ladder_offset + shift
        distance = goal_x - self._x
        tolerance = max(1.6, self.speed * 0.56)
        direction = self._direction(distance) if abs(distance) > tolerance else 0

        # Once a ladder has engaged, UP is kept until its upper landing.
        # Before engagement a jump can still escape a bomb at the foot.
        if abs(floor_error) <= 6:
            escape = self._falling_bomb_escape(floor, self._x, self._feet,
                                                player['width'], player['height'], direction)
            if escape:
                return self._emit(self._move(escape))
        threat = self._threat(self._x, self._feet, player['width'], player['height'], direction)
        can_jump = floor != 0 and abs(floor_error) <= 6 and self.time - self.last_fire >= 3
        if threat is not None and can_jump:
            arrival, bomb = threat
            ahead = (bomb['x'] - self._x) * direction > 0
            same_way = bomb['vx'] * direction > 0.7
            closing = self.speed - abs(bomb['vx'])
            if (ahead and same_way and 0 < closing < max(2.0, self.speed * 0.5) and
                    abs(bomb['x'] - self._x) > (player['width'] + bomb['w']) * 0.5 + 2):
                return self._emit(0)
            if direction != 0 or link is None or arrival < 1.2 or bomb['kind'] == 'MagicBomb':
                self.recent_threat = (self.time, False)
                return self._launch(direction, floor, 'bomb')

        if link is not None and direction == 0:
            self.climb = {'link': link, 'age': 0, 'stall': 0,
                          'feet': self._feet, 'progress': 0,
                          'calibrated': False}
            return self._emit(2)

        gap = self._gap_ahead(floor, self._x, goal_x, direction) if direction else None
        if gap is not None and can_jump:
            edge_distance, gap_width, far_edge = gap
            if edge_distance <= max(3.0, self.speed + 1.0):
                previous_direction = 1 if self.previous_action == 3 else -1 if self.previous_action == 4 else 0
                if previous_direction == direction or self._direction(self._dx) == direction:
                    return self._launch(direction, floor, 'gap')
                # Establish momentum while there is still solid ground.
                if edge_distance > self.speed * 0.5:
                    return self._emit(self._move(direction))
                return self._emit(self._move(-direction))

        if direction:
            return self._emit(self._move(direction))
        return self._emit(2 if link is None else 0)
