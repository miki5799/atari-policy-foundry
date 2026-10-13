class Policy:
    """Rescue divers, preserve oxygen, and fire while avoiding nearby enemies."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.previous = []
        self.facing = 1
        self.returning = False
        self.old_oxygen = 0
        self.old_lives = 3
        self.surface_x = None

    def act(self, observation):
        objects = observation['objects']
        hud = {o['category']: o['value'] for o in objects if o['hud']}
        player = next((o for o in objects if o['category'] == 'Player'), None)
        if not player:
            return 1
        x, y = player['x'], player['y']
        oxygen = hud.get('OxygenBar', 64)
        divers = hud.get('CollectedDivers', 0)
        lives = hud.get('Lives', 0)
        if lives < self.old_lives:
            self.returning = False
            self.surface_x = None
        if y <= 46 and oxygen > self.old_oxygen:
            self.returning = False
            self.surface_x = None
        self.old_oxygen = oxygen
        self.old_lives = lives
        threats = []
        moving = []
        # Match consecutive public boxes to estimate horizontal motion.
        for o in objects:
            cat = o['category']
            if cat not in ('Shark', 'Submarine', 'SurfaceSubmarine', 'EnemyMissile', 'Diver'):
                continue
            matches = [p for p in self.previous if p[0] == cat and abs(p[2]-o['y']) < 8]
            p = min(matches, key=lambda p:abs(p[1]-o['x']), default=None)
            if p is not None and abs(o['x']-p[1]) < 16:
                vx = o['x']-p[1]
                if vx == 0:
                    vx = p[3]
            else:
                vx = 1.33 if o['x'] < 80 else -1.33
                if cat == 'EnemyMissile':
                    vx = 4 if o['x'] < 80 else -4
            moving.append((cat,o['x'],o['y'],vx))
            if cat != 'Diver':
                threats.append((o['x'],o['y'],o['width'],o['height'],vx,cat))
        self.previous = moving
        if divers >= 6 or (oxygen <= 7 + max(0,y-46)/32 and divers > 0):
            self.returning = True
        if self.returning:
            patrol = next((z for z in threats if z[5] == 'SurfaceSubmarine'), None)
            if self.surface_x is None:
                # Reserve space for the patrol throughout delivery and refill.
                options=[]
                for tx in (21,45,76,105,134,x):
                    tm=max(abs(tx-x)/4,(y-46)/4)
                    cost=tm
                    if patrol:
                        ex,ey,ew,eh,vx,cat=patrol
                        arrival=ex+vx*tm
                        finish=arrival+vx*(35+(oxygen/2+20 if divers==6 else 0))
                        lo,hi=min(arrival,finish),max(arrival,finish)
                        gap=max(lo-(tx+16),tx-(hi+8),0)
                        if gap<12:
                            cost+=1000+(12-gap)*50
                    options.append((cost,tx))
                self.surface_x=min(options)[1]
            gx, gy = self.surface_x, 46
            if abs(gx-x)>8 and y<62:
                gy=62
        else:
            choices = []
            for c, ox, oy, vx in moving:
                if c != 'Diver':
                    continue
                tm = max(abs(oy-y)/4, abs(ox-x)/4)
                tx = min(134,max(21,ox+vx*tm-4))
                dist = max(abs(oy-y),abs(tx-x))
                # Overlap the diver while keeping the torpedo near its lane.
                choices.append((dist, tx, oy-6))
            if choices:
                _,gx,gy = min(choices)
            else:
                gx,gy = 76,69
        actions = [(1,0,0),(10,0,-1),(13,0,1),(11,1,0),(12,-1,0),
                   (14,1,-1),(15,-1,-1),(16,1,1),(17,-1,1)]
        best = (float('inf'),1,0)
        # Score all movement directions with fire held continuously.
        for action,dx,dy in actions:
            nx = min(134,max(21,x+4*dx))
            ny = min(141,max(46,y+4*dy))
            face = dx if dx else self.facing
            score = max(abs(gx-nx),abs(gy-ny)) + .25*(abs(gx-nx)+abs(gy-ny))
            if ny <= 46 and divers == 0 and y > 46:
                score += 10000
            for ex,ey,ew,eh,vx,cat in threats:
                for tm in (0,1,2,3):
                    px = min(134,max(21,x+4*dx*tm))
                    py = min(141,max(46,y+4*dy*tm))
                    ox = ex+vx*tm
                    hx = max(ox-(px+16),px-(ox+ew),0)
                    hy = max(ey-(py+11),py-(ey+eh),0)
                    if hx < 7 and hy < 5:
                        score += (7-hx)*(5-hy)*20/(tm+1)
                    elif hy < 5 and hx < 28:
                        score += (28-hx)*.3/(tm+1)
                if abs((ey+eh/2)-(ny+7)) < 6 and (ex-nx)*face > 0:
                    score -= 18*max(0,1-abs(ex-nx)/110)
            if dx == 0 and dy == 0:
                score += .3
            if dx and nx == x:
                score += 4
            if score < best[0]:
                best = score,action,dx
        if best[2]:
            self.facing = best[2]
        return best[1]
