class Policy:
    VERSION='climb-jump7'
    TARGETS=(105,77,85,65,105,75)
    def __init__(self): self.reset()
    def reset(self):
        self.age=0; self.reserve=2; self.wait=0; self.previous=None
        self.last_action=0; self.mode=None; self._route_reset()
    def _route_reset(self):
        self.stage=0; self.phase='walk'; self.seen_climb=False
        self.still=0; self.climb_age=0
        self.rrow=0;self.rleg='up'
        self.gap=None;self.gap_phase=None
    def act(self,o):
        self.age+=1
        objs=o['objects']
        p=next((v for v in objs if v['category']=='Player'),None)
        reserve=next((v['value'] for v in objs if v['category']=='Lives'),self.reserve)
        if reserve<self.reserve:
            self._route_reset(); self.wait=10; self.previous=None
        self.reserve=reserve
        if p is None: return 1
        mode='rivet' if any(v['category']=='Rivet' for v in objs) else 'barrel'
        if self.mode is not None and mode!=self.mode:
            self._route_reset();self.previous=None;self.wait=10
        self.mode=mode
        if not any(v['category']=='BonusPoints' for v in objs):
            self._route_reset();self.wait=10;self.previous=None; return 1
        if self.wait: self.wait-=1; return 0
        x,y=p['x'],p['y']
        old=self.previous
        self.previous=(x,y)
        if mode=='rivet':
            a=self._rivet(x,y,old,objs)
            self.last_action=a
            return a
        target=self.TARGETS[min(self.stage,5)]
        if self.phase=='climb':
            self.climb_age+=1
            if old and self.last_action==2:
                if y<old[1]: self.seen_climb=True
                self.still=self.still+1 if y==old[1] else 0
            if self.seen_climb and self.still>=2:
                self.stage=min(self.stage+1,5);self.phase='walk'
                target=self.TARGETS[self.stage]
            elif not self.seen_climb and abs(x-target)>0:
                self.phase='walk'
            else:
                self.last_action=2;return 2
        if x==target:
            self.phase='climb';self.seen_climb=False;self.still=0;self.climb_age=0
            a=2
        else:
            a=3 if x<target else 4
            if abs(x-target)>16 and self.stage>=3:
                a=11 if a==3 else 12
            danger=any(v['category']=='Barrel' and abs(v['x']-x)<26 and -2<=v['y']-y<=20 for v in objs)
            if danger and self.stage==5:
                a=1 if abs(x-target)<=16 else (11 if a in (3,11) else 12)
        self.last_action=a
        return a
    def _rivet(self,x,y,old,objs):
        if self.phase=='rclimb':
            if old and self.last_action==2:
                if y<old[1]:self.seen_climb=True
                self.still=self.still+1 if y==old[1] else 0
            if self.seen_climb and self.still>=2:
                self.rrow+=1;self.rleg='out';self.phase='walk';self.gap=None
            else:return 2
        if self.rleg=='out':
            if x>=114:self.rleg='back';self.gap=None
            else:return 11
        if self.rleg=='back':
            if x>40:
                if self.gap is None:
                    for hole in (104,52):
                        if hole+8<=x<=hole+24:
                            self.gap=hole;self.gap_phase='wait';break
                if self.gap is not None:
                    hole=self.gap;ground=155-28*self.rrow
                    if self.gap_phase=='wait':
                        if y<ground:return 1
                        self.gap_phase='approach'
                    if self.gap_phase=='approach':
                        if y<ground:return 1
                        if any(v['category']=='Fireball' and abs(v['x']-x)<30 and abs(v['y']-(ground+9))<=2 for v in objs):return 1
                        if x>hole+7:return 4
                        self.gap_phase='cross';return 12
                    if self.gap_phase=='cross':
                        if x<=hole-5:self.gap=None
                        elif y<ground:return 12
                        else:return 12
                return 12 if x-39>6 else 4
            if self.rrow>=4:
                self.rleg='out';return 11
            self.rleg='up'
        if self.rleg=='up':
            if x<39:return 3
            if x>40:return 4
            ground=155-28*self.rrow
            if any(v['category']=='Fireball' and abs(v['x']-x)<22 and abs(v['y']-(ground+9))<=2 for v in objs):return 1
            if y<ground:return 1
            self.phase='rclimb';self.seen_climb=False;self.still=0
            return 2
        return 0
    def explain(self):
        return {'version':self.VERSION,'mode':self.mode,'stage':self.stage,'rrow':self.rrow,'rleg':self.rleg,'phase':self.phase}
def make_policy(): return Policy()

class Policy(Policy):
    VERSION='fast-capture5'
    def _route_reset(self):
        super()._route_reset();self.farm_phase='up';self.flame_prev=None;self.lower_prev=None
    def _rivet(self,x,y,old,objs):
        flame=next((v for v in objs if v['category']=='Fireball' and v['y']==108),None)
        bx=flame['x'] if flame else None
        vx=bx-self.flame_prev if bx is not None and self.flame_prev is not None else 0
        self.flame_prev=bx
        lower=next((v['x'] for v in objs if v['category']=='Fireball' and v['y']==136),None)
        lvx=lower-self.lower_prev if lower is not None and self.lower_prev is not None else 0
        self.lower_prev=lower
        if self.farm_phase=='up':
            if y<=127:self.farm_phase='out'
            else:
                if x<39:return 3
                if x>40:return 4
                return 2
        if self.farm_phase=='out':
            if x<88:return 11
            self.farm_phase='brake';return 1
        if self.farm_phase=='brake':
            if x<95:return 3
            if x>96:return 4
            self.farm_phase='ready2';return 1
        if self.farm_phase=='ready2':
            if x<95:return 3
            if x>96:return 4
            if bx is not None and bx<=85 and vx<0 and lower is not None and lower<=70 and lvx>0:
                self.farm_phase='climb2';return 2
            return 1
        if self.farm_phase=='climb2':
            if (x<95 or x>96) and y>100:
                self.farm_phase='brake';return 0
            if y<=99:self.farm_phase='wait'
            else:return 2
        if self.farm_phase=='wait':
            if y==99 and bx is not None and bx>=108 and vx>0:
                self.farm_phase='exit';return 11
            if bx is not None and abs(bx-x)>18:return 0
            return 1
        if self.farm_phase=='exit':
            if x<116:return 11
            self.farm_phase='farm'
        return 1
    def explain(self):
        return {'version':self.VERSION,'mode':self.mode,'farm_phase':self.farm_phase}
