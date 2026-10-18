"""Observation-driven navigation for King Kong."""

class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.t = 0
        self.prev = None
        self.previous_bombs = []
        self.last_action = 0
        self.walk_speed = 2.0
        self.climb_speed = 2.0
        self.bias = 0.0
        self.floor = None
        self.still = 0
        self.flight = None
        self.climb = None
        self.target = None
        self.target_age = 0
        self.ladder_offset = 0.0
        self.jump_time = 8.0
        self.jump_apex = 4.0
        self.jump_rise = 17.0
        self.geometry = None
        self.rows = []
        self.segments = {}
        self.links = []
        self.absent = 0
        self.progress_t = 0
        self.score = None
        self.stalled = 0
        self.avoid_ladders = {}

    def _geometry(self, platforms, ladders):
        key = tuple(sorted((o['x'], o['y'], o['width'], o['height'])
                           for o in platforms + ladders))
        if key == self.geometry:
            return
        self.geometry = key
        self.rows = sorted(set(o['y'] for o in platforms if o['width'] > 0))
        self.segments = {y: [] for y in self.rows}
        for o in platforms:
            if o['y'] in self.segments:
                self.segments[o['y']].append((o['x'], o['x'] + o['width']))
        for y in self.rows:
            runs = []
            for a, b in sorted(self.segments[y]):
                if runs and a <= runs[-1][1] + 1:
                    runs[-1] = (runs[-1][0], max(b, runs[-1][1]))
                else:
                    runs.append((a, b))
            self.segments[y] = runs
        self.links = []
        for o in ladders:
            if not self.rows:
                continue
            y0, y1 = o['y'], o['y'] + o['height']
            top = min(self.rows, key=lambda y: abs(y - y0))
            bottom = min(self.rows, key=lambda y: abs(y - y1))
            if top == bottom:
                above = [y for y in self.rows if y < (y0+y1)/2]
                below = [y for y in self.rows if y > (y0+y1)/2]
                if not above or not below:
                    continue
                top, bottom = max(above), min(below)
            if top > bottom:
                top, bottom = bottom, top
            self.links.append((top, bottom, o['x'] + o['width']/2))
        self.target = None

    def _supported(self, floor, x, margin=0):
        return any(a-margin <= x <= b+margin
                   for a, b in self.segments.get(floor, ()))

    def _gap(self, floor, x, goal):
        direction = 1 if goal > x else -1
        runs = self.segments.get(floor, ())
        for a, b in runs:
            if a-1 <= x <= b+1:
                if direction > 0 and goal > b:
                    after = [c for c, d in runs if c > b]
                    if after:
                        return b-x, min(after)-b
                if direction < 0 and goal < a:
                    before = [d for c, d in runs if d < a]
                    if before:
                        return x-a, a-max(before)
        return None

    def _route(self, floor, x):
        cache = {}
        def remaining(y, at):
            key = (y, at)
            if key in cache:
                return cache[key]
            above = [z for z in self.links if z[1] == y and z[0] < y]
            if not above:
                answer = 0 if y == self.rows[0] else 250
            else:
                answer = min(abs(at-c) + .4*(b-a) + remaining(a, c)
                             + (40 if self._gap(y, at, c) else 0)
                             for a, b, c in above)
            cache[key] = answer
            return answer
        choices = [z for z in self.links if z[1] == floor and z[0] < floor]
        if not choices:
            return None
        def cost(z):
            a, b, c = z
            gap = self._gap(floor, x, c)
            return (abs(x-c) + remaining(a, c) + (40 if gap else 0)
                    + self.avoid_ladders.get(z, 0))
        return min(choices, key=cost)

    def _bombs(self, objects):
        bombs = []
        used = set()
        for o in objects:
            cat = o['category']
            if cat not in ('Bomb', 'MagicBomb'):
                continue
            x = o['x'] + o['width']/2
            y = o['y'] + o['height']/2
            matches = [(abs(x-p[0]) + 1.4*abs(y-p[1]), i, p)
                       for i, p in enumerate(self.previous_bombs)
                       if i not in used and p[6] == cat]
            vx, vy = 0.0, 0.0
            if matches:
                distance, i, p = min(matches)
                if distance < 24:
                    used.add(i)
                    vx, vy = x-p[0], y-p[1]
            bombs.append((x, y, vx, vy, o['width']/2,
                          o['height']/2, cat))
        self.previous_bombs = bombs
        return bombs

    def _hazard(self, p, bombs, direction):
        x, foot, width, height = p
        speed = direction*self.walk_speed
        best = None
        for bx, by, vx, vy, bw, bh, cat in bombs:
            if by+bh < foot-height+2 or by-bh > foot+4:
                continue
            d = bx-x
            relative = speed-vx
            closing = d*relative > 0
            edge = abs(d) - width/2 - bw
            if edge > 42 or edge < -width:
                continue
            if abs(d) > width/2+bw+4 and not closing:
                continue
            tcontact = max(0.0, abs(d)/max(.5, abs(relative)))
            # Nominal widths exaggerate the collision overlap. Time the
            # centers' crossing to the measured apex of the jump.
            if tcontact > self.jump_apex + .8:
                continue
            if best is None or tcontact < best[0]:
                best = (tcontact, cat, bx, vx)
        return best

    def _emit(self, action, p):
        self.prev = p
        self.last_action = int(action)
        return int(action)

    def act(self, observation):
        self.t += 1
        objects = observation.get('objects', ())
        players = [o for o in objects if o.get('category') == 'Player']
        platforms = [o for o in objects if o.get('category') == 'Platform']
        ladders = [o for o in objects if o.get('category') == 'Ladder']
        self._geometry(platforms, ladders)
        bombs = self._bombs(objects)
        if not players or not self.rows:
            self.absent += 1
            if self.absent > 2:
                self.prev = None
                self.flight = None
                self.climb = None
                self.target = None
                self.floor = None
                if self.absent == 3:
                    self.progress_t = self.t
            self.last_action = 2
            return 2
        self.absent = 0
        scores = [o.get('value') for o in objects if o.get('category') == 'PlayerScore']
        if scores:
            if scores[0] != self.score:
                self.progress_t = self.t
                self.score = scores[0]
        o = players[0]
        x = o['x'] + o['width']/2
        foot = o['y'] + o['height']
        p = (x, foot, o['width'], o['height'])
        dx, dy = 0.0, 0.0
        if self.prev is not None:
            dx, dy = x-self.prev[0], foot-self.prev[1]
            if dy > 42 or abs(dx) > 50:
                self.floor = None
                self.target = None
                self.flight = None
                self.climb = None
                self.progress_t = self.t
            elif self.last_action in (3, 4) and .25 < abs(dx) < 8:
                self.walk_speed = .7*self.walk_speed + .3*abs(dx)
        self.still = self.still+1 if abs(dy) < .25 else 0
        near = min(self.rows, key=lambda y: abs(y-foot-self.bias))
        if self.floor not in self.rows:
            self.floor = near
            if self.prev is None and abs(near-foot) < 12:
                self.bias = near-foot
        if self.still >= 2 and self.flight is None and self.climb is None:
            if abs(near-foot) <= 10 and self._supported(near, x, 2):
                self.bias = near-foot
                if near != self.floor:
                    self.floor = near
                    self.target = None
                    self.progress_t = self.t
        surface_foot = foot+self.bias
        rescue = self.t-self.progress_t > 220
        if rescue and self.climb is not None and not self.climb['moving']:
            self.climb = None

        if self.flight is not None:
            f = self.flight
            f['age'] += 1
            if f['foot']-foot > f['rise']:
                f['rise'] = f['foot']-foot
                f['peak_age'] = f['age']
            landed = f['age'] >= 3 and dy >= 0 and surface_foot >= f['floor']-2
            boosted = (self.still >= 2 and near < f['floor']-10
                       and abs(near-surface_foot) <= 5)
            if landed or boosted or f['age'] > 26:
                if landed and f['rise'] > 3 and f['age'] < 20:
                    self.jump_time = .7*self.jump_time+.3*f['age']
                    self.jump_apex = .7*self.jump_apex+.3*f['peak_age']
                    self.jump_rise = .7*self.jump_rise+.3*f['rise']
                self.flight = None
                if boosted:
                    self.floor = near
                    self.target = None
                    self.progress_t = self.t
                elif abs(near-surface_foot) < 8:
                    self.floor = near
            else:
                if f['age'] <= 2 and f['rise'] < 2:
                    return self._emit(1, p)
                return self._emit(3 if f['direction'] > 0 else 4 if f['direction'] < 0 else 0, p)

        if self.climb is not None:
            c = self.climb
            c['age'] += 1
            c['idle'] = c['idle']+1 if abs(dy) < .25 else 0
            if abs(dy) > .25 and dy < 0:
                c['moving'] = True
                if -dy < 10:
                    self.climb_speed = .7*self.climb_speed+.3*(-dy)
                self.ladder_offset = .8*self.ladder_offset+.2*(x-c['x'])
            arrived = (c['moving'] and c['idle'] >= 2
                       and foot < c['start']-4)
            if arrived or (surface_foot < c['top']-3 and c['age'] > 2):
                self.floor = c['top']
                if arrived and abs(c['top']-foot) < 14:
                    self.bias = c['top']-foot
                self.climb = None
                self.target = None
                self.still = 0
                self.progress_t = self.t
            elif c['age'] > 7 and not c['moving']:
                self.climb = None
                self.target_age += 1
                offsets = (0, -2, 2, -4, 4, -6, 6, -8, 8, -12, 12)
                adjustment = offsets[self.target_age % len(offsets)]
                self.ladder_offset = adjustment
                if self.target_age >= len(offsets):
                    self.avoid_ladders[self.target] = self.avoid_ladders.get(self.target, 0)+100
                    self.target = None
            elif c['age'] > 65:
                self.climb = None
                self.target = None
            else:
                return self._emit(2, p)

        if self.target is None or self.target[1] != self.floor:
            self.target = self._route(self.floor, x)
            self.target_age = 0
        if self.target is not None:
            top, bottom, ladder_x = self.target
            goal = ladder_x+self.ladder_offset
        else:
            princesses = [o for o in objects if o.get('category') == 'Princess']
            goal = (princesses[0]['x']+princesses[0]['width']/2
                    if princesses else 80)
        delta = goal-x
        tolerance = max(1.5, .55*self.walk_speed)
        direction = 1 if delta > tolerance else -1 if delta < -tolerance else 0
        if rescue:
            direction = 0

        hazard = self._hazard(p, bombs, direction)
        gap = self._gap(self.floor, x, goal) if direction else None
        jump_range = self.walk_speed*self.jump_time
        gap_lead = (min(5.0, max(1.0, (jump_range-gap[1])*.4))
                    + self.walk_speed*.5) if gap else 0
        gap_urgent = gap is not None and gap[0] <= gap_lead
        if (hazard is not None or gap_urgent) and self.floor != self.rows[0]:
            intended = 3 if direction > 0 else 4 if direction < 0 else 0
            if direction and self.last_action != intended and abs(dx) < .25:
                if not gap_urgent or gap[0] > self.walk_speed+1:
                    return self._emit(intended, p)
            if direction == 0 and abs(dx) > .25 and hazard is not None and hazard[0] > 2:
                return self._emit(0, p)
            self.flight = {'age': 0, 'foot': foot, 'floor': self.floor,
                           'direction': direction, 'rise': 0.0, 'peak_age': 0}
            return self._emit(1, p)
        if direction == 0 and self.target is not None and not rescue:
            # Delay a climb if a bomb will cross its top at our arrival.
            travel = max(1.0, (surface_foot-top)/max(.5, self.climb_speed))
            unsafe = any(abs(by+bh-top) < 7 and abs(bx+vx*travel-ladder_x) < 12
                         for bx, by, vx, vy, bw, bh, cat in bombs)
            if unsafe:
                return self._emit(0, p)
            self.climb = {'top': top, 'x': ladder_x, 'age': 0, 'moving': False,
                          'idle': 0, 'start': foot}
            return self._emit(2, p)
        if direction:
            return self._emit(3 if direction > 0 else 4, p)
        return self._emit(2 if self.floor == self.rows[0] else 0, p)
