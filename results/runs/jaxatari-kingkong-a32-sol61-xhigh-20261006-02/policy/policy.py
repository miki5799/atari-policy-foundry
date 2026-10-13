class Policy:
    FARM_FLOOR = 203
    WAIT_X = 34
    def __init__(self):
        self.reset()

    def reset(self):
        self.prev_bombs=[]
        self.last_player=None
        self.last_action=0
        self.facing=1
        self.jump_age=0
        self.prep=None
        self.floor=227
        self.target=None
        self.target_floor=None

    def act(self, observation):
        objs=observation['objects']
        p=next((b for b in objs if b['category']=='Player'),None)
        bombs=[b for b in objs if b['category'] in ('Bomb','MagicBomb')]
        tracked=[]
        available=list(self.prev_bombs)
        for b in bombs:
            matches=[q for q in available if q['category']==b['category']]
            q=min(matches,key=lambda q:abs(q['x']-b['x'])+abs(q['y']-b['y'])) if matches else None
            vx=vy=0
            if q and abs(q['x']-b['x'])+abs(q['y']-b['y'])<=12:
                vx=b['x']-q['x']; vy=b['y']-q['y']
                available.remove(q)
            tracked.append((b,vx,vy))
        self.prev_bombs=bombs
        if p is None:
            self.last_player=None
            self.jump_age=0
            self.prep=None
            self.target=None
            return self._return(0,p)
        x,y=p['x'],p['y']
        # Convert changing animation anchors to a stable horizontal reference.
        pos=x+(3 if self.facing<0 else 0)
        floors=sorted(set(b['y'] for b in objs if b['category']=='Platform'))
        ground=min(floors,key=lambda f:abs(f-y-15))
        grounded=abs(ground-y-15)<=1
        if self.last_player is None:
            self.floor=ground
        if self.jump_age:
            self.jump_age+=1
            if (grounded and self.jump_age>5) or self.jump_age>32:
                self.jump_age=0
                self.floor=ground
            else:
                return self._return(0,p)
        if self.prep is not None:
            stage,direction=self.prep
            if stage==0:
                self.prep=(1,direction)
                return self._return(0,p)
            self.prep=None
            self.jump_age=1
            return self._return(1,p)
        if grounded:
            self.floor=ground
        elif self.floor>self.FARM_FLOOR:
            return self._return(2,p)
        else:
            return self._return(0,p)
        if self.floor>self.FARM_FLOOR:
            ladder=min((b for b in objs if b['category']=='Ladder' and abs(b['y']+b['height']+2-self.floor)<=2),key=lambda l:abs(l['x']+2-pos))
            target=ladder['x']+2
            if abs(pos-target)<=1:
                return self._return(2,p)
            return self._return(3 if target>pos else 4,p)
        # Choose a safe waiting point in a long solid platform segment.
        segments=[b for b in objs if b['category']=='Platform' and b['y']==self.floor]
        seg=min(segments,key=lambda b:0 if b['x']+18<=pos<=b['x']+b['width']-18 else min(abs(pos-b['x']-18),abs(pos-b['x']-b['width']+18))+30)
        lo,hi=seg['x']+18,seg['x']+seg['width']-18
        center=max(lo,min(hi,self.WAIT_X))
        threats=[]
        for b,vx,vy in tracked:
            bx=b['x']+2
            if abs(b['y']+13-self.floor)<=3 and vx:
                dist=(pos-bx)*(1 if vx>0 else -1)
                if dist>=-3:
                    threats.append((max(0,dist)/max(1,abs(vx)),dist,b,vx))
            elif vy and abs(self.floor-(b['y']+13))<48 and abs(bx-pos)<14:
                center=max(lo,min(hi,pos+(20 if pos<80 else -20)))
        if threats:
            _,dist,b,vx=min(threats,key=lambda a:a[0])
            direction=-1 if vx>0 else 1
            threshold=(abs(vx)+1)*8+2
            if dist<=threshold:
                if self.facing!=direction or self.last_action in (3,4):
                    if self.facing!=direction:
                        self.prep=(0,direction)
                        return self._return(3 if direction>0 else 4,p)
                    self.prep=(1,direction)
                    return self._return(0,p)
                self.jump_age=1
                return self._return(1,p)
        if abs(pos-center)>2:
            return self._return(3 if center>pos else 4,p)
        return self._return(0,p)

    def _return(self,a,p):
        if a==3:
            self.facing=1
        elif a==4:
            self.facing=-1
        self.last_action=a
        self.last_player=p
        return a
