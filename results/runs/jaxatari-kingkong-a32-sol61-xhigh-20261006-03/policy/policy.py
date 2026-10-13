class Policy:
    """Route through the ladders using tracked public bomb motion."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.mode = 'walk'
        self.face = 1
        self.last_player = None
        self.tracks = []
        self.base = 212
        self.goal = None
        self.dest = 188
        self.jump_direction = 1
        self.jump_age = 0
        self.reason = ''
        self.last_action = 0
        self.climb_tries = 0
        self.climb_still = 0
        self.align_remaining = 0
        self.align_direction = -1
        self.wait_position = None

    def explain(self):
        return {'mode':self.mode,'goal':self.goal,'reason':self.reason}

    def track(self, objects):
        bombs = [o for o in objects if o['category'] in ('Bomb','MagicBomb')]
        candidates = []
        for i,b in enumerate(bombs):
            for j,t in enumerate(self.tracks):
                if b['category'] != t[4]:
                    continue
                cost = abs(b['x']-t[0]-t[2]) + abs(b['y']-t[1]-t[3])
                if cost <= 12:
                    candidates.append((cost,i,j))
        used_new,used_old,matches = set(),set(),{}
        for _,i,j in sorted(candidates):
            if i not in used_new and j not in used_old:
                matches[i] = self.tracks[j]
                used_new.add(i)
                used_old.add(j)
        updated=[]
        for i,b in enumerate(bombs):
            old=matches.get(i)
            vx=b['x']-old[0] if old else 0
            vy=b['y']-old[1] if old else 0
            memory=vx if vx else old[5] if old else 2
            updated.append((b['x'],b['y'],vx,vy,b['category'],memory))
        self.tracks=updated

    def bomb_at(self, b, t):
        bx,by,vx,vy,_,memory=b
        if vy:
            rows=(46,70,94,118,142,166,190,214)
            target=min((r for r in rows if r>by),default=238) if vy>0 else max((r for r in rows if r<by),default=46)
            duration=abs(target-by)/abs(vy)
            if t <= duration:
                return bx+4, by+vy*t
            return bx+4+memory*(t-duration),target
        nx=bx+vx*t
        lo,hi=(17,135) if by==46 else (8,144)
        while nx<lo or nx>hi:
            nx=2*lo-nx if nx<lo else 2*hi-nx
        return nx+4,by

    def risk(self, cx, y, dy, horizon):
        for t in range(1,horizon+1):
            py=max(self.dest,y+dy*t) if dy<0 else min(self.base,y+dy*t) if dy>0 else y
            for b in self.tracks:
                bx,by=self.bomb_at(b,t)
                upper_lane=(dy<0 or self.mode=='climb') and abs(by-(self.dest+2))<=3
                if abs(cx-bx)<10 and (upper_lane or by-14<py<by+20):
                    return True
        return False

    def start_jump(self, direction, reason):
        self.reason=reason
        self.jump_direction=direction
        self.jump_age=0
        if direction != self.face:
            self.mode='turn_jump'
            self.face=direction
            return 3 if direction>0 else 4
        if direction<0 and self.last_action==4:
            self.mode='prepare_jump'
            return 0
        self.mode='jump'
        return 1

    def act(self, observation):
        action=self.choose(observation)
        self.last_action=action
        return action

    def choose(self, observation):
        objects=observation['objects']
        self.track(objects)
        p=next((o for o in objects if o['category']=='Player'),None)
        self.reason=''
        if p is None:
            self.mode='walk'
            self.goal=None
            self.last_player=None
            self.face=1
            self.wait_position=None
            return 0
        x,y=p['x'],p['y']
        previous=self.last_player
        dy=y-previous[1] if previous else 0
        self.last_player=(x,y)
        if previous is None or abs(dy)>30:
            self.mode='walk'
            self.goal=None
            self.face=1
        rows=sorted({o['y']-15 for o in objects if o['category']=='Platform'},reverse=True)
        grounded=y in rows
        if y<=24:
            return 0
        if self.mode=='turn_jump':
            self.mode='prepare_jump'
            return 0
        if self.mode=='prepare_jump':
            self.mode='jump'
            self.jump_age=0
            return 1
        if self.mode=='jump':
            self.jump_age+=1
            if grounded and dy>=0 and self.jump_age>=5:
                self.mode='walk'
                self.goal=None
                self.base=y
                self.face=self.jump_direction
                self.wait_position=None
            else:
                return 0
        cx=x+(5 if self.face<0 else 2)
        if self.mode=='align':
            if self.align_remaining:
                self.align_remaining-=1
                self.face=self.align_direction
                return 3 if self.align_direction>0 else 4
            self.mode='climb'
            self.climb_still=0
            return 2
        if self.mode=='climb':
            if y<self.base:
                self.face=1
                cx=x+2
            if y<=self.dest:
                self.mode='walk'
                self.goal=None
                self.face=1
                cx=x+2
            else:
                self.climb_still=self.climb_still+1 if y==self.base and dy==0 and self.last_action==2 else 0
                if self.climb_still>=3:
                    self.climb_tries+=1
                    self.align_direction=-1 if self.climb_tries%2 else 1
                    self.align_remaining=min(self.climb_tries,6)-1
                    self.mode='align'
                    self.face=self.align_direction
                    self.reason='align_ladder'
                    return 3 if self.align_direction>0 else 4
                if not self.risk(cx,y,-1,min(12,y-self.dest)):
                    return 2
                if not self.risk(cx,y,0,10):
                    self.reason='wait_climbing'
                    return 0
                self.reason='retreat'
                return 5
        if not grounded:
            return 0
        bonus=next((o['value'] for o in objects if o['category']=='BonusPoints'),990)
        clear_now=y==44 and bonus<120
        if self.goal is None or self.base!=y or (clear_now and self.dest!=24):
            self.base=y
            if y<=188 and not clear_now:
                self.goal=24 if y==116 else 32
                self.dest=y
            else:
                ladders=[o for o in objects if o['category']=='Ladder' and abs(o['y']+o['height']-(y+13))<=3]
                if not ladders: return 2
                ladder=max(ladders,key=lambda o:o['x'])
                self.goal=ladder['x']+3
                self.dest=ladder['y']-19
        if self.wait_position is not None:
            if not self.risk(self.goal,y,-1,y-self.dest+4):
                self.wait_position=None
        walk_goal=self.wait_position if self.wait_position is not None else self.goal
        desired=1 if walk_goal>cx else -1
        velocity=desired if walk_goal!=cx else 0
        threats=[]
        for b in self.tracks:
            bx,by,vx,vy,category,memory=b
            if abs(by-(y+2))>3 or vy:
                continue
            distance=bx+4-cx
            if not vx:
                vx=memory
            relative=velocity-vx
            t=distance/relative if relative else 1000
            if t>0 and abs(distance)<60:
                jumpdir=-1 if vx>0 else 1
                speed=abs(vx)
                trigger=(speed+1)*6 + (speed*2+1 if jumpdir!=self.face else speed if jumpdir<0 and self.last_action==4 else 0)
                if abs(distance)<=trigger:
                    threats.append((abs(distance),jumpdir))
        if threats:
            _,direction=min(threats)
            return self.start_jump(direction,'bomb')
        gates=[o['x']+4 for o in objects if o['category']=='Ladder' and abs(o['y']-(y-5))<3]
        upper_runs=sorted((o['x'],o['x']+o['width']) for o in objects if o['category']=='Platform' and o['y']==y-9)
        gates.extend((end+start)/2 for (_,end),(start,_) in zip(upper_runs,upper_runs[1:]))
        for b in self.tracks:
            bx,by,vx,vy,_,memory=b
            bc=bx+4
            falling_near=vy and abs(bc-cx)<18 and y-28<=by<=y+22 and not (vy<0 and by<y-18) and not (vy>0 and by>y+16)
            arriving_above=abs(by-(y-22))<3 and any(abs(g-cx)<18 and abs(bc-g)<8 and (bc-g)*vx<=0 for g in gates)
            if falling_near or arriving_above:
                direction=1 if cx>=bc else -1
                self.face=direction
                self.reason='avoid_vertical_bomb'
                return 3 if direction>0 else 4
        if cx==walk_goal:
            if self.wait_position is not None:
                self.reason='wait_beside_ladder'
                return 0
            if self.dest<y:
                if self.risk(cx,y,-1,y-self.dest+3):
                    self.reason='wait_ladder'
                    self.wait_position=self.goal-16 if self.goal>125 else self.goal+16
                    self.face=-1 if self.wait_position<cx else 1
                    return 4 if self.face<0 else 3
                self.mode='climb'
                self.climb_still=0
                self.climb_tries=0
                self.reason='ladder'
                return 2
            return 0
        runs=sorted((o['x'],o['x']+o['width']) for o in objects if o['category']=='Platform' and o['y']==y+15)
        for (_,end),(start,_) in zip(runs,runs[1:]):
            distance=end-x if desired>0 else x+4-start
            if 0<distance<=7:
                return self.start_jump(desired,'hole')
        self.face=desired
        return 3 if desired>0 else 4
