class Policy:
    """Farm bomb jumps in the centre, then renew the clock at the roof."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.t = 0
        self.prev = None
        self.face = 1
        self.phase = 'approach'
        self.mode = 'walk'
        self.last_action = 0
        self.bombs = []
        self.climb = None
        self.jump = None
        self.ground_ticks = 0
        self.last_release = -100
        self.settle = 0
        self.align_wait = 0
        self.align_trial = 0
        self.align_key = None
        self.preparing = False
        self.standing_floor = None

    def emit(self, action, pose=True):
        if pose:
            if action == 3:
                self.face = 1
            elif action == 4:
                self.face = -1
        self.last_action = action
        return int(action)

    def fire(self, feet, floor):
        self.mode = 'jump'
        self.jump = [feet, floor, self.t, False]
        self.preparing = False
        return self.emit(1)

    def safe_jump(self, feet, floor):
        if self.last_action in (3,4):
            self.preparing = True
            return self.emit(0)
        return self.fire(feet,floor)

    def climb_risk(self, x, feet, top, full_top=False):
        # Project the visible bombs through the part of the climb where the
        # player can meet them. Also leave room for a bomb to take the ladder.
        for bx,bf,vx,vy in self.bombs:
            if abs(bf-feet) <= 3 and vx*(x-bx) > 0 and abs(x-bx) < 35:
                return True
            if abs(bx-x) < 10 and abs(vy)>0 and abs(bf-feet)<45:
                return True
            for dt in range(2,25,2):
                pf = max(top+1,feet-dt)
                bf2 = bf+vy*dt
                if abs(bx+vx*dt-x)<9 and -3 <= pf-bf2 <= 18:
                    return True
            if full_top and abs(bf-top-1)<4 and abs(vx)>0:
                for dt in range(16,89,2):
                    q = bx+vx*dt
                    while q<12 or q>146:
                        if q<12:
                            q=24-q
                        if q>146:
                            q=292-q
                    px = x if dt<24 else max(79,x-(dt-24))
                    pf = top+1 if dt<78 else top+1-(dt-78)
                    if abs(q-px)<9 and pf >= top-6:
                        return True
        return False

    def act(self, observation):
        self.t += 1
        objects = observation.get('objects', [])
        player = next((o for o in objects if o['category']=='Player'), None)
        if player is None:
            self.prev = None
            self.mode = 'walk'
            self.phase = 'approach'
            self.face = 1
            self.climb = None
            self.jump = None
            self.ground_ticks = 0
            self.settle = 2
            self.align_key = None
            self.preparing = False
            self.standing_floor = None
            return self.emit(0)

        feet = player['y']+player['height']
        dy = feet-self.prev[1] if self.prev else 0
        if self.mode=='climb' and dy<0:
            self.face=0
        x = player['x']+(3 if self.face==-1 else 1 if self.face==0 else 0)
        self.prev = (x,feet)
        platforms = [o for o in objects if o['category']=='Platform']
        ladders = [o for o in objects if o['category']=='Ladder']
        levels = sorted(set(o['y'] for o in platforms))
        if not levels:
            return self.emit(0)
        floor = min(levels, key=lambda y: abs(y+1-feet))
        grounded = abs(floor+1-feet)<0.1 and dy>=0
        if grounded or self.standing_floor is None:
            self.standing_floor=floor
        elif self.mode!='climb':
            floor=self.standing_floor
        self.ground_ticks = self.ground_ticks+1 if grounded else 0
        bonus = next((o['value'] for o in objects if o['category']=='BonusPoints'),990)

        bombs = []
        used = set()
        for b in objects:
            if b['category'] not in ('Bomb','MagicBomb'):
                continue
            bx,bf = b['x']+b['width']/2,b['y']+b['height']
            candidates = [(abs(a[0]-bx)+abs(a[1]-bf),i,a)
                          for i,a in enumerate(self.bombs) if i not in used
                          and abs(a[0]-bx)<=7 and abs(a[1]-bf)<=6]
            if candidates:
                _,i,a=min(candidates)
                used.add(i)
                vx,vy=bx-a[0],bf-a[1]
                if vx==0 and vy==0:
                    vx,vy=a[2],a[3]
            else:
                vx,vy=0,0
            bombs.append((bx,bf,vx,vy))
        self.bombs=bombs

        if self.mode=='jump':
            j=self.jump
            if feet<j[0]-1:
                j[3]=True
            landed = j[3] and grounded and dy>=0 and self.t-j[2]>3
            failed = self.t-j[2]>6 and not j[3]
            if landed or failed or self.t-j[2]>120 or feet>j[0]+4:
                self.mode='walk'
                self.align_key=None
                if failed:
                    self.preparing=True
                    return self.emit(0)
            else:
                return self.emit(1)

        if self.mode=='climb':
            c=self.climb
            if feet<=c['top']+1:
                self.mode='walk'
                self.climb=None
                self.align_key=None
                self.align_wait=0
            elif feet>c['bottom']+5:
                self.mode='walk'
                self.climb=None
            elif feet<c['bottom']-1:
                c['started']=True
                # Descend briefly if an upper-floor bomb is about to meet us.
                if feet<c['bottom']-4:
                    for bx,bf,vx,vy in self.bombs:
                        if bf<feet and abs(bx+vx*3-x)<9 and 0<feet-bf<19:
                            return self.emit(5,False)
                return self.emit(2,False)
            elif c['started']:
                return self.emit(2,False)
            else:
                self.mode='walk'

        if self.preparing:
            return self.fire(feet,floor)

        if floor<=179 and self.phase=='approach' and grounded:
            self.phase='farm'
            self.settle=2

        # Central platforms have solid ground at this position on every floor.
        # Magic bombs lift this stationary jump through successive floors.
        if self.phase=='farm':
            remaining = max(0,(floor-59)/24)
            threshold = 125+remaining*60
            if floor<=59 or bonus<=threshold:
                self.phase='route'
                self.settle=0
            else:
                if self.settle>0:
                    self.settle-=1
                    return self.emit(0)
                if not grounded:
                    return self.emit(1,False)
                return self.farm(objects,x,feet,floor,platforms)

        if floor<=39:
            return self.emit(0)

        upward=[l for l in ladders if abs(l['y']+l['height']-floor)<=5
                and l['y']<floor-8]
        if not upward:
            return self.emit(2,False)
        segments=sorted((o['x'],o['x']+o['width']) for o in platforms if o['y']==floor)
        if len(segments)>1:
            target=max(upward,key=lambda l:l['x'])
        else:
            target=min(upward,key=lambda l:abs(l['x']+l['width']/2-x))
        center=target['x']+target['width']/2
        key=(floor,center)
        if key!=self.align_key:
            self.align_key=key
            self.align_wait=0
            self.align_trial=0
        offsets=(0,-1,1,-2,2,-3,3)
        tx=center-1.5+offsets[self.align_trial%len(offsets)]
        sign=1 if tx>x else -1

        if grounded and floor>59:
            for bx,bf,vx,vy in self.bombs:
                if abs(bf-feet)<=4 and abs(vy)<1:
                    separation=bx-x
                    approaching = separation*vx<0
                    if abs(separation)<7:
                        return self.fire(feet,floor)
                    if approaching and abs(separation)<=19:
                        return self.safe_jump(feet,floor)
            if sign>0:
                for a,b in zip(segments,segments[1:]):
                    if b[0]>a[1] and tx>b[0] and 0<a[1]+2-x<=10:
                        return self.fire(feet,floor)

        if abs(tx-x)<=0.6:
            upper=min(levels,key=lambda y:abs(y-target['y']))
            if floor>59 and self.climb_risk(x,feet,upper,floor==83):
                return self.safe_jump(feet,floor)
            self.align_wait+=1
            if self.align_wait>4:
                self.align_trial+=1
                self.align_wait=0
            else:
                self.mode='climb'
                self.climb={'top':upper,'bottom':floor+1,'started':False}
                return self.emit(2,False)
        return self.emit(3 if sign>0 else 4)

    def farm(self, objects, x, feet, floor, platforms):
        incoming=[]
        magic_near=False
        for b in objects:
            if b['category']=='MagicBomb' and abs(b['x']+4-x)<45:
                if feet-30 <= b['y']+b['height'] <= feet+4:
                    magic_near=True
        for bx,bf,vx,vy in self.bombs:
            if feet-27<=bf<=feet+4 and abs(bx-x)<12 and vy>0:
                return self.fire(feet,floor)
            on_floor=abs(bf-feet)<=4
            above=abs(bf-feet+24)<=4
            if on_floor and abs(bx-x)<9:
                return self.fire(feet,floor)
            if (on_floor or above) and abs(vy)<1 and (bx-x)*vx<0:
                incoming.append((abs(bx-x)/max(1,abs(vx)),bx,bf,vx))

        segments=sorted((o['x'],o['x']+o['width']) for o in platforms
                        if o['y']==floor)
        def solid(px, level=floor, margin=1):
            return any(o['y']==level and o['x']+margin<=px<=o['x']+o['width']-margin
                       for o in platforms)

        # A directional step primes the next running jump. Holding FIRE
        # throughout its arc preserves that direction.
        if incoming:
            _,bx,bf,vx=min(incoming)
            toward=1 if bx>x else -1
            choices=[]
            for direction in (-1,1):
                extent=29 if magic_near else 13
                endpoint=x+direction*extent
                landing=floor-24 if magic_near else floor
                cost=abs(endpoint-79)/4
                if direction!=toward:
                    cost+=2
                if magic_near and 73<=x<=84 and direction<0:
                    cost+=6
                if not solid(endpoint,landing,2):
                    cost+=50
                choices.append((cost,direction))
            direction=min(choices)[1]
            if self.face!=direction:
                if not solid(x+direction,margin=2):
                    return self.emit(3 if direction<0 else 4)
                return self.emit(3 if direction>0 else 4)
            relative=direction-vx
            crossing=(bx-x)/relative if relative else 1000
            if 0<crossing<=7.5:
                return self.fire(feet,floor)
            return self.emit(0)

        # Return to the central solid run only when nearby bombs leave time.
        clear=all(abs(bx-x)>30 or abs(bf-feet)>5 for bx,bf,vx,vy in self.bombs)
        if clear and (x<64 or x>96):
            direction=1 if x<79 else -1
            if self.face!=direction:
                if not solid(x+direction,margin=2):
                    return self.emit(3 if direction<0 else 4)
                return self.emit(3 if direction>0 else 4)
            for a,b in zip(segments,segments[1:]):
                near=a[1] if direction>0 else b[0]
                if b[0]>a[1] and 0<direction*(near-x)<=8:
                    return self.fire(feet,floor)
            return self.emit(3 if direction>0 else 4)
        return self.emit(0)
