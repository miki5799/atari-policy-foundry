import math

MOVES = ((1,0,0),(10,0,-1),(11,1,0),(12,-1,0),(13,0,1),
         (14,1,-1),(15,-1,-1),(16,1,1),(17,-1,1))


class Policy:
    HORIZON = 5
    WIDTH = 12
    MISSILE_HEIGHT = 4
    MARGIN = 1.0
    KILL_REWARD = 12
    TARGET_Y = -2
    TARGET_X = 2

    def __init__(self):
        self.reset()

    def reset(self):
        self.previous = []
        self.face = 1
        self.bullet = None
        self.returning = False
        self.lives = 3
        self.count = 0
        self.surface_x = None
        self.enemy_shot_speed = 4.

    def act(self, observation):
        objects = observation['objects']
        hud = {o['category']: o['value'] for o in objects if o['hud']}
        p = next((o for o in objects if o['category']=='Player'), None)
        if p is None:
            return 1
        px, py = p['x'], p['y']
        oxygen = hud.get('OxygenBar',64)
        count = hud.get('CollectedDivers',0)
        lives = hud.get('Lives',3)
        if lives < self.lives or (count < self.count and py <= 47):
            self.returning = False
            self.surface_x = None
        self.lives, self.count = lives, count

        tracked = []
        used = set()
        for o in objects:
            cat = o['category']
            if cat not in ('Diver','Shark','Submarine','SurfaceSubmarine','EnemyMissile') or o['y'] < 40:
                continue
            matches = [(i,q) for i,q in enumerate(self.previous) if i not in used and q[0]==cat and abs(o['y']-q[2])<8 and abs(o['x']-q[1])<18]
            if matches:
                i,q = min(matches, key=lambda iq: abs(iq[1][1]+iq[1][5]-o['x'])+3*abs(iq[1][2]-o['y']))
                used.add(i)
                delta = o['x']-q[1]
                vx = .65*delta+.35*q[5] if delta else q[5]
                vy = .6*(o['y']-q[2])+.4*q[6]
            else:
                speed = self.enemy_shot_speed if cat=='EnemyMissile' else 1 if cat=='SurfaceSubmarine' else 2
                vx = speed if o['x']<80 else -speed
                vy = 0
                if cat == 'EnemyMissile':
                    parents = [q for q in tracked if q[0]=='Submarine' and abs(q[2]+4-o['y'])<3]
                    if parents:
                        parent = min(parents,key=lambda q:abs(q[1]+8-o['x']))
                        vx = max(4,abs(parent[5])+3)*(1 if parent[5]>0 else -1)
            if cat=='EnemyMissile' and 3 <= abs(vx) <= 16:
                self.enemy_shot_speed = .9*self.enemy_shot_speed+.1*abs(vx)
            tracked.append((cat,o['x'],o['y'],o['width'],o['height'],vx,vy))
        self.previous = tracked
        divers = [o for o in tracked if o[0]=='Diver']
        enemies = [o for o in tracked if o[0]!='Diver']

        bullet_obj = next((o for o in objects if o['category']=='PlayerMissile'),None)
        bullet = None
        if bullet_obj:
            bx = bullet_obj['x']
            if self.bullet and 15 <= abs(bx-self.bullet[0]) <= 25:
                bface = 1 if bx > self.bullet[0] else -1
            else:
                bface = self.face if abs(bx-px-8) < 20 else 1 if bx > px+8 else -1
            bullet = (bx,bface)
        self.bullet = bullet

        if count >= 6 or (count>0 and py>51 and oxygen <= (py-46)*.035+5):
            self.returning = True
        if py <= 47 and oxygen < 64 and not self.returning:
            return 13
        if py < 58 and not self.returning:
            return 13

        if self.returning:
            tx,ty = 25,46
            patrols = [e for e in enemies if e[0]=='SurfaceSubmarine']
            if patrols:
                patrol = patrols[0]
                time_up = (py-46)/4
                at_land = patrol[1]+patrol[5]*time_up
                end_fill = at_land+patrol[5]*38
                choices = [x for x in (25,50,75,100,130) if x+22<min(at_land,end_fill) or x-12>max(at_land,end_fill)]
                if choices:
                    tx = min(choices,key=lambda x:abs(x-px))
                elif py < 62:
                    ty = 60
                    tx = min(130,max(25,at_land+20))
            if abs(tx-px)>6 and ty==46:
                ty = max(58,min(py,62))
        elif divers and count < 6:
            def target_cost(d):
                t = max(abs(d[1]-px)/4,abs(d[2]-py)/4)
                x = max(21,min(134,d[1]+d[5]*t+self.TARGET_X))
                return max(abs(x-px),abs(d[2]-py))+.2*abs(d[2]-py)
            target = min(divers,key=target_cost)
            t = max(abs(target[1]-px)/4,abs(target[2]-py)/4)
            tx = max(21,min(134,target[1]+target[5]*t+self.TARGET_X))
            ty = target[2]+(self.TARGET_Y if target[2]<130 else -6)
        else:
            tx,ty = 76,82

        horizon = self.HORIZON
        predictions = []
        for frame in range(horizon*4+1):
            t = frame/4
            pred = []
            for cat,ex,ey,ew,eh,vx,vy in enemies:
                if cat == 'Shark':
                    lane = min((69,93,117,137), key=lambda lane:abs(lane-ey))
                    yy = max(lane-2,min(lane+5,ey+vy*min(t,3)))
                else:
                    yy = ey
                pred.append((ex+vx*t,yy,ew,self.MISSILE_HEIGHT if cat=='EnemyMissile' else eh,cat))
            predictions.append(pred)

        # px, py, direction, missile position/direction, enemy mask,
        # accumulated path cost, first action.
        beam = [(px,py,self.face,bullet,(1<<len(enemies))-1,0.,1)]
        for depth in range(horizon):
            candidates = []
            seen = set()
            for x,y,face,shot,mask,pathcost,first in beam:
                for action,dx,dy in MOVES:
                    nf = dx if dx else face
                    nx,ny = x,y
                    b = shot
                    alive = mask
                    cost = pathcost + .025*(abs(dx)+abs(dy))
                    if not self.returning and y > 47 and y+4*dy <= 47:
                        continue
                    if self.returning and ty==46 and py>47 and y+4*dy < 46:
                        pass
                    for subframe in range(1,5):
                        nx = max(21,min(134,nx+dx))
                        ny = max(46,min(141,ny+dy))
                        frame = depth*4+subframe
                        pred = predictions[frame]
                        if b is None:
                            b = (nx+8,nf)
                        bx,bf = b
                        bx += 5*bf
                        by = ny+7
                        if bx < 0 or bx > 160:
                            b = None
                        else:
                            hit = None
                            for k,(ex,ey,ew,eh,cat) in enumerate(pred):
                                if alive&(1<<k) and cat!='EnemyMissile' and ey+.5 <= by <= ey+eh-.5 and bx+7 >= ex and bx <= ex+ew-1:
                                    hit = k
                                    break
                            if hit is not None:
                                alive &= ~(1<<hit)
                                cost -= self.KILL_REWARD
                                b = None
                            else:
                                b = (bx,bf)
                        for k,(ex,ey,ew,eh,cat) in enumerate(pred):
                            if not mask&(1<<k):
                                continue
                            if ex < -8 or ex > 163:
                                continue
                            if ex>nx+21 or nx>ex+ew+5 or ey>ny+16 or ny>ey+eh+5:
                                continue
                            xgap = max(ex-(nx+16),nx-(ex+ew))
                            ygap = max(ey-(ny+11),ny-(ey+eh))
                            if xgap <= self.MARGIN and ygap <= self.MARGIN:
                                cost += 10000 + 100*max(0,2-xgap)*max(0,2-ygap)
                            elif xgap < 5 and ygap < 5:
                                cost += .3*(5-max(0,xgap))*(5-max(0,ygap))
                    dist = .7*abs(nx-tx)+abs(ny-ty)
                    cost += .06*dist
                    rank = cost + dist
                    key = (nx,ny,nf,b,alive)
                    if key in seen:
                        continue
                    seen.add(key)
                    candidates.append((rank,(nx,ny,nf,b,alive,cost,action if depth==0 else first)))
            if not candidates:
                return 1
            candidates.sort(key=lambda c:c[0])
            beam = [c[1] for c in candidates[:self.WIDTH]]
        chosen = beam[0][6]
        if chosen in (11,14,16):
            self.face = 1
        elif chosen in (12,15,17):
            self.face = -1
        return chosen
