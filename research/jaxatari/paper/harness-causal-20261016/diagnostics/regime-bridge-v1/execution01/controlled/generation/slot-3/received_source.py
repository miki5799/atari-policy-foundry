import math
import json
import heapq

_NAMES = {s.lower(): s for s in ('Player', 'Kong', 'Princess', 'Bomb', 'MagicBomb', 'Platform', 'Ladder', 'PlayerScore', 'BonusPoints', 'Lives')}
_HUD = {'PlayerScore', 'BonusPoints', 'Lives'}
_SIZES = {'Player': (7, 16), 'Kong': (16, 22), 'Princess': (8, 14), 'Bomb': (6, 8), 'MagicBomb': (6, 8), 'Platform': (24, 2), 'Ladder': (6, 20)}
_LIMITS = {'Player': (24, 35), 'Kong': (48, 55), 'Princess': (24, 35), 'Bomb': (20, 22), 'MagicBomb': (20, 22), 'Platform': (161, 18), 'Ladder': (32, 240)}


def _num(v):
    if isinstance(v, bool):
        return None
    try:
        z = float(v)
        return z if math.isfinite(z) else None
    except (TypeError, ValueError, OverflowError):
        return None


def _cat(v):
    if isinstance(v, dict):
        v = v.get('name', v.get('label', v.get('value')))
    elif not isinstance(v, str):
        v = getattr(v, 'name', None)
    if not isinstance(v, str):
        return None
    s = ''.join(c for c in v.rsplit('.', 1)[-1].lower() if c.isalnum()).rstrip('0123456789')
    return _NAMES.get(s) or _NAMES.get(s[:-1] if s.endswith('s') else s)


def _box(v, category, mode=''):
    x = y = w = h = None
    centered = False
    seq = False
    if isinstance(v, dict):
        local_mode = v.get('bbox_format', v.get('coordinate_format', v.get('format', mode)))
        local_mode = str(local_mode or '').lower()
        for key in ('xywh', 'xyxy', 'bbox', 'bounding_box', 'boundingBox', 'box', 'rect', 'bounds', 'geometry'):
            if key in v and v[key] is not v:
                fmt = key if key in ('xywh', 'xyxy') else local_mode
                b = _box(v[key], category, fmt)
                if b is not None:
                    return b
        x = _num(v.get('x', v.get('left', v.get('x1', v.get('xmin')))))
        y = _num(v.get('y', v.get('top', v.get('y1', v.get('ymin')))))
        w = _num(v.get('w', v.get('width')))
        h = _num(v.get('h', v.get('height')))
        pos = v.get('xy', v.get('position', v.get('pos')))
        if pos is None and 'center' in v:
            pos = v['center']
            centered = True
        if isinstance(pos, dict):
            if x is None:
                x = _num(pos.get('x', pos.get('left')))
            if y is None:
                y = _num(pos.get('y', pos.get('top')))
        elif isinstance(pos, (list, tuple)) and len(pos) >= 2:
            if x is None:
                x = _num(pos[0])
            if y is None:
                y = _num(pos[1])
        size = v.get('wh', v.get('size', v.get('dimensions')))
        if isinstance(size, dict):
            if w is None:
                w = _num(size.get('w', size.get('width')))
            if h is None:
                h = _num(size.get('h', size.get('height')))
        elif isinstance(size, (list, tuple)) and len(size) >= 2:
            if w is None:
                w = _num(size[0])
            if h is None:
                h = _num(size[1])
        right = _num(v.get('right', v.get('x2', v.get('xmax'))))
        bottom = _num(v.get('bottom', v.get('y2', v.get('ymax'))))
        if x is not None and w is None and right is not None:
            w = right - x
        if y is not None and h is None and bottom is not None:
            h = bottom - y
    elif isinstance(v, (list, tuple)):
        if len(v) == 1 and isinstance(v[0], (dict, list, tuple)):
            return _box(v[0], category, mode)
        if len(v) == 2 and all(isinstance(a, (list, tuple)) and len(a) == 2 for a in v):
            x, y = _num(v[0][0]), _num(v[0][1])
            w, h = _num(v[1][0]), _num(v[1][1])
            seq = True
        elif len(v) >= 4:
            x, y, w, h = (_num(v[i]) for i in range(4))
            seq = True
        elif len(v) == 2:
            x, y = _num(v[0]), _num(v[1])
    if x is None or y is None:
        return None
    if seq and w is not None and h is not None:
        corners = mode in ('xyxy', 'ltrb', 'corners', 'x1y1x2y2')
        if not mode:
            mw, mh = _LIMITS.get(category, (160, 250))
            plausible = 0 <= w - x <= mw and 0 <= h - y <= mh
            if plausible and (w > mw or h > mh or x + w > 163 or y + h > 253):
                corners = True
            if category not in _HUD and 0 <= x < w <= 1 and 0 <= y < h <= 1:
                if category in ('Player', 'Bomb', 'MagicBomb', 'Princess') and h > 0.3:
                    corners = True
        if corners:
            w, h = w - x, h - y
        if mode in ('cxcywh', 'center'):
            centered = True
    dw, dh = _SIZES.get(category, (0, 0))
    w = dw if w is None else w
    h = dh if h is None else h
    if w < 0 or h < 0 or w > 1000 or h > 1000:
        return None
    if centered:
        x -= w / 2
        y -= h / 2
    return (x, y, w, h)


def _read(observation):
    out = {s: [] for s in _NAMES.values()}
    if isinstance(observation, (str, bytes)):
        try:
            observation = json.loads(observation)
        except Exception:
            return out
    budget = [6500]

    def visit(v, hint=None, depth=0):
        if depth > 16 or budget[0] <= 0:
            return
        budget[0] -= 1
        if isinstance(v, dict):
            category = None
            for key in ('category', 'class_name', 'object_type', 'type', 'label', 'class', 'kind', 'name'):
                category = _cat(v.get(key))
                if category:
                    break
            category = category or hint
            if category:
                if v.get('visible') is False or v.get('active') is False:
                    return
                b = _box(v, category)
                value = None
                for key in ('value', 'score', 'count', 'number', 'text'):
                    value = _num(v.get(key))
                    if value is not None:
                        break
                if b is not None or (category in _HUD and value is not None):
                    b = b or (0.0, 0.0, 0.0, 0.0)
                    if category in _HUD or (b[2] > 0 and b[3] > 0):
                        out[category].append(b + (value,))
                    return
            for key, item in v.items():
                if str(key).lower() in ('rgb', 'pixels', 'framebuffer', 'ram', 'rgb_frame', 'image'):
                    continue
                child_hint = _cat(key) or category
                if isinstance(item, (dict, list, tuple)) or _cat(key):
                    visit(item, child_hint, depth + 1)
        elif isinstance(v, (list, tuple)):
            if hint:
                b = _box(v, hint)
                if b is not None:
                    val = _num(v[4]) if len(v) > 4 else None
                    if hint in _HUD or (b[2] > 0 and b[3] > 0):
                        out[hint].append(b + (val,))
                    return
            if v and _cat(v[0]):
                visit(v[1:], _cat(v[0]), depth + 1)
                return
            if v and all(isinstance(a, (int, float, bool)) for a in v[:8]):
                return
            for item in v:
                visit(item, hint, depth + 1)
        elif hint in _HUD:
            z = _num(v)
            if z is not None:
                out[hint].append((0.0, 0.0, 0.0, 0.0, z))
        elif not isinstance(v, (str, bytes, int, float, bool, type(None))):
            d = {}
            for key in ('category', 'class_name', 'xywh', 'xyxy', 'xy', 'wh', 'bbox', 'x', 'y', 'w', 'h', 'width', 'height', 'position', 'size', 'value', 'objects', 'entities', 'observation', 'state'):
                try:
                    a = getattr(v, key, None)
                    if a is not None:
                        d[key] = a
                except Exception:
                    pass
            if 'category' not in d:
                d['category'] = type(v).__name__
            if d:
                visit(d, hint, depth + 1)

    visit(observation)
    dynamic = out['Player'] + out['Bomb'] + out['MagicBomb']
    if dynamic and all(0 <= b[0] <= 1 and 0 <= b[1] <= 1 and 0 < b[2] <= 1 and 0 < b[3] <= 1 for b in dynamic):
        for category in out:
            if category not in _HUD:
                out[category] = [(160 * x, 250 * y, 160 * w, 250 * h, value) for x, y, w, h, value in out[category]]
    return out


def _median(values):
    s = sorted(values)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.t = 0
        self.last_action = 0
        self.prev = None
        self.data = {s: [] for s in _NAMES.values()}
        self.platforms = []
        self.ladders = []
        self.geometry_key = None
        self.rows = []
        self.links = []
        self.route = None
        self.jump = None
        self.climb = None
        self.entry_target = None
        self.stop_jump = None
        self.bombs = []
        self.walk_step = 3.0
        self.walk_samples = []
        self.climb_step = 2.5
        self.climb_samples = []
        self.duration = 8.0
        self.peak = 16.0
        self.profile = None
        self.physics_known = False
        self.run_factor = 1.0
        self.run_known = False
        self.calibration = 0
        self.calibration_tries = 0
        self.offset = 0.0
        self.offset_ready = False
        self.offset_samples = []
        self.entry_bias = 0.0
        self.ladder_info = {}
        self.gap_failures = {}
        self.last_fire = -100
        self.last_row = None
        self.floor_time = 0
        self.ground_ticks = 0
        self.entry_wait = 0
        self.top_wait = 0
        self.stuck = 0
        self.missing = 0
        self.life_visible = False
        self.bonus = None
        self.score = None
        self.score_delta = 0

    def act(self, observation):
        self.t += 1
        try:
            action = self._step(observation)
        except Exception:
            self.route = None
            self.jump = None
            self.climb = None
            self.entry_target = None
            action = self._fallback()
        if type(action) is not int or not 0 <= action <= 17:
            action = 0
        self.last_action = action
        return action

    def _gap_failure(self):
        if self.jump is not None:
            key = self.jump.get('gap_key')
            if key is not None and not self.jump.get('failed'):
                self.gap_failures[key] = self.gap_failures.get(key, 0) + 1
                self.jump['failed'] = True

    def _clear_motion(self, failure=False):
        if failure:
            self._gap_failure()
        self.route = None
        self.jump = None
        self.climb = None
        self.entry_target = None
        self.stop_jump = None
        self.last_row = None
        self.ground_ticks = 0
        self.entry_wait = 0
        self.top_wait = 0
        self.stuck = 0

    def _geometry(self, platforms, ladders):
        if platforms:
            self.platforms = platforms
        if ladders:
            self.ladders = ladders
        ps = tuple(sorted(set(tuple(round(z, 2) for z in p[:4]) for p in self.platforms)))
        ls = tuple(sorted(set(tuple(round(z, 2) for z in p[:4]) for p in self.ladders)))
        key = (ps, ls)
        if key == self.geometry_key:
            return
        self.geometry_key = key
        self._clear_motion()
        rows = []
        for x, y, w, h in sorted(ps, key=lambda z: (z[1], z[0])):
            if w < 1.5 or h <= 0 or y < 26 or y > 249:
                continue
            a, b = max(0.0, x), min(160.0, x + w)
            if b <= a:
                continue
            if rows and y - rows[-1]['y'] <= 4:
                rows[-1]['spans'].append((a, b))
            else:
                rows.append({'y': y, 'spans': [(a, b)]})
        if not rows and ls:
            for y in sorted(v for x, y, w, h in ls for v in (y, y + h)):
                if 26 <= y <= 249 and (not rows or y - rows[-1]['y'] > 12):
                    rows.append({'y': y, 'spans': [(0.0, 160.0)]})
        for row in rows:
            merged = []
            for a, b in sorted(row['spans']):
                if merged and a <= merged[-1][1] + 0.1:
                    merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
                else:
                    merged.append((a, b))
            row['spans'] = merged
        self.rows = rows
        self.links = []
        if len(rows) < 2:
            return
        groups = []
        for x, y, w, h in sorted(ls, key=lambda z: (z[0] + z[2] / 2, z[1])):
            if w <= 0 or h <= 0:
                continue
            cx = x + w / 2
            found = None
            for g in groups:
                if abs(cx - g['x']) <= 3 and y <= g['b'] + 7 and y + h >= g['a'] - 7:
                    found = g
                    break
            if found is None:
                groups.append({'x': cx, 'a': y, 'b': y + h, 'w': w})
            else:
                found['a'] = min(found['a'], y)
                found['b'] = max(found['b'], y + h)
                found['w'] = max(found['w'], w)
        used = set()
        for g in groups:
            u = min(range(len(rows)), key=lambda i: abs(rows[i]['y'] - g['a']))
            d = min(range(len(rows)), key=lambda i: abs(rows[i]['y'] - g['b']))
            if u == d:
                mid = (g['a'] + g['b']) / 2
                above = [i for i, r in enumerate(rows) if r['y'] < mid]
                below = [i for i, r in enumerate(rows) if r['y'] > mid]
                if not above or not below:
                    continue
                u, d = above[-1], below[0]
            if u > d:
                u, d = d, u
            for i in range(u, d):
                if rows[i + 1]['y'] - rows[i]['y'] < 10:
                    continue
                lk = (round(g['x'], 1), round(rows[i]['y'], 1), round(rows[i + 1]['y'], 1))
                if lk not in used:
                    used.add(lk)
                    self.links.append({'u': i, 'd': i + 1, 'x': g['x'], 'w': g['w'], 'key': lk})

    def _solid(self, row, x, margin=0.0):
        return 0 <= row < len(self.rows) and any(a - margin <= x <= b + margin for a, b in self.rows[row]['spans'])

    def _nearest(self, feet):
        return min(range(len(self.rows)), key=lambda r: abs(feet - self.rows[r]['y'] - self.offset))

    def _range(self):
        return max(8.0, self.walk_step * self.run_factor * self.duration)

    def _info(self, link):
        key = link['key']
        if key not in self.ladder_info:
            self.ladder_info[key] = {'bad_u': [], 'bad_d': [], 'bias_u': None, 'bias_d': None, 'fails': 0, 'block': 0}
        return self.ladder_info[key]

    def _track(self, data):
        now = []
        for kind in ('Bomb', 'MagicBomb'):
            for x, y, w, h, value in data[kind]:
                now.append({'x': x + w / 2, 'y': y, 'w': w, 'h': h, 'kind': kind, 'vx': None, 'vy': 0.0, 'age': 1, 'history': []})
        pairs = []
        for i, b in enumerate(now):
            for j, old in enumerate(self.bombs):
                if b['kind'] != old['kind']:
                    continue
                dx, dy = b['x'] - old['x'], b['y'] - old['y']
                if abs(dx) > 26 or abs(dy) > 40:
                    continue
                vx = old['vx'] if old['vx'] is not None else 0.0
                error = (dx - vx) ** 2 + 0.7 * (dy - old['vy']) ** 2
                pairs.append((error, i, j))
        ni, oi = set(), set()
        for error, i, j in sorted(pairs):
            if i in ni or j in oi:
                continue
            ni.add(i)
            oi.add(j)
            b, old = now[i], self.bombs[j]
            dx, dy = b['x'] - old['x'], b['y'] - old['y']
            hist = (old['history'] + [(dx, dy)])[-3:]
            b['history'] = hist
            if old['vx'] is not None and dx * old['vx'] < -0.5:
                vx = dx
            else:
                vx = _median([v[0] for v in hist])
            vy = dy if abs(dy - old['vy']) > 4 else _median([v[1] for v in hist])
            b['vx'] = max(-18.0, min(18.0, vx))
            b['vy'] = max(-20.0, min(24.0, vy))
            b['age'] = old['age'] + 1
        self.bombs = now

    def _hit(self, px, feet, pw, ph, vx=0.0, vy=0.0, horizon=3.0, path=None):
        best = None
        steps = max(1, int(horizon * 4))
        for b in self.bombs:
            bv = b['vx']
            rolling = abs(b['vy']) <= 2.6 and abs(b['y'] + b['h'] - feet) <= 13 and b['y'] > feet - ph - 4
            if bv is None:
                bv = (-1 if b['x'] > px else 1) * max(2.0, self.walk_step * 0.8) if rolling else 0.0
            radius = max(2.0, (pw + b['w']) / 2 - 0.2)
            for k in range(1, steps + 1):
                t = k / 4.0
                if best is not None and t > best[0]:
                    break
                if path is None:
                    xx, ff = px + vx * t, feet + vy * t
                else:
                    xx, ff = path(t)
                bx = b['x'] + bv * t
                by = b['y'] + b['vy'] * t
                if abs(bx - xx) <= radius and by < ff - 1.0 and by + b['h'] > ff - ph + 2.0:
                    candidate = (t, b, rolling)
                    if best is None or t < best[0] or (t == best[0] and b['kind'] == 'MagicBomb'):
                        best = candidate
                    break
        return best

    def _height(self, t):
        if t <= 0 or t >= self.duration:
            return 0.0
        u = t / self.duration
        if self.profile:
            for i in range(1, len(self.profile)):
                a, ha = self.profile[i - 1]
                b, hb = self.profile[i]
                if u <= b:
                    q = (u - a) / max(0.001, b - a)
                    return max(0.0, ha + q * (hb - ha))
        return max(0.0, 4 * self.peak * u * (1 - u))

    def _jump_check(self, row, px, feet, pw, ph, direction):
        speed = direction * self.walk_step * self.run_factor
        landing = px + speed * self.duration
        uncertainty = max(1.0, abs(speed) * 0.65) if self.physics_known else max(2.0, abs(speed * self.duration) * 0.2)
        safe = all(self._solid(row, landing + e, -1.2) for e in (-uncertainty, 0.0, uncertainty))
        hit = self._hit(px, feet, pw, ph, horizon=min(10.0, self.duration + 0.25), path=lambda t: (px + speed * t, feet - self._height(t)))
        return safe, hit

    def _evade(self, row, px, feet, pw, ph, direction):
        choices = []
        for d in (direction, 0, -1, 1):
            if any(c[2] == d for c in choices):
                continue
            if d and not all(self._solid(row, px + d * self.walk_step * f, -1.0) for f in (0.5, 1.0, 1.5)):
                continue
            hit = self._hit(px, feet, pw, ph, d * self.walk_step, horizon=3.5)
            cost = 0.0 if hit is None else 500.0 / (hit[0] + 0.2)
            cost += 0.0 if d == direction else 0.4 if d == 0 else 0.8
            choices.append((cost, abs(d - direction), d))
        if not choices:
            return 0
        d = min(choices)[2]
        return 3 if d > 0 else 4 if d < 0 else 0

    def _walk_cost(self, row, x, target):
        lo, hi = sorted((x, target))
        cost = abs(target - x) / max(1.0, self.walk_step)
        spans = self.rows[row]['spans']
        for left, right in zip(spans, spans[1:]):
            a, b = left[1], right[0]
            if hi > a and lo < b:
                if row == 0:
                    return 1e8
                width = b - a
                cost += 24.0 if self.physics_known else 55.0
                capacity = self._range() - 4.0 - self.walk_step * 0.5
                if width > capacity:
                    cost += 300.0 + 70.0 * (width - capacity)
                key = (round(self.rows[row]['y']), round(a), round(b))
                cost += 100.0 * self.gap_failures.get(key, 0)
        if not self._solid(row, target, 2):
            cost += 80.0
        return cost

    def _goal(self, data, pw):
        if data['Princess']:
            p = data['Princess'][0]
            goal = p[0] + p[2] / 2
        elif data['Kong']:
            k = data['Kong'][0]
            goal = 145.0 if k[0] + k[2] / 2 < 80 else 15.0
        else:
            goal = 145.0
        choices = []
        for a, b in self.rows[0]['spans']:
            m = min(pw / 2, (b - a) / 2)
            xx = max(a + m, min(b - m, goal))
            choices.append((abs(xx - goal), xx))
        return min(choices)[1]

    def _plan(self, row, px, goal):
        if self.route is not None and self.route['from'] == row:
            return self.route
        nodes = []
        index = {}

        def node(r, x):
            key = (r, round(x, 2))
            if key not in index:
                index[key] = len(nodes)
                nodes.append(key)
            return index[key]

        start = node(row, px)
        finish = node(0, goal)
        endpoints = []
        for link in self.links:
            a = node(link['u'], link['x'])
            b = node(link['d'], link['x'])
            endpoints.append((a, b, link))
        edges = [[] for _ in nodes]
        by_row = {}
        for i, (r, x) in enumerate(nodes):
            by_row.setdefault(r, []).append(i)
        for r, group in by_row.items():
            for ii, i in enumerate(group):
                for j in group[:ii]:
                    cost = self._walk_cost(r, nodes[i][1], nodes[j][1])
                    if cost < 1e7:
                        edges[i].append((j, cost, None, 0))
                        edges[j].append((i, cost, None, 0))
        for a, b, link in endpoints:
            info = self._info(link)
            height = self.rows[link['d']]['y'] - self.rows[link['u']]['y']
            cost = height / max(1.0, self.climb_step) + 1.0
            cost += min(40.0, info['fails'] * 2.0)
            if self.t < info['block']:
                cost += 250.0
            edges[b].append((a, cost, link, 2))
            edges[a].append((b, cost + 7.0, link, 5))
        distances = [float('inf')] * len(nodes)
        previous = [None] * len(nodes)
        distances[start] = 0.0
        queue = [(0.0, start)]
        while queue:
            value, i = heapq.heappop(queue)
            if value != distances[i]:
                continue
            if i == finish:
                break
            for j, cost, link, action in edges[i]:
                nd = value + cost
                if nd < distances[j]:
                    distances[j] = nd
                    previous[j] = (i, link, action)
                    heapq.heappush(queue, (nd, j))
        path = []
        cur = finish
        while cur != start and previous[cur] is not None:
            old, link, action = previous[cur]
            path.append((old, cur, link, action))
            cur = old
        if cur == start:
            for old, new, link, action in reversed(path):
                if link is not None:
                    self.route = {'link': link, 'from': nodes[old][0], 'to': nodes[new][0], 'action': action}
                    self.entry_target = None
                    return self.route
            self.route = None
            return None
        possible = [link for link in self.links if link['d'] == row]
        if possible:
            link = min(possible, key=lambda q: self._walk_cost(row, px, q['x']) + (200 if self.t < self._info(q)['block'] else 0))
            self.route = {'link': link, 'from': row, 'to': link['u'], 'action': 2}
            self.entry_target = None
            return self.route
        return None

    def _align(self, route, px, pw):
        link = route['link']
        suffix = 'u' if route['action'] == 2 else 'd'
        info = self._info(link)
        bias = info['bias_' + suffix]
        base = link['x'] + (self.entry_bias if bias is None else bias)
        key = (link['key'], route['action'])
        if self.entry_target is not None and self.entry_target[0] == key:
            return self.entry_target[1]
        if abs(px - base) > 18:
            return base
        bad = [v for v in info['bad_' + suffix] if self.t - v[2] < 500]
        info['bad_' + suffix] = bad
        window = max(12.0, (link['w'] + pw) / 2 + 4)
        choices = []
        for k in range(-6, 7):
            xx = px + k * self.walk_step
            if abs(xx - base) > window or not self._solid(route['from'], xx, 3):
                continue
            penalty = sum(65.0 * count for bx, count, when in bad if abs(xx - bx) < max(1.1, self.walk_step * 0.3))
            cost = 2.0 * abs(xx - base) + 0.08 * abs(xx - px) + penalty
            choices.append((cost, abs(k), xx))
        target = min(choices)[2] if choices else base
        self.entry_target = (key, target)
        return target

    def _bad_entry(self, c):
        info = self._info(c['link'])
        suffix = 'u' if c['action'] == 2 else 'd'
        records = info['bad_' + suffix]
        for record in records:
            if abs(record[0] - c['startx']) < 1.2:
                record[1] += 1
                record[2] = self.t
                break
        else:
            records.append([c['startx'], 1, self.t])
        info['fails'] += 1
        self.entry_target = None
        if info['fails'] % 8 == 0:
            info['block'] = self.t + 90
            self.route = None
        if info['fails'] % 24 == 0:
            records.clear()
            info['bias_' + suffix] = None

    def _start_climb(self, route, px, feet, started=False):
        self.climb = {'link': route['link'], 'from': route['from'], 'to': route['to'], 'action': route['action'], 'startx': px, 'startfeet': feet, 'started': started, 'learned': False, 'n': 0, 'stall': 0, 'waits': 0, 'reverses': 0}
        self.entry_wait = 0
        return route['action']

    def _climb_advance(self, px, feet, pw, ph, dy):
        c = self.climb
        c['n'] += 1
        sign = -1 if c['action'] == 2 else 1
        target = self.rows[c['to']]['y'] + self.offset
        if sign * (feet - c['startfeet']) >= 2:
            c['started'] = True
        c['stall'] = c['stall'] + 1 if sign * dy < 0.15 else 0
        if c['started'] and not c['learned']:
            info = self._info(c['link'])
            suffix = 'u' if c['action'] == 2 else 'd'
            bias = max(-14.0, min(14.0, c['startx'] - c['link']['x']))
            info['bias_' + suffix] = bias
            info['bad_' + suffix] = []
            info['block'] = 0
            info['fails'] = max(0, info['fails'] - 2)
            self.entry_bias = 0.6 * self.entry_bias + 0.4 * bias
            c['learned'] = True
        reached = c['started'] and sign * (feet - target) >= -0.6
        if c['started'] and c['stall'] >= 2:
            rr = self._nearest(feet)
            if rr != c['from'] and abs(feet - self.rows[rr]['y'] - self.offset) <= 7:
                reached = True
        if reached:
            self.climb = None
            self.route = None
            self.entry_target = None
            self.last_row = None
            self.floor_time = self.t
            return None
        if not c['started'] and c['stall'] >= 4:
            self._bad_entry(c)
            self.climb = None
            return None
        if c['started'] and (c['stall'] >= 9 or c['n'] > 85):
            self._bad_entry(c)
            self.climb = None
            self.route = None
            return None
        if c['started'] and c['waits'] < 7:
            moving = self._hit(px, feet, pw, ph, 0, sign * self.climb_step, 2.5)
            if moving is not None and moving[0] <= 2:
                holding = self._hit(px, feet, pw, ph, horizon=2.5)
                if holding is None or holding[0] > moving[0] + 0.75:
                    c['waits'] += 1
                    c['stall'] = 0
                    return 0
                reverse = self._hit(px, feet, pw, ph, 0, -sign * self.climb_step, 2)
                if moving[0] <= 0.75 and reverse is None and c['reverses'] < 2:
                    c['reverses'] += 1
                    c['waits'] += 1
                    c['stall'] = 0
                    return 5 if c['action'] == 2 else 2
        return c['action']

    def _next_gap(self, row, px, target, direction):
        choices = []
        spans = self.rows[row]['spans']
        for left, right in zip(spans, spans[1:]):
            a, b = left[1], right[0]
            if direction > 0 and b > px + 0.1 and a < target - 0.1:
                choices.append((a - px, a, b))
            elif direction < 0 and a < px - 0.1 and b > target + 0.1:
                choices.append((px - b, a, b))
        return min(choices, key=lambda z: z[0]) if choices else None

    def _launch(self, px, feet, row, direction, gap=None, purpose='bomb'):
        key = None if gap is None else (round(self.rows[row]['y']), round(gap[1]), round(gap[2]))
        self.jump = {'x': px, 'feet': feet, 'row': row, 'dir': direction, 'n': 0, 'seen': False, 'down': False, 'stable': 0, 'boost': False, 'failed': False, 'gap_key': key, 'gap': gap, 'purpose': purpose, 'samples': [(0, px, feet)], 'walk': self.walk_step}
        self.climb = None
        self.stop_jump = None
        self.last_fire = self.t
        return 1

    def _learn_jump(self, j, px, feet, dy):
        if j['boost'] or j['failed']:
            return
        samples = j['samples']
        heights = [(t, j['feet'] - f) for t, x, f in samples]
        peak = max(h for t, h in heights)
        n = j['n']
        if not 3 <= n <= 22 or not 4 <= peak <= 45:
            return
        h = j['feet'] - feet
        duration = n + h / max(0.75, dy) if dy > 0.2 else float(n)
        duration = max(n - 1.0, min(n + 1.0, duration))
        duration = max(3.0, min(23.0, duration))
        if not self.physics_known:
            self.duration = duration
            self.peak = peak
        else:
            self.duration = 0.75 * self.duration + 0.25 * duration
            self.peak = 0.75 * self.peak + 0.25 * peak
        profile = [(0.0, 0.0)]
        for t, height in heights[1:]:
            u = t / duration
            if 0 < u < 1:
                profile.append((u, max(0.0, height)))
        profile.append((1.0, 0.0))
        self.profile = profile
        self.physics_known = True
        self.calibration = 2
        if j['dir']:
            speeds = []
            for a, b in zip(samples, samples[1:]):
                speed = j['dir'] * (b[1] - a[1])
                if speed > 0.2 and b[0] < duration - 0.5:
                    speeds.append(speed)
            if speeds:
                factor = _median(speeds) / max(0.5, j['walk'])
                if 0.35 <= factor <= 3:
                    self.run_factor = 0.7 * self.run_factor + 0.3 * factor if self.run_known else factor
                    self.run_known = True

    def _jump_advance(self, px, feet, dx, dy):
        j = self.jump
        j['n'] += 1
        j['samples'].append((j['n'], px, feet))
        height = j['feet'] - feet
        if height > 1.0:
            j['seen'] = True
        if dy > 0.25 and j['seen']:
            j['down'] = True
        j['stable'] = j['stable'] + 1 if abs(dy) < 0.4 else 0
        if self.score_delta >= 100 and self.score_delta % 125 == 0:
            j['boost'] = True
        row = self._nearest(feet)
        distance = abs(feet - self.rows[row]['y'] - self.offset)
        supported = self._solid(row, px, 1)
        same_landing = row == j['row'] and abs(height) <= 2.8 and dy >= -0.2 and distance <= 4 and supported
        higher_landing = row < j['row'] and height > 15 and distance <= 5 and supported and j['stable'] >= 2
        if j['seen'] and j['n'] >= 3 and ((j['down'] and same_landing) or higher_landing):
            if higher_landing:
                j['boost'] = True
            else:
                self._learn_jump(j, px, feet, dy)
            self.jump = None
            if row != j['row']:
                self.route = None
                self.entry_target = None
                self.last_row = None
            return None
        if height < -9:
            self._gap_failure()
            if j['stable'] >= 2 or j['n'] > 20:
                self.jump = None
                self.route = None
                return None
        if not j['seen'] and j['n'] >= 4:
            if j['purpose'] == 'calibrate' and self.calibration_tries < 2:
                self.calibration = 0
            self.jump = None
            return None
        if j['n'] > 28:
            self.jump = None
            self.route = None
            return None
        d = j['dir']
        if not d:
            return 0
        spans = self.rows[j['row']]['spans']
        projected = px + d * self.walk_step
        if projected < spans[0][0] + 1 or projected > spans[-1][1] - 1:
            return 0
        if j['down'] and height < 5 and j['gap'] is None and self.route is not None:
            target = self.route['link']['x'] + self.entry_bias
            if abs(target - px) <= self.walk_step + 1 and self._solid(j['row'], px, -1):
                return 0
        return 3 if d > 0 else 4

    def _fallback(self):
        data = self.data
        if data.get('Player'):
            p = max(data['Player'], key=lambda z: z[2] * z[3])
            px, feet = p[0] + p[2] / 2, p[1] + p[3]
            for kind in ('MagicBomb', 'Bomb'):
                for b in data.get(kind, []):
                    if abs(b[0] + b[2] / 2 - px) < 20 and abs(b[1] + b[3] - feet) < 12 and self.t - self.last_fire > 8:
                        self.last_fire = self.t
                        return 1
            choices = []
            for x, y, w, h, value in data.get('Ladder', []):
                if y < feet - 4:
                    choices.append((abs(y + h - feet) * 3 + abs(x + w / 2 - px), x + w / 2))
            if choices:
                target = min(choices)[1] + self.entry_bias
                return 2 if abs(target - px) < 4 else 3 if target > px else 4
            return 2
        if self.t < 150 or any(data.values()):
            return 0
        k = self.t % 64
        if k in (14, 30, 46, 60):
            return 1
        return 2 if k < 12 or k >= 52 else 3 if k < 32 else 4

    def _step(self, observation):
        data = _read(observation)
        self.data = data
        self._geometry(data['Platform'], data['Ladder'])
        self._track(data)
        visible = bool(data['Lives'])
        respawn = visible and not self.life_visible
        self.life_visible = visible
        self.score_delta = 0
        if data['PlayerScore']:
            value = data['PlayerScore'][0][4]
            if value is not None:
                if self.score is not None:
                    delta = (value - self.score) % 10000
                    if delta < 2500:
                        self.score_delta = delta
                self.score = value
        if data['BonusPoints']:
            value = data['BonusPoints'][0][4]
            if value is not None:
                if self.bonus is not None and value > self.bonus + 100:
                    respawn = True
                self.bonus = value
        if respawn:
            self._clear_motion(True)
            self.prev = None
            self.floor_time = self.t
        if not data['Player']:
            self.missing += 1
            if self.missing >= 2:
                self._clear_motion(True)
            self.prev = None
            return self._fallback() if not any(data.values()) else 0
        self.missing = 0
        x, y, pw, ph = max(data['Player'], key=lambda b: b[2] * b[3])[:4]
        px, feet = x + pw / 2, y + ph
        dx = px - self.prev[0] if self.prev is not None else 0.0
        dy = feet - self.prev[1] if self.prev is not None else 0.0
        if self.prev is not None and (dy > 48 or abs(dx) > 65):
            self._clear_motion(True)
            dx = dy = 0.0
        elif self.prev is not None and dy < -65:
            self._clear_motion()
            dx = dy = 0.0
        if self.jump is None and self.climb is None and self.last_action in (3, 4) and abs(dy) < 0.6:
            sign = 1 if self.last_action == 3 else -1
            if 0.5 <= sign * dx <= 14:
                self.walk_samples.append(abs(dx))
                self.walk_samples = self.walk_samples[-9:]
                self.walk_step = max(1.0, min(12.0, _median(self.walk_samples)))
            self.stuck = self.stuck + 1 if abs(dx) < 0.2 else 0
        else:
            self.stuck = 0
        if self.climb is not None:
            sign = -1 if self.climb['action'] == 2 else 1
            if 0.5 <= sign * dy <= 12:
                self.climb_samples.append(abs(dy))
                self.climb_samples = self.climb_samples[-9:]
                self.climb_step = max(1.0, min(10.0, _median(self.climb_samples)))
        self.prev = (px, feet)
        if not self.rows:
            return self._fallback()
        if self.jump is None and self.climb is None and abs(dy) < 0.4:
            candidates = [(abs(feet - r['y']), i) for i, r in enumerate(self.rows) if self._solid(i, px, 2)]
            if candidates:
                rr = min(candidates)[1]
                diff = feet - self.rows[rr]['y']
                if abs(diff) <= 12 and (not self.offset_ready or abs(diff - self.offset) <= 4):
                    self.offset_samples.append(diff)
                    self.offset_samples = self.offset_samples[-15:]
                    self.offset = _median(self.offset_samples)
                    self.offset_ready = True
        if self.jump is not None:
            action = self._jump_advance(px, feet, dx, dy)
            if action is not None:
                return action
        if self.climb is not None:
            action = self._climb_advance(px, feet, pw, ph, dy)
            if action is not None:
                return action
        row = self._nearest(feet)
        distance = abs(feet - self.rows[row]['y'] - self.offset)
        grounded = distance <= 5 and abs(dy) <= 2.2
        if not grounded:
            self.ground_ticks = 0
            possible = []
            if self.last_action in (2, 5):
                for link in self.links:
                    upper = self.rows[link['u']]['y'] + self.offset
                    lower = self.rows[link['d']]['y'] + self.offset
                    if upper + 1 < feet < lower - 1 and abs(px - link['x'] - self.entry_bias) < max(8.0, link['w'] / 2 + 4):
                        possible.append((abs(px - link['x'] - self.entry_bias), link))
            if possible:
                link = min(possible, key=lambda z: z[0])[1]
                action = 5 if self.last_action == 5 else 2
                source, dest = (link['u'], link['d']) if action == 5 else (link['d'], link['u'])
                return self._start_climb({'link': link, 'from': source, 'to': dest, 'action': action}, px, feet, True)
            if dy > 0.3:
                below = [i for i, r in enumerate(self.rows) if r['y'] + self.offset >= feet - 3]
                rr = below[0] if below else len(self.rows) - 1
                choices = []
                for a, b in self.rows[rr]['spans']:
                    m = min(2.0, (b - a) / 2)
                    xx = max(a + m, min(b - m, px))
                    choices.append((abs(xx - px), xx))
                target = min(choices)[1]
                return 3 if target > px + 1 else 4 if target < px - 1 else 0
            if abs(dx) > 0.3 and self.last_action in (3, 4):
                return self.last_action
            return 0
        self.ground_ticks = self.ground_ticks + 1 if abs(dy) < 0.5 else 0
        if row != self.last_row:
            self.route = None
            self.entry_target = None
            self.last_row = row
            self.floor_time = self.t
            self.top_wait = 0
            self.entry_wait = 0
        goal = self._goal(data, pw)
        if self.route is not None and self.t - self.floor_time > 225:
            self._info(self.route['link'])['block'] = self.t + 100
            self.route = None
            self.entry_target = None
            self.floor_time = self.t - 90
        route = self._plan(row, px, goal)
        target = self._align(route, px, pw) if route is not None else goal
        tolerance = max(1.2, self.walk_step * 0.45)
        delta = target - px
        direction = 1 if delta > tolerance else -1 if delta < -tolerance else 0
        base_action = 3 if direction > 0 else 4 if direction < 0 else 0
        running = 1 if self.last_action == 3 and dx > 0.3 else -1 if self.last_action == 4 and dx < -0.3 else 0
        gap = self._next_gap(row, px, target, direction) if direction else None
        if self.stop_jump is not None:
            wanted = self.stop_jump
            self.stop_jump = None
            hit = self._hit(px, feet, pw, ph, horizon=3.5)
            if wanted == row and row > 0 and hit is not None and hit[2] and self.t - self.last_fire > 3:
                return self._launch(px, feet, row, 0)
        if self.calibration == 1:
            self.calibration = 2
            if row > 0 and abs(dx) < 0.3:
                self.calibration_tries += 1
                return self._launch(px, feet, row, 0, purpose='calibrate')
        if self.calibration == 0 and not self.physics_known and self.calibration_tries < 2 and row > 0 and self.t > 8 and self.t - self.last_fire > 12 and self.ground_ticks >= 2:
            if self._solid(row, px, -3) and self._hit(px, feet, pw, ph, horizon=5.0) is None:
                self.calibration = 1
                return 0
        if gap is not None:
            near, a, b = gap
            launch_margin = max(2.0, min(3.5, pw * 0.35))
            if near <= self.walk_step + launch_margin:
                if row == 0:
                    self.route = None
                    self.entry_target = None
                    return 2
                if running == direction and self.t - self.last_fire > 3:
                    return self._launch(px, feet, row, direction, gap, 'gap')
                back = px - direction * self.walk_step
                if self._solid(row, back, -1):
                    return 4 if direction > 0 else 3
                if near > self.walk_step + launch_margin:
                    return base_action
                return self._launch(px, feet, row, 0, gap, 'gap')
        hit = self._hit(px, feet, pw, ph, direction * self.walk_step, horizon=3.5)
        if hit is not None:
            tt, bomb, rolling = hit
            aligned = route is not None and direction == 0
            if aligned:
                sign = -1 if route['action'] == 2 else 1
                climb_hit = self._hit(px, feet, pw, ph, 0, sign * self.climb_step, 3.0)
                if climb_hit is None and bomb['kind'] != 'MagicBomb':
                    return self._start_climb(route, px, feet)
            if rolling and row > 0 and self.t - self.last_fire > 3:
                trigger = 3.0 if bomb['kind'] == 'MagicBomb' else 2.75
                if tt <= trigger:
                    safe, jump_hit = self._jump_check(row, px, feet, pw, ph, running)
                    acceptable = jump_hit is None or jump_hit[0] > max(4.5, tt + 2)
                    if safe and acceptable:
                        return self._launch(px, feet, row, running)
                    if running and not safe and tt >= 1.25:
                        standing_safe, standing_hit = self._jump_check(row, px, feet, pw, ph, 0)
                        if standing_safe:
                            self.stop_jump = row
                            return 0
                    if safe and tt < 0.75 and (jump_hit is None or jump_hit[0] > tt + 0.25):
                        return self._launch(px, feet, row, running)
                    return self._evade(row, px, feet, pw, ph, direction)
            elif tt <= 3.0:
                return self._evade(row, px, feet, pw, ph, direction)
        if route is not None and direction == 0:
            sign = -1 if route['action'] == 2 else 1
            end = self.rows[route['to']]['y'] + self.offset
            horizon = min(10.0, abs(end - feet) / max(1.0, self.climb_step) + 1)
            def path(t):
                ff = feet + sign * self.climb_step * t
                ff = max(end, ff) if sign < 0 else min(end, ff)
                return px, ff
            moving_hit = self._hit(px, feet, pw, ph, horizon=horizon, path=path)
            holding_hit = self._hit(px, feet, pw, ph, horizon=min(4.0, horizon))
            if moving_hit is not None and holding_hit is None and self.entry_wait < 12:
                self.entry_wait += 1
                return 0
            return self._start_climb(route, px, feet)
        if direction == 0:
            self.top_wait += 1
            if row == 0 and self.top_wait > 14:
                d = 1 if goal > px else -1
                if self.top_wait % 24 >= 12:
                    d = -d
                if self._solid(row, px + d * self.walk_step, -1):
                    return 3 if d > 0 else 4
            return 2
        self.top_wait = 0
        if self.stuck >= 4:
            if route is not None and abs(px - route['link']['x'] - self.entry_bias) < 18:
                return self._start_climb(route, px, feet)
            if row > 0 and self.t - self.last_fire > 12:
                return self._launch(px, feet, row, running)
            return 2
        projected = px + direction * self.walk_step
        spans = self.rows[row]['spans']
        if projected < spans[0][0] + 1 or projected > spans[-1][1] - 1:
            if route is not None and abs(px - route['link']['x'] - self.entry_bias) < 15:
                return self._start_climb(route, px, feet)
            return 2
        if not self._solid(row, projected, 0) and gap is None:
            if row > 0 and running == direction and self.t - self.last_fire > 3:
                return self._launch(px, feet, row, direction)
            return 0
        return base_action
