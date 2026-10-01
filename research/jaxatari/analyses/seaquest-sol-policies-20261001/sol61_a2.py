class Policy:
    """Rescue divers while planning around enemy motion and torpedo travel."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.previous = []
        self.facing = 1
        self.returning = False
        self.last_oxygen = 0
        self.last_lives = 3
        self.missile = None
        self.missile_direction = 1

    def act(self, observation):
        objects = observation['objects']
        hud = {o['category']: o['value'] for o in objects if o['hud']}
        player = next((o for o in objects if o['category'] == 'Player'), None)
        if player is None:
            return 1
        px, py = player['x'], player['y']
        oxygen = hud.get('OxygenBar', 64)
        carried = hud.get('CollectedDivers', 0)
        lives = hud.get('Lives', 3)
        divers, hazards, moving = [], [], []
        for o in objects:
            cat = o['category']
            if cat not in ('Diver', 'Shark', 'Submarine', 'SurfaceSubmarine', 'EnemyMissile'):
                continue
            matches = [p for p in self.previous if p['category'] == cat and abs(p['y']-o['y']) < 10 and abs(p['x']-o['x']) < 15]
            p = min(matches, key=lambda p: abs(p['x']-o['x'])+abs(p['y']-o['y']), default=None)
            vx = o['x']-p['x'] if p else (1.4 if o['x'] < 80 else -1.4)
            if p and vx == 0:
                vx = p.get('vx', vx)
            c = dict(o, vx=vx)
            moving.append(c)
            (divers if cat == 'Diver' else hazards).append(c)
        self.previous = moving
        missile = next((o for o in objects if o['category'] == 'PlayerMissile'), None)
        if missile and self.missile:
            delta = missile['x']-self.missile['x']
            if 10 <= abs(delta) <= 23:
                self.missile_direction = 1 if delta > 0 else -1
            else:
                self.missile_direction = self.facing
        elif missile:
            self.missile_direction = self.facing
        self.missile = missile

        if lives < self.last_lives:
            self.returning = False
        self.last_lives = lives
        if carried >= 6 or (carried and oxygen < (py-46)/32+7):
            self.returning = True
        if py <= 46 and oxygen > self.last_oxygen:
            self.returning = False
        self.last_oxygen = oxygen
        if px == 0 or (py <= 46 and oxygen < 64):
            return 13

        if self.returning:
            tx, ty = px, 44
            surface = [h for h in hazards if h['category'] == 'SurfaceSubmarine']
            if surface:
                h = surface[0]
                arrival = max(0,(py-46)/4)
                def clearance(x,delay):
                    gap = 1000
                    for dt in range(36):
                        hx = (h['x']+h['vx']*(delay+dt)+16)%176-16
                        gap = min(gap,max(hx-x-16,x-hx-h['width'],0))
                    return gap
                safe = [x for x in range(21,135) if clearance(x,max(arrival,abs(x-px)/4)) >= 8]
                if safe:
                    tx = min(safe,key=lambda x:abs(x-px))
                else:
                    tx = max(range(21,135),key=lambda x:clearance(x,arrival))
                if clearance(px,arrival) < 6:
                    ty = 53
        elif divers:
            candidates = []
            for d in divers:
                direction = 1 if d['vx'] > 0 else -1
                ahead = (px+8-d['x']-4)*direction
                if 15 < ahead < 65:
                    dx = px
                    wait = max(0,ahead-15)/max(1,abs(d['vx']))
                else:
                    travel = max(abs(d['x']-px-4)/4, abs(d['y']-py)/4)
                    dx = max(21,min(134,d['x']+d['vx']*travel-4))
                    wait = abs(dx-px)/4
                cost = max(wait,abs(d['y']-3-py)/4)
                for h in hazards:
                    if abs(h['y']-d['y']) < 12 and abs(h['x']-d['x']) < 30:
                        cost += 3
                aim_y = d['y']-3
                same_lane = [h for h in hazards if h['category'] in ('Shark','Submarine') and abs(h['y']-d['y']) < 10 and abs(h['x']-d['x']) < 45]
                if same_lane:
                    h = min(same_lane,key=lambda h:abs(h['x']-px))
                    aim_y = max(d['y']-8,min(d['y']+2,h['y']-4))
                candidates.append((cost,dx,aim_y,direction,d))
            _,tx,ty,direction,target = min(candidates, key=lambda c:c[0])
        else:
            tx, ty = 76, 88

        best = None
        directions = [(0,0,1), (0,-1,10), (1,0,11), (-1,0,12), (0,1,13), (1,-1,14), (-1,-1,15), (1,1,16), (-1,1,17)]
        for dx,dy,action in directions:
            nx = max(21,min(134,px+4*dx))
            ny = max(46,min(141,py+4*dy))
            face = dx or self.facing
            score = abs(nx-tx)+1.5*abs(ny-ty)
            if ny < 52 and not self.returning:
                score += 1000
            for h in hazards:
                # Estimate when a continuously fired torpedo reaches this enemy.
                kill_time = 100
                if h['category'] in ('Shark','Submarine'):
                    gap = max(h['x']-px-16,px-h['x']-h['width'],0)
                    incoming = (h['x']-px-8)*h['vx'] < 0
                    if incoming and 12 < gap < 65 and abs(h['y']+3-py-7) < 10 and (h['x']-px-8)*face < 0:
                        score += (65-gap)*2
                    line = ny+7
                    if h['y']+1 <= line <= h['y']+h['height']-1:
                        if missile and (h['x']-missile['x'])*self.missile_direction > 0:
                            kill_time = abs(h['x']-missile['x'])/max(10,20-h['vx']*self.missile_direction)
                        if (h['x']-nx-8)*face > 0:
                            delay = 0
                            if missile:
                                delay = ((168-missile['x']) if self.missile_direction > 0 else missile['x']+8)/20
                            new_kill = delay+max(0,abs(h['x']-nx-8)-10)/max(10,20-h['vx']*face)+0.7
                            kill_time = min(kill_time,new_kill)
                            score -= max(0,28-abs(h['x']-nx)/5)
                for t in (0.5,1,2,3):
                    hx = h['x']+h['vx']*t
                    hy = h['y']
                    fx = max(21,min(134,px+4*dx*min(t,max(1,abs(tx-px)/4))))
                    fy = max(46,min(141,py+4*dy*min(t,max(1,abs(ty-py)/4))))
                    gapx = max(hx-fx-16,fx-hx-h['width'],0)
                    gapy = max(hy-fy-11,fy-hy-h['height'],0)
                    if gapx < 7 and gapy < 4:
                        weight = 0.05 if t > kill_time+0.5 and (dy == 0 or abs(ty-ny) < 5) else 1
                        score += weight*(7-gapx)*(4-gapy)*12/t
            if best is None or score < best[0]:
                best = (score,action,dx)
        if best[2]:
            self.facing = best[2]
        return best[1]
