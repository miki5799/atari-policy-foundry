"""Object-based Donkey Kong policy with ladder, gap, and hazard planning."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.floor = 0
        self.climbing = False
        self.prev = None
        self.still = 0
        self.enemies = []
        self.reason = ''
        self.pause = 0
        self.mode = 'barrels'
        self.carrying=False

    def ground(self, floor, x):
        # Platform heights are inferred from public movement observations.
        if self.mode=='rivets':
            return 155-28*floor
        if floor == 0:
            return 176
        if floor == 1:
            return 148 + (x-32)/12
        if floor == 2:
            return 127 - (x-32)/12
        if floor == 3:
            return 92 + (x-32)/12
        if floor == 4:
            return 71 - (x-32)/12
        if floor == 5:
            return 43
        return 18

    def act(self, observation):
        objs=observation['objects']
        p=next((z for z in objs if z['category']=='Player'),None)
        if not p:
            return 1
        x,y=p['x'],p['y']
        mode='rivets' if any(z['category']=='Rivet' for z in objs) else 'barrels' if any(z['category']=='Platform' and z['y']==193 for z in objs) else self.mode
        if mode!=self.mode:
            self.mode=mode
            self.floor=0
            self.climbing=False
            self.still=0
            self.pause=0
            self.prev=None
            self.carrying=False
        enemies=[z for z in objs if z['category'] in ('Barrel','Fireball')]
        old_enemies=self.enemies
        self.enemies=enemies
        active=any(z['category']=='BonusPoints' for z in objs)
        if not active:
            self.floor=0
            self.climbing=False
            self.prev=(x,y)
            self.still=0
            self.pause=0
            self.carrying=False
            return 11
        if self.prev:
            px,py=self.prev
            if y>py+16:
                self.floor=0
                self.climbing=False
                self.carrying=False
            self.still=self.still+1 if (x,y)==self.prev else 0
        self.prev=(x,y)
        hammers=[z for z in objs if z['category']=='Hammer']
        static=(78,68) if self.mode=='rivets' else (39,68)
        if any((h['x'],h['y'])!=static and abs(h['x']-x)<20 and abs(h['y']-y)<20 for h in hammers):
            self.carrying=True
        if not hammers:
            self.carrying=False
        if self.carrying:
            self.climbing=False
            gy=self.ground(self.floor,x)
            here=[b for b in enemies if 0<b['y']-gy<21]
            if here:
                b=min(here,key=lambda b:abs(b['x']-x))
                facing=1 if hammers[0]['x']>x else -1
                wanted=1 if b['x']>x else -1
                if abs(b['x']-x)<45 and facing!=wanted:
                    self.reason='face hammer'
                    return 3 if wanted==1 else 4
            self.reason='hold hammer'
            return 0
        if self.climbing:
            dest=self.ground(self.floor+1,x)
            # Pause below the upper fireball's path before finishing a climb.
            if self.mode=='rivets' and dest+17<y<=dest+21:
                remaining=(y-dest)/1.333+2
                threats=[b for b in enemies if 0<b['y']-dest<21]
                if any(abs(b['x']-x)<2*remaining+12 for b in threats):
                    self.still=0
                    self.reason='wait midway'
                    return 0
            if y<=dest+1 and self.still>=1:
                self.floor+=1
                self.climbing=False
                self.still=0
                if self.floor==4 and self.mode=='barrels':
                    self.pause=20
            elif self.still>=6:
                self.climbing=False
                self.still=0
            else:
                self.reason='climb'
                return 2
        if self.mode=='rivets':
            row_rivets=[z for z in objs if z['category']=='Rivet' and abs(z['y']-(172-28*self.floor))<3]
            target=[39,95,39,95,39][min(self.floor,4)]
            if row_rivets:
                nearest=min(row_rivets,key=lambda z:abs(z['x']-x))
                target=nearest['x']+5 if nearest['x']>=x else nearest['x']-5
        else:
            # Visible ladder boxes include broken ladders; use tested routes.
            target=[105,77,105,45,105,75,65][min(self.floor,6)]
        gy=self.ground(self.floor,x)
        airborne=y<gy-2
        direction=3 if x<target else 4 if x>target else 0
        if self.mode=='rivets' and self.floor>0 and not airborne and direction:
            present={z['x'] for z in row_rivets}
            for hx in (52,104):
                toward=(hx-x)*(1 if direction==3 else -1)>0
                if (hx not in present and abs(hx-x)<6) or (hx in present and toward and abs(hx-x)<8):
                    self.reason='jump gap'
                    return self.jump_choice(x,gy,target,enemies,old_enemies,present)
        danger=False
        falling=False
        for b in enemies:
            bx,by=b['x'],b['y']
            prev=min(old_enemies,key=lambda q:abs(q['x']-bx)+2*abs(q['y']-by),default=None)
            vy=by-prev['y'] if prev else 0
            if -18<by-gy<10 and abs(bx-x)<14 and vy>1:
                falling=True
            if 0<by-gy<21 and abs(bx-x)<(13 if self.mode=='rivets' else 15):
                vx=bx-prev['x'] if prev else (2 if self.floor%2==0 else -2)
                relative=vx-(1.333 if direction==3 else -1.333 if direction==4 else 0)
                if (bx-x)*relative<0 or abs(bx-x)<10:
                    danger=True
        if falling and not airborne:
            self.reason='dodge falling'
            return 11 if x>=80 else 12
        if danger and not airborne:
            self.pause=0
            self.reason='jump'
            if self.mode=='rivets':
                return self.jump_choice(x,gy,target,enemies,old_enemies,{z['x'] for z in row_rivets})
            if not direction:
                closest=min(enemies,key=lambda q:abs(q['x']-x)+2*abs(q['y']-gy-10))
                return 12 if closest['x']<x else 11
            return 11 if direction==3 else 12 if direction==4 else 1
        if self.pause:
            self.pause-=1
            self.reason='pause upper ramp'
            return 0
        if direction:
            self.reason='walk'
            return direction
        if airborne:
            self.reason='land'
            return 0
        dg=self.ground(self.floor+1,x)
        if self.mode=='rivets':
            for b in enemies:
                if 0<b['y']-gy<21 and abs(b['x']-x)<30:
                    prev=min(old_enemies,key=lambda q:abs(q['x']-b['x'])+2*abs(q['y']-b['y']),default=None)
                    vx=b['x']-prev['x'] if prev else 2
                    if (b['x']-x)*vx<0:
                        self.reason='wait current fireball'
                        return 0
        for b in enemies:
            bx,by=b['x'],b['y']
            if self.mode=='barrels' and 0<by-dg<21:
                prev=min(old_enemies,key=lambda q:abs(q['x']-bx)+2*abs(q['y']-by),default=None)
                vx=bx-prev['x'] if prev else (-2 if (self.floor+1)%2==0 else 2)
                if vx==0:
                    vx=-2 if (self.floor+1)%2==0 else 2
                dx=bx-x
                future=dx+vx*((gy-dg)/1.333+2)
                unsafe=abs(dx)<12 or dx*future<0 or abs(future)<15
                if unsafe:
                    self.reason='wait ladder'
                    return 0
        self.climbing=True
        self.still=0
        self.reason='enter ladder'
        return 2

    def jump_choice(self,x,gy,target,enemies,old,present):
        # A jump locks horizontal motion. Score its landing position rather
        # than attempting to steer while airborne.
        choices=[]
        for direction,action in ((1,11),(-1,12),(0,1)):
            end=max(32,min(120,x+12*direction))
            cost=abs(end-target)*.05
            for hx in (52,104):
                if abs(end-hx)<2:
                    cost+=1000
            for b in enemies:
                if 0<b['y']-gy<21:
                    prev=min(old,key=lambda q:abs(q['x']-b['x'])+2*abs(q['y']-b['y']),default=None)
                    vx=b['x']-prev['x'] if prev else 2
                    paths={(b['x'],vx)}
                    # Fireballs may cross a removed rivet or reverse there.
                    # Keep both possibilities when assessing landing clearance.
                    for _ in range(8):
                        following=set()
                        for bx,speed in paths:
                            nx=bx+speed
                            ns=speed
                            if nx<32:
                                nx=64-nx
                                ns=abs(ns)
                            if nx>120:
                                nx=240-nx
                                ns=-abs(ns)
                            following.add((nx,ns))
                            for hx in (52,104):
                                if hx not in present and (bx-hx)*(nx-hx)<=0 and bx!=nx:
                                    following.add((2*hx-nx,-speed))
                        paths=following
                    clearance=min(abs(bx-end) for bx,_ in paths)
                    if clearance<12:
                        cost+=100*(12-clearance)
            choices.append((cost,action))
        return min(choices)[1]

    def explain(self):
        return {'mode':self.mode,'floor':self.floor,'climbing':self.climbing,'reason':self.reason}
