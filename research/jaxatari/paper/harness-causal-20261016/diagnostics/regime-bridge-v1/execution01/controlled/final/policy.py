import math
import json
import heapq

_NAMES = {s.lower(): s for s in ('Player', 'Kong', 'Princess', 'Bomb', 'MagicBomb', 'Platform', 'Ladder', 'PlayerScore', 'BonusPoints', 'Lives')}
_HUD = {'PlayerScore', 'BonusPoints', 'Lives'}
_DEFAULT = {'Player': (8, 16), 'Kong': (16, 22), 'Princess': (8, 14), 'Bomb': (6, 8), 'MagicBomb': (6, 8), 'Platform': (24, 2), 'Ladder': (6, 20)}
_LIMIT = {'Player': (24, 35), 'Kong': (48, 55), 'Princess': (24, 35), 'Bomb': (20, 22), 'MagicBomb': (20, 22), 'Platform': (161, 18), 'Ladder': (32, 48)}


def _num(v):
    if isinstance(v, bool):
        return None
    try:
        n = float(v)
        return n if math.isfinite(n) else None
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
    if s.endswith('object'):
        s = s[:-6]
    return _NAMES.get(s) or _NAMES.get(s[:-1] if s.endswith('s') else s)


def _box(v, category, mode='', depth=0):
    if depth > 7:
        return None
    x = y = w = h = None
    centered = False
    sequence = False
    if isinstance(v, dict):
        fmt = str(v.get('bbox_format', v.get('coordinate_format', v.get('format', mode))) or '').lower().replace('_', '')
        for key in ('xywh', 'xyxy', 'bbox_xywh', 'bbox_xyxy', 'bbox', 'bounding_box', 'boundingBox', 'box', 'rect', 'bounds', 'geometry'):
            if key in v and v[key] is not v:
                fm = 'xyxy' if key in ('xyxy', 'bbox_xyxy') else 'xywh' if key in ('xywh', 'bbox_xywh') else fmt
                b = _box(v[key], category, fm, depth + 1)
                if b is not None:
                    return b
        x = _num(v.get('x', v.get('left', v.get('x1', v.get('xmin')))))
        y = _num(v.get('y', v.get('top', v.get('y1', v.get('ymin')))))
        w = _num(v.get('w', v.get('width')))
        h = _num(v.get('h', v.get('height')))
        pos = v.get('xy', v.get('position', v.get('pos', v.get('top_left', v.get('topLeft')))))
        if pos is None and x is None and y is None:
            pos = v.get('center')
            centered = pos is not None
        if isinstance(pos, dict):
            if x is None:
                x = _num(pos.get('x', pos.get('left')))
            if y is None:
                y = _num(pos.get('y', pos.get('top')))
        elif isinstance(pos, (tuple, list)) and len(pos) >= 2:
            if x is None:
                x = _num(pos[0])
            if y is None:
                y = _num(pos[1])
        if x is None and y is None and 'cx' in v and 'cy' in v:
            x, y = _num(v['cx']), _num(v['cy'])
            centered = True
        size = v.get('wh', v.get('size', v.get('dimensions', v.get('extent'))))
        if isinstance(size, dict):
            if w is None:
                w = _num(size.get('w', size.get('width', size.get('x'))))
            if h is None:
                h = _num(size.get('h', size.get('height', size.get('y'))))
        elif isinstance(size, (tuple, list)) and len(size) >= 2:
            if w is None:
                w = _num(size[0])
            if h is None:
                h = _num(size[1])
        right = _num(v.get('right', v.get('x2', v.get('xmax'))))
        bottom = _num(v.get('bottom', v.get('y2', v.get('ymax'))))
        corner = v.get('bottom_right', v.get('bottomRight'))
        if isinstance(corner, (list, tuple)) and len(corner) >= 2:
            right, bottom = _num(corner[0]), _num(corner[1])
        if w is None and right is not None and x is not None:
            w = right - x
        if h is None and bottom is not None and y is not None:
            h = bottom - y
    elif isinstance(v, (list, tuple)):
        if len(v) == 1 and isinstance(v[0], (dict, list, tuple)):
            return _box(v[0], category, mode, depth + 1)
        if v and isinstance(v[0], (list, tuple)) and len(v[0]) >= 4:
            return _box(v[0], category, mode, depth + 1)
        if len(v) == 2 and all(isinstance(a, (list, tuple)) and len(a) == 2 for a in v):
            x, y = _num(v[0][0]), _num(v[0][1])
            w, h = _num(v[1][0]), _num(v[1][1])
        elif len(v) >= 4:
            x, y, w, h = (_num(v[i]) for i in range(4))
            sequence = True
        elif len(v) == 2:
            x, y = _num(v[0]), _num(v[1])
    if x is None or y is None:
        return None
    if sequence and w is not None and h is not None:
        corners = mode in ('xyxy', 'ltrb', 'corners', 'x1y1x2y2')
        if not mode:
            mw, mh = _LIMIT.get(category, (160, 250))
            plausible = 0 < w - x <= mw and 0 < h - y <= mh
            if plausible and (w > mw or h > mh or x + w > 163 or y + h > 253):
                corners = True
            if category in ('Player', 'Bomb', 'MagicBomb', 'Princess') and 0 <= x < w <= 1 and 0 <= y < h <= 1 and h > 0.3:
                corners = True
        if corners:
            w, h = w - x, h - y
        if mode in ('cxcywh', 'center'):
            centered = True
    dw, dh = _DEFAULT.get(category, (0, 0))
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
    budget = [7000]

    def visit(v, hint=None, depth=0):
        if depth > 16 or budget[0] <= 0:
            return
        budget[0] -= 1
        if isinstance(v, dict):
            category = None
            for key in ('category', 'class_name', 'object_type', 'type', 'label', 'class', 'kind', 'name', 'object_class'):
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
                if str(key).lower() in ('rgb', 'image', 'pixels', 'framebuffer', 'ram', 'rgb_frame'):
                    continue
                child_hint = _cat(key) or category
                if isinstance(item, (dict, list, tuple)) or _cat(key):
                    visit(item, child_hint, depth + 1)
        elif isinstance(v, (list, tuple)):
            if v and _cat(v[0]):
                visit(v[1:], _cat(v[0]), depth + 1)
                return
            if hint:
                b = _box(v, hint)
                if b is not None:
                    value = None
                    if len(v) >= 5:
                        for item in v[4:]:
                            z = _num(item)
                            if z is not None:
                                value = z
                                break
                    elif len(v) == 2 and isinstance(v[0], (dict, list, tuple)):
                        value = _num(v[1])
                    if hint in _HUD or (b[2] > 0 and b[3] > 0):
                        out[hint].append(b + (value,))
                    return
            if v and all(isinstance(a, (int, float, bool)) for a in v[:8]):
                return
            for item in v:
                visit(item, hint, depth + 1)
        elif hint in _HUD:
            value = _num(v)
            if value is not None:
                out[hint].append((0.0, 0.0, 0.0, 0.0, value))
        elif not isinstance(v, (str, bytes, int, float, bool, type(None))):
            d = {}
            for key in ('category', 'class_name', 'xywh', 'xyxy', 'xy', 'wh', 'bbox', 'x', 'y', 'w', 'h', 'width', 'height', 'position', 'size', 'value', 'objects', 'entities', 'observation', 'state'):
                try:
                    item = getattr(v, key, None)
                    if item is not None:
                        d[key] = item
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
    for category in out:
        out[category] = list(dict.fromkeys(out[category]))
    return out


def _median(values):
    s = sorted(values)
    return s[len(s) // 2]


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
        self.climbing = None
        self.pending_jump = None
        self.tracks = []
        self.bombs = []
        self.walk_step = 4.0
        self.walk_samples = []
        self.climb_step = 3.0
        self.climb_samples = []
        self.jump_range = 32.0
        self.duration = 8.0
        self.peak = 16.0
        self.range_samples = []
        self.duration_samples = []
        self.peak_samples = []
        self.jump_known = False
        self.physics_known = False
        self.calibrated = False
        self.offset = 0.0
        self.offset_ready = False
        self.offset_samples = []
        self.entry_bias = 0.0
        self.ladder_info = {}
        self.gap_failures = {}
        self.last_fire = -100
        self.last_row = None
        self.floor_time = 0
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
            self.climbing = None
            self.pending_jump = None
            try:
                action = self._fallback()
            except Exception:
                action = self._blind()
        if type(action) is not int or not 0 <= action <= 17:
            action = 0
        self.last_action = action
        return action

    def _blind(self):
        k = self.t % 72
        if k in (0, 12, 28, 44, 60):
            return 1
        if k < 20 or 40 <= k < 52:
            return 2
        return 3 if k < 40 else 4

    def _fail_gap(self):
        if self.jump is not None:
            key = self.jump.get('gap_key')
            if key is not None and not self.jump.get('failed'):
                self.gap_failures[key] = self.gap_failures.get(key, 0) + 1
                self.jump['failed'] = True

    def _clear(self, failure=False):
        if failure:
            self._fail_gap()
        self.route = None
        self.jump = None
        self.climbing = None
        self.pending_jump = None
        self.last_row = None
        self.stuck = 0
        self.entry_wait = 0
        self.top_wait = 0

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
        self._clear()
        rows = []
        for x, y, w, h in sorted(ps, key=lambda z: (z[1], z[0])):
            if w < 1.5 or h <= 0:
                continue
            a, b = max(0.0, x), min(160.0, x + w)
            if b <= a:
                continue
            if rows and abs(rows[-1]['y'] - y) <= 3.0:
                rows[-1]['spans'].append((a, b))
            else:
                rows.append({'y': y, 'spans': [(a, b)]})
        if not rows and ls:
            for y in sorted(v for x, y, w, h in ls for v in (y, y + h)):
                if not rows or y - rows[-1]['y'] > 12:
                    rows.append({'y': y, 'spans': [(0.0, 160.0)]})
        for row in rows:
            spans = []
            for a, b in sorted(row['spans']):
                if spans and a <= spans[-1][1] + 0.1:
                    spans[-1] = (spans[-1][0], max(b, spans[-1][1]))
                else:
                    spans.append((a, b))
            row['spans'] = spans
        self.rows = rows
        self.links = []
        if len(rows) < 2:
            return
        groups = []
        for x, y, w, h in sorted(ls, key=lambda z: (z[0] + z[2] / 2, z[1])):
            if w <= 0 or h <= 0:
                continue
            cx = x + w / 2
            match = None
            for g in groups:
                if abs(cx - g['x']) <= 3 and y <= g['b'] + 7 and y + h >= g['a'] - 7:
                    match = g
                    break
            if match is None:
                groups.append({'x': cx, 'a': y, 'b': y + h, 'w': w})
            else:
                match['a'] = min(match['a'], y)
                match['b'] = max(match['b'], y + h)
                match['w'] = max(match['w'], w)
        used = set()
        for g in groups:
            u = min(range(len(rows)), key=lambda i: abs(rows[i]['y'] - g['a']))
            d = min(range(len(rows)), key=lambda i: abs(rows[i]['y'] - g['b']))
            if u == d:
                mid = (g['a'] + g['b']) / 2
                above = [i for i, row in enumerate(rows) if row['y'] < mid]
                below = [i for i, row in enumerate(rows) if row['y'] > mid]
                if not above or not below:
                    continue
                u, d = above[-1], below[0]
            if u > d:
                u, d = d, u
            for i in range(u, d):
                lk = (round(g['x'], 1), round(rows[i]['y'], 1), round(rows[i + 1]['y'], 1))
                if lk not in used:
                    used.add(lk)
                    self.links.append({'u': i, 'd': i + 1, 'x': g['x'], 'w': g['w'], 'key': lk})

    def _solid(self, row, x, margin=0.0):
        return 0 <= row < len(self.rows) and any(a - margin <= x <= b + margin for a, b in self.rows[row]['spans'])

    def _nearest(self, feet):
        return min(range(len(self.rows)), key=lambda i: abs(feet - self.rows[i]['y'] - self.offset))

    def _range(self):
        return max(8.0, self.jump_range if self.jump_known else self.walk_step * self.duration)

    def _info(self, link):
        key = link['key']
        if key not in self.ladder_info:
            self.ladder_info[key] = {'bad_u': [], 'bad_d': [], 'bias_u': None, 'bias_d': None, 'fails': 0, 'block': 0}
        return self.ladder_info[key]

    def _track(self, data):
        current = []
        for kind in ('Bomb', 'MagicBomb'):
            for x, y, w, h, value in data[kind]:
                current.append({'x': x + w / 2, 'y': y, 'w': w, 'h': h, 'kind': kind, 'vx': None, 'vy': 0.0, 'age': 1, 't': self.t})
        pairs = []
        for i, b in enumerate(current):
            for j, old in enumerate(self.tracks):
                dt = self.t - old['t']
                if b['kind'] != old['kind'] or not 1 <= dt <= 3:
                    continue
                dx, dy = b['x'] - old['x'], b['y'] - old['y']
                if abs(dx) > 28 * dt or abs(dy) > 40 * dt:
                    continue
                ov = old['vx'] if old['vx'] is not None else 0.0
                error = (dx - ov * dt) ** 2 + 0.7 * (dy - old['vy'] * dt) ** 2
                pairs.append((error, i, j, dt))
        ni, oi = set(), set()
        for error, i, j, dt in sorted(pairs):
            if i in ni or j in oi:
                continue
            ni.add(i)
            oi.add(j)
            b, old = current[i], self.tracks[j]
            vx, vy = (b['x'] - old['x']) / dt, (b['y'] - old['y']) / dt
            if old['vx'] is not None and vx * old['vx'] > 0:
                vx = 0.8 * vx + 0.2 * old['vx']
            b['vx'] = max(-18.0, min(18.0, vx))
            b['vy'] = max(-20.0, min(24.0, vy))
            b['age'] = old['age'] + 1
        for j, old in enumerate(self.tracks):
            if j not in oi and self.t - old['t'] == 1:
                current.append(old)
        self.tracks = current[:48]
        self.bombs = []
        for b in self.tracks:
            dt = self.t - b['t']
            q = dict(b)
            q['x'] += (q['vx'] or 0.0) * dt
            q['y'] += q['vy'] * dt
            if -12 <= q['x'] <= 172 and -20 <= q['y'] <= 250:
                self.bombs.append(q)

    def _threat(self, px, feet, pw, ph, vx=0.0, vy=0.0, horizon=3.0):
        best = None
        for b in self.bombs:
            rolling = abs(b['vy']) < 3.2 and abs(b['y'] + b['h'] - feet) < 15 and b['y'] > feet - ph - 5
            bv = b['vx']
            if bv is None:
                bv = (-1 if b['x'] > px else 1) * max(2.0, self.walk_step * 0.75) if rolling else 0.0
            radius = (pw + b['w']) / 2 + 0.6
            for k in range(int(horizon * 2) + 1):
                tt = k / 2.0
                if best is not None and tt > best[0]:
                    break
                bx = b['x'] + bv * tt
                by = b['y'] + b['vy'] * tt
                pf = feet + vy * tt
                if abs(bx - px - vx * tt) <= radius and by < pf - 0.5 and by + b['h'] > pf - ph + 2:
                    candidate = (tt, b, rolling, bv)
                    if best is None or tt < best[0] or (tt == best[0] and b['kind'] == 'MagicBomb'):
                        best = candidate
                    break
        return best

    def _avoid(self, row, px, feet, pw, ph, direction):
        choices = []
        for d in set((direction, 0, -1, 1)):
            if d and not all(self._solid(row, px + d * self.walk_step * f, -1) for f in (0.5, 1.0, 1.5)):
                continue
            hit = self._threat(px, feet, pw, ph, d * self.walk_step, 0, 3.0)
            cost = 0.0 if hit is None else 100.0 / (hit[0] + 0.3)
            cost += 0.0 if d == direction else 0.3 if d == 0 else 0.5
            for b in self.bombs:
                by = b['y'] + b['vy']
                if by < feet and by + b['h'] > feet - ph:
                    cost += 1.0 / (abs(b['x'] + (b['vx'] or 0.0) - px - d * self.walk_step) + 1)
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
                cost += 16.0 + width * 0.25
                if width > self._range() - 3:
                    cost += 200.0 + 35.0 * (width - self._range() + 3)
                key = (round(self.rows[row]['y']), round(a), round(b))
                cost += 120.0 * self.gap_failures.get(key, 0)
        if not self._solid(row, target, 4):
            cost += 150.0
        return cost

    def _goal(self, data, pw):
        if data['Princess']:
            p = data['Princess'][0]
            goal = p[0] + p[2] / 2
        elif data['Kong']:
            p = data['Kong'][0]
            goal = 145.0 if p[0] + p[2] / 2 < 80 else 15.0
        else:
            goal = 145.0
        choices = []
        for a, b in self.rows[0]['spans']:
            margin = min(pw / 2, (b - a) / 2)
            xx = max(a + margin, min(b - margin, goal))
            choices.append((abs(xx - goal), xx))
        return min(choices)[1]

    def _plan(self, row, px, goal):
        if self.route is not None and self.route['from'] == row:
            if self.t >= self._info(self.route['link'])['block']:
                return self.route
        self.route = None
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
        for i, (ri, xi) in enumerate(nodes):
            for j in range(i):
                rj, xj = nodes[j]
                if ri == rj:
                    cost = self._walk_cost(ri, xi, xj)
                    if cost < 1e7:
                        edges[i].append((j, cost, None, 0))
                        edges[j].append((i, cost, None, 0))
        for a, b, link in endpoints:
            info = self._info(link)
            height = self.rows[link['d']]['y'] - self.rows[link['u']]['y']
            cost = height / max(1.0, self.climb_step) + 2.0
            penalty = min(30.0, info['fails'] * 2.0) + (180.0 if self.t < info['block'] else 0.0)
            edges[b].append((a, cost + penalty, link, 2))
            edges[a].append((b, cost + penalty + 6.0, link, 5))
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
                    return self.route
            return None
        candidates = [link for link in self.links if link['d'] == row]
        if candidates:
            link = min(candidates, key=lambda q: self._walk_cost(row, px, q['x']) + (180 if self.t < self._info(q)['block'] else 0))
            self.route = {'link': link, 'from': row, 'to': link['u'], 'action': 2}
        elif row > 0:
            fy = self.rows[row]['y']
            possible = []
            for x, y, w, h, value in self.ladders:
                if y < fy - 4:
                    possible.append((abs(y + h - fy) * 3 + abs(x + w / 2 - px), x, y, w, h))
            if possible:
                _, x, y, w, h = min(possible)
                upper = min(range(row), key=lambda r: abs(self.rows[r]['y'] - y))
                link = {'u': upper, 'd': row, 'x': x + w / 2, 'w': w, 'key': (round(x + w / 2, 1), round(self.rows[upper]['y'], 1), round(fy, 1))}
                self.route = {'link': link, 'from': row, 'to': upper, 'action': 2}
        return self.route

    def _alignment(self, route, px, pw):
        link = route['link']
        info = self._info(link)
        suffix = 'u' if route['action'] == 2 else 'd'
        bias = info['bias_' + suffix]
        base = link['x'] + (self.entry_bias if bias is None else bias)
        if abs(px - base) > max(18.0, self.walk_step * 2.5):
            return base
        bad = [v for v in info['bad_' + suffix] if self.t - v[2] < 400]
        info['bad_' + suffix] = bad
        window = max(10.0, (link['w'] + pw) / 2 + self.walk_step)
        choices = []
        for k in range(-5, 6):
            xx = px + k * self.walk_step
            if abs(xx - base) > window or not self._solid(route['from'], xx, 3):
                continue
            penalty = sum(40.0 * count for bx, count, when in bad if abs(xx - bx) < max(1.3, self.walk_step * 0.36))
            choices.append((2.0 * abs(xx - base) + 0.2 * abs(xx - px) + penalty, abs(k), xx))
        return min(choices)[2] if choices else base

    def _bad_entry(self, c):
        info = self._info(c['link'])
        suffix = 'u' if c['action'] == 2 else 'd'
        records = info['bad_' + suffix]
        for record in records:
            if abs(record[0] - c['startx']) < 1.5:
                record[1] += 1
                record[2] = self.t
                break
        else:
            records.append([c['startx'], 1, self.t])
        info['bad_' + suffix] = records[-16:]
        info['fails'] += 1
        if info['fails'] % 7 == 0:
            info['block'] = self.t + 80
            self.route = None
        if info['fails'] % 16 == 0:
            info['bad_' + suffix] = []
            biases = (0.0, -3.0, 3.0, -6.0, 6.0)
            info['bias_' + suffix] = biases[(info['fails'] // 16) % len(biases)]

    def _start_climb(self, route, px, feet, started=False):
        self.climbing = {'link': route['link'], 'from': route['from'], 'to': route['to'], 'action': route['action'], 'startx': px, 'startfeet': feet, 'started': started, 'learned': False, 'n': 0, 'stall': 0, 'finish': 0, 'wait': 0, 'reverse': 0}
        self.entry_wait = 0
        return route['action']

    def _climb_advance(self, px, feet, pw, ph, dy):
        c = self.climbing
        c['n'] += 1
        sign = -1 if c['action'] == 2 else 1
        target = self.rows[c['to']]['y'] + self.offset
        if sign * (feet - c['startfeet']) > 1.5:
            c['started'] = True
        intended = self.last_action == c['action']
        c['stall'] = c['stall'] + 1 if intended and sign * dy < 0.2 else 0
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
        near_end = c['started'] and sign * (feet - target) >= -3.0
        c['finish'] = c['finish'] + 1 if near_end and intended and abs(dy) < 0.4 else 0
        reached = c['finish'] >= 2
        if c['started'] and c['stall'] >= 3:
            rr = self._nearest(feet)
            if rr != c['from'] and abs(feet - self.rows[rr]['y'] - self.offset) <= 6:
                reached = True
        if reached:
            self.climbing = None
            self.route = None
            self.last_row = None
            self.floor_time = self.t
            return None
        if not c['started']:
            threat = self._threat(px, feet, pw, ph, horizon=2.0)
            if threat is not None and threat[2] and c['from'] > 0 and self.t - self.last_fire > 4:
                self.climbing = None
                return self._launch(px, feet, c['from'], 0)
            if c['stall'] >= 3:
                self._bad_entry(c)
                self.climbing = None
                return None
        elif c['stall'] >= 7 or c['n'] > 100:
            self._bad_entry(c)
            self.climbing = None
            self.route = None
            return None
        if c['started'] and c['wait'] < 7:
            moving = self._threat(px, feet, pw, ph, 0, sign * self.climb_step, 2.5)
            if moving is not None and moving[0] <= 2:
                hold = self._threat(px, feet, pw, ph, horizon=2.5)
                if hold is None or hold[0] > moving[0] + 0.75:
                    c['wait'] += 1
                    c['stall'] = 0
                    return 0
                reverse = self._threat(px, feet, pw, ph, 0, -sign * self.climb_step, 2.0)
                if moving[0] <= 0.75 and reverse is None and c['reverse'] < 2:
                    c['reverse'] += 1
                    c['wait'] += 1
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
        target = self.route['link']['x'] + self.entry_bias if self.route is not None else None
        self.jump = {'x': px, 'feet': feet, 'row': row, 'dir': direction, 'n': 0, 'seen': False, 'down': False, 'stable': 0, 'peak': 0.0, 'gap_key': key, 'failed': False, 'stopped': False, 'touch': None, 'target': target, 'retried': False, 'boost': False, 'purpose': purpose, 'samples': [(0, px, feet)]}
        self.climbing = None
        self.pending_jump = None
        self.last_fire = self.t
        return 1

    def _learn_jump(self, j):
        if j['boost'] or j['failed'] or j['touch'] is None:
            return
        travel, duration = j['touch']
        if not 3 <= duration <= 20 or not 4 <= j['peak'] <= 42:
            return
        self.duration_samples = (self.duration_samples + [duration])[-7:]
        self.peak_samples = (self.peak_samples + [j['peak']])[-7:]
        self.duration = float(_median(self.duration_samples))
        self.peak = float(_median(self.peak_samples))
        self.physics_known = True
        self.calibrated = True
        if j['dir'] and not j['stopped'] and 8 <= travel <= 100:
            self.range_samples = (self.range_samples + [travel])[-7:]
            self.jump_range = float(_median(self.range_samples))
            self.jump_known = True

    def _jump_advance(self, px, feet, dx, dy):
        j = self.jump
        j['n'] += 1
        j['samples'].append((j['n'], px, feet))
        height = j['feet'] - feet
        if height > 1.25:
            j['seen'] = True
        if dy > 0.3 and j['seen']:
            j['down'] = True
        j['stable'] = j['stable'] + 1 if abs(dy) < 0.4 else 0
        j['peak'] = max(j['peak'], height)
        if self.score_delta >= 125 and self.score_delta % 125 == 0:
            j['boost'] = True
        if height > max(36.0, self.peak + 14.0):
            j['boost'] = True
        rr = self._nearest(feet)
        distance = abs(feet - self.rows[rr]['y'] - self.offset)
        supported = self._solid(rr, px, 1)
        if j['down'] and rr == j['row'] and -4 <= height <= 3.5 and distance <= 4 and supported and j['touch'] is None:
            extra = max(-1.0, min(1.0, height / max(0.75, dy))) if dy > 0.3 else 0.0
            speed = abs(dx) if j['dir'] else 0.0
            j['touch'] = (max(0.0, abs(px - j['x']) + speed * extra), j['n'] + extra)
        same_landing = rr == j['row'] and abs(height) <= 4 and distance <= 4 and supported and abs(dy) < 0.8
        higher_landing = rr < j['row'] and height > 16 and distance <= 5 and supported and j['stable'] >= 2
        if j['seen'] and j['n'] >= 3 and ((j['down'] and same_landing) or higher_landing):
            if higher_landing:
                j['boost'] = True
            self._learn_jump(j)
            self.jump = None
            if rr != j['row']:
                self.route = None
                self.last_row = None
            return None
        if height < -10:
            self._fail_gap()
            j['failed'] = True
            if j['stable'] >= 2 or j['n'] > 22:
                self.jump = None
                self.route = None
                return None
        if not j['seen']:
            if j['n'] == 2 and not j['retried']:
                j['retried'] = True
                j['n'] = 0
                j['x'], j['feet'] = px, feet
                j['samples'] = [(0, px, feet)]
                self.last_fire = self.t
                return 1
            if j['n'] >= 4:
                self.jump = None
                return None
        if j['n'] > 26:
            self.jump = None
            self.route = None
            return None
        if not j['dir'] and j['seen'] and j['n'] == 1 and abs(dx) > max(0.5, self.walk_step * 0.4):
            j['dir'] = 1 if dx > 0 else -1
        d = j['dir']
        if d:
            spans = self.rows[j['row']]['spans']
            projected = px + d * self.walk_step
            if projected < spans[0][0] + 1 or projected > spans[-1][1] - 1:
                j['stopped'] = True
                return 0
            if j['down'] and abs(height) <= 5 and self._solid(j['row'], px, -2):
                target = j['target']
                if target is not None and abs(target - px) < self.walk_step + 1:
                    j['stopped'] = True
                    return 0
        return 3 if d > 0 else 4 if d < 0 else 0

    def _fallback(self):
        data = self.data
        if data['Player']:
            p = max(data['Player'], key=lambda z: z[2] * z[3])
            px, feet = p[0] + p[2] / 2, p[1] + p[3]
            for kind in ('MagicBomb', 'Bomb'):
                for b in data[kind]:
                    if abs(b[0] + b[2] / 2 - px) < 18 and abs(b[1] + b[3] - feet) < 14 and self.t - self.last_fire > 7:
                        self.last_fire = self.t
                        return 1
            choices = []
            for x, y, w, h, value in data['Ladder']:
                if y < feet - 4:
                    choices.append((abs(y + h - feet) * 3 + abs(x + w / 2 - px), x + w / 2))
            if choices:
                target = min(choices)[1] + self.entry_bias
                tolerance = self.walk_step / 2 + 0.85
                return 2 if abs(target - px) <= tolerance else 3 if target > px else 4
            return self._blind()
        return 0 if self.t < 120 else self._blind()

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
                if self.bonus is not None and value > self.bonus + 90:
                    respawn = True
                self.bonus = value
        if respawn:
            self._clear(True)
            self.prev = None
            self.floor_time = self.t
        if not data['Player']:
            self.missing += 1
            if self.missing >= 2:
                self._clear(True)
            self.prev = None
            if (not any(data.values()) and self.missing > 45) or self.missing > 120:
                return self._blind()
            return 0
        self.missing = 0
        x, y, pw, ph = max(data['Player'], key=lambda z: z[2] * z[3])[:4]
        px, feet = x + pw / 2, y + ph
        dx = px - self.prev[0] if self.prev is not None else 0.0
        dy = feet - self.prev[1] if self.prev is not None else 0.0
        if self.prev is not None and (dy > 48 or abs(dx) > 65):
            self._clear(True)
            dx = dy = 0.0
        elif self.prev is not None and dy < -65:
            self._clear()
            dx = dy = 0.0
        if self.jump is None and self.climbing is None and self.last_action in (3, 4) and abs(dy) < 0.7:
            sign = 1 if self.last_action == 3 else -1
            if 0.5 <= sign * dx <= 16:
                self.walk_samples = (self.walk_samples + [abs(dx)])[-9:]
                self.walk_step = max(1.0, min(12.0, float(_median(self.walk_samples))))
            self.stuck = self.stuck + 1 if abs(dx) < 0.2 else 0
        else:
            self.stuck = 0
        if self.climbing is not None:
            sign = -1 if self.climbing['action'] == 2 else 1
            if 0.5 <= sign * dy <= 12:
                self.climb_samples = (self.climb_samples + [abs(dy)])[-9:]
                self.climb_step = max(1.0, min(10.0, float(_median(self.climb_samples))))
        had_previous = self.prev is not None
        self.prev = (px, feet)
        if not self.rows:
            return self._fallback()
        if had_previous and self.jump is None and self.climbing is None and abs(dy) < 0.4:
            candidates = [(abs(feet - row['y']), i) for i, row in enumerate(self.rows) if self._solid(i, px, 2)]
            if candidates:
                rr = min(candidates)[1]
                diff = feet - self.rows[rr]['y']
                if abs(diff) <= 18 and (not self.offset_ready or abs(diff - self.offset) <= 3.5):
                    self.offset_samples = (self.offset_samples + [diff])[-13:]
                    self.offset = float(_median(self.offset_samples))
                    self.offset_ready = True
        if self.jump is not None:
            action = self._jump_advance(px, feet, dx, dy)
            if action is not None:
                return action
        if self.climbing is not None:
            action = self._climb_advance(px, feet, pw, ph, dy)
            if action is not None:
                return action
        row = self._nearest(feet)
        distance = abs(feet - self.rows[row]['y'] - self.offset)
        grounded = distance <= 5.5 and abs(dy) <= 2.0
        if not grounded:
            possible = []
            for link in self.links:
                upper = self.rows[link['u']]['y'] + self.offset
                lower = self.rows[link['d']]['y'] + self.offset
                if upper + 2 < feet < lower - 2 and abs(px - link['x'] - self.entry_bias) <= max(7.0, link['w'] / 2 + 4):
                    if self.last_action in (2, 5) or dy < -0.5:
                        possible.append((abs(px - link['x'] - self.entry_bias), link))
            if possible:
                link = min(possible, key=lambda z: z[0])[1]
                action = 5 if self.last_action == 5 else 2
                source, destination = (link['u'], link['d']) if action == 5 else (link['d'], link['u'])
                return self._start_climb({'link': link, 'from': source, 'to': destination, 'action': action}, px, feet, True)
            if row > 0 and distance <= 8 and 0 < dy <= 4 and self.last_action in (3, 4) and self.t - self.last_fire > 7:
                return self._launch(px, feet, row, 1 if self.last_action == 3 else -1)
            if dy > 0.5:
                below = [i for i, r in enumerate(self.rows) if r['y'] + self.offset >= feet - 3]
                rr = below[0] if below else len(self.rows) - 1
                points = []
                for a, b in self.rows[rr]['spans']:
                    margin = min(2.0, (b - a) / 2)
                    xx = max(a + margin, min(b - margin, px))
                    points.append((abs(xx - px), xx))
                target = min(points)[1]
                return 3 if target > px + 1 else 4 if target < px - 1 else 0
            return self.last_action if self.last_action in (3, 4) and abs(dx) > 0.3 else 2
        if row != self.last_row:
            self.route = None
            self.last_row = row
            self.floor_time = self.t
            self.top_wait = 0
            self.entry_wait = 0
        goal = self._goal(data, pw)
        if self.route is not None and self.t - self.floor_time > 230:
            self._info(self.route['link'])['block'] = self.t + 80
            self.route = None
            self.floor_time = self.t - 80
        route = self._plan(row, px, goal)
        target = self._alignment(route, px, pw) if route is not None else goal
        tolerance = max(1.5, self.walk_step / 2 + 0.85)
        delta = target - px
        direction = 1 if delta > tolerance else -1 if delta < -tolerance else 0
        base_action = 3 if direction > 0 else 4 if direction < 0 else 0
        gap = self._next_gap(row, px, target, direction) if direction else None
        running = 1 if self.last_action == 3 and dx > 0.2 else -1 if self.last_action == 4 and dx < -0.2 else 0
        if self.pending_jump is not None:
            wanted = self.pending_jump
            self.pending_jump = None
            if wanted == row and row > 0:
                return self._launch(px, feet, row, 0)
        hit = self._threat(px, feet, pw, ph, direction * self.walk_step, 0, 3.5)
        if hit is not None:
            tt, bomb, rolling, bv = hit
            if route is not None and direction == 0 and bomb['kind'] != 'MagicBomb':
                sign = -1 if route['action'] == 2 else 1
                climb_hit = self._threat(px, feet, pw, ph, 0, sign * self.climb_step, 3.0)
                if climb_hit is None:
                    return self._start_climb(route, px, feet)
            lead = 2.5
            if self.physics_known:
                lead = max(1.25, min(3.0, self.duration * (0.35 if running else 0.30)))
            if rolling and row > 0 and self.t - self.last_fire > 3 and tt <= lead:
                if running and (bomb['x'] - px) * running > 0 and bv * running >= 0 and abs(bv - running * self.walk_step) < max(1.0, self.walk_step * 0.35) and tt >= 1.0:
                    return 0
                safe = True
                if running:
                    reach = self._range()
                    fractions = (0.90, 1.0, 1.10) if self.jump_known else (0.83, 1.0, 1.12)
                    safe = all(self._solid(row, px + running * reach * f, -1) for f in fractions)
                    if gap is not None and running == direction:
                        near, a, b = gap
                        landing = px + running * reach
                        safe = self._solid(row, landing, -1) and (landing >= b + 2 if running > 0 else landing <= a - 2)
                if not safe and tt >= 1.25:
                    self.pending_jump = row
                    return 0
                return self._launch(px, feet, row, running, gap if running == direction else None)
            if not rolling or row == 0:
                alternative = self._avoid(row, px, feet, pw, ph, direction)
                if alternative != base_action or tt <= 1.0:
                    return alternative
        if route is not None and direction == 0:
            sign = -1 if route['action'] == 2 else 1
            moving = self._threat(px, feet, pw, ph, 0, sign * self.climb_step, 3.0)
            holding = self._threat(px, feet, pw, ph, horizon=3.0)
            if moving is not None and holding is None and self.entry_wait < 8:
                self.entry_wait += 1
                return 0
            return self._start_climb(route, px, feet)
        if direction == 0:
            self.top_wait += 1
            if row == 0 and self.top_wait > 10:
                d = 1 if goal < 80 else -1
                if self.top_wait % 20 >= 10:
                    d = -d
                if self._solid(row, px + d * self.walk_step, -1):
                    return 3 if d > 0 else 4
            return 2
        self.top_wait = 0
        if gap is not None:
            near, a, b = gap
            trigger = self.walk_step + 1.5
            if near <= trigger:
                if row == 0:
                    self.route = None
                    return 2
                if running != direction:
                    back = px - direction * self.walk_step
                    if self._solid(row, back, -1):
                        return 4 if direction > 0 else 3
                    if near > self.walk_step + 0.2:
                        return base_action
                    return self._launch(px, feet, row, 0)
                if self.t - self.last_fire > 3:
                    return self._launch(px, feet, row, direction, gap, 'gap')
        if self.stuck >= 4:
            if route is not None and abs(px - route['link']['x'] - self.entry_bias) < 18:
                return self._start_climb(route, px, feet)
            if row > 0 and self.t - self.last_fire > 10:
                return self._launch(px, feet, row, running)
            return 2
        if not self.calibrated and row > 0 and running == direction and abs(delta) > 42 and self.t > 8:
            clear = max(50.0, self._range() + self.walk_step * 3)
            if all(self._solid(row, px + direction * clear * f, -3) for f in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)):
                self.calibrated = True
                return self._launch(px, feet, row, direction, purpose='calibrate')
        projected = px + direction * self.walk_step
        spans = self.rows[row]['spans']
        if projected < spans[0][0] + 1 or projected > spans[-1][1] - 1:
            if route is not None and abs(px - route['link']['x'] - self.entry_bias) < 18:
                return self._start_climb(route, px, feet)
            return 2
        if not self._solid(row, projected, 0) and gap is None:
            if row > 0 and running == direction and self.t - self.last_fire > 3:
                return self._launch(px, feet, row, direction)
            return 0
        return base_action
