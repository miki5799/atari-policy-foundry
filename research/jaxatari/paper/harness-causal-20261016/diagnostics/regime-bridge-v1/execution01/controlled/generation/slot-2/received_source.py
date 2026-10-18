import math
import json
import heapq

_NAMES = {'player': 'Player', 'kong': 'Kong', 'princess': 'Princess', 'bomb': 'Bomb', 'magicbomb': 'MagicBomb', 'platform': 'Platform', 'ladder': 'Ladder', 'playerscore': 'PlayerScore', 'bonuspoints': 'BonusPoints', 'lives': 'Lives'}
_HUD = {'PlayerScore', 'BonusPoints', 'Lives'}
_DEFAULTS = {'Player': (8, 16), 'Kong': (16, 22), 'Princess': (8, 14), 'Bomb': (6, 8), 'MagicBomb': (6, 8), 'Platform': (24, 2), 'Ladder': (6, 20)}
_LIMITS = {'Player': (20, 30), 'Kong': (44, 48), 'Princess': (22, 30), 'Bomb': (18, 18), 'MagicBomb': (18, 18), 'Platform': (160, 14), 'Ladder': (28, 48)}


def _number(v):
    if isinstance(v, bool):
        return None
    try:
        n = float(v)
        return n if math.isfinite(n) else None
    except (TypeError, ValueError, OverflowError):
        return None


def _category(v):
    if not isinstance(v, str):
        if isinstance(v, dict):
            v = v.get('name', v.get('label', v.get('value')))
        else:
            v = getattr(v, 'name', None)
    if not isinstance(v, str):
        return None
    v = v.rsplit('.', 1)[-1]
    s = ''.join(c for c in v.lower() if c.isalnum()).rstrip('0123456789')
    return _NAMES.get(s) or _NAMES.get(s[:-1] if s.endswith('s') else s)


def _decode_box(v, category, mode=''):
    x = y = w = h = None
    center = False
    sequence = False
    if isinstance(v, dict):
        x = _number(v.get('x', v.get('left', v.get('x1', v.get('xmin')))))
        y = _number(v.get('y', v.get('top', v.get('y1', v.get('ymin')))))
        w = _number(v.get('w', v.get('width')))
        h = _number(v.get('h', v.get('height')))
        pos = v.get('xy', v.get('position', v.get('pos')))
        if pos is None and 'center' in v:
            pos = v['center']
            center = True
        if isinstance(pos, dict):
            if x is None:
                x = _number(pos.get('x', pos.get('left')))
            if y is None:
                y = _number(pos.get('y', pos.get('top')))
        elif isinstance(pos, (list, tuple)) and len(pos) >= 2:
            if x is None:
                x = _number(pos[0])
            if y is None:
                y = _number(pos[1])
        size = v.get('wh', v.get('size', v.get('dimensions')))
        if isinstance(size, dict):
            if w is None:
                w = _number(size.get('w', size.get('width')))
            if h is None:
                h = _number(size.get('h', size.get('height')))
        elif isinstance(size, (list, tuple)) and len(size) >= 2:
            if w is None:
                w = _number(size[0])
            if h is None:
                h = _number(size[1])
        right = _number(v.get('right', v.get('x2', v.get('xmax'))))
        bottom = _number(v.get('bottom', v.get('y2', v.get('ymax'))))
        if w is None and right is not None and x is not None:
            w = right - x
        if h is None and bottom is not None and y is not None:
            h = bottom - y
    elif isinstance(v, (list, tuple)):
        if len(v) == 1 and isinstance(v[0], (dict, list, tuple)):
            return _decode_box(v[0], category, mode)
        if len(v) == 2 and all(isinstance(a, (list, tuple)) and len(a) == 2 for a in v):
            x, y = _number(v[0][0]), _number(v[0][1])
            w, h = _number(v[1][0]), _number(v[1][1])
        elif len(v) >= 4:
            x, y, w, h = (_number(v[i]) for i in range(4))
            sequence = True
        elif len(v) >= 2:
            x, y = _number(v[0]), _number(v[1])
    if x is None or y is None:
        return None
    if sequence and w is not None and h is not None:
        convert = mode in ('xyxy', 'ltrb', 'corners', 'x1y1x2y2')
        if not mode:
            mw, mh = _LIMITS.get(category, (160, 250))
            plausible_corners = 0 < w - x <= mw and 0 < h - y <= mh
            if plausible_corners and (w > mw or h > mh or x + w > 162 or y + h > 252):
                convert = True
        if convert:
            w, h = w - x, h - y
    dw, dh = _DEFAULTS.get(category, (0, 0))
    w = dw if w is None else w
    h = dh if h is None else h
    if w < 0 or h < 0 or w > 1000 or h > 1000:
        return None
    if center:
        x -= w / 2
        y -= h / 2
    return (x, y, w, h)


def _rectangle(v, category):
    if isinstance(v, dict):
        fmt = str(v.get('bbox_format', v.get('coordinate_format', v.get('format', '')))).lower()
        for key in ('xywh', 'bbox', 'bounding_box', 'boundingBox', 'box', 'rect', 'bounds', 'xyxy', 'geometry'):
            if key in v:
                mode = 'xyxy' if key == 'xyxy' else 'xywh' if key == 'xywh' else fmt
                b = _decode_box(v[key], category, mode)
                if b is not None:
                    return b
    return _decode_box(v, category)


def _observe(observation):
    result = {name: [] for name in _NAMES.values()}
    if isinstance(observation, (str, bytes)):
        try:
            observation = json.loads(observation)
        except Exception:
            return result
    remaining = [7000]

    def visit(v, hint=None, depth=0):
        if depth > 15 or remaining[0] <= 0:
            return
        remaining[0] -= 1
        if isinstance(v, dict):
            category = None
            for key in ('category', 'class_name', 'object_type', 'type', 'label', 'class', 'kind', 'name'):
                category = _category(v.get(key))
                if category:
                    break
            category = category or hint
            if category:
                if v.get('visible') is False or v.get('active') is False:
                    return
                box = _rectangle(v, category)
                value = None
                for key in ('value', 'score', 'count', 'number', 'text'):
                    value = _number(v.get(key))
                    if value is not None:
                        break
                if box is not None or (category in _HUD and value is not None):
                    if box is None:
                        box = (0.0, 0.0, 0.0, 0.0)
                    if category in _HUD or (box[2] > 0 and box[3] > 0):
                        result[category].append(box + (value,))
                    return
            for key, item in v.items():
                if str(key).lower() in ('rgb', 'image', 'pixels', 'framebuffer', 'ram', 'screen', 'rgb_frame'):
                    continue
                child_hint = _category(key) or category
                if isinstance(item, (dict, list, tuple)) or _category(key):
                    visit(item, child_hint, depth + 1)
        elif isinstance(v, (list, tuple)):
            if hint:
                box = _rectangle(v, hint)
                if box is not None:
                    value = _number(v[4]) if len(v) > 4 else None
                    if hint in _HUD or (box[2] > 0 and box[3] > 0):
                        result[hint].append(box + (value,))
                    return
            if v and _category(v[0]):
                visit(v[1:], _category(v[0]), depth + 1)
                return
            if v and all(isinstance(a, (int, float, bool)) for a in v[:8]):
                return
            for item in v:
                visit(item, hint, depth + 1)
        elif hint in _HUD:
            n = _number(v)
            if n is not None:
                result[hint].append((0.0, 0.0, 0.0, 0.0, n))
        elif not isinstance(v, (str, bytes, int, float, bool, type(None))):
            d = {}
            for key in ('category', 'class_name', 'xywh', 'xy', 'wh', 'bbox', 'x', 'y', 'w', 'h', 'width', 'height', 'position', 'size', 'value', 'objects', 'entities', 'observation', 'state'):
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
    dynamic = result['Player'] + result['Bomb'] + result['MagicBomb']
    if dynamic and all(0 <= b[0] <= 1 and 0 <= b[1] <= 1 and 0 < b[2] <= 1 and 0 < b[3] <= 1 for b in dynamic):
        for name in result:
            if name not in _HUD:
                result[name] = [(x * 160, y * 250, w * 160, h * 250, value) for x, y, w, h, value in result[name]]
    return result


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.t = 0
        self.last_action = 0
        self.prev = None
        self.rows = []
        self.links = []
        self.static_platforms = []
        self.static_ladders = []
        self.geometry_key = None
        self.route = None
        self.jump = None
        self.climbing = None
        self.pending_jump = None
        self.bombs = []
        self.walk_step = 4.0
        self.climb_step = 3.0
        self.jump_range = 32.0
        self.jump_duration = 8.0
        self.jump_known = False
        self.calibration_tried = False
        self.offset = 0.0
        self.offset_ready = False
        self.offset_samples = []
        self.entry_bias = 0.0
        self.ladder_info = {}
        self.gap_failures = {}
        self.last_fire = -100
        self.last_row = None
        self.floor_time = 0
        self.progress_time = 0
        self.score = None
        self.bonus = None
        self.life_visible = False
        self.missing = 0
        self.stuck = 0
        self.top_wait = 0
        self.entry_wait = 0

    def _blind(self):
        k = self.t % 72
        if k in (0, 12, 28, 44, 60):
            return 1
        if k < 20 or 40 <= k < 52:
            return 2
        return 3 if k < 40 else 4

    def act(self, observation):
        self.t += 1
        try:
            action = self._step(observation)
        except Exception:
            self.jump = None
            self.climbing = None
            self.route = None
            self.pending_jump = None
            action = self._blind()
        if type(action) is not int or action < 0 or action > 17:
            action = 0
        self.last_action = action
        return action

    def _gap_key(self, row, gap):
        return (round(self.rows[row]['y']), round(gap[1]), round(gap[2]))

    def _clear_motion(self, failure=False):
        if failure and self.jump is not None:
            j = self.jump
            if j.get('gap_key') is not None and not j.get('failed'):
                key = j['gap_key']
                self.gap_failures[key] = self.gap_failures.get(key, 0) + 1
        self.route = None
        self.jump = None
        self.climbing = None
        self.pending_jump = None
        self.last_row = None
        self.stuck = 0
        self.top_wait = 0
        self.entry_wait = 0

    def _geometry(self, platforms, ladders):
        if platforms:
            self.static_platforms = platforms
        if ladders:
            self.static_ladders = ladders
        ps = tuple(sorted(set(tuple(round(z, 2) for z in p[:4]) for p in self.static_platforms)))
        ls = tuple(sorted(set(tuple(round(z, 2) for z in p[:4]) for p in self.static_ladders)))
        key = (ps, ls)
        if key == self.geometry_key:
            return
        self.geometry_key = key
        self._clear_motion()
        rows = []
        for x, y, w, h in sorted(ps, key=lambda p: (p[1], p[0])):
            if w < 2 or h <= 0:
                continue
            if rows and abs(rows[-1]['y'] - y) <= 3.0:
                r = rows[-1]
                r['spans'].append((max(0.0, x), min(160.0, x + w)))
            else:
                rows.append({'y': y, 'spans': [(max(0.0, x), min(160.0, x + w))]})
        if not rows and ls:
            heights = sorted([v for x, y, w, h in ls for v in (y, y + h)])
            for y in heights:
                if not rows or y - rows[-1]['y'] > 12:
                    rows.append({'y': y, 'spans': [(0.0, 160.0)]})
        for r in rows:
            spans = []
            for a, b in sorted(r['spans']):
                if b <= a:
                    continue
                if spans and a <= spans[-1][1] + 0.1:
                    spans[-1] = (spans[-1][0], max(b, spans[-1][1]))
                else:
                    spans.append((a, b))
            r['spans'] = spans
        self.rows = [r for r in rows if r['spans']]
        self.links = []
        if len(self.rows) < 2:
            return
        groups = []
        for x, y, w, h in sorted(ls, key=lambda p: (p[0] + p[2] / 2, p[1])):
            cx = x + w / 2
            found = None
            for g in groups:
                if abs(g['x'] - cx) <= 3 and y <= g['b'] + 7 and y + h >= g['a'] - 7:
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
            u = min(range(len(self.rows)), key=lambda i: abs(self.rows[i]['y'] - g['a']))
            d = min(range(len(self.rows)), key=lambda i: abs(self.rows[i]['y'] - g['b']))
            if u == d:
                mid = (g['a'] + g['b']) / 2
                above = [i for i, r in enumerate(self.rows) if r['y'] < mid]
                below = [i for i, r in enumerate(self.rows) if r['y'] > mid]
                if not above or not below:
                    continue
                u, d = above[-1], below[0]
            if u > d:
                u, d = d, u
            for i in range(u, d):
                lk = (round(g['x'], 1), round(self.rows[i]['y']), round(self.rows[i + 1]['y']))
                if lk in used:
                    continue
                used.add(lk)
                self.links.append({'u': i, 'd': i + 1, 'x': g['x'], 'w': g['w'], 'key': lk})

    def _solid(self, r, x, margin=0.0):
        if r < 0 or r >= len(self.rows):
            return False
        return any(a - margin <= x <= b + margin for a, b in self.rows[r]['spans'])

    def _nearest_row(self, feet):
        return min(range(len(self.rows)), key=lambda r: abs(feet - self.rows[r]['y'] - self.offset))

    def _info(self, link):
        key = link['key']
        if key not in self.ladder_info:
            self.ladder_info[key] = {'bad_u': [], 'bad_d': [], 'bias_u': None, 'bias_d': None, 'block': 0, 'fails': 0}
        return self.ladder_info[key]

    def _track_bombs(self, data):
        now = []
        for kind in ('Bomb', 'MagicBomb'):
            for x, y, w, h, value in data[kind]:
                now.append({'x': x + w / 2, 'y': y, 'w': w, 'h': h, 'kind': kind, 'vx': None, 'vy': 0.0, 'age': 1})
        pairs = []
        for i, b in enumerate(now):
            for j, old in enumerate(self.bombs):
                if old['kind'] != b['kind']:
                    continue
                dx, dy = b['x'] - old['x'], b['y'] - old['y']
                if abs(dx) > 28 or abs(dy) > 42:
                    continue
                ov = old['vx'] if old['vx'] is not None else 0.0
                err = (dx - ov) ** 2 + 0.65 * (dy - old['vy']) ** 2
                pairs.append((err, i, j))
        ni, oi = set(), set()
        for error, i, j in sorted(pairs):
            if i in ni or j in oi:
                continue
            ni.add(i)
            oi.add(j)
            b, old = now[i], self.bombs[j]
            vx = b['x'] - old['x']
            vy = b['y'] - old['y']
            if old['vx'] is not None and vx * old['vx'] > 0:
                vx = 0.8 * vx + 0.2 * old['vx']
            b['vx'] = max(-18.0, min(18.0, vx))
            b['vy'] = max(-16.0, min(24.0, vy))
            b['age'] = old['age'] + 1
        self.bombs = now
        return now

    def _threat(self, px, feet, pw, ph, vx=0.0, vy=0.0, horizon=3.0):
        best = None
        for b in self.bombs:
            bv = b['vx']
            if bv is None:
                bv = (-1 if b['x'] > px else 1) * max(2.0, self.walk_step * 0.75) if abs(b['y'] + b['h'] - feet) < 16 else 0.0
            rolling = abs(b['vy']) < 3.2 and abs(b['y'] + b['h'] - feet) < 15 and b['y'] > feet - ph - 5
            radius = (pw + b['w']) / 2 + 1.0
            for k in range(int(horizon * 2) + 1):
                t = k / 2.0
                bx = b['x'] + bv * t
                by = b['y'] + b['vy'] * t
                pf = feet + vy * t
                if abs(bx - px - vx * t) <= radius and by < pf - 0.5 and by + b['h'] > pf - ph + 2:
                    candidate = (t, b, rolling, bv)
                    if best is None or t < best[0] or (t == best[0] and b['kind'] == 'MagicBomb'):
                        best = candidate
                    break
        return best

    def _avoid(self, r, px, feet, pw, ph, base_direction):
        directions = [base_direction, 0, -1, 1]
        choices = []
        for d in set(directions):
            v = d * self.walk_step
            if d and not self._solid(r, px + v * 1.5, -1):
                continue
            hit = self._threat(px, feet, pw, ph, v, 0, 3.0)
            cost = 0.0 if hit is None else 100.0 / (hit[0] + 0.35)
            for b in self.bombs:
                by = b['y'] + b['vy']
                if by < feet and by + b['h'] > feet - ph:
                    bv = b['vx'] if b['vx'] is not None else 0.0
                    cost += 2.0 / (abs(b['x'] + bv - px - v) + 1)
            if d != base_direction:
                cost += 0.3
            choices.append((cost, abs(d - base_direction), d))
        if not choices:
            return 0
        d = min(choices)[2]
        return 3 if d > 0 else 4 if d < 0 else 0

    def _walk_cost(self, r, x, target):
        lo, hi = sorted((x, target))
        cost = abs(target - x) / max(1.0, self.walk_step)
        spans = self.rows[r]['spans']
        for left, right in zip(spans, spans[1:]):
            a, b = left[1], right[0]
            if hi > a and lo < b:
                width = b - a
                cost += 5.0 + width * 0.15
                if r == 0:
                    cost += 100000.0
                elif width > self.jump_range - 3:
                    cost += 180.0 + 25.0 * (width - self.jump_range + 3)
                key = (round(self.rows[r]['y']), round(a), round(b))
                cost += 28.0 * self.gap_failures.get(key, 0)
        if not self._solid(r, target, 5):
            cost += 250.0
        return cost

    def _plan(self, r, px, goal):
        if self.route is not None and self.route['from'] == r:
            info = self._info(self.route['link'])
            if self.t >= info['block']:
                return self.route
        nodes = []
        index = {}

        def node(rr, xx):
            key = (rr, round(xx, 2))
            if key not in index:
                index[key] = len(nodes)
                nodes.append(key)
            return index[key]

        start = node(r, px)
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
                    w = self._walk_cost(ri, xi, xj)
                    edges[i].append((j, w, None, 0))
                    edges[j].append((i, w, None, 0))
        for a, b, link in endpoints:
            info = self._info(link)
            height = self.rows[link['d']]['y'] - self.rows[link['u']]['y']
            time = height / max(1.0, self.climb_step) + 1.5
            blocked = 120.0 if self.t < info['block'] else 0.0
            edges[b].append((a, time + blocked + min(18, len(info['bad_u']) * 1.5), link, 2))
            edges[a].append((b, time + 4.0 + blocked + min(18, len(info['bad_d']) * 1.5), link, 5))
        distance = [float('inf')] * len(nodes)
        previous = [None] * len(nodes)
        distance[start] = 0.0
        queue = [(0.0, start)]
        while queue:
            value, i = heapq.heappop(queue)
            if value != distance[i]:
                continue
            if i == finish:
                break
            for j, cost, link, action in edges[i]:
                nd = value + cost
                if nd < distance[j]:
                    distance[j] = nd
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
            self.route = None
            return None
        candidates = [link for link in self.links if link['d'] == r]
        if candidates:
            link = min(candidates, key=lambda q: self._walk_cost(r, px, q['x']))
            self.route = {'link': link, 'from': r, 'to': link['u'], 'action': 2}
            return self.route
        if r > 0:
            fy = self.rows[r]['y']
            possible = []
            for x, y, w, h, value in self.static_ladders:
                if y < fy - 4:
                    possible.append((abs(y + h - fy) * 3 + abs(x + w / 2 - px), x, y, w, h))
            if possible:
                _, x, y, w, h = min(possible)
                u = min(range(r), key=lambda i: abs(self.rows[i]['y'] - y))
                link = {'u': u, 'd': r, 'x': x + w / 2, 'w': w, 'key': (round(x + w / 2, 1), round(self.rows[u]['y']), round(fy))}
                self.route = {'link': link, 'from': r, 'to': u, 'action': 2}
                return self.route
        return None

    def _alignment(self, route, px, pw):
        link = route['link']
        info = self._info(link)
        suffix = 'u' if route['action'] == 2 else 'd'
        bias = info['bias_' + suffix]
        if bias is None:
            bias = self.entry_bias
        base = link['x'] + bias
        if abs(px - base) > max(17.0, self.walk_step * 2.5):
            return base
        bad = [v for v in info['bad_' + suffix] if self.t - v[2] < 240]
        info['bad_' + suffix] = bad
        window = max(10.0, link['w'] / 2 + pw / 2 + self.walk_step)
        choices = []
        for k in range(-4, 5):
            xx = px + k * self.walk_step
            if abs(xx - base) > window or not self._solid(route['from'], xx, 2):
                continue
            penalty = sum(30.0 * count for bx, count, when in bad if abs(xx - bx) < max(1.3, self.walk_step * 0.36))
            cost = abs(xx - base) * 2.0 + abs(xx - px) * 0.22 + penalty
            choices.append((cost, abs(k), xx))
        return min(choices)[2] if choices else base

    def _bad_entry(self, c):
        info = self._info(c['link'])
        suffix = 'u' if c['action'] == 2 else 'd'
        records = info['bad_' + suffix]
        merged = False
        for record in records:
            if abs(record[0] - c['startx']) < 1.5:
                record[1] += 1
                record[2] = self.t
                merged = True
                break
        if not merged:
            records.append([c['startx'], 1, self.t])
        info['fails'] += 1
        if info['fails'] % 7 == 0:
            info['block'] = self.t + 80
            self.route = None
        if info['fails'] % 16 == 0:
            records.clear()
            biases = (0.0, -3.0, 3.0, -6.0, 6.0)
            info['bias_' + suffix] = biases[(info['fails'] // 16) % len(biases)]

    def _start_climb(self, route, px, feet, started=False):
        self.climbing = {'link': route['link'], 'from': route['from'], 'to': route['to'], 'action': route['action'], 'startx': px, 'startfeet': feet, 'started': started, 'n': 0, 'stall': 0, 'wait': 0, 'learned': False}
        return route['action']

    def _climb_advance(self, px, feet, pw, ph, dy):
        c = self.climbing
        c['n'] += 1
        sign = -1 if c['action'] == 2 else 1
        target = self.rows[c['to']]['y'] + self.offset
        if sign * (feet - c['startfeet']) > 1.0:
            c['started'] = True
        if c['started'] and not c['learned']:
            info = self._info(c['link'])
            suffix = 'u' if c['action'] == 2 else 'd'
            bias = max(-12.0, min(12.0, c['startx'] - c['link']['x']))
            info['bias_' + suffix] = bias
            info['bad_' + suffix] = []
            info['block'] = 0
            info['fails'] = max(0, info['fails'] - 2)
            self.entry_bias = 0.5 * self.entry_bias + 0.5 * bias
            c['learned'] = True
        c['stall'] = c['stall'] + 1 if sign * dy < 0.2 else 0
        reached = c['started'] and sign * (feet - target) >= -1.5
        if c['started'] and c['stall'] >= 2:
            rr = self._nearest_row(feet)
            if rr != c['from'] and abs(feet - self.rows[rr]['y'] - self.offset) <= 6:
                reached = True
        if reached:
            self.climbing = None
            self.route = None
            self.entry_wait = 0
            self.progress_time = self.t
            return None
        if not c['started']:
            threat = self._threat(px, feet, pw, ph, 0, 0, 2.0)
            if threat is not None and threat[2] and c['from'] > 0 and self.t - self.last_fire > 4:
                self.climbing = None
                return self._launch(px, feet, c['from'], 0)
            if c['stall'] >= 3:
                self._bad_entry(c)
                self.climbing = None
                return None
        elif c['stall'] >= 7 or c['n'] > 75:
            self._bad_entry(c)
            self.climbing = None
            self.route = None
            return None
        if c['started'] and c['wait'] < 10:
            moving = self._threat(px, feet, pw, ph, 0, sign * self.climb_step, 3.0)
            if moving is not None and moving[0] <= 2.5:
                hold = self._threat(px, feet, pw, ph, 0, 0, 3.0)
                if hold is None or hold[0] > moving[0] + 1.0:
                    c['wait'] += 1
                    c['stall'] = 0
                    return 0
                reverse = self._threat(px, feet, pw, ph, 0, -sign * self.climb_step, 2.0)
                if moving[0] <= 1.0 and reverse is None:
                    c['wait'] += 1
                    c['stall'] = 0
                    return 5 if c['action'] == 2 else 2
        return c['action']

    def _next_gap(self, r, px, target, direction):
        choices = []
        spans = self.rows[r]['spans']
        for left, right in zip(spans, spans[1:]):
            a, b = left[1], right[0]
            if direction > 0 and b > px + 0.1 and a < target - 0.1:
                choices.append((a - px, a, b))
            elif direction < 0 and a < px - 0.1 and b > target + 0.1:
                choices.append((px - b, a, b))
        return min(choices, key=lambda q: q[0]) if choices else None

    def _launch(self, px, feet, r, direction, gap=None):
        key = self._gap_key(r, gap) if gap is not None and self.rows else None
        target = self.route['link']['x'] if self.route is not None else None
        self.jump = {'x': px, 'feet': feet, 'row': r, 'dir': direction, 'n': 0, 'seen': False, 'down': False, 'stable': 0, 'peak': 0.0, 'gap_key': key, 'failed': False, 'stopped': False, 'touch': None, 'target': target, 'retried': False}
        self.climbing = None
        self.pending_jump = None
        self.last_fire = self.t
        return 1

    def _jump_advance(self, px, feet, dx, dy):
        j = self.jump
        j['n'] += 1
        if abs(feet - j['feet']) > 1.5:
            j['seen'] = True
        if dy > 0.35:
            j['down'] = True
        j['stable'] = j['stable'] + 1 if abs(dy) < 0.4 else 0
        j['peak'] = max(j['peak'], j['feet'] - feet)
        rr = self._nearest_row(feet)
        distance = abs(feet - self.rows[rr]['y'] - self.offset)
        supported = self._solid(rr, px, 1)
        if j['down'] and rr == j['row'] and feet >= j['feet'] - 2.5 and distance <= 3.5 and supported and j['touch'] is None:
            j['touch'] = (abs(px - j['x']), j['n'])
        landed = distance <= 4.0 and supported and abs(dy) < 0.7
        boosted = rr < j['row'] and feet < j['feet'] - 18 and j['stable'] >= 2
        if j['seen'] and j['n'] >= 3 and landed and (j['down'] or boosted):
            if rr == j['row'] and j['dir'] and not j['stopped']:
                travel, duration = j['touch'] if j['touch'] is not None else (abs(px - j['x']), j['n'])
                if 9 <= travel <= 100 and 3 <= duration <= 18:
                    estimate = max(9.0, travel - self.walk_step * 0.2)
                    self.jump_range = 0.65 * self.jump_range + 0.35 * estimate if self.jump_known else estimate
                    self.jump_duration = 0.7 * self.jump_duration + 0.3 * duration
                    self.jump_known = True
                    self.calibration_tried = True
            self.jump = None
            if rr != j['row']:
                self.route = None
                self.progress_time = self.t
            return None
        if feet > j['feet'] + 12 and j['gap_key'] is not None and not j['failed']:
            key = j['gap_key']
            self.gap_failures[key] = self.gap_failures.get(key, 0) + 1
            j['failed'] = True
        if not j['seen']:
            if j['n'] == 2 and not j['retried']:
                j['retried'] = True
                self.last_fire = self.t
                return 1
            if j['n'] >= 4:
                self.jump = None
                return None
        if j['n'] > 24:
            self.jump = None
            return None
        d = j['dir']
        if d:
            spans = self.rows[j['row']]['spans']
            projected = px + d * self.walk_step
            if projected < spans[0][0] + 2 or projected > spans[-1][1] - 2:
                j['stopped'] = True
                return 0
            if j['down'] and abs(feet - j['feet']) <= 5 and self._solid(j['row'], px, -2):
                target = j['target']
                if target is not None and abs(target - px) < self.walk_step + 1:
                    j['stopped'] = True
                    return 0
        return 3 if d > 0 else 4 if d < 0 else 0

    def _fallback_geometry(self, data, px, feet, pw, ph):
        hit = self._threat(px, feet, pw, ph, 0, 0, 3)
        if hit is not None and hit[2] and self.t - self.last_fire > 7:
            self.last_fire = self.t
            return 1
        possible = []
        for x, y, w, h, value in data['Ladder']:
            if y < feet - 4:
                possible.append((abs(y + h - feet) * 3 + abs(x + w / 2 - px), x + w / 2))
        if possible:
            target = min(possible)[1] + self.entry_bias
            tol = self.walk_step / 2 + 1
            return 2 if abs(target - px) <= tol else 3 if target > px else 4
        return self._blind()

    def _step(self, observation):
        data = _observe(observation)
        self._geometry(data['Platform'], data['Ladder'])
        self._track_bombs(data)
        visible = bool(data['Lives'])
        respawn = visible and not self.life_visible
        self.life_visible = visible
        if data['BonusPoints']:
            value = data['BonusPoints'][0][4]
            if value is not None:
                if self.bonus is not None and value > self.bonus + 90:
                    respawn = True
                self.bonus = value
        if data['PlayerScore']:
            value = data['PlayerScore'][0][4]
            if value is not None and value != self.score:
                self.score = value
                self.progress_time = self.t
        if respawn:
            self._clear_motion(True)
            self.prev = None
        if not data['Player']:
            self.missing += 1
            if self.missing >= 2:
                self._clear_motion(True)
            self.prev = None
            if not any(data.values()) and self.missing > 45:
                return self._blind()
            return 1 if self.missing > 80 and self.t % 90 == 0 else 0
        self.missing = 0
        x, y, pw, ph = max(data['Player'], key=lambda b: b[2] * b[3])[:4]
        px, feet = x + pw / 2, y + ph
        dx = px - self.prev[0] if self.prev is not None else 0.0
        dy = feet - self.prev[1] if self.prev is not None else 0.0
        if self.prev is not None and (dy > 46 or abs(dx) > 65):
            self._clear_motion(True)
            dx = dy = 0.0
        if self.prev is not None and dy < -65:
            self._clear_motion()
            dx = dy = 0.0
        if self.jump is None and self.climbing is None and self.last_action in (3, 4) and abs(dy) < 0.7:
            expected = 1 if self.last_action == 3 else -1
            if 0.4 <= expected * dx <= 16:
                self.walk_step = max(1.0, min(12.0, 0.45 * self.walk_step + 0.55 * abs(dx)))
                if not self.jump_known:
                    self.jump_range = self.walk_step * self.jump_duration
            self.stuck = self.stuck + 1 if abs(dx) < 0.2 else 0
        else:
            self.stuck = 0
        if self.climbing is not None:
            sign = -1 if self.climbing['action'] == 2 else 1
            if 0.5 <= sign * dy <= 12:
                self.climb_step = max(1.0, min(10.0, 0.75 * self.climb_step + 0.25 * abs(dy)))
        self.prev = (px, feet)
        if not self.rows:
            return self._fallback_geometry(data, px, feet, pw, ph)
        if self.jump is None and self.climbing is None and abs(dy) < 0.4:
            rr = min(range(len(self.rows)), key=lambda i: abs(feet - self.rows[i]['y']) + (0 if self._solid(i, px, 2) else 5))
            diff = feet - self.rows[rr]['y']
            if self._solid(rr, px, 2) and abs(diff) <= 18:
                if not self.offset_ready or abs(diff - self.offset) <= 3.5:
                    self.offset_samples.append(diff)
                    self.offset_samples = self.offset_samples[-13:]
                    self.offset = sorted(self.offset_samples)[len(self.offset_samples) // 2]
                    self.offset_ready = True
        if self.jump is not None:
            action = self._jump_advance(px, feet, dx, dy)
            if action is not None:
                return action
        if self.climbing is not None:
            action = self._climb_advance(px, feet, pw, ph, dy)
            if action is not None:
                return action
        r = self._nearest_row(feet)
        distance = abs(feet - self.rows[r]['y'] - self.offset)
        grounded = distance <= 5.5 and abs(dy) <= 2.0
        if not grounded:
            possible = []
            for link in self.links:
                upper = self.rows[link['u']]['y'] + self.offset
                lower = self.rows[link['d']]['y'] + self.offset
                if upper + 2 < feet < lower - 2 and abs(px - link['x'] - self.entry_bias) <= max(7.0, link['w'] / 2 + 4):
                    possible.append((abs(px - link['x'] - self.entry_bias), link))
            if possible and (dy <= 0.5 or self.last_action in (2, 5)):
                link = min(possible, key=lambda q: q[0])[1]
                action = 5 if self.last_action == 5 else 2
                source, dest = (link['u'], link['d']) if action == 5 else (link['d'], link['u'])
                route = {'link': link, 'from': source, 'to': dest, 'action': action}
                return self._start_climb(route, px, feet, True)
            if r > 0 and distance <= 8 and 0 < dy <= 4 and self.last_action in (3, 4) and self.t - self.last_fire > 6:
                d = 1 if self.last_action == 3 else -1
                return self._launch(px, feet, r, d)
            if dy > 0.5:
                points = []
                for a, b in self.rows[r]['spans']:
                    xx = max(a + 2, min(b - 2, px))
                    points.append((abs(xx - px), xx))
                target = min(points)[1]
                return 3 if target > px + 1 else 4 if target < px - 1 else 0
            return 2
        if r != self.last_row:
            self.route = None
            self.last_row = r
            self.floor_time = self.t
            self.progress_time = self.t
            self.top_wait = 0
            self.entry_wait = 0
        if data['Princess']:
            p = data['Princess'][0]
            goal = p[0] + p[2] / 2
        elif data['Kong']:
            k = data['Kong'][0]
            goal = 145.0 if k[0] + k[2] / 2 < 80 else 15.0
        else:
            goal = 145.0
        points = []
        for a, b in self.rows[0]['spans']:
            half = min(pw / 2, (b - a) / 2)
            xx = max(a + half, min(b - half, goal))
            points.append((abs(xx - goal), xx))
        goal = min(points)[1]
        if self.route is not None and self.t - max(self.floor_time, self.progress_time) > 230:
            self._info(self.route['link'])['block'] = self.t + 50
            self.route = None
            self.floor_time = self.t - 70
        route = self._plan(r, px, goal)
        target = self._alignment(route, px, pw) if route is not None else goal
        tolerance = max(1.5, self.walk_step / 2 + 0.85)
        delta = target - px
        direction = 1 if delta > tolerance else -1 if delta < -tolerance else 0
        gap = self._next_gap(r, px, target, direction) if direction else None
        running = 1 if self.last_action == 3 and dx > 0.2 else -1 if self.last_action == 4 and dx < -0.2 else 0
        if self.pending_jump is not None:
            wanted_row = self.pending_jump
            self.pending_jump = None
            if wanted_row == r and r > 0:
                return self._launch(px, feet, r, 0)
        hit = self._threat(px, feet, pw, ph, direction * self.walk_step, 0, 3.0)
        if hit is not None:
            tt, bomb, rolling, bv = hit
            if rolling and r > 0 and self.t - self.last_fire > 3 and tt <= 2.5:
                safe = True
                if running:
                    safe = all(self._solid(r, px + running * self.jump_range * f, -1) for f in (0.83, 1.0, 1.12))
                    if gap is not None and running == direction:
                        near, a, b = gap
                        landing = px + running * self.jump_range
                        if running > 0:
                            safe = landing >= b + 2 and self._solid(r, landing, -1)
                        else:
                            safe = landing <= a - 2 and self._solid(r, landing, -1)
                if not safe and tt >= 1.3:
                    self.pending_jump = r
                    return 0
                return self._launch(px, feet, r, running, gap)
            if not rolling or r == 0:
                alternative = self._avoid(r, px, feet, pw, ph, direction)
                if alternative != (3 if direction > 0 else 4 if direction < 0 else 0) or tt <= 1.0:
                    return alternative
        if route is not None and direction == 0:
            sign = -1 if route['action'] == 2 else 1
            up_hit = self._threat(px, feet, pw, ph, 0, sign * self.climb_step, 3.0)
            hold_hit = self._threat(px, feet, pw, ph, 0, 0, 3.0)
            if up_hit is not None and hold_hit is None and self.entry_wait < 8:
                self.entry_wait += 1
                return 0
            self.entry_wait = 0
            return self._start_climb(route, px, feet)
        if direction == 0:
            self.top_wait += 1
            if r == 0 and self.top_wait > 10:
                d = 1 if goal < 80 else -1
                if self.top_wait % 20 >= 10:
                    d = -d
                if self._solid(r, px + d * self.walk_step, -1):
                    return 3 if d > 0 else 4
            return 2
        self.top_wait = 0
        if gap is not None:
            near, a, b = gap
            trigger = self.walk_step + 2.0
            if near <= trigger:
                if r == 0:
                    self.route = None
                    return 2
                if running != direction:
                    back = px - direction * self.walk_step
                    if self._solid(r, back, -1):
                        return 4 if direction > 0 else 3
                    if near > self.walk_step + 0.2:
                        return 3 if direction > 0 else 4
                    return self._launch(px, feet, r, 0)
                return self._launch(px, feet, r, direction, gap)
        if self.stuck >= 4:
            if route is not None and abs(px - route['link']['x'] - self.entry_bias) < 18:
                return self._start_climb(route, px, feet)
            if r > 0 and self.t - self.last_fire > 10:
                return self._launch(px, feet, r, running)
            return 2
        if not self.calibration_tried and r > 0 and running == direction and abs(delta) > 38 and self.t > 8:
            clear = max(48.0, self.jump_range + self.walk_step * 3)
            if all(self._solid(r, px + direction * clear * f, -3) for f in (0.2, 0.4, 0.6, 0.8, 1.0)):
                self.calibration_tried = True
                return self._launch(px, feet, r, direction)
        projected = px + direction * self.walk_step
        spans = self.rows[r]['spans']
        if projected < spans[0][0] + 1 or projected > spans[-1][1] - 1:
            if route is not None:
                return self._start_climb(route, px, feet)
            return 2
        return 3 if direction > 0 else 4
