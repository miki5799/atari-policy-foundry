class Policy:
    START_WAIT = 24
    FARM_ROUNDS = 0
    DANGER_DIST = 42
    COMBAT_DIST = 32
    COMBAT_WAIT = 2
    def __init__(self):
        self.reset()

    def reset(self):
        self.climb = None
        self.last_step = -1
        self.last_y = None
        self.target = None
        self.lives = None
        self.time = None
        self.age = 0
        self.layout = None
        self.stage = 0
        self.settle = 0
        self.prev_y = None
        self.farm = None
        self.farm_round = 0
        self.farm_wait = 0
        self.previous_shots = []
        self.previous_x = None
        self.low_jump = 0
        self.low_direction = -1
        self.combat_ticks=0
        self.combat_floor=None
        self.combat_direction=1
        self.combat_ground=0
        self.previous_y=None

    def act(self, observation):
        action=self.choose(observation)
        objects=observation['objects']
        p=next((o for o in objects if o['category']=='Player'),None)
        shots=[(o['x'],o['y']) for o in objects if o['category']=='ThrownCoconut']
        old_shots=self.previous_shots
        self.previous_shots=shots
        old_x=self.previous_x
        old_y=self.previous_y
        self.previous_x=p['x'] if p else None
        self.previous_y=p['y'] if p else None
        if p:
            monkeys=[o for o in objects if o['category']=='Monkey']
            if self.combat_ticks>0:
                self.combat_ticks-=1
                if any(abs(o['y']+o['height']-self.combat_floor)<4 and abs(o['x']-p['x'])<40 for o in monkeys):
                    if p['height']>=23 and abs(p['y']+p['height']-self.combat_floor)<=2 and p['y']==old_y:
                        self.combat_ground+=1
                    else:
                        self.combat_ground=0
                    facing=90 if self.combat_direction>0 else 270
                    action=(11 if self.combat_direction>0 else 12) if self.combat_ground>=self.COMBAT_WAIT or p['orientation']!=facing else 1
                else:
                    self.combat_ticks=0
            elif action in (11,12,14,15):
                direction=1 if action in (11,14) else -1
                near=[o for o in monkeys if 5<direction*(o['x']-p['x'])<self.COMBAT_DIST and abs(o['y']+o['height']-(p['y']+p['height']))<=3]
                if near:
                    self.combat_ticks=24
                    self.combat_ground=0
                    self.combat_direction=direction
                    self.combat_floor=near[0]['y']+near[0]['height']
                    facing=90 if direction>0 else 270
                    action=(11 if direction>0 else 12) if self.COMBAT_WAIT==0 or p['orientation']!=facing else 1
        if self.low_jump>0:
            self.low_jump-=1
            return 14 if self.low_direction>0 else 15
        if p and self.climb is None:
            feet=p['y']+p['height']
            ground=[o['y'] for o in objects if o['category']=='Platform' and o['x']-3<=p['x']+4<=o['x']+o['width']+3 and o['y']>=feet-2]
            if ground:
                stand=min(ground)-24
                on_ladder=any(o['category']=='Ladder' and abs(o['x']-p['x'])<7 and o['y']-24<=p['y']<=o['y']+o['height'] for o in objects)
                high=any(o['category']=='ThrownCoconut' and abs(o['x']-p['x'])<self.DANGER_DIST and 0<=o['y']-stand<=10 for o in objects)
                if not on_ladder and action in (11,12,14,15,1,10):
                    for qx,qy in shots:
                        if not 16<=qy-stand<=24: continue
                        matches=[ox for ox,oy in old_shots if abs(oy-qy)<=2 and abs(ox-qx)<=12]
                        if not matches: continue
                        ox=min(matches,key=lambda xx:abs(xx-qx))
                        vx=qx-ox
                        pvx=p['x']-old_x if old_x is not None else 0
                        delta=qx-p['x']
                        rel=vx-pvx
                        if delta*rel<0 and vx!=0 and abs(delta)<55:
                            entry=(abs(delta)-10)/max(1,abs(rel))
                            if 1<=entry<=4.5:
                                self.low_direction=1 if action in (11,14) else -1 if action in (12,15) else (-1 if delta>0 else 1)
                                self.low_jump=9
                                return 14 if self.low_direction>0 else 15
                if high and not on_ladder:
                    return 16 if action in (3,11,14,16) else 17 if action in (4,12,15,17) else 13
        return action

    def choose(self, observation):
        objects = observation['objects']
        p = next((o for o in objects if o['category'] == 'Player'), None)
        if p is None:
            return 1
        x, y = p['x'], p['y']
        lives = next((o['value'] for o in objects if o['category']=='Lives'),None)
        time = next((o['value'] for o in objects if o['category']=='Time'),None)
        reset_event = lives != self.lives or (self.time is not None and time>self.time) or y>172
        if reset_event:
            self.climb = None
            self.stage = 0
            self.settle = 0
            self.age = 0
            self.farm = None
            self.farm_round = 0
            self.farm_wait = 0
            self.low_jump=0
            self.combat_ticks=0
        self.lives, self.time = lives, time
        layout=tuple(sorted((o['x'],o['y'],o['width'],o['height']) for o in objects if o['category']=='Platform'))
        if layout!=self.layout:
            self.layout=layout
            self.climb=None
            self.stage=0
            self.age=0
            self.farm=None
            self.farm_round=0
            self.farm_wait=0
        self.age+=1
        if len(layout)==4 and self.age <= self.START_WAIT:
            return 1
        if len(layout)>10:
            ladders=[o for o in objects if o['category']=='Ladder']
            if len(ladders)>3:
                route=[(128,140),(20,116),(36,84),(54,76),(20,68),(60,60),(132,68),(132,52),(120,36),(104,4)]
            else:
                route=[(120,100),(24,84),(128,52),(28,44),(128,20),(128,4)]
            if self.stage<len(route):
                target,ty=route[self.stage]
                self.target=(target,ty,self.stage)
                if abs(x-target)<=2:
                    if y<=ty and y==self.prev_y:
                        self.settle+=1
                    else:
                        self.settle=0
                    self.prev_y=y
                    if self.settle>=4:
                        self.stage+=1
                        self.settle=0
                        return 1
                    if y<=ty:
                        return 1
                    return 10
                self.settle=0
                self.prev_y=y
                return 14 if x<target else 15
            child=next((o for o in objects if o['category']=='Child'),None)
            target=child['x'] if child else 120
            return 11 if x<target else 12
        self.last_y = y
        floors = sorted(set(o['y'] for o in objects if o['category'] == 'Platform'), reverse=True)
        if self.climb is not None:
            if y <= self.climb - p['height']:
                self.climb = None
            else:
                return 10
        floor = min(floors, key=lambda f: abs(f - y - 24))
        if floor==76 and len(layout)==4 and self.farm_round<self.FARM_ROUNDS and time>700:
            upper=any(o['category']=='Fruit' and o['y']==60 for o in objects)
            if self.farm is None:
                self.farm='bell'
            if self.farm=='bell':
                if upper and x>85:
                    self.farm='fruit'
                    self.farm_wait=0
                else:
                    self.target=('bell',self.farm_round)
                    if abs(x-93)<=2:
                        self.farm_wait+=1
                        if self.farm_wait>40:
                            self.farm_round=self.FARM_ROUNDS
                        else:
                            return 10
                    else:
                        return 14 if x<93 else 15
            if self.farm=='fruit':
                if not upper:
                    self.farm_round+=1
                    self.farm='bell'
                else:
                    self.target=('fruit',self.farm_round)
                    return 11 if x<59 else 12
        ladders = [o for o in objects if o['category'] == 'Ladder' and floor-48 < o['y'] < floor]
        if ladders:
            ladder = min(ladders, key=lambda o: abs(o['x']-x))
            target = ladder['x']
            if abs(x-target) <= 5:
                self.climb = floor - 48
                return 10
        else:
            child = next((o for o in objects if o['category'] == 'Child'), None)
            target = child['x'] if child else 120
        self.target = target
        return 14 if x < target else 15

    def explain(self):
        return {'climb': self.climb, 'target': self.target}

def make_policy():
    return Policy()
