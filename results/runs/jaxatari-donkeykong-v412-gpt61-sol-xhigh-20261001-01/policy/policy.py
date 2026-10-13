class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.rivet_level=0
        self.last_phase='barrel'
        self.reset_controller()

    def reset_controller(self):
        self.stage=0
        self.mode='walk'
        self.same=0
        self.previous=None
        self.start_y=176
        self.retreat=False
        self.phase='barrel'
        self.r_stage=0
        self.r_climbing=None
        self.last_fireballs={}
        self.fire_velocity={}
        self.prev_lives=None
        self.hammer_detour=False
        self.holding_hammer=False
        self.hammer_age=0
        self.hammer_retired=False
        self.r_hammer_active=False
        self.r_aim=None

    def fire_x(self, xx, velocity, t):
        z=(xx-32+velocity*t)%176
        return 32+(z if z<=88 else 176-z)

    def rivets(self, objects, x, y):
        balls={o['y']:o['x'] for o in objects if o['category']=='Fireball'}
        for row,xx in balls.items():
            old=self.last_fireballs.get(row)
            if old is not None and 0<abs(xx-old)<=4:
                self.fire_velocity[row]=1.9 if xx>old else -1.9
        self.last_fireballs=balls
        if self.rivet_level>=4:
            hammers=[o for o in objects if o['category']=='Hammer']
            if hammers and not any(o['x']==78 and o['y']==68 for o in hammers):
                self.r_hammer_active=True
            if not hammers: self.r_hammer_active=False
            if self.r_hammer_active:
                enemy=balls.get(80)
                if enemy is not None:
                    aim=3 if enemy>x else 4
                    actual_aim=3 if hammers[0]['x']>x else 4
                    if aim!=actual_aim:
                        self.r_aim=aim
                        return aim
                return 0
        goals=[(116,127,1),(45,127,0),(40,99,1),(110,99,0),(116,71,1),(45,71,0),(40,43,1),(110,43,0)]
        if self.rivet_level>=3:
            goals=[(116,127,1),(45,127,0),(60,99,1),(45,99,0),(110,99,0),(116,71,1),(45,71,0),(116,43,1),(45,43,0),(110,43,0)]
        for _ in range(3):
            target,top,climb=goals[min(self.r_stage,len(goals)-1)]
            if climb and y<=top:
                self.r_stage+=1
                self.r_climbing=None
                continue
            if not climb:
                rivet_x=104 if target>90 else 52
                if not any(o['category']=='Rivet' and o['x']==rivet_x and o['y']==top+17 for o in objects):
                    self.r_stage=min(len(goals)-1,self.r_stage+1)
                    continue
            base=top+28 if climb else top
            danger=any(o['category']=='Fireball' and abs(o['x']-x)<22 and abs(o['y']-(base+9))<5 for o in objects)
            if base<150:
                danger=danger or any(abs(x-hole)<11 and ((x-hole)*(target-hole)<0 or abs(x-hole)<4) for hole in (52,104))
            if x<target-1: return 11 if target-x>16 or danger else 3
            if x>target:
                if self.rivet_level>=4 and base==71 and x>78:
                    nearby=any(o['category']=='Fireball' and abs(o['x']-x)<17 and abs(o['y']-80)<3 for o in objects)
                    gap=104<x<115 and not any(o['category']=='Rivet' and o['x']==104 and o['y']==88 for o in objects)
                    return 12 if nearby or gap else 4
                return 12 if x-target>16 or danger else 4
            if climb:
                if self.r_climbing!=self.r_stage:
                    if y<base-2: return 1 if danger else 0
                    unsafe=False
                    for row,xx in balls.items():
                        velocity=self.fire_velocity.get(row,1.9)
                        if abs(row-(top+9))<3:
                            unsafe=unsafe or any(abs(self.fire_x(xx,velocity,t)-target)<13 for t in range(6,29))
                        if abs(row-(base+9))<3:
                            unsafe=unsafe or any(abs(self.fire_x(xx,velocity,t)-target)<13 for t in range(1,7))
                    if unsafe: return 1 if danger else 0
                    self.r_climbing=self.r_stage
                return 2
            self.r_stage+=1
        return 1

    def act(self, observation):
        objects=observation['objects']
        raw_phase='rivet' if any(o['category'] in ('Rivet','Fireball') for o in objects) else 'barrel'
        if raw_phase!=self.last_phase:
            self.last_phase=raw_phase
            if raw_phase=='rivet': self.rivet_level+=1
        lives=next((o['value'] for o in objects if o['category']=='Lives'),0)
        if self.prev_lives is not None and lives<self.prev_lives:
            self.reset_controller()
        self.prev_lives=lives
        p=next((o for o in objects if o['category']=='Player'),None)
        if p is None: return 1
        if any(o['category']=='PlayerScore' for o in objects):
            self.reset_controller()
            self.prev_lives=lives
            return 1
        x,y=p['x'],p['y']
        phase='rivet' if any(o['category'] in ('Rivet','Fireball') for o in objects) else 'barrel'
        if phase!=self.phase:
            self.reset_controller()
            self.phase=phase
            self.prev_lives=lives
        if phase=='rivet': return self.rivets(objects,x,y)
        targets=[106,78,86,46,106,76]
        tops=[154,123,96,70,43,18]
        if self.mode=='climb' and y<=tops[self.stage]:
            self.stage=min(5,self.stage+1)
            self.mode='walk'
        if self.stage==4 and not self.hammer_detour:
            static_hammer=any(o['category']=='Hammer' and o['x']==39 and o['y']==68 for o in objects)
            if static_hammer:
                if any(o['category']=='Barrel' and 0<o['x']-x<25 and 73<=o['y']<=83 for o in objects):
                    return 11
                if x>39: return 12
                if x<38: return 11
                return 1
            self.hammer_detour=True
        hammers=[o for o in objects if o['category']=='Hammer']
        if self.stage==4 and self.hammer_detour and hammers:
            self.holding_hammer=True
        if not hammers: self.holding_hammer=False
        if self.holding_hammer:
            self.hammer_age+=1
            if self.hammer_age>=130:
                if not self.hammer_retired:
                    if x>86: return 4
                    self.hammer_retired=True
                    return 3
                return 0
            if 58<x<90 and any(o['category']=='Barrel' and 58<=o['x']<=82 and 48<=o['y']<=74 for o in objects):
                return 0
            if x<105: return 3
            if x>106: return 4
            return 0
        target=targets[self.stage]
        base=[176,148+(x-32)/12,127-(x-32)/12,92+(x-32)/12,72-(x-32)/12,43][self.stage]
        danger=any(o['category']=='Barrel' and abs(o['x']-x)<25 and base+3<=o['y']<=base+17 for o in objects)
        upper=tops[self.stage]
        incoming=(-1 if self.stage%2==1 else 1)
        duration=max(8,(base-upper)/1.333+6)
        blocked=any(o['category']=='Barrel' and upper+3<=o['y']<=upper+17 and -10<incoming*(target-o['x'])<2*duration for o in objects)
        falling=any(o['category']=='Barrel' and abs(o['x']-target)<8 and upper+10<=o['y']<=base+15 for o in objects)
        if self.stage==4 and self.mode=='walk' and (blocked or falling):
            self.retreat=True
        if self.retreat:
            if x>86: return 12 if x-86>16 else 4
            if blocked or falling: return 1 if danger else 0
            self.retreat=False
        if self.mode=='climb' and not target-1<=x<=target:
            self.mode='walk'
        if self.mode=='walk':
            if x<target-1: return 11 if target-x>16 or danger else 3
            if x>target:
                if self.rivet_level>=4 and base==71 and x>78:
                    nearby=any(o['category']=='Fireball' and abs(o['x']-x)<17 and abs(o['y']-80)<3 for o in objects)
                    gap=104<x<115 and not any(o['category']=='Rivet' and o['x']==104 and o['y']==88 for o in objects)
                    return 12 if nearby or gap else 4
                return 12 if x-target>16 or danger else 4
            if danger and y>=base-6:
                return 1
            if blocked: return 0
            self.mode='climb'
            self.start_y=y
            self.same=0
        if self.previous==(x,y): self.same+=1
        else: self.same=0
        self.previous=(x,y)
        if self.same>=12 and not target-1<=x<=target:
            self.mode='walk'
        return 2

def make_policy():
    return Policy()
