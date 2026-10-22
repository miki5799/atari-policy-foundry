import math


class Policy:
    ACTIONS = ((1, 0, 0), (10, 0, -1), (11, 1, 0), (12, -1, 0),
               (13, 0, 1), (14, 1, -1), (15, -1, -1),
               (16, 1, 1), (17, -1, 1))

    def __init__(self):
        self.reset()

    def reset(self):
        self.tracks = []
        self.facing = 1
        self.mx = None
        self.md = 1
        self.surfacing = False
        self.lives = 3
        self.last_oxygen = 0
        self.speeds = {'Shark': 1.4, 'Submarine': 1.4, 'Diver': 0.7, 'EnemyMissile': 4, 'SurfaceSubmarine': 1}
        self.ingress = [-1, -1, -1, -1]

    def track(self, objects):
        result = []
        used = set()
        for o in objects:
            cat = o['category']
            if cat not in ('Shark', 'Submarine', 'EnemyMissile', 'SurfaceSubmarine', 'Diver'):
                continue
            x, y = o['x'], o['y']
            candidates = [(abs(x-(q[1]+q[5])) + abs(y-q[2]), i, q)
                          for i, q in enumerate(self.tracks)
                          if i not in used and cat == q[0] and abs(y-q[2]) < 6]
            match = min(candidates, default=None)
            if match and match[0] < 9:
                _, i, q = match
                used.add(i)
                vx = (x-q[1])*0.7 + q[5]*0.3
                vy = y-q[2] if y != q[2] else q[6]
                if 0 < abs(x-q[1]) < 32:
                    self.speeds[cat] = 0.85*self.speeds[cat]+0.15*abs(x-q[1])
                    if cat in ('Shark', 'Submarine'):
                        other = 'Shark' if cat == 'Submarine' else 'Submarine'
                        self.speeds[other] = self.speeds[cat]
            else:
                speed = self.speeds[cat]
                vx = speed if x < 80 else -speed
                vy = 0.5
                if cat == 'SurfaceSubmarine':
                    vx = -1
                if cat == 'EnemyMissile':
                    subs = [q for q in result if q[0] == 'Submarine' and abs(q[2]+4-y) < 3]
                    if subs:
                        sub = min(subs, key=lambda q: abs(q[1]-x))
                        vx = math.copysign(speed, sub[5])
            if cat != 'Shark':
                vy = 0
            else:
                vy = math.copysign(0.5, vy or 0.5)
            result.append((cat, x, y, o['width'], o['height'], vx, vy))
        self.tracks = result
        return result

    def act(self, observation):
        objects = observation['objects']
        p = next((o for o in objects if o['category'] == 'Player'), None)
        if not p:
            return 1
        hud = {o['category']: o['value'] for o in objects if o['hud']}
        x, y = p['x'], p['y']
        oxygen = hud.get('OxygenBar', 64)
        carried = hud.get('CollectedDivers', 0)
        lives = hud.get('Lives', 3)
        if lives < self.lives:
            self.surfacing = False
            self.tracks = []
            self.facing = 1
            self.mx = None
        self.lives = lives
        tracks = self.track(objects)
        for q in tracks:
            if q[0] in ('Shark', 'Submarine') and (q[1] < 16 and q[5] > 0 or q[1] > 144 and q[5] < 0):
                lane = min(range(4), key=lambda j: abs(q[2]-(69,93,117,137)[j]))
                self.ingress[lane] = -1 if q[5] > 0 else 1
        m = next((o for o in objects if o['category'] == 'PlayerMissile'), None)
        mx = m['x'] if m else None
        if mx is not None:
            if self.mx is not None and 17 <= abs(mx-self.mx) <= 22:
                self.md = 1 if mx > self.mx else -1
            else:
                self.md = self.facing
        self.mx = mx
        if carried >= 6 or oxygen < 10 and carried > 0 and y > 46:
            self.surfacing = True
        if y <= 46 and oxygen >= 64:
            self.surfacing = False
        if y <= 46 and oxygen < 64:
            return 1
        enemies = [q for q in tracks if q[0] != 'Diver']
        divers = [q for q in tracks if q[0] == 'Diver']
        tx, ty, tv = 33, 65, 0
        intercept_time = 0
        fast_divers = self.speeds['Diver'] > 3.0
        if fast_divers:
            tx, ty = 76, 110
        target = None
        if self.surfacing:
            tx, ty = x, 44
            patrol = next((q for q in enemies if q[0] == 'SurfaceSubmarine'), None)
            if patrol:
                ex = patrol[1] - (y-46)/4
                tx = max(21, min(110, ex+16)) if ex < x+55 else min(x, ex-56)
        elif divers:
            def target_cost(d):
                if fast_divers:
                    for k in range(81):
                        t = k*0.5
                        ex = d[1]+d[5]*t
                        if ex+8 < 21 or ex > 150:
                            continue
                        if max(21,x-4*t) <= ex+8 and min(134,x+4*t)+16 >= ex and max(46,y-4*t) <= d[2]+11 and min(142,y+4*t)+11 >= d[2]:
                            return t*4+abs(d[2]-y)*0.01
                    return 1000+abs(d[2]-y)
                travel = abs(d[2]-y)/4
                future = d[1]+d[5]*travel
                return abs(future-x)*0.7 + abs(d[2]-y)*1.3 + max(0, abs(future-77)-75)*5
            choice = min(divers, key=target_cost)
            if not fast_divers or target_cost(choice) < 900:
                target = choice
                tx, ty, tv = target[1]-4, target[2]-2, target[5]
                if fast_divers:
                    intercept_time = max(0, (target_cost(choice)-abs(choice[2]-y)*0.01)/4)
                else:
                    tx = max(21, min(110, tx))
        horizon = 6
        # Predict horizontal motion and the small triangular shark animation.
        forecasts = []
        for k in range(horizon*4+1):
            t = k*0.25
            frame = []
            for q in enemies:
                cat, ex, ey, w, h, vx, vy = q
                if cat == 'Shark':
                    base = min((67,91,115,135), key=lambda a: abs(a-ey))
                    raw = ey-base + vy*t
                    raw %= 14
                    ey = base + (raw if raw <= 7 else 14-raw)
                frame.append((ex+vx*t, ey, w, h, cat, vx))
            forecasts.append(frame)
        # State: position, facing, missile, killed mask, initial action, cost, pickup.
        beam = [(x, y, self.facing, mx, self.md, 0, 1, 0.0, False)]
        for depth in range(horizon):
            expanded = {}
            for sx, sy, sf, sm, sd, mask, first, cost, picked in beam:
                for action, dx, dy in self.ACTIONS:
                    px, py, face = sx, sy, dx or sf
                    missile, md, dead = sm, sd, mask
                    penalty, reward = 0.0, 0.0
                    take = picked
                    for half in (1, 2, 3, 4):
                        oldpx, oldpy = px, py
                        px = max(21, min(134, px+dx))
                        py = max(46, min(142, py+dy))
                        if missile is None or missile < 0 or missile > 160:
                            md = sf if half == 1 else face
                            missile = px+(13 if md > 0 else 3)
                            oldm = missile
                        else:
                            oldm = missile
                            missile += md*5
                        fs = forecasts[depth*4+half]
                        hit = []
                        for i, (ex, ey, ew, eh, cat, vx) in enumerate(fs):
                            if dead >> i & 1 or ex < -12 or ex > 166:
                                continue
                            if cat not in ('EnemyMissile', 'SurfaceSubmarine') and ey <= py+7 <= ey+eh and missile+8 >= ex and missile <= ex+ew:
                                hit.append(((ex-oldm)*md, i))
                        for i, (ex, ey, ew, eh, cat, vx) in enumerate(fs):
                            if dead >> i & 1 or ex < -12 or ex > 166:
                                continue
                            gx = max(ex-px-16, px-ex-ew, 0)
                            gy = max(ey-py-11, py-ey-eh, 0)
                            if gx < 2.5 and gy < 1.5:
                                penalty += 10000*(2.5-gx)*(1.5-gy)/(1+depth*0.2)
                            elif gx < 5 and gy < 3:
                                penalty += (5-gx)*(3-gy)*0.8
                            if cat == 'Submarine' and gx < 38 and py <= ey+4 <= py+11:
                                toward = (px-ex)*vx > 0
                                if toward:
                                    penalty += (38-gx)*0.08
                        if hit:
                            _, i = min(hit)
                            dead |= 1 << i
                            missile = None
                            reward += 3
                        if self.surfacing and py <= 56:
                            patrol = next((q for q in fs if q[4] == 'SurfaceSubmarine'), None)
                            if patrol and patrol[0]+9 >= px and patrol[0]-35 <= px+18:
                                penalty += 5000
                        if target and not take:
                            ex = target[1]+target[5]*(depth+half*0.25)
                            if px <= ex+8 and px+16 >= ex and py <= target[2]+11 and py+11 >= target[2]:
                                take = True
                                reward += 90
                    ttx = max(21, min(134, tx+tv*max(intercept_time,depth+1)))
                    distance = abs(ttx-px)+1.25*abs(ty-py)
                    nc = cost+penalty-reward+0.03*distance
                    facing_weight = max(0, min(2.0, (self.speeds['Shark']-4)*0.5))
                    if facing_weight:
                        lane = min(range(4), key=lambda j: abs(py+7-(72,96,120,140)[j]))
                        wanted = self.ingress[lane]
                        threats = [(abs(ex+ew*0.5-px-8), ex+ew*0.5-px-8)
                                   for i, (ex,ey,ew,eh,cat,vx) in enumerate(forecasts[(depth+1)*4])
                                   if not dead >> i & 1 and cat in ('Shark','Submarine') and abs(ey+eh*0.5-py-7) < 10]
                        if threats:
                            _, delta = min(threats)
                            wanted = 1 if delta > 0 else -1
                        if face != wanted:
                            nc += facing_weight
                    if py == 46 and not self.surfacing:
                        nc += 200
                    fa = action if depth == 0 else first
                    rank = nc+distance*(0.1 if take else 1)
                    key = (px, py, face, None if missile is None else round(missile/10), md, dead, take)
                    previous = expanded.get(key)
                    if previous is None or rank < previous[0]:
                        expanded[key] = (rank, (px, py, face, missile, md, dead, fa, nc, take))
            beam = [v[1] for v in sorted(expanded.values(), key=lambda z:z[0])[:10]]
        best = min(beam, key=lambda s: s[7]+(abs(max(21,min(134,tx+tv*max(intercept_time,horizon)))-s[0])+1.25*abs(ty-s[1]))*(0.1 if s[8] else 1))
        action = best[6]
        dx = next(a[1] for a in self.ACTIONS if a[0] == action)
        if dx:
            self.facing = dx
        return action
