"""Observation-driven climbing and collision avoidance for King Kong."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.tick = 0
        self.previous = None
        self.last_action = 0
        self.bombs = []
        self.ground_offset = 0.0
        self.offset_samples = 0
        self.target = None
        self.target_floor = None
        self.climbing = False
        self.climb_still = 0
        self.climb_age = 0
        self.align_age = 0
        self.align_trial = 0
        self.jump = None
        self.fire_tick = -100
        self.still = 0
        self.last_direction = 1
        self.floor_memory = None
        self.walk_speed = 1.0
        self.jump_span = 30.0
        self.jump_samples = 0
        self.best_y = 250
        self.no_progress = 0
        self.ladder_offset = None
        self.bad_targets = {}
        self.last_bonus = None
        self.last_floor = None
        self.floor_age = 0
        self.scan_mode = 0
        self.runup = None

    @staticmethod
    def _center(obj):
        return obj['x'] + obj['width'] * 0.5

    def _send(self, action, player):
        self.last_action = int(action)
        if action == 3:
            self.last_direction = 1
        elif action == 4:
            self.last_direction = -1
        self.previous = (player['x'], player['y'], player['width'], player['height'])
        return int(action)

    def _geometry(self, objects):
        groups = {}
        for obj in objects:
            if obj['category'] != 'Platform' or obj['width'] <= 0:
                continue
            y = obj['y']
            key = next((k for k in groups if abs(k - y) <= 2), y)
            groups.setdefault(key, []).append((obj['x'], obj['x'] + obj['width']))
        floors = sorted(groups)
        for y, intervals in groups.items():
            intervals.sort()
            merged = []
            for left, right in intervals:
                if merged and left <= merged[-1][1] + 1:
                    merged[-1] = (merged[-1][0], max(right, merged[-1][1]))
                else:
                    merged.append((left, right))
            groups[y] = merged
        ladders = []
        for obj in objects:
            if obj['category'] == 'Ladder':
                ladders.append((self._center(obj), obj['y'], obj['y'] + obj['height'], obj['width']))
        # Combine pieces of a ladder if its rungs are supplied separately.
        ladders.sort(key=lambda z: (z[0], z[1]))
        merged = []
        for x, top, bottom, width in ladders:
            if merged and abs(x - merged[-1][0]) <= 1 and top <= merged[-1][2] + 3:
                old = merged[-1]
                merged[-1] = (x, min(top, old[1]), max(bottom, old[2]), max(width, old[3]))
            else:
                merged.append((x, top, bottom, width))
        return floors, groups, merged

    @staticmethod
    def _up_ladders(row, ladders, floors):
        answer = []
        for x, top, bottom, width in ladders:
            if top < row - 7 and bottom >= row - 18:
                above = [f for f in floors if f < row - 7]
                if above:
                    destination = min(above, key=lambda f: abs(f - top))
                    answer.append((x, top, bottom, width, destination))
                elif top < row - 12:
                    answer.append((x, top, bottom, width, top))
        return answer

    def _path_cost(self, x, target, intervals):
        left, right = sorted((x, target))
        cost = abs(target - x)
        for a, b in zip(intervals, intervals[1:]):
            if a[1] < right and b[0] > left:
                gap = b[0] - a[1]
                cost += 5 + max(0, gap - self.jump_span + 7) * 12
        return cost

    def _choose_ladder(self, row, x, floors, platforms, ladders, princess):
        options = self._up_ladders(row, ladders, floors)
        if not options:
            return None
        memo = {}

        def remaining(level, pos):
            key = (level, pos)
            if key in memo:
                return memo[key]
            higher = self._up_ladders(level, ladders, floors)
            if not higher:
                result = abs(pos - princess)
            else:
                result = min(self._path_cost(pos, item[0], platforms.get(level, []))
                             + 20 + remaining(item[4], item[0]) for item in higher)
            memo[key] = result
            return result

        return min(options, key=lambda item: self._path_cost(x, item[0], platforms.get(row, []))
                   + 0.65 * remaining(item[4], item[0])
                   + (300 if self.bad_targets.get((row, item[0]), 0) > self.tick else 0))

    def _bombs(self, objects):
        current = []
        used = set()
        for obj in objects:
            if obj['category'] not in ('Bomb', 'MagicBomb'):
                continue
            x = self._center(obj)
            y = obj['y'] + obj['height'] * 0.5
            best = None
            distance = 700
            for i, old in enumerate(self.bombs):
                if i in used or old[6] != obj['category']:
                    continue
                dx, dy = x - old[0], y - old[1]
                d = dx * dx + dy * dy
                if d < distance:
                    best, distance = i, d
            if best is None:
                vx, vy = 0.0, 0.0
            else:
                used.add(best)
                old = self.bombs[best]
                vx, vy = (x - old[0]) / 4, (y - old[1]) / 4
                if abs(vx) > 3:
                    vx = 0.0
                if abs(vy) > 5:
                    vy = 0.0
            current.append((x, y, vx, vy, obj['width'], obj['height'], obj['category']))
        self.bombs = current
        return current

    def _danger(self, player, dx, bombs):
        px = self._center(player)
        py = player['y']
        foot = py + player['height']
        earliest = 1000.0
        for bx, by, vx, vy, bw, bh, kind in bombs:
            # Look ahead only while the bomb's height intersects our body.
            for frames in (0, 4, 8, 12, 16, 20, 24):
                future_y = by + vy * frames
                if future_y + bh * 0.5 < py + 3 or future_y - bh * 0.5 > foot - 2:
                    continue
                future_x = bx + vx * frames
                our_x = px + dx * frames
                if abs(future_x - our_x) < (player['width'] + bw) * 0.5 + 2:
                    earliest = min(earliest, frames)
                    break
        return earliest

    def act(self, observation):
        self.tick += 1
        objects = observation.get('objects', [])
        player = next((o for o in objects if o['category'] == 'Player'), None)
        if player is None:
            self.previous = None
            self.target = None
            self.climbing = False
            self.jump = None
            self.runup = None
            self.bombs = []
            self.last_action = 0
            return 0
        bonus_obj = next((o for o in objects if o['category'] == 'BonusPoints'), None)
        bonus = bonus_obj.get('value') if bonus_obj else None
        if isinstance(bonus, (int, float)):
            if self.last_bonus is not None and bonus > self.last_bonus + 100:
                self.best_y = player['y']
                self.no_progress = 0
                self.floor_age = 0
                self.bad_targets = {}
                self.target = None
            self.last_bonus = bonus
        floors, platforms, ladders = self._geometry(objects)
        bombs = self._bombs(objects)
        px = self._center(player)
        foot = player['y'] + player['height']
        dx = dy = 0.0
        if self.previous is not None:
            dx = player['x'] - self.previous[0]
            dy = player['y'] - self.previous[1]
            if abs(dx) > 25 or abs(dy) > 45:
                self.target = None
                self.target_floor = None
                self.climbing = False
                self.jump = None
                self.runup = None
                self.align_age = 0
                self.still = 0
                self.best_y = player['y']
                self.no_progress = 0
                self.floor_age = 0
                dx = dy = 0
        if abs(dx) + abs(dy) < 0.2:
            self.still += 1
        else:
            self.still = 0
        if self.last_action in (3, 4) and abs(dx) > 0.1 and abs(dy) < 0.1:
            self.walk_speed = self.walk_speed * 0.8 + min(3.0, abs(dx) / 4) * 0.2
        if not floors:
            return self._send(2, player)
        row = min(floors, key=lambda y: abs(y - (foot + self.ground_offset)))
        if (self.last_action in (0, 3, 4) and abs(dy) < 0.1 and self.jump is None
                and abs(row - foot) <= 15):
            offset = row - foot
            if self.offset_samples == 0:
                self.ground_offset = offset
            else:
                self.ground_offset = self.ground_offset * 0.9 + offset * 0.1
            self.offset_samples += 1
        grounded = abs(row - foot - self.ground_offset) <= 3 and abs(dy) < 1
        if player['y'] < self.best_y - 2:
            self.best_y = player['y']
            self.no_progress = 0
        else:
            self.no_progress += 1
        if self.jump is not None:
            jump = self.jump
            age = self.tick - jump['tick']
            if dy < -0.5:
                jump['rose'] = True
            if (jump['rose'] and dy > 0.5
                    and foot >= jump['foot'] - max(4, dy * 1.2)):
                jump['release'] = True
            finished = (age >= 3 and grounded and
                        (jump['rose'] or age > 7))
            if finished:
                span = abs(px - jump['x'])
                if jump['rose'] and span > 8 and abs(row - jump['row']) < 8:
                    self.jump_span = max(16, min(60, 0.65 * self.jump_span + 0.35 * span))
                    self.jump_samples += 1
                self.jump = None
            elif age > 18 or (age > 3 and not jump['rose'] and abs(dy) < 0.1):
                self.jump = None
            else:
                if not jump.get('release', False):
                    return self._send(1, player)
                return self._send(3 if jump['direction'] > 0 else 4 if jump['direction'] < 0 else 0, player)
        if self.climbing:
            self.climb_age += 1
            if dy < -0.1:
                self.climb_still = 0
                return self._send(2, player)
            self.climb_still += 1
            if self.climb_still < 3 and self.climb_age < 60:
                return self._send(2, player)
            self.climbing = False
            self.target = None
            self.align_age = 0
        elif self.last_action == 2 and dy < -0.1:
            if self.target is not None:
                offset = px - self.target[0]
                if abs(offset) <= 16:
                    self.ladder_offset = offset
            self.climbing = True
            self.climb_still = 0
            self.climb_age = 0
            return self._send(2, player)
        if self.runup is not None:
            run = self.runup
            if (run['row'] != row or self.tick >= run['until']
                    or (px - run['goal']) * run['direction'] <= 0):
                self.runup = None
            else:
                return self._send(4 if run['direction'] > 0 else 3, player)
        princess_obj = next((o for o in objects if o['category'] == 'Princess'), None)
        princess = self._center(princess_obj) if princess_obj else 80.0
        if self.target_floor != row:
            self.target = None
            self.target_floor = row
            self.align_age = 0
            self.align_trial = 0
            self.floor_age = 0
        else:
            self.floor_age += 1
        if self.floor_age > 180 and self.target is not None:
            self.bad_targets[(row, self.target[0])] = self.tick + 300
            self.target = None
            self.floor_age = 0
            self.align_trial = 0
        if self.target is None:
            self.target = self._choose_ladder(row, px, floors, platforms, ladders, princess)
            if self.target is None and row != floors[0]:
                # If a renderer anchor puts the feet between rows, also consider
                # ladders ending in the immediate vicinity of those feet.
                nearby = [l for l in ladders if l[1] < foot - 12
                          and abs(l[2] - foot) <= 22]
                if nearby:
                    item = min(nearby, key=lambda l: abs(l[0] - px) + 2 * abs(l[2] - foot))
                    self.target = item + (item[1],)
        if self.target is None:
            # Once above the final ladder, walk to the captive.
            target_x = princess
            if abs(target_x - px) <= 4:
                return self._send(2, player)
        else:
            # A small alignment search compensates for sprite/rung anchor offsets.
            offsets = (0, -2, 2, -4, 4, -6, 6, -8, 8, -10, 10, -12, 12)
            base = self.ladder_offset if self.ladder_offset is not None else 0
            target_x = self.target[0] + base + offsets[self.align_trial % len(offsets)]
        delta = target_x - px
        direction = 1 if delta > 0 else -1
        tolerance = max(2.0, self.walk_speed * 2.1)
        if self.target is not None and abs(delta) <= tolerance:
            self.align_age += 1
            if self.align_age >= 3:
                self.align_trial += 1
                self.align_age = 0
                if self.align_trial >= len(offsets):
                    self.bad_targets[(row, self.target[0])] = self.tick + 300
                    self.target = None
                    self.align_trial = 0
            # A bomb about to strike at the ladder foot merits a standing jump.
            if grounded and self.tick - self.fire_tick > 8 and self._danger(player, 0, bombs) <= 12:
                self.jump = {'tick': self.tick, 'x': px, 'row': row, 'foot': foot, 'rose': False,
                             'direction': self.last_direction if abs(dx) > 0.5 else 0}
                self.fire_tick = self.tick
                return self._send(1, player)
            return self._send(2, player)
        self.align_age = 0
        action = 3 if direction > 0 else 4
        speed = direction * self.walk_speed
        hole = False
        runway = 1000
        gap_width = 0
        support = None
        intervals = platforms.get(row, [])
        for i, (left, right) in enumerate(intervals):
            if left - 2 <= px <= right + 2:
                support = (left, right)
                if direction > 0 and i + 1 < len(intervals) and target_x > right:
                    runway = right - px
                    gap_width = intervals[i + 1][0] - right
                elif direction < 0 and i > 0 and target_x < left:
                    runway = px - left
                    gap_width = left - intervals[i - 1][1]
                break
        launch = max(3.0, self.walk_speed * 5)
        if self.jump_samples:
            launch = max(self.walk_speed * 3 + 1,
                         min(launch, self.jump_span - gap_width - 5))
        hole = -1 <= runway <= launch
        danger = self._danger(player, speed, bombs)
        can_fire = self.tick - self.fire_tick > 7
        moving_correctly = dx * direction > 0.1 and self.last_action in (3, 4)
        if grounded and hole and not moving_correctly and danger > 4:
            # Build horizontal momentum on solid ground before pressing FIRE.
            goal = px - direction * max(9, self.walk_speed * 9)
            if support is not None:
                goal = max(support[0] + 4, min(support[1] - 4, goal))
            if (px - goal) * direction > self.walk_speed * 3:
                self.runup = {'direction': direction, 'row': row, 'goal': goal,
                              'until': self.tick + 10}
                return self._send(4 if direction > 0 else 3, player)
        if grounded and hole and not can_fire:
            return self._send(0, player)
        if grounded and can_fire and (hole or danger <= 16):
            if moving_correctly or danger <= 4:
                self.jump = {'tick': self.tick, 'x': px, 'row': row,
                             'foot': foot, 'direction': direction if moving_correctly else 0,
                             'rose': False}
                self.fire_tick = self.tick
                return self._send(1, player)
        # Escape a geometric dead end by reconsidering the route and alignment.
        if self.still > 20:
            self.target = None
            self.align_trial += 1
            self.still = 0
            return self._send(2, player)
        return self._send(action, player)
