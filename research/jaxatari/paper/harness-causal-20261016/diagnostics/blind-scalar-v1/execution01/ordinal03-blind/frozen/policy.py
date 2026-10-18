"""Object based climbing, running jumps, and bomb avoidance for King Kong."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.t = 0
        self.previous = None
        self.last_action = 0
        self.walk_step = 4.0
        self.walk_samples = 0
        self.foot_offset = 0.0
        self.offset_samples = 0
        self.jump_range = 24.0
        self.jump_peak = 12.0
        self.jump_samples = 0
        self.last_fire = -100
        self.flight = None
        self.climb = None
        self.climb_speed = 1.0
        self.climb_samples = 0
        self.climb_wait = None
        self.target = None
        self.ladder_bias = 0.0
        self.align_failures = {}
        self.vertical_still = 0
        self.horizontal_still = 0
        self.tracks = []
        self.floor_velocities = {}
        self.geometry = None
        self.floors = []
        self.ladders = []
        self.missing = 0
        self.calibrated = False
        self.pending_jump = False
        self.last_score = None

    @staticmethod
    def _sign(x):
        return 1 if x > 0 else (-1 if x < 0 else 0)

    @staticmethod
    def _inside(x, segments, margin=0.0):
        return any(a + margin <= x <= b - margin for a, b in segments)

    def _emit(self, action):
        self.last_action = int(action)
        return int(action)

    def _read_geometry(self, objects):
        platforms = sorted((o['x'], o['y'], o['width'], o['height'])
                           for o in objects if o['category'] == 'Platform'
                           and o['width'] > 0 and o['height'] > 0)
        raw_ladders = sorted((o['x'], o['y'], o['width'], o['height'])
                             for o in objects if o['category'] == 'Ladder'
                             and o['width'] > 0 and o['height'] > 0)
        signature = (tuple(platforms), tuple(raw_ladders))
        if not platforms or signature == self.geometry:
            return
        self.geometry = signature
        self.target = None
        self.climb = None
        self.climb_wait = None
        self.flight = None
        self.pending_jump = False
        rows = []
        for x, y, w, h in sorted(platforms, key=lambda a: a[1]):
            if rows and abs(y - rows[-1]['y']) <= 3:
                rows[-1]['segments'].append((float(x), float(x + w)))
            else:
                rows.append({'y': float(y), 'segments': [(float(x), float(x + w))]})
        for row in rows:
            merged = []
            for a, b in sorted(row['segments']):
                if merged and a <= merged[-1][1]:
                    merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
                else:
                    merged.append((a, b))
            row['segments'] = merged
        self.floors = rows

        # Usually each ladder is one box. Join individual rung boxes as well.
        groups = []
        for x, y, w, h in sorted(raw_ladders, key=lambda a: (a[0], a[1])):
            cx = x + w / 2.0
            found = None
            for group in groups:
                if abs(group[0] - cx) <= 2 and y <= group[2] + 7 and y + h >= group[1] - 7:
                    found = group
                    break
            if found is None:
                groups.append([cx, float(y), float(y + h), float(w)])
            else:
                found[1] = min(found[1], y)
                found[2] = max(found[2], y + h)
                found[3] = max(found[3], w)
        ladders = []
        for cx, top, bottom, width in groups:
            if len(rows) < 2:
                continue
            upper = min(range(len(rows)), key=lambda i: abs(rows[i]['y'] - top))
            lower = min(range(len(rows)), key=lambda i: abs(rows[i]['y'] - bottom))
            if upper == lower:
                middle = (top + bottom) / 2.0
                above = [i for i, r in enumerate(rows) if r['y'] < middle]
                below = [i for i, r in enumerate(rows) if r['y'] > middle]
                if not above or not below:
                    continue
                upper, lower = above[-1], below[0]
                if bottom - top < (rows[lower]['y'] - rows[upper]['y']) * 0.25:
                    continue
            for lo in range(upper + 1, lower + 1):
                ladders.append((lo - 1, lo, cx, width))
        self.ladders = list(dict.fromkeys(ladders))
        self.floor_velocities = {}

    def _floor(self, foot):
        if not self.floors:
            return None
        return min(range(len(self.floors)),
                   key=lambda i: abs(self.floors[i]['y'] - foot - self.foot_offset))

    def _gap_cost(self, floor, x, target):
        lo, hi = sorted((x, target))
        segments = self.floors[floor]['segments']
        cost = abs(target - x)
        for left, right in zip(segments, segments[1:]):
            a, b = left[1], right[0]
            if lo < b and hi > a:
                cost += 18.0 + 2.0 * (b - a)
        return cost

    def _choose_target(self, floor, x, goal_x):
        if floor == 0:
            segments = self.floors[0]['segments']
            if not self._inside(goal_x, segments, 1):
                goal_x = min((max(a + 2, min(b - 2, goal_x)) for a, b in segments),
                             key=lambda p: abs(p - goal_x))
            return (None, goal_x)
        if self.target is not None and self.target[1] == floor and self.target in self.ladders:
            return (self.target, self.target[2])
        memo = {}

        def remaining(f, at):
            key = (f, at)
            if key in memo:
                return memo[key]
            if f == 0:
                value = self._gap_cost(0, at, goal_x)
            else:
                choices = [e for e in self.ladders if e[1] == f]
                if choices:
                    value = min(self._gap_cost(f, at, e[2])
                                + 1.4 * (self.floors[f]['y'] - self.floors[e[0]]['y'])
                                + remaining(e[0], e[2]) for e in choices)
                else:
                    value = 300.0 + 40.0 * f
            memo[key] = value
            return value

        choices = [e for e in self.ladders if e[1] == floor]
        if choices:
            edge = min(choices, key=lambda e: self._gap_cost(floor, x, e[2])
                       + 1.4 * (self.floors[floor]['y'] - self.floors[e[0]]['y'])
                       + remaining(e[0], e[2]))
            self.target = edge
            return (edge, edge[2])
        # A partially exposed ladder may not have both endpoints on a floor.
        candidates = [e for e in self.ladders if e[0] < floor]
        if candidates:
            edge = min(candidates, key=lambda e: 50 * abs(e[1] - floor) + abs(e[2] - x))
            return (edge, edge[2])
        return (None, goal_x)

    def _track_bombs(self, objects):
        old = self.tracks
        used = set()
        tracks = []
        for o in objects:
            if o['category'] not in ('Bomb', 'MagicBomb'):
                continue
            x = o['x'] + o['width'] / 2.0
            foot = o['y'] + o['height']
            candidates = [(abs(x - p['x']) + 1.8 * abs(foot - p['foot']), i)
                          for i, p in enumerate(old)
                          if i not in used and p['category'] == o['category']
                          and abs(x - p['x']) <= 20 and abs(foot - p['foot']) <= 20]
            vx = None
            vy = 0.0
            if candidates:
                _, i = min(candidates)
                used.add(i)
                p = old[i]
                vx = (x - p['x']) / 4.0
                vy = (foot - p['foot']) / 4.0
                if p['vx'] is not None and abs(vx - p['vx']) < 0.8:
                    vx = 0.65 * vx + 0.35 * p['vx']
            fi = self._floor(foot)
            if fi is not None and vx is not None and abs(vy) < 0.3 and 0.05 < abs(vx) < 3:
                self.floor_velocities[fi] = vx
            tracks.append({'x': x, 'foot': foot, 'y': o['y'], 'w': o['width'],
                           'h': o['height'], 'vx': vx, 'vy': vy, 'floor': fi,
                           'category': o['category']})
        self.tracks = tracks

    def _threat(self, x, foot, width, height, floor, direction):
        urgent = False
        contact = 1000.0
        player_v = direction * self.walk_step / 4.0
        for b in self.tracks:
            vertical = b['foot'] >= foot - height + 3 and b['y'] <= foot + 4
            on_floor = (floor is not None and b['floor'] == floor
                        and abs(b['foot'] - foot) <= 10)
            if not (vertical or on_floor):
                continue
            delta = b['x'] - x
            vx = b['vx']
            if vx is None:
                vx = self.floor_velocities.get(floor)
            if vx is None:
                vx = -self._sign(delta) * max(0.5, self.walk_step / 8.0)
            closing = -(vx - player_v) * self._sign(delta)
            radius = (width + b['w']) / 2.0 + 2.0
            distance = abs(delta)
            if closing <= 0.05 and distance > radius + 1:
                continue
            lead = radius + max(0.0, closing) * max(4.0, self.jump_peak * 0.55)
            lead = max(radius + 4.0, min(34.0, lead))
            if distance <= lead:
                urgent = True
                contact = min(contact, max(0.0, distance - radius) / max(0.2, closing))
        return urgent, contact

    def _start_jump(self, x, foot, floor, direction, reason):
        self.flight = {'start': self.t, 'x': x, 'foot': foot, 'floor': floor,
                       'direction': direction, 'reason': reason, 'air': False,
                       'minimum': foot, 'peak': 0, 'needs_motion': False}
        self.last_fire = self.t
        self.pending_jump = False
        self.climb_wait = None
        return self._emit(1)

    def _clear_ladder_exit(self, edge, x, foot, width, height):
        upper = edge[0]
        upper_y = self.floors[upper]['y']
        arrival = max(0.0, foot + self.foot_offset - upper_y) / max(0.25, self.climb_speed)
        beginning = max(0.0, arrival - min(12.0, height / max(0.25, self.climb_speed)))
        end = arrival + 5.0
        for b in self.tracks:
            if b['floor'] != upper or abs(b['foot'] - upper_y) > 10:
                continue
            vx = b['vx']
            if vx is None:
                vx = self.floor_velocities.get(upper)
            if vx is None:
                vx = -self._sign(b['x'] - x) * 0.5
            a, z = b['x'] + vx * beginning, b['x'] + vx * end
            radius = (width + b['w']) / 2.0 + 3.0
            if min(a, z) - radius <= x <= max(a, z) + radius:
                return False
        return True

    def _in_flight(self, x, foot, dx, dy, floor):
        f = self.flight
        age = self.t - f['start']
        if foot < f['minimum'] - 0.3:
            f['minimum'] = foot
            f['peak'] = age * 4
        if abs(foot - f['foot']) > 1.5:
            f['air'] = True
        supported = (floor is not None
                     and abs(foot + self.foot_offset - self.floors[floor]['y']) <= 4
                     and self._inside(x, self.floors[floor]['segments'], 0))
        landed = (f['air'] and age >= 2 and dy >= -0.3
                  and foot >= f['foot'] - 1.5 and supported)
        elevated_landing = (f['air'] and age >= 2 and supported and foot < f['foot'] - 5
                            and (self.vertical_still >= 2
                                 or (f.get('boosted', False) and self.vertical_still >= 1)))
        if landed or elevated_landing or age >= 24 or (not f['air'] and age >= 3):
            if (landed and floor == f['floor'] and f['foot'] - f['minimum'] >= 3
                    and 2 <= age <= 18):
                distance = abs(x - f['x'])
                if f['direction'] and 6 <= distance <= 70:
                    self.jump_range = (distance if self.jump_samples == 0 else
                                       0.65 * self.jump_range + 0.35 * distance)
                    self.jump_samples += 1
                if 4 <= f['peak'] <= 28:
                    self.jump_peak = 0.5 * self.jump_peak + 0.5 * f['peak']
                self.calibrated = True
            self.flight = None
            self.target = None
            return None
        # Most native running jumps retain their launch velocity. If movement
        # instead responds to the held direction, discover that during flight.
        if f['direction'] and age >= 2 and abs(dx) < 0.2 and foot < f['foot'] - 3:
            f['needs_motion'] = True
        if f['direction'] and (f['needs_motion'] or foot > f['foot'] + 3):
            return self._emit(3 if f['direction'] > 0 else 4)
        return self._emit(0)

    def _continue_climb(self, x, foot, dy, floor):
        c = self.climb
        age = self.t - c['start']
        if foot < c['lowest'] - 0.5:
            c['lowest'] = foot
            c['progress'] = self.t
        if foot < c['foot'] - 1.5:
            c['moving'] = True
        if c['moving']:
            upper_y = self.floors[c['edge'][0]]['y'] - self.foot_offset
            if -10 <= dy < -0.4 and foot > upper_y + 3:
                speed = -dy / 4.0
                self.climb_speed = (speed if self.climb_samples == 0 else
                                    0.8 * self.climb_speed + 0.2 * speed)
                self.climb_samples += 1
            rise = c['foot'] - foot
            if (self.vertical_still >= 1 and foot <= upper_y + 4) or (
                    self.vertical_still >= 3 and rise > 8):
                if c['attempt']:
                    self.ladder_bias = max(-6.0, min(6.0, c['launch_x'] - c['edge'][2]))
                self.align_failures.pop(c['edge'], None)
                self.climb = None
                self.target = None
                return None
            if self.t - c['progress'] > 18 or age > 160:
                self.climb = None
                self.target = None
                return None
            return self._emit(2)
        if age < 3:
            return self._emit(2)
        key = c['edge']
        self.align_failures[key] = self.align_failures.get(key, 0) + 1
        self.climb = None
        return None

    def _next_gap(self, floor, x, target, direction):
        segments = self.floors[floor]['segments']
        gaps = []
        for left, right in zip(segments, segments[1:]):
            a, b = left[1], right[0]
            if direction > 0 and x < b and target > a:
                gaps.append((a - x, b - a, a, b))
            elif direction < 0 and x > a and target < b:
                gaps.append((x - b, b - a, a, b))
        return min(gaps) if gaps else None

    def act(self, observation):
        self.t += 1
        objects = observation.get('objects', [])
        self._read_geometry(objects)
        score = next((o.get('value') for o in objects if o['category'] == 'PlayerScore'), None)
        if score is not None:
            if self.last_score is not None and self.flight is not None:
                gain = (score - self.last_score) % 10000
                if gain in (125, 150, 250, 275, 375):
                    self.flight['boosted'] = True
            self.last_score = score
        players = [o for o in objects if o['category'] == 'Player']
        self._track_bombs(objects)
        if not players:
            self.missing += 1
            self.previous = None
            self.flight = None
            self.climb = None
            self.climb_wait = None
            self.target = None
            self.pending_jump = False
            self.vertical_still = 0
            self.horizontal_still = 0
            return self._emit(1 if self.missing % 48 == 0 else 2)
        self.missing = 0
        p = players[0]
        x, foot = p['x'] + p['width'] / 2.0, p['y'] + p['height']
        dx, dy = (0.0, 0.0) if self.previous is None else (x - self.previous[0], foot - self.previous[1])
        old_action = self.last_action
        self.previous = (x, foot)
        self.vertical_still = self.vertical_still + 1 if abs(dy) < 0.4 else 0
        self.horizontal_still = self.horizontal_still + 1 if abs(dx) < 0.4 and abs(dy) < 0.4 else 0
        if abs(dx) > 55 or dy > 38:
            self.flight = None
            self.climb = None
            self.climb_wait = None
            self.target = None
            self.pending_jump = False
        floor = self._floor(foot)
        if (self.previous is not None and not self.flight and not self.climb
                and abs(dy) < 0.4 and old_action in (3, 4) and 0.3 <= abs(dx) <= 10):
            self.walk_step = (abs(dx) if self.walk_samples == 0 else
                              0.75 * self.walk_step + 0.25 * abs(dx))
            self.walk_samples += 1
            if self.jump_samples == 0:
                self.jump_range = 6.0 * self.walk_step
        if (floor is not None and not self.flight and not self.climb
                and self.vertical_still >= 2 and old_action in (0, 3, 4)
                and self._inside(x, self.floors[floor]['segments'], 1)):
            offset = self.floors[floor]['y'] - foot
            spacing = min((abs(r['y'] - self.floors[floor]['y'])
                           for i, r in enumerate(self.floors) if i != floor), default=28)
            if abs(offset) <= min(10, spacing * 0.42):
                self.foot_offset = (offset if self.offset_samples == 0 else
                                    0.85 * self.foot_offset + 0.15 * offset)
                self.offset_samples += 1
        if self.flight is not None:
            action = self._in_flight(x, foot, dx, dy, floor)
            if action is not None:
                return action
            floor = self._floor(foot)
        if self.climb is not None:
            action = self._continue_climb(x, foot, dy, floor)
            if action is not None:
                return action
            floor = self._floor(foot)
        if (floor is not None and abs(foot + self.foot_offset - self.floors[floor]['y']) > 5
                and any(abs(x - e[2]) <= max(4, e[3] / 2.0 + 1)
                        and self.floors[e[0]]['y'] - 4 <= foot + self.foot_offset
                        <= self.floors[e[1]]['y'] + 4 for e in self.ladders)):
            return self._emit(2)
        if floor is None:
            # Retain useful behavior if static objects are temporarily absent.
            ladders = [o for o in objects if o['category'] == 'Ladder' and o['y'] < foot]
            if not ladders:
                return self._emit(2)
            l = min(ladders, key=lambda o: abs(o['x'] + o['width'] / 2 - x)
                    + abs(o['y'] + o['height'] - foot))
            target_x = l['x'] + l['width'] / 2.0
            return self._emit(2 if abs(target_x - x) <= 2.5 else (3 if target_x > x else 4))
        princess = next((o for o in objects if o['category'] == 'Princess'), None)
        goal_x = princess['x'] + princess['width'] / 2.0 if princess else 80.0
        edge, target_x = self._choose_target(floor, x, goal_x)
        if edge is None and floor > 0:
            raw = [o for o in objects if o['category'] == 'Ladder'
                   and o['y'] < foot - 5 and abs(o['y'] + o['height'] - foot) < 14]
            if raw:
                l = min(raw, key=lambda o: abs(o['x'] + o['width'] / 2.0 - x))
                upper = min(range(floor), key=lambda i: abs(self.floors[i]['y'] - l['y']))
                edge = (upper, floor, l['x'] + l['width'] / 2.0, l['width'])
                target_x = edge[2]
        attempt = 0
        if edge is not None:
            attempt = self.align_failures.get(edge, 0)
            shifts = (0.0, -3.0, 3.0, -6.0, 6.0, -9.0, 9.0)
            target_x += max(-8.0, min(8.0, self.ladder_bias + shifts[attempt % len(shifts)]))
        tolerance = max(1.2, min(3.0, max(self.walk_step, abs(dx)) / 2.0 + 0.2))
        delta = target_x - x
        aligned = abs(delta) <= tolerance
        direction = self._sign(delta) if not aligned else 0
        urgent, contact = self._threat(x, foot, p['width'], p['height'], floor, direction)
        can_jump = floor != 0 and self.t - self.last_fire >= 3
        running = (1 if old_action == 3 else (-1 if old_action == 4 else 0))
        exit_clear = True
        if aligned and edge is not None:
            exit_clear = self._clear_ladder_exit(edge, x, foot, p['width'], p['height'])
            if not exit_clear:
                if self.climb_wait is None or self.climb_wait[0] != edge:
                    self.climb_wait = (edge, self.t)
                if self.t - self.climb_wait[1] >= 12:
                    exit_clear = True
        else:
            self.climb_wait = None

        if self.pending_jump and can_jump:
            return self._start_jump(x, foot, floor, 0, 'bomb')
        if urgent and can_jump and not (aligned and edge is not None and contact > 5 and exit_clear):
            landing_x = x + running * self.jump_range
            safe = self._inside(landing_x, self.floors[floor]['segments'], 3)
            if running and not safe and contact > 3:
                self.pending_jump = True
                return self._emit(0)
            return self._start_jump(x, foot, floor, running, 'bomb')

        if aligned:
            if edge is not None:
                if not exit_clear:
                    return self._emit(0)
                self.climb_wait = None
                self.climb = {'edge': edge, 'start': self.t, 'foot': foot,
                              'lowest': foot, 'progress': self.t, 'moving': False,
                              'attempt': attempt, 'launch_x': x}
            return self._emit(2)

        gap = self._next_gap(floor, x, target_x, direction)
        if gap is not None and can_jump:
            distance, width, a, b = gap
            trigger = max(self.walk_step + 0.5,
                          min(9.0, self.jump_range - width - 3.0))
            if distance <= trigger:
                if running == direction:
                    return self._start_jump(x, foot, floor, direction, 'gap')
                if distance <= self.walk_step + 1:
                    back = x - direction * self.walk_step
                    if self._inside(back, self.floors[floor]['segments'], 1):
                        return self._emit(4 if direction > 0 else 3)
                    return self._start_jump(x, foot, floor, running, 'gap')

        # One optional jump on a long clear runway estimates the native arc.
        if (not self.calibrated and can_jump and not urgent and running == direction
                and abs(dx) > 0.5 and abs(delta) > 42 and gap is None
                and not any(abs(b['x'] - x) < 80 and abs(b['foot'] - foot) < 40
                            for b in self.tracks)):
            far = x + direction * 64.0
            if any(a + 3 < min(x, far) and max(x, far) < b - 3
                   for a, b in self.floors[floor]['segments']):
                self.calibrated = True
                return self._start_jump(x, foot, floor, direction, 'calibration')

        # Horizontal input is ignored in the middle of a climb. Finish climbing
        # before trying to move sideways if an unobserved mode change occurred.
        if self.horizontal_still >= 6 and old_action in (3, 4):
            return self._emit(2)
        return self._emit(3 if direction > 0 else 4)
