import math


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.previous = []
        self.facing = 1
        self.returning = False
        self.last_oxygen = 0
        self.last_lives = 3
        self.goal = None
        self.debug = {}
        self.enemy_speed = 1.2
        self.wave = {}
        self.bullet_direction = 1
        self.missile_speed = 2.2

    def act(self, observation):
        objects = observation['objects']
        hud = {o['category']: o['value'] for o in objects if o['hud']}
        player = next((o for o in objects if o['category'] == 'Player'), None)
        if player is None:
            return 1
        x, y = player['x'], player['y']
        if x < 21:
            return 1
        oxygen = hud.get('OxygenBar', 64)
        count = hud.get('CollectedDivers', 0)
        lives = hud.get('Lives', 0)
        if lives < self.last_lives:
            self.returning = False
            self.goal = None
        self.last_lives = lives
        moving = []
        speed_samples = []
        missile_samples = []
        for o in objects:
            if o['category'] not in ('Diver', 'Shark', 'Submarine', 'SurfaceSubmarine', 'EnemyMissile'):
                continue
            matches = [p for p in self.previous if p['category'] == o['category'] and abs(p['y'] - o['y']) < 8]
            old = min(matches, key=lambda p: abs(max(0,min(160,p['x']+p.get('vx',0))) - o['x']), default=None)
            default_speed = self.enemy_speed
            if o['category'] == 'SurfaceSubmarine':
                default_speed = 1
            if o['category'] == 'EnemyMissile':
                default_speed = self.missile_speed
            vx = o['x'] - old['x'] if old and abs(o['x']-old['x']) < 18 else (default_speed if o['x'] < 80 else -default_speed)
            if old and 'vx' in old and abs(o['x']-old['x']) < 18:
                if vx * old['vx'] > 0:
                    vx = vx*.4 + old['vx']*.6
                elif vx == 0 and (o['x'] <= 1 or o['x'] >= 159):
                    vx = old['vx']
            if o['category'] == 'EnemyMissile' and (not old or abs(o['x']-old['x']) >= 18):
                sources = [p for p in moving if p['category'] == 'Submarine' and abs(p['y']+4-o['y']) < 3]
                if sources:
                    source = min(sources, key=lambda p: abs(p['x']-o['x']))
                    vx = default_speed * (1 if o['x'] > source['x'] else -1)
            vy = o['y'] - old['y'] if old else 0
            moving.append(dict(o, vx=vx, vy=vy))
            if old and o['category'] in ('Shark', 'Submarine') and .5 < abs(vx) < 12:
                speed_samples.append(abs(vx))
            if old and o['category'] == 'EnemyMissile' and .5 < abs(vx) < 16:
                missile_samples.append(abs(vx))
        if speed_samples:
            self.enemy_speed = self.enemy_speed*.8 + sorted(speed_samples)[len(speed_samples)//2]*.2
        if missile_samples:
            self.missile_speed = self.missile_speed*.8 + sorted(missile_samples)[len(missile_samples)//2]*.2
        enemies = [o for o in moving if o['category'] != 'Diver']
        divers = [o for o in moving if o['category'] == 'Diver']
        step = observation['episode_step']
        for e in enemies:
            if e['category'] == 'Shark':
                base = min((69,93,117,137), key=lambda yy: abs(yy-e['y']))
                self.wave[step % 32] = (step, e['y']-base)
                break
        oldbullet = next((o for o in self.previous if o['category'] == 'PlayerMissile'), None)
        self.previous = moving + [dict(o) for o in objects if o['category'] == 'PlayerMissile']
        if count >= 6 or (count > 0 and oxygen < 12 + (y-46)/24):
            self.returning = True
        if y <= 46:
            if oxygen < 64:
                self.last_oxygen = oxygen
                return 1
            self.returning = False
        if self.returning:
            tx, ty = x, 46
            patrol = next((e for e in enemies if e['category'] == 'SurfaceSubmarine'), None)
            if patrol is not None:
                choices = []
                for sx in range(25, 131, 4):
                    travel = max(abs(sx-x), y-46)/4
                    future = patrol['x'] - travel
                    penalty = 0
                    for t in range(0, 45, 2):
                        ex = (future - t + 32) % 192 - 32
                        if sx-12 < ex < sx+20:
                            penalty += 1000
                    choices.append((travel + penalty + abs(sx-77)*.005, sx))
                _, tx = min(choices)
                if abs(tx-x) > 5:
                    ty = max(58, y-4)
        elif divers:
            targets = []
            for d in divers:
                interception = None
                for halfstep in range(81):
                    t = halfstep/2
                    fx = d['x'] + d['vx']*t
                    lo = max(21,x-4*t,fx-14)
                    hi = min(134,x+4*t,fx+6)
                    if lo <= hi and y-4*t <= d['y']+9 and y+4*t >= d['y']-9:
                        txd = max(lo,min(hi,x))
                        if x < lo:
                            txd = min(hi,txd+2)
                        elif x > hi:
                            txd = max(lo,txd-2)
                        interception = (t,txd)
                        break
                if interception is None:
                    continue
                t,txd = interception
                current_wave = self.wave.get(step%32,(step,0))[1]
                wave = self.wave.get((step+int(t))%32,(step,current_wave))[1]
                base = 137 if d['y']==141 else d['y']
                tyd = max(d['y']-8,min(d['y']+5,base+wave-3))
                cost = t*4 + abs(tyd-y)*.1
                for e in enemies:
                    if abs(e['y']-d['y']) < 13 and abs(e['x']+e['vx']*t-txd) < 24:
                        cost += 15
                targets.append((cost, txd, tyd))
            if targets:
                _, tx, ty = min(targets)
            else:
                tx,ty = 76,69
        else:
            tx, ty = 76, 69
        threats = [e for e in enemies if e['category'] in ('Shark','Submarine') and abs(e['y']+e['height']/2-y-5.5) < 15 and abs(e['x']-x) < 80]
        threat = min(threats, key=lambda e: abs(e['x']-x), default=None)
        bullet = next((o for o in objects if o['category'] == 'PlayerMissile'), None)
        if bullet:
            self.bullet_direction = 1 if bullet['x'] > x+8 else -1
        self.hunting = not self.returning and bool(divers) and count < 6
        self.carry_count = count
        if self.hunting:
            enemies = enemies + divers
        action = self.plan(x, y, tx, ty, enemies, bullet, step)
        dx = {3:1,4:-1,6:1,7:-1,8:1,9:-1,11:1,12:-1,14:1,15:-1,16:1,17:-1}.get(action,0)
        if dx:
            self.facing = dx
        self.last_oxygen = oxygen
        self.debug = dict(target=(tx,ty),returning=self.returning,count=count,oxygen=oxygen)
        return action

    def plan(self, x, y, tx, ty, enemies, bullet, step):
        horizon = 10
        beam_width = 24
        actions = [(0,0,1),(0,-1,10),(1,0,11),(-1,0,12),(0,1,13),(1,-1,14),(-1,-1,15),(1,1,16),(-1,1,17)]
        enemies = [e for e in enemies if abs(e['x']-x) < 90 and abs(e['y']-y) < 55]
        diver_mask = sum(1<<i for i,e in enumerate(enemies) if e['category']=='Diver')
        future = []
        for frame in range(horizon*4+1):
            t = frame/4
            shapes = []
            for i,e in enumerate(enemies):
                ex = e['x'] + e['vx']*t
                ey = e['y']
                if e['category'] == 'Shark':
                    phase = (step + frame//4) % 32
                    v = self.wave.get(phase)
                    now = self.wave.get(step % 32)
                    if v and now and step-v[0] < 100:
                        nex = self.wave.get((phase+1)%32, v)
                        ey += v[1] + (nex[1]-v[1])*(frame%4)/4 - now[1]
                    else:
                        ey += max(-.5,min(.5,e['vy']))*min(t,5)
                left_pad = right_pad = 0
                if e['category'] == 'Submarine':
                    if not any(m['category'] == 'EnemyMissile' and abs(m['y']-e['y']-4) < 2 for m in enemies):
                        if e['vx'] < 0:
                            left_pad = 10
                        else:
                            right_pad = 10
                shapes.append((ex,ey,e['width'],e['height'],e['category'] in ('Shark','Submarine'),1<<i,left_pad,right_pad,e['category']=='Diver'))
            future.append(shapes)
        bx = bullet['x'] if bullet else -1000
        # cost, x, y, facing, missile x, missile facing, removed enemies, first action
        beam = [(0,x,y,self.facing,bx,self.bullet_direction,0,1)]
        for depth in range(horizon):
            candidates = {}
            for cost,px,py,face,mbx,mbface,dead,first in beam:
                choices = actions
                if mbx == -1000:
                    choices = actions + [(dx,dy,{11:3,12:4,14:6,15:7,16:8,17:9}[a]) for dx,dy,a in actions if dx and dx != face]
                for dx,dy,action in choices:
                    nx,ny = px,py
                    nf = face
                    nbx,nbf,ndead = mbx,mbface,dead
                    fire = action == 1 or action >= 10
                    nc = cost + .2 + (0 if fire else .01)
                    collided = False
                    for f in range(1,5):
                        nx = max(21,min(134,nx+dx))
                        ny = max(46,min(141,ny+dy))
                        if not self.returning and py >= 50 and ny < 50:
                            collided = True
                            break
                        if nbx == -1000 and fire:
                            nbx = nx+8
                            nbf = nf
                        if nbx != -1000:
                            nbx += 5*nbf
                            if nbx < 0 or nbx > 160:
                                nbx = -1000
                        nf = dx or nf
                        for ex,ey,ew,eh,shootable,bit,left_pad,right_pad,is_diver in future[depth*4+f]:
                            already_dead = ndead & bit
                            if is_diver:
                                if not already_dead and (ndead & diver_mask).bit_count() < 6-self.carry_count and ex < nx+14 and ex+ew > nx+2 and ey < ny+9 and ey+eh > ny+2:
                                    ndead |= bit
                                    nc -= 80*(1-depth*.025)
                                continue
                            if already_dead and depth >= 2:
                                continue
                            if not already_dead and shootable and nbx != -1000 and nbx+1 <= ex+ew and nbx+5 >= ex and ey+1 <= ny+7 <= ey+eh-1:
                                ndead |= bit
                                nbx = -1000
                                nc -= 2 if self.hunting else 7
                                if depth >= 2:
                                    continue
                            gx = max(ex-left_pad-(nx+16),nx-(ex+ew+right_pad))
                            gy = max(ey-(ny+11),ny-(ey+eh))
                            if gx < 1 and gy < 1:
                                collided = True
                                break
                            if gx < 8 and gy < 3:
                                nc += (8-gx)*.025
                        if collided:
                            break
                    if collided:
                        continue
                    heuristic = max(abs(tx-nx),abs(ty-ny)) + .25*(abs(tx-nx)+abs(ty-ny))
                    total = nc + heuristic
                    nfirst = action if depth == 0 else first
                    key = (nx,ny,nf,int(nbx/10),ndead)
                    node = (total,nc,nx,ny,nf,nbx,nbf,ndead,nfirst)
                    if key not in candidates or total < candidates[key][0]:
                        candidates[key] = node
            if not candidates:
                if depth == 0:
                    return self.escape(x,y,tx,ty,enemies)
                return beam[0][-1]
            ranked = sorted(candidates.values())
            chosen = ranked[:beam_width-9]
            roots = set(n[-1] for n in chosen)
            for n in ranked:
                if n[-1] not in roots:
                    chosen.append(n)
                    roots.add(n[-1])
            chosen = sorted(chosen)
            beam = [(c,nx,ny,nf,nbx,nbf,dead,first) for _,c,nx,ny,nf,nbx,nbf,dead,first in chosen]
        return chosen[0][-1]

    def escape(self, x, y, tx, ty, enemies):
        best = (float('inf'),1)
        for dx,dy,a in [(0,0,1),(0,-1,10),(1,0,11),(-1,0,12),(0,1,13),(1,-1,14),(-1,-1,15),(1,1,16),(-1,1,17)]:
            nx,ny = max(21,min(134,x+4*dx)),max(46,min(141,y+4*dy))
            cost = max(abs(tx-nx),abs(ty-ny))
            if ny < 50 and not self.returning:
                cost += 10000
            for f in (1,2,3,4):
                px,py = max(21,min(134,x+dx*f)), max(46,min(141,y+dy*f))
                for e in enemies:
                    ex,ey = e['x']+e['vx']*f/4,e['y']+e['vy']*f/4
                    gx=max(ex-px-16,px-ex-e['width'])
                    gy=max(ey-py-11,py-ey-e['height'])
                    if gx <= 0 and gy <= 0:
                        cost += 10000+(5-f)*1000
            best = min(best,(cost,a))
        return best[1]

    def explain(self):
        return self.debug
