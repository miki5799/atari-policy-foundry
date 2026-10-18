import math

_TAGS = {'player': 'Player', 'kong': 'Kong', 'princess': 'Princess', 'bomb': 'Bomb', 'magicbomb': 'MagicBomb', 'platform': 'Platform', 'ladder': 'Ladder', 'playerscore': 'PlayerScore', 'bonuspoints': 'BonusPoints', 'lives': 'Lives'}
_HUD = {'PlayerScore', 'BonusPoints', 'Lives'}
_DIMS = {'Player': (7, 16), 'Kong': (16, 22), 'Princess': (8, 14), 'Bomb': (6, 8), 'MagicBomb': (6, 8), 'Platform': (24, 2), 'Ladder': (4, 20)}


def _num(v):
    if isinstance(v, bool):
        return None
    try:
        z = float(v)
        return z if math.isfinite(z) else None
    except (ValueError, TypeError, OverflowError):
        return None


def _cat(v):
    if not isinstance(v, str):
        return None
    s = ''.join(c for c in v.lower() if c.isalnum()).rstrip('0123456789')
    return _TAGS.get(s) or _TAGS.get(s.rstrip('s'))


def _decode_box(v, defaults, xyxy=False):
    x = y = w = h = None
    if isinstance(v, dict):
        x = _num(v.get('x', v.get('left', v.get('x1', v.get('xmin')))))
        y = _num(v.get('y', v.get('top', v.get('y1', v.get('ymin')))))
        w = _num(v.get('w', v.get('width')))
        h = _num(v.get('h', v.get('height')))
        pos = v.get('xy', v.get('position', v.get('pos')))
        if isinstance(pos, (list, tuple)) and len(pos) >= 2:
            if x is None:
                x = _num(pos[0])
            if y is None:
                y = _num(pos[1])
        elif isinstance(pos, dict):
            if x is None:
                x = _num(pos.get('x'))
            if y is None:
                y = _num(pos.get('y'))
        size = v.get('wh', v.get('size', v.get('dimensions')))
        if isinstance(size, (list, tuple)) and len(size) >= 2:
            if w is None:
                w = _num(size[0])
            if h is None:
                h = _num(size[1])
        elif isinstance(size, dict):
            if w is None:
                w = _num(size.get('w', size.get('width')))
            if h is None:
                h = _num(size.get('h', size.get('height')))
        right = _num(v.get('right', v.get('x2', v.get('xmax'))))
        bottom = _num(v.get('bottom', v.get('y2', v.get('ymax'))))
        if w is None and right is not None and x is not None:
            w = right - x
        if h is None and bottom is not None and y is not None:
            h = bottom - y
    elif isinstance(v, (list, tuple)) and len(v) >= 2:
        x, y = _num(v[0]), _num(v[1])
        if len(v) >= 4:
            w, h = _num(v[2]), _num(v[3])
            if xyxy and None not in (x, y, w, h):
                w, h = w - x, h - y
    if x is None or y is None:
        return None
    if w is None:
        w = defaults[0]
    if h is None:
        h = defaults[1]
    if w < 0 or h < 0:
        return None
    return (x, y, w, h)


def _rect(v, cat):
    defaults = _DIMS.get(cat, (0, 0))
    if isinstance(v, dict):
        fmt = str(v.get('bbox_format', v.get('format', ''))).lower()
        for k in ('xywh', 'bbox', 'bounding_box', 'box', 'rect', 'bounds', 'xyxy'):
            if k in v:
                box = _decode_box(v[k], defaults, k == 'xyxy' or fmt in ('xyxy', 'ltrb'))
                if box is not None:
                    return box
    return _decode_box(v, defaults)


def _scan(obs):
    out = {v: [] for v in _TAGS.values()}
    budget = [8000]

    def visit(v, hint=None, depth=0):
        if depth > 14 or budget[0] <= 0:
            return
        budget[0] -= 1
        if isinstance(v, dict):
            cat = None
            for k in ('category', 'type', 'label', 'name', 'class', 'class_name', 'object_type'):
                q = v.get(k)
                if isinstance(q, dict):
                    q = q.get('name', q.get('label'))
                cat = _cat(q)
                if cat:
                    break
            cat = cat or hint
            if cat:
                box = _rect(v, cat)
                value = _num(v.get('value', v.get('score', v.get('count', v.get('number')))))
                if box is not None or (cat in _HUD and value is not None):
                    if box is None:
                        box = (0.0, 0.0, 0.0, 0.0)
                    if cat in _HUD or (box[2] > 0 and box[3] > 0):
                        out[cat].append(box + (value,))
                    return
            for k, item in v.items():
                if str(k).lower() in ('rgb', 'image', 'pixels', 'framebuffer', 'ram'):
                    continue
                if isinstance(item, (dict, list, tuple)) or _cat(k):
                    visit(item, _cat(k) or cat, depth + 1)
        elif isinstance(v, (list, tuple)):
            if hint:
                box = _rect(v, hint)
                if box is not None:
                    value = _num(v[4]) if len(v) > 4 else None
                    if hint in _HUD or (box[2] > 0 and box[3] > 0):
                        out[hint].append(box + (value,))
                    return
            if v and _cat(v[0]):
                visit(v[1:], _cat(v[0]), depth + 1)
                return
            for item in v:
                visit(item, hint, depth + 1)
        elif hint in _HUD and _num(v) is not None:
            out[hint].append((0.0, 0.0, 0.0, 0.0, _num(v)))
        elif not isinstance(v, (str, int, float, bool, bytes, type(None))):
            d = {}
            for k in ('category', 'xywh', 'xy', 'wh', 'bbox', 'x', 'y', 'w', 'h', 'width', 'height', 'position', 'size', 'value', 'objects', 'entities', 'observation', 'state'):
                try:
                    z = getattr(v, k, None)
                    if z is not None:
                        d[k] = z
                except Exception:
                    pass
            if not any(k in d for k in ('category',)):
                d['category'] = type(v).__name__
            if d:
                visit(d, hint, depth + 1)

    visit(obs)
    return out


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.t = 0
        self.last_action = 0
        self.prev = None
        self.previous_bombs = []
        self.geometry_key = None
        self.rows = []
        self.links = []
        self.route = None
        self.jump = None
        self.climbing = None
        self.pending = False
        self.last_floor = None
        self.aim = {}
        self.offset = 0.0
        self.offset_ready = False
        self.walk_speed = 0.8
        self.climb_speed = 0.7
        self.jump_range = 24.0
        self.last_fire = -100
        self.wait_key = None
        self.wait_count = 0
        self.life_visible = False
        self.bonus = None
        self.stuck = 0
        self.missing = 0

    def _clear_motion(self):
        self.route = None
        self.jump = None
        self.climbing = None
        self.pending = False
        self.last_floor = None
        self.wait_key = None
        self.wait_count = 0
        self.stuck = 0

    def act(self, observation):
        self.t += 1
        try:
            action = self._step(observation)
        except Exception:
            self.jump = None
            self.climbing = None
            self.pending = False
            action = 2
        if type(action) is not int or not 0 <= action <= 17:
            action = 0
        self.last_action = action
        return action

    def _geometry(self, platforms, ladders):
        ps = tuple(sorted(set(tuple(round(z, 2) for z in p[:4]) for p in platforms)))
        ls = tuple(sorted(set(tuple(round(z, 2) for z in p[:4]) for p in ladders)))
        key = (ps, ls)
        if key == self.geometry_key:
            return
        self.geometry_key = key
        self._clear_motion()
        rows = []
        for x, y, w, h in sorted(ps, key=lambda p: (p[1], p[0])):
            if w < 2 or h <= 0:
                continue
            if rows and abs(rows[-1]['y'] - y) <= 2.1:
                r = rows[-1]
                total = r['weight'] + w
                r['y'] = (r['y'] * r['weight'] + y * w) / total
                r['weight'] = total
                r['spans'].append((x, x + w))
            else:
                rows.append({'y': y, 'weight': w, 'spans': [(x, x + w)]})
        for r in rows:
            spans = []
            for a, b in sorted(r['spans']):
                if spans and a <= spans[-1][1] + 0.01:
                    spans[-1] = (spans[-1][0], max(b, spans[-1][1]))
                else:
                    spans.append((a, b))
            r['spans'] = spans
        self.rows = rows
        self.links = []
        if len(rows) < 2:
            return
        groups = []
        for x, y, w, h in sorted(ls, key=lambda p: (p[0] + p[2] / 2, p[1])):
            cx = x + w / 2
            matched = False
            for g in groups:
                if abs(g['x'] - cx) <= 2.5 and y <= g['b'] + 5 and y + h >= g['a'] - 5:
                    g['a'] = min(g['a'], y)
                    g['b'] = max(g['b'], y + h)
                    g['w'] = max(g['w'], w)
                    matched = True
                    break
            if not matched:
                groups.append({'x': cx, 'a': y, 'b': y + h, 'w': w})
        used = set()
        for g in groups:
            u = min(range(len(rows)), key=lambda i: abs(rows[i]['y'] - g['a']))
            d = min(range(len(rows)), key=lambda i: abs(rows[i]['y'] - g['b']))
            if u == d:
                mid = (g['a'] + g['b']) / 2
                above = [i for i, r in enumerate(rows) if r['y'] < mid - 1]
                below = [i for i, r in enumerate(rows) if r['y'] > mid + 1]
                if not above or not below:
                    continue
                u, d = above[-1], below[0]
            if u > d:
                u, d = d, u
            for i in range(u, d):
                lk = (round(g['x'], 2), i, i + 1)
                if lk in used:
                    continue
                used.add(lk)
                self.links.append({'u': i, 'd': i + 1, 'x': g['x'], 'w': g['w'], 'uy': rows[i]['y'], 'dy': rows[i + 1]['y'], 'key': lk})

    def _track_bombs(self, data):
        current = []
        for kind in ('Bomb', 'MagicBomb'):
            for x, y, w, h, value in data[kind]:
                current.append({'x': x, 'y': y, 'w': w, 'h': h, 'cx': x + w / 2, 'cy': y + h / 2, 'kind': kind, 'vx': None, 'vy': 0.0, 'age': 1})
        pairs = []
        for i, b in enumerate(current):
            for j, old in enumerate(self.previous_bombs):
                if b['kind'] != old['kind']:
                    continue
                dx, dy = b['cx'] - old['cx'], b['cy'] - old['cy']
                if abs(dx) <= 26 and abs(dy) <= 36:
                    pairs.append((dx * dx + 0.7 * dy * dy, i, j))
        taken_current, taken_old = set(), set()
        for dist, i, j in sorted(pairs):
            if i in taken_current or j in taken_old:
                continue
            taken_current.add(i)
            taken_old.add(j)
            b, old = current[i], self.previous_bombs[j]
            vx = (b['cx'] - old['cx']) / 4.0
            vy = (b['cy'] - old['cy']) / 4.0
            if old['vx'] is not None and vx * old['vx'] >= 0:
                vx = 0.65 * vx + 0.35 * old['vx']
            b['vx'], b['vy'] = vx, vy
            b['age'] = old['age'] + 1
        self.previous_bombs = current
        return current

    def _support(self, r, x, margin=0.0):
        return any(a - margin <= x <= b + margin for a, b in self.rows[r]['spans'])

    def _walk_cost(self, r, a, b):
        lo, hi = min(a, b), max(a, b)
        cost = abs(a - b) / max(0.3, self.walk_speed)
        spans = self.rows[r]['spans']
        capacity = max(12.0, self.jump_range - 4.0)
        for left, right in zip(spans, spans[1:]):
            ga, gb = left[1], right[0]
            if hi > ga and lo < gb:
                width = gb - ga
                cost += 9 + 0.3 * width
                if width > capacity:
                    cost += 250 + 30 * (width - capacity)
                if r == 0:
                    cost += 1000
        return cost

    def _select_target(self, r, px, goal, raw_ladders):
        if r == 0:
            self.route = None
            return None, goal
        if self.route is not None and self.route[0] == r:
            link = self.route[1]
            biases = (0.0, -2.0, 2.0, -4.0, 4.0, -1.0, 1.0)
            return link, link['x'] + biases[self.aim.get(link['key'], 0) % len(biases)]
        memo = {}

        def tail(rr, xx):
            k = (rr, xx)
            if k in memo:
                return memo[k]
            if rr == 0:
                result = self._walk_cost(0, xx, goal)
            else:
                opts = []
                for link in self.links:
                    if link['d'] == rr and link['u'] < rr:
                        climb = (link['dy'] - link['uy']) / max(0.3, self.climb_speed)
                        opts.append(self._walk_cost(rr, xx, link['x']) + climb + tail(link['u'], link['x']))
                result = min(opts) if opts else 1000000 + rr * 1000
            memo[k] = result
            return result

        options = []
        for link in self.links:
            if link['d'] == r:
                cost = self._walk_cost(r, px, link['x']) + (link['dy'] - link['uy']) / max(0.3, self.climb_speed) + tail(link['u'], link['x'])
                options.append((cost, abs(px - link['x']), link))
        if options:
            link = min(options, key=lambda z: (z[0], z[1]))[2]
        else:
            candidates = []
            fy = self.rows[r]['y']
            for x, y, w, h, value in raw_ladders:
                if y < fy - 4 and abs(y + h - fy) <= 18:
                    candidates.append((abs(y + h - fy) * 3 + abs(x + w / 2 - px), x, y, w, h))
            if not candidates:
                return None, goal
            _, x, y, w, h = min(candidates)
            u = max(0, r - 1)
            link = {'u': u, 'd': r, 'x': x + w / 2, 'w': w, 'uy': self.rows[u]['y'], 'dy': fy, 'key': (x + w / 2, u, r)}
        self.route = (r, link)
        biases = (0.0, -2.0, 2.0, -4.0, 4.0, -1.0, 1.0)
        return link, link['x'] + biases[self.aim.get(link['key'], 0) % len(biases)]

    def _next_gap(self, r, px, target, direction):
        spans = self.rows[r]['spans']
        choices = []
        for left, right in zip(spans, spans[1:]):
            a, b = left[1], right[0]
            if direction > 0 and b > px + 0.1 and a < target - 0.1:
                choices.append((a - px, a, b))
            elif direction < 0 and a < px - 0.1 and b > target + 0.1:
                choices.append((px - b, a, b))
        return min(choices, key=lambda z: z[0]) if choices else None

    def _threat(self, px, feet, pw, ph, direction, bombs):
        pv = direction * self.walk_speed
        best = None
        for b in bombs:
            vx = b['vx']
            if vx is None:
                vx = -0.7 if b['cx'] > px else 0.7
            rolling = abs(b['y'] + b['h'] - feet) <= 11 and b['y'] >= feet - ph - 4 and abs(b['vy']) < 1.1
            half = (pw + b['w']) / 2 + 1.0
            for tt in (0, 2, 4, 6, 8, 10, 12):
                bx = b['cx'] + vx * tt
                by = b['y'] + b['vy'] * tt
                if abs(bx - (px + pv * tt)) <= half and by < feet + 1 and by + b['h'] > feet - ph + 1:
                    candidate = (tt, b, abs(vx - pv), rolling)
                    if best is None or tt < best[0] or (tt == best[0] and rolling and not best[3]):
                        best = candidate
                    break
        return best

    def _climb_unsafe(self, link, px, feet, pw, ph, bombs):
        speed = max(0.35, self.climb_speed)
        end = link['uy'] + self.offset
        duration = min(48, max(8, int((feet - end) / speed + 5)))
        for tt in range(4, duration + 1, 4):
            pf = max(end, feet - speed * tt)
            for b in bombs:
                vx = b['vx'] if b['vx'] is not None else 0.0
                bx = b['cx'] + vx * tt
                by = b['y'] + b['vy'] * tt
                if abs(bx - px) <= (pw + b['w']) / 2 + 1 and by < pf - 1 and by + b['h'] > pf - ph + 1:
                    return True
        return False

    def _fire(self, px, feet, r, direction, gap=None):
        self.pending = False
        self.jump = {'x': px, 'feet': feet, 'r': r, 'dir': direction, 'n': 0, 'seen': False, 'down': False, 'stable': 0, 'gap': gap}
        self.climbing = None
        self.last_fire = self.t
        return 1

    def _jump_step(self, px, feet, dx, dy):
        j = self.jump
        j['n'] += 1
        if abs(feet - j['feet']) > 2.5:
            j['seen'] = True
        if dy > 0.25:
            j['down'] = True
        j['stable'] = j['stable'] + 1 if abs(dy) < 0.3 else 0
        near = min(range(len(self.rows)), key=lambda i: abs(feet - self.rows[i]['y'] - self.offset))
        dist = abs(feet - self.rows[near]['y'] - self.offset)
        landed = dist <= 4.0 and abs(dy) <= 1.2 and dy >= -0.25
        boosted = near != j['r'] and abs(feet - j['feet']) > 18 and j['stable'] >= 2
        if j['n'] >= 3 and j['seen'] and landed and (j['down'] or boosted):
            travel = abs(px - j['x'])
            if near == j['r'] and j['dir'] and 8 <= travel <= 60 and j['n'] <= 16:
                self.jump_range = 0.75 * self.jump_range + 0.25 * travel
            self.jump = None
            if self.last_floor != near:
                self.route = None
            self.last_floor = near
            return None
        if (j['n'] >= 3 and not j['seen']) or j['n'] > 24:
            self.jump = None
            return None
        if j['n'] <= 2 and not j['seen']:
            return 1
        if j['dir'] == 0 and abs(dx) > 0.5:
            j['dir'] = 1 if dx > 0 else -1
        return 3 if j['dir'] > 0 else 4 if j['dir'] < 0 else 0

    def _climb_step(self, px, feet, dy):
        c = self.climbing
        c['n'] += 1
        link = c['link']
        upper = link['uy'] + self.offset
        if feet <= upper + 1.5 or (abs(feet - upper) <= 4 and abs(dy) < 0.2 and c['n'] >= 3):
            self.climbing = None
            self.route = None
            self.last_floor = link['u']
            self.aim[link['key']] = 0
            self.wait_key = None
            self.wait_count = 0
            return None
        c['idle'] = c['idle'] + 1 if dy >= -0.2 else 0
        if c['idle'] >= 3 or c['n'] > 65:
            self.aim[link['key']] = self.aim.get(link['key'], 0) + 1
            self.climbing = None
            return None
        return 2

    def _step(self, observation):
        data = _scan(observation)
        self._geometry(data['Platform'], data['Ladder'])
        bombs = self._track_bombs(data)
        visible = bool(data['Lives'])
        if visible and not self.life_visible:
            self._clear_motion()
            self.prev = None
        self.life_visible = visible
        if data['BonusPoints']:
            bonus = data['BonusPoints'][0][4]
            if bonus is not None:
                if self.bonus is not None and bonus > self.bonus + 80:
                    self._clear_motion()
                    self.prev = None
                self.bonus = bonus
        if not data['Player']:
            self.missing += 1
            self._clear_motion()
            self.prev = None
            return 0
        self.missing = 0
        p = max(data['Player'], key=lambda z: z[2] * z[3])
        x, y, pw, ph = p[:4]
        px, feet = x + pw / 2, y + ph
        dx = px - self.prev[0] if self.prev is not None else 0.0
        dy = feet - self.prev[1] if self.prev is not None else 0.0
        if self.prev is not None and (abs(dx) > 65 or abs(dy) > 55):
            self._clear_motion()
            dx = dy = 0.0
        if self.last_action in (3, 4) and self.jump is None and self.climbing is None and abs(dy) < 0.3:
            if 0.5 <= abs(dx) <= 10:
                self.walk_speed = max(0.2, min(2.0, 0.7 * self.walk_speed + 0.3 * abs(dx) / 4))
            self.stuck = self.stuck + 1 if abs(dx) < 0.2 else 0
        else:
            self.stuck = 0
        if self.climbing is not None and -12 <= dy < -0.5:
            self.climb_speed = max(0.25, min(2.0, 0.7 * self.climb_speed + 0.3 * abs(dy) / 4))
        self.prev = (px, feet)
        if not self.rows:
            candidates = []
            for lx, ly, lw, lh, value in data['Ladder']:
                if ly < feet - 3:
                    candidates.append((abs(ly + lh - feet) * 3 + abs(lx + lw / 2 - px), lx + lw / 2))
            for b in bombs:
                if abs(b['cx'] - px) < 15 and abs(b['y'] + b['h'] - feet) < 10 and self.t - self.last_fire > 8:
                    self.last_fire = self.t
                    return 1
            if candidates:
                target = min(candidates)[1]
                return 2 if abs(target - px) <= 3 else 3 if target > px else 4
            return 2
        nearest = min(range(len(self.rows)), key=lambda i: abs(self.rows[i]['y'] + self.offset - feet))
        if self.jump is None and self.climbing is None and abs(dy) < 0.3:
            diff = feet - self.rows[nearest]['y']
            limit = 10 if not self.offset_ready else 6
            if abs(diff - self.offset) <= limit and self._support(nearest, px, 1):
                if not self.offset_ready:
                    self.offset = diff
                    self.offset_ready = True
                elif abs(diff - self.offset) <= 3:
                    self.offset = 0.9 * self.offset + 0.1 * diff
        if self.jump is not None:
            action = self._jump_step(px, feet, dx, dy)
            if action is not None:
                return action
        if self.climbing is not None:
            action = self._climb_step(px, feet, dy)
            if action is not None:
                return action
        r = min(range(len(self.rows)), key=lambda i: abs(self.rows[i]['y'] + self.offset - feet))
        distance = abs(self.rows[r]['y'] + self.offset - feet)
        if distance > 6 and self.last_floor is not None and self.last_floor < len(self.rows):
            old_y = self.rows[self.last_floor]['y'] + self.offset
            if feet <= old_y + 7 and feet >= old_y - 23:
                r = self.last_floor
                distance = abs(old_y - feet)
        grounded = distance <= 5.5 and abs(dy) <= 1.5
        if grounded and r != self.last_floor:
            self.route = None
            self.last_floor = r
        if data['Princess']:
            princess = data['Princess'][0]
            goal = princess[0] + princess[2] / 2
        elif data['Kong']:
            k = data['Kong'][0]
            goal = 145.0 if k[0] + k[2] / 2 < 80 else 15.0
        else:
            goal = 145.0
        top_spans = self.rows[0]['spans']
        goal = max(top_spans[0][0] + pw / 2, min(top_spans[-1][1] - pw / 2, goal))
        link, target = self._select_target(r, px, goal, data['Ladder'])
        tolerance = 2.6 if link is not None else 2.0
        delta = target - px
        direction = 1 if delta > tolerance else -1 if delta < -tolerance else 0
        gap = self._next_gap(r, px, target, direction) if direction else None
        if not grounded:
            if link is not None and direction == 0 and link['uy'] + self.offset + 2 < feet <= link['dy'] + self.offset + 6:
                self.climbing = {'link': link, 'n': 0, 'idle': 0}
                return 2
            return 3 if direction > 0 else 4 if direction < 0 else 2
        if self.pending:
            if r != 0:
                return self._fire(px, feet, r, 0)
            self.pending = False
        threat = self._threat(px, feet, pw, ph, direction, bombs)
        if threat is not None and threat[0] <= 10:
            tt, bomb, relative, rolling = threat
            if not rolling:
                away = 1 if px >= bomb['cx'] else -1
                if abs(px - bomb['cx']) < 2 and direction:
                    away = direction
                next_x = px + away * max(3.0, self.walk_speed * 4)
                if self._support(r, next_x, -0.5):
                    return 3 if away > 0 else 4
            elif r != 0 and not (link is not None and direction == 0 and tt >= 6):
                bv = bomb['vx']
                if direction and bv is not None and (bomb['cx'] - px) * direction > 0 and bv * direction >= 0 and relative < 0.55 and tt >= 4:
                    return 0
                running = 1 if self.last_action == 3 else -1 if self.last_action == 4 else 0
                landing = px + running * self.jump_range
                if running and not self._support(r, landing, -1.0) and tt >= 6:
                    self.pending = True
                    return 0
                return self._fire(px, feet, r, running, gap)
        if link is not None and direction == 0:
            if self.wait_key != link['key']:
                self.wait_key = link['key']
                self.wait_count = 0
            if self.wait_count < 20 and self._climb_unsafe(link, px, feet, pw, ph, bombs):
                self.wait_count += 1
                return 0
            self.climbing = {'link': link, 'n': 0, 'idle': 0}
            return 2
        if direction == 0:
            return 2
        if gap is not None and r != 0:
            near, ga, gb = gap
            step = max(1.0, self.walk_speed * 4)
            launch = max(4.0, step + 0.6)
            if near <= launch:
                running = self.last_action == (3 if direction > 0 else 4)
                if not running:
                    if near <= step + 0.5:
                        return 4 if direction > 0 else 3
                    return 3 if direction > 0 else 4
                return self._fire(px, feet, r, direction, gap)
        spans = self.rows[r]['spans']
        projected = px + direction * self.walk_speed * 4
        if (projected < spans[0][0] - 1 and direction < 0) or (projected > spans[-1][1] + 1 and direction > 0):
            return 2
        if self.stuck >= 10 and r != 0 and self.t - self.last_fire > 20:
            running = 1 if self.last_action == 3 else -1 if self.last_action == 4 else 0
            return self._fire(px, feet, r, running)
        return 3 if direction > 0 else 4
