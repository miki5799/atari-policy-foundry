"""Observation-only climbing controller for King Kong."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.tick = 0
        self.previous = None
        self.previous_action = 0
        self.horizontal_step = 4.0
        self.vertical_step = 2.0
        self.foot_offset = 0.0
        self.bombs = []
        self.climb = None
        self.jump = None
        self.last_jump = -100
        self.air_time = 8.0
        self.peak_time = 3.5
        self.jump_range = 30.0
        self.still = 0
        self.failed_ladders = {}
        self.runup = None
        self.geometry = None
        self.floors = []
        self.ladders = []

    @staticmethod
    def _center(obj):
        return obj['x'] + obj['width'] * 0.5

    @staticmethod
    def _merge(segments):
        result = []
        for left, right in sorted(segments):
            if result and left <= result[-1][1] + 1:
                result[-1] = (result[-1][0], max(right, result[-1][1]))
            else:
                result.append((left, right))
        return result

    def _map(self, platforms, ladder_objects):
        signature = tuple(sorted((o['category'], o['x'], o['y'],
                                  o['width'], o['height'])
                                 for o in platforms + ladder_objects))
        if signature == self.geometry:
            return
        self.geometry = signature
        floors = []
        for obj in sorted(platforms, key=lambda o: o['y']):
            if obj['width'] < 2 or obj['height'] < 1:
                continue
            y = float(obj['y'])
            segment = (float(obj['x']), float(obj['x'] + obj['width']))
            if floors and abs(y - floors[-1]['y']) <= 3:
                floors[-1]['segments'].append(segment)
            else:
                floors.append({'y': y, 'segments': [segment]})
        for floor in floors:
            floor['segments'] = self._merge(floor['segments'])
        self.floors = floors
        ladders = []
        # A single semantic ladder can span more than one pair of floors.
        # Conversely, several small rung boxes may describe one ladder.
        for lower in range(1, len(floors)):
            upper = lower - 1
            top, bottom = floors[upper]['y'], floors[lower]['y']
            if bottom - top < 7:
                continue
            candidates = []
            for obj in ladder_objects:
                lo, hi = obj['y'], obj['y'] + obj['height']
                overlap = min(hi, bottom) - max(lo, top)
                mid = (lo + hi) * 0.5
                if overlap > 0 and (top + 1 <= mid <= bottom - 1 or
                                       overlap >= 0.45 * (bottom - top)):
                    candidates.append((self._center(obj), obj['width'], lo, hi))
            groups = []
            for x, width, lo, hi in sorted(candidates):
                if groups and abs(x - groups[-1][0]) <= 3:
                    old = groups[-1]
                    groups[-1] = (0.5 * (old[0] + x), max(old[1], width),
                                  min(old[2], lo), max(old[3], hi))
                else:
                    groups.append((x, width, lo, hi))
            for x, width, lo, hi in groups:
                # Rungs should cover most of the space between floors. The
                # margin allows the solid floor graphic to hide their ends.
                if hi - lo < max(3, 0.30 * (bottom - top)):
                    continue
                ladders.append({'upper': upper, 'lower': lower, 'x': x,
                                'width': width, 'top': top, 'bottom': bottom,
                                'key': (round(x), round(top), round(bottom))})
        self.ladders = ladders
        self.failed_ladders = {}

    def _track_bombs(self, objects):
        old = self.bombs
        used = set()
        bombs = []
        for obj in objects:
            cat = obj['category']
            x = self._center(obj)
            y = obj['y'] + obj['height']
            best, distance = None, 1000.0
            for index, previous in enumerate(old):
                if index in used or previous['category'] != cat:
                    continue
                d = (abs(x - previous['x'] - previous['vx']) +
                     1.4 * abs(y - previous['y'] - previous['vy']))
                if d < distance:
                    best, distance = index, d
            vx, vy, known = 0.0, 0.0, False
            if best is not None and distance < 20:
                previous = old[best]
                used.add(best)
                raw_x, raw_y = x - previous['x'], y - previous['y']
                if abs(raw_x) <= 14 and abs(raw_y) <= 18:
                    if previous['known']:
                        vx = 0.75 * raw_x + 0.25 * previous['vx']
                        vy = 0.75 * raw_y + 0.25 * previous['vy']
                    else:
                        vx, vy = raw_x, raw_y
                    known = True
            bombs.append({'category': cat, 'x': x, 'y': y,
                          'width': obj['width'], 'height': obj['height'],
                          'vx': vx, 'vy': vy, 'known': known})
        self.bombs = bombs

    def _gaps(self, floor):
        segments = self.floors[floor]['segments']
        return [(segments[i][1], segments[i + 1][0])
                for i in range(len(segments) - 1)
                if segments[i + 1][0] - segments[i][1] > 1]

    def _travel_cost(self, floor, start, end):
        cost = abs(end - start) / max(self.horizontal_step, 1.0)
        for left, right in self._gaps(floor):
            if max(start, end) <= left or min(start, end) >= right:
                continue
            cost += 3.0
            if right - left > max(16, self.jump_range - 7):
                cost += 200.0
        return cost

    def _choose_ladder(self, floor, x, goal_x):
        memo = {}

        def route(level, position):
            key = (level, round(position, 1))
            if key in memo:
                return memo[key]
            best = (level, self._travel_cost(level, position, goal_x), None)
            for ladder in self.ladders:
                if ladder['lower'] != level:
                    continue
                terminal, tail, _ = route(ladder['upper'], ladder['x'])
                cost = (self._travel_cost(level, position, ladder['x']) +
                        (ladder['bottom'] - ladder['top']) /
                        max(1, self.vertical_step) + tail)
                failed = self.failed_ladders.get(ladder['key'])
                if failed and self.tick - failed < 150:
                    cost += 300
                for bomb in self.bombs:
                    if (abs(bomb['x'] - ladder['x']) < 14 and
                            abs(bomb['y'] - ladder['top']) < 8):
                        cost += 4
                candidate = (terminal, cost, ladder)
                if (candidate[0], candidate[1]) < (best[0], best[1]):
                    best = candidate
            memo[key] = best
            return best

        return route(floor, x)[2]

    def _jump_needed(self, x, foot, width, direction):
        speed = direction * self.horizontal_step
        best_time = 1000.0
        for bomb in self.bombs:
            # A bomb on a neighboring floor is harmless while walking here.
            vertical_gap = foot - bomb['y']
            if abs(vertical_gap) > 10:
                # Falling bombs immediately above the player also matter.
                if not (0 < vertical_gap < 22 and bomb['vy'] > 1):
                    continue
            dx = bomb['x'] - x
            velocity = bomb['vx']
            if not bomb['known']:
                velocity = -2.0 if dx > 0 else 2.0
            relative = velocity - speed
            radius = max(5.0, 0.5 * (width + bomb['width']) - 1)
            closing = -relative if dx > 0 else relative
            if closing <= 0.2:
                if abs(dx) < radius + 2:
                    best_time = min(best_time, 0.0)
                continue
            # Time to crossing centers, rather than the first overlapping
            # boxes: the jump should be near its apex at the crossing.
            crossing = abs(dx) / closing
            first_contact = (abs(dx) - radius) / closing
            lead = max(2.0, min(4.0, self.peak_time - 0.4))
            if first_contact <= 0.8 or crossing <= lead:
                if crossing >= -1:
                    best_time = min(best_time, crossing)
        return best_time < 1000.0

    def _start_jump(self, x, foot, floor, direction, reason):
        self.jump = {'start': self.tick, 'x': x, 'foot': foot,
                     'floor': floor, 'direction': direction, 'reason': reason,
                     'airborne': False, 'min_foot': foot, 'peak': 0,
                     'settled': 0}
        self.last_jump = self.tick
        return 1

    def _action(self, action, x=None, foot=None):
        self.previous_action = int(action)
        if x is not None:
            self.previous = (x, foot)
        return int(action)

    def act(self, observation):
        self.tick += 1
        objects = observation.get('objects', [])
        players = [obj for obj in objects if obj.get('category') == 'Player']
        platforms = [obj for obj in objects if obj.get('category') == 'Platform']
        ladder_objects = [obj for obj in objects if obj.get('category') == 'Ladder']
        self._map(platforms, ladder_objects)
        self._track_bombs([obj for obj in objects
                           if obj.get('category') in ('Bomb', 'MagicBomb')])
        if not players:
            self.previous = None
            self.climb = None
            self.jump = None
            self.runup = None
            self.still = 0
            return self._action(2)

        player = players[0]
        x = self._center(player)
        raw_foot = float(player['y'] + player['height'])
        foot = raw_foot + self.foot_offset
        dx = dy = 0.0
        if self.previous is not None:
            dx, dy = x - self.previous[0], foot - self.previous[1]
            if abs(dx) > 36 or abs(dy) > 45:
                # Respawns and scene transitions invalidate movement modes.
                self.climb = None
                self.jump = None
                self.runup = None
                self.still = 0
            if (self.previous_action in (3, 4) and 0.5 <= abs(dx) <= 10
                    and abs(dy) < 2 and self.jump is None):
                self.horizontal_step = 0.75 * self.horizontal_step + 0.25 * abs(dx)
            if (self.previous_action == 2 and 0.5 <= -dy <= 8
                    and self.climb is not None):
                self.vertical_step = 0.75 * self.vertical_step + 0.25 * -dy
            if abs(dx) < 0.5 and abs(dy) < 0.5:
                self.still += 1
            else:
                self.still = 0

        if not self.floors:
            return self._action(2, x, foot)

        floor = min(range(len(self.floors)),
                    key=lambda i: abs(self.floors[i]['y'] - foot))
        if (self.jump is None and self.climb is None and abs(dy) < 0.5
                and self.previous is not None and self.still >= 1):
            offset = self.floors[floor]['y'] - raw_foot
            if abs(offset) <= 8:
                old = self.foot_offset
                self.foot_offset = 0.8 * old + 0.2 * offset
                foot = raw_foot + self.foot_offset

        # Finish a running jump before issuing another navigation command.
        if self.jump is not None:
            jump = self.jump
            age = self.tick - jump['start']
            if foot < jump['min_foot'] - 0.5:
                jump['min_foot'] = foot
                jump['peak'] = age
            if foot < jump['foot'] - 2:
                jump['airborne'] = True
            jump['settled'] = jump['settled'] + 1 if abs(dy) < 0.6 else 0
            landed = (jump['airborne'] and age >= 3 and
                      foot >= jump['foot'] - 2 and dy >= -0.5)
            boosted = (jump['airborne'] and age >= 4 and
                       jump['settled'] >= 3 and floor < jump['floor'] and
                       abs(foot - self.floors[floor]['y']) <= 7)
            if landed or boosted or age > 24:
                if landed and age <= 16:
                    self.air_time = 0.6 * self.air_time + 0.4 * age
                    if jump['peak'] > 0:
                        self.peak_time = 0.6 * self.peak_time + 0.4 * jump['peak']
                    if jump['direction'] and abs(x - jump['x']) >= 12:
                        self.jump_range = 0.65 * self.jump_range + 0.35 * abs(x - jump['x'])
                self.jump = None
            elif not jump['airborne'] and age >= 3 and abs(dy) < 0.5:
                # FIRE can be ignored when the player is still on a ladder.
                self.jump = None
            else:
                direction = jump['direction']
                if direction > 0 and x >= 153:
                    direction = 0
                if direction < 0 and x <= 7:
                    direction = 0
                return self._action(3 if direction > 0 else 4 if direction < 0 else 0,
                                    x, foot)

        if self.climb is not None:
            climb = self.climb
            ladder = climb['ladder']
            age = self.tick - climb['start']
            if dy < -0.4:
                climb['moved'] = True
            # Continue UP until the avatar has actually stopped at the top;
            # leaving on the first frame near the platform can cause a fall.
            near_top = foot <= ladder['top'] + 7
            if climb['moved'] and near_top and self.still >= 2:
                self.climb = None
                floor = min(range(len(self.floors)),
                            key=lambda i: abs(self.floors[i]['y'] - foot))
            elif climb['moved'] and foot < ladder['top'] - 10:
                self.climb = None
            elif not climb['moved'] and age >= 4:
                error = ladder['x'] - x
                tolerance = max(1.0, self.horizontal_step * 0.52)
                if abs(error) > tolerance:
                    return self._action(3 if error > 0 else 4, x, foot)
                if age < 9:
                    # The nominal sprite center can differ a little from the
                    # ladder collision anchor. Search both adjacent positions.
                    if age in (4, 6):
                        return self._action(3 if age == 4 else 4, x, foot)
                    return self._action(2, x, foot)
                self.failed_ladders[ladder['key']] = self.tick
                self.climb = None
            elif age > 90:
                self.failed_ladders[ladder['key']] = self.tick
                self.climb = None
            else:
                return self._action(2, x, foot)

        princesses = [obj for obj in objects if obj.get('category') == 'Princess']
        goal_x = self._center(princesses[0]) if princesses else 80.0
        safe_positions = []
        edge_margin = 0.5 * player['width'] + 1
        for left, right in self.floors[floor]['segments']:
            if right - left >= 2 * edge_margin:
                safe_positions.append(max(left + edge_margin,
                                          min(right - edge_margin, goal_x)))
        if safe_positions:
            goal_x = min(safe_positions, key=lambda point: abs(point - goal_x))
        target_ladder = self._choose_ladder(floor, x, goal_x)
        target_x = target_ladder['x'] if target_ladder else goal_x
        target_x = max(6.0, min(154.0, target_x))
        error = target_x - x
        tolerance = max(1.25, 0.53 * self.horizontal_step)
        direction = 1 if error > tolerance else -1 if error < -tolerance else 0

        if self.runup is not None:
            runup = self.runup
            if (self.tick - runup['start'] <= 2 and
                    7 < x < 153 and floor == runup['floor']):
                direction = runup['direction']
                return self._action(3 if direction > 0 else 4, x, foot)
            self.runup = None

        # A player between floors should keep climbing if a ladder is nearby.
        floor_distance = abs(foot - self.floors[floor]['y'])
        if floor_distance > 9 and dy <= 0:
            for ladder in self.ladders:
                if (abs(x - ladder['x']) <= max(4, tolerance) and
                        ladder['top'] - 3 < foot < ladder['bottom'] + 7):
                    self.climb = {'ladder': ladder, 'start': self.tick,
                                  'moved': True}
                    return self._action(2, x, foot)

        if target_ladder is not None and direction == 0:
            self.climb = {'ladder': target_ladder, 'start': self.tick, 'moved': False}
            return self._action(2, x, foot)

        on_floor = floor_distance <= 9 and abs(dy) <= 2
        gap_to_jump = None
        if direction and on_floor:
            for left, right in self._gaps(floor):
                distance = left - x if direction > 0 else x - right
                ahead = ((x < right and target_x > left) if direction > 0
                         else (x > left and target_x < right))
                if ahead and -3 <= distance <= max(4.0, self.horizontal_step + 1):
                    gap_to_jump = (left, right)
                    break

        ready = self.tick - self.last_jump >= 3
        if gap_to_jump is not None and ready:
            running = (self.previous_action == (3 if direction > 0 else 4)
                       and dx * direction > 0.4)
            if running:
                action = self._start_jump(x, foot, floor, direction, 'gap')
                return self._action(action, x, foot)
            # Back away briefly to obtain the walking state needed for an arc.
            self.runup = {'start': self.tick, 'direction': -direction, 'floor': floor}
            return self._action(4 if direction > 0 else 3, x, foot)

        if (ready and on_floor and
                self._jump_needed(x, foot, player['width'], direction)):
            running = (direction and
                       self.previous_action == (3 if direction > 0 else 4) and
                       dx * direction > 0.4)
            jump_direction = direction if running else 0
            action = self._start_jump(x, foot, floor, jump_direction, 'bomb')
            return self._action(action, x, foot)

        if direction:
            # A blocked horizontal command often indicates that UP has not
            # fully cleared the head of the ladder yet.
            if self.still >= 4 and self.previous_action in (3, 4):
                if any(abs(x - ladder['x']) < 6 and
                       abs(foot - ladder['top']) < 12 for ladder in self.ladders):
                    return self._action(2, x, foot)
            return self._action(3 if direction > 0 else 4, x, foot)

        # On the top floor, keep pushing toward the rescue position. Elsewhere
        # UP also handles a ladder obscured by an incomplete observation.
        return self._action(2, x, foot)
