class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.facing = 1
        self.last_lives = 3
        self.surface = False
        self.previous_bodies = []
        self.previous_body_step = None
        self.body_speed = 1.33
        self.return_x = None
        self.patrol_previous = None
        self.patrol_vx = -1
        self.last_x = None

    def shark_vertical_motion(self, enemy, consecutive, current_enemies=None):
        # A single zero delta after observed motion is quantization uncertainty,
        # not proof of either continuing velocity or a stationary native shark.
        # The interval expires after that one zero, or any identity/life gap.
        stationary = (0, 0, 0, False)
        if enemy['category'] != 'Shark' or not consecutive:
            return stationary
        matches = [p for p in self.previous_bodies
                   if p['category'] == 'Shark'
                   and abs(p['x']-enemy['x']) <= 10
                   and abs(p['y']-enemy['y']) < 8]
        if len(matches) != 1:
            return stationary
        previous = matches[0]
        claimants = [e for e in (current_enemies if current_enemies is not None else [enemy])
                     if e['category'] == 'Shark'
                     and abs(e['x']-previous['x']) <= 10
                     and abs(e['y']-previous['y']) < 8]
        if len(claimants) != 1:
            return stationary
        delta = enemy['y']-previous['y']
        if abs(delta) > 4:
            return stationary
        if delta:
            return (delta, delta, delta, False)
        last = previous.get('vy', 0)
        if last and not previous.get('quantized_hold', False):
            return (0, min(0, last), max(0, last), True)
        return stationary

    def vertical_bounds(self, enemy, horizon=1):
        y = enemy['y']
        low = y + enemy.get('vy_low', enemy.get('vy', 0))*horizon
        high = y + enemy.get('vy_high', enemy.get('vy', 0))*horizon
        return min(y, low, high), max(y, low, high)+enemy['height']

    def firing_factor(self,e,x,y,nx,ny,dx,face,bullet,enemies):
        if e['category'] not in ('Shark','Submarine'):
            return 1
        side=1 if e['x']>x else -1
        if face!=side or not e['y'] <= ny+7 <= e['y']+e['height']:
            return 1
        gap=e['x']-(nx+16) if side>0 else nx-(e['x']+e['width'])
        if gap <= 5:
            return 1
        speed=max(1,e.get('speed',self.body_speed))
        hit_time=.4+max(0,gap-8)/(20+speed)
        if bullet:
            heading=1 if bullet['x']>x+8 else -1
            if heading==side and (e['x']-bullet['x'])*side>=-4:
                hit_time=max(.1,(e['x']-bullet['x'])*side/(20+speed))
            else:
                delay=((168-bullet['x']) if heading>0 else bullet['x']+8)/20
                hit_time=max(.2,delay)+max(0,gap-8)/(20+speed)
        copies=sum(z['category']==e['category'] and abs(z['x']-e['x'])<10 and abs(z['y']-e['y'])<5 for z in enemies)
        hit_time+=max(0,copies-1)*1.5
        if e.get('vy_low', e.get('vy', 0)) or e.get('vy_high', e.get('vy', 0)):
            # Do not reduce collision risk on a shot forecast that follows the
            # current lane while a shark is leaving it. Long extrapolation is
            # unqualified, so keep the original full risk in that case too.
            predicted_low = e['y'] + e.get('vy_low', e.get('vy', 0))*hit_time
            predicted_high = e['y'] + e.get('vy_high', e.get('vy', 0))*hit_time
            # Discount only if every velocity in the bounded interval leaves
            # the target on the shot line; uncertainty cannot promise a kill.
            if hit_time > 4 or not predicted_high <= ny+7 <= predicted_low+e['height']:
                return 1
        collision_time=gap/(speed+max(0,4*dx*side))
        return .45 if hit_time+.2 < collision_time else 1

    def return_position(self,x,y,oxygen,carried,patrol):
        if patrol is None:
            return x
        current=patrol['x']
        vx=self.patrol_vx
        best=None
        for goal in (21,32,48,64,80,96,112,128,134,x):
            arrival=max(abs(goal-x)/4,(y-46)/4)+3
            ox=max(0,oxygen-arrival/8)
            duration=36 if carried==6 else (64-ox)/2+4
            minimum=160
            for k in range(int(duration)+1):
                position=(current+vx*(arrival+k)+8)%168-8
                if position < -7 or position>160:
                    continue
                gap=max(0,position-(goal+16),goal-(position+8))
                minimum=min(minimum,gap)
            cost=.25*abs(goal-x)+max(0,20-minimum)*100
            if ox<1:
                cost+=10000
            if best is None or cost<best[0]:
                best=cost,goal
        return best[1]

    def act(self, observation):
        objects = observation['objects']
        player = next((o for o in objects if o['category'] == 'Player'), None)
        if player is None:
            return 1
        hud = {o['category']: o['value'] for o in objects if o['hud']}
        x, y = player['x'], player['y']
        oxygen, carried = hud['OxygenBar'], hud['CollectedDivers']
        if hud['Lives'] != self.last_lives:
            self.previous_body_step = None
            self.surface = False
            self.return_x = None
            if hud['Lives'] < self.last_lives:
                self.facing = 1
                self.last_x = x
        self.last_lives = hud['Lives']
        if self.last_x is not None and 21 <= x <= 134:
            delta=x-self.last_x
            if 0<abs(delta)<=5:
                self.facing=1 if delta>0 else -1
        if 21<=x<=134:
            self.last_x=x
        if carried == 6 or (oxygen < 10 and y > 46):
            self.surface = True
        if y <= 46 and oxygen >= 63:
            self.surface = False
        divers = [o for o in objects if o['category'] == 'Diver']
        enemies = [o for o in objects if o['category'] in ('Shark', 'Submarine', 'EnemyMissile', 'SurfaceSubmarine')]
        bodies=[]
        consecutive = self.previous_body_step is not None and observation['episode_step'] == self.previous_body_step+1
        for e in enemies:
            speed=self.body_speed
            if e['category'] in ('Shark','Submarine'):
                p=min((p for p in self.previous_bodies if p['category']==e['category'] and abs(p['y']-e['y'])<8),
                      key=lambda p:abs(p['x']-e['x']),default=None)
                if p:
                    delta=abs(e['x']-p['x'])
                    if 0<delta<=10:
                        speed=.5*p.get('speed',speed)+.5*delta
                        self.body_speed=.98*self.body_speed+.02*speed
                motion = self.shark_vertical_motion(e,consecutive,enemies)
                bodies.append(dict(e,speed=speed,vy=motion[0],vy_low=motion[1],vy_high=motion[2],quantized_hold=motion[3]))
        self.previous_bodies=bodies
        self.previous_body_step = observation['episode_step']
        enemies=[dict(e,**next(({k:p[k] for k in ('speed','vy','vy_low','vy_high','quantized_hold')}
                      for p in bodies if p['category']==e['category'] and p['x']==e['x'] and p['y']==e['y']),
                      {'speed':self.body_speed,'vy':0,'vy_low':0,'vy_high':0,'quantized_hold':False})) for e in enemies]
        bullet=next((o for o in objects if o['category']=='PlayerMissile'),None)
        patrol=next((o for o in enemies if o['category']=='SurfaceSubmarine'),None)
        if patrol is not None:
            if self.patrol_previous is not None:
                difference=patrol['x']-self.patrol_previous
                if 0<abs(difference)<=4:
                    self.patrol_vx=.5*self.patrol_vx+.5*difference
            self.patrol_previous=patrol['x']
        else:
            self.patrol_previous=None
        if not self.surface or y<=46:
            self.return_x=None
        if self.surface:
            if self.return_x is None and y>46:
                self.return_x=self.return_position(x,y,oxygen,carried,patrol)
            tx, ty = self.return_x if self.return_x is not None else x, 46
        elif y < 60:
            tx, ty = x, 66
        elif divers:
            target = min(divers, key=lambda d: abs(d['x']-x) + 1.2*abs(d['y']-y))
            tx, ty = min(123,max(32,target['x']-4)), target['y']-3
        else:
            target = min((e for e in enemies if e['category'] in ('Shark','Submarine')),
                         key=lambda e:abs(e['x']-x)+2*abs(e['y']-y),default=None)
            tx = 76
            ty = min((69,93,117,137),key=lambda z:abs(z-target['y']))-4 if target else y
        best = None
        for dx, dy, action in ((0,0,1),(0,-1,10),(1,0,11),(-1,0,12),
                                (0,1,13),(1,-1,14),(-1,-1,15),
                                (1,1,16),(-1,1,17)):
            nx, ny = min(134,max(21,x+4*dx)), min(141,max(46,y+4*dy))
            cost = abs(nx-tx) + 1.2*abs(ny-ty)
            face = dx if dx else self.facing
            for e in enemies:
                ex, ey = e['x'], e['y']
                gapx = max(0, ex-(nx+16), nx-(ex+e['width']))
                low_y, high_y = self.vertical_bounds(e)
                gapy = max(0, low_y-(ny+11), ny-high_y)
                if gapx < 22 and gapy < 10:
                    factor=self.firing_factor(e,x,y,nx,ny,dx,face,bullet,enemies)
                    cost += factor*180*(1-gapx/22)*(1-gapy/10)
            face = dx if dx else self.facing
            for e in enemies:
                if e['category'] != 'EnemyMissile' and abs(e['y']-y) < 8:
                    side = 1 if e['x'] > x else -1
                    distance = abs(e['x']-x)
                    if face != side and distance < 65:
                        cost += (65-distance)*.7
            cost += .05*(dx != 0 and dx != self.facing)
            if best is None or cost < best[0]:
                best = cost, action, dx
        return best[1]

def make_policy():
    return Policy()
