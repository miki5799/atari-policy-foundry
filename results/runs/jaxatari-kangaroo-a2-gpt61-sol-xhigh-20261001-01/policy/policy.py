class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.floor = 0
        self.climb = None
        self.layout = None
        self.last_time = 2000
        self.dodge = None
        self.prev = None
        self.route = None
        self.counter = 0
        self.phase = 0
        self.top_safe = False
        self.top_dodge = False
        self.settle_count = 0
        self.fired_last = False
        self.bait_ready = False
        self.bridge_ready = False

    def act(self, observation):
        action = self.navigate(observation)
        requested = action
        p = next((o for o in observation['objects'] if o['category']=='Player'),None)
        if p:
            if self.phase in (6,7) and len([o for o in observation['objects'] if o['category']=='Platform'])>18:
                for c in observation['objects']:
                    if c['category']=='FallingCoconut' and 25<c['y']<p['y']+28 and p['x']-12<c['x']<p['x']+22:
                        action = 12 if p['x']-3<c['x']<p['x']+9 else 1
            self.prev = (p['x'],p['y'])
        action = 0 if action==1 else action-8 if action>=10 else action
        if p:
            threats=[o for o in observation['objects'] if o['category']=='Monkey' and abs(o['y']+7-(p['y']+12))<20 and abs(o['x']-p['x'])<=18]
            if threats:
                m=min(threats,key=lambda o:abs(o['x']-p['x']))
                dx=m['x']-p['x']
                face=90 if dx>0 else 270
                if p.get('orientation')!=face:
                    action=3 if dx>0 else 4
                elif abs(dx)<=10 and not self.fired_last:
                    action=1
                elif abs(dx)<=16:
                    action=0
        else:
            self.counter += 1
            if self.counter%2:
                action=requested
        self.fired_last = action==1 or action>=10
        return action

    def navigate(self, observation):
        obs = observation['objects']
        groups = {}
        for o in obs:
            groups.setdefault(o['category'], []).append(o)
        if not groups.get('Player'):
            return 1
        p = groups['Player'][0]
        x, y = p['x'], p['y']
        platforms = groups.get('Platform', [])
        signature = tuple((o['x'], o['y'], o['width']) for o in platforms)
        time = groups.get('Time', [{'value': 0}])[0]['value']
        spawned = self.prev is not None and x<45 and y>=124 and self.prev[1]<50
        if signature != self.layout or time > self.last_time or y > 175 or spawned:
            self.floor = 0
            self.climb = None
            self.dodge = None
            self.route = None
            self.phase = 0
            self.top_safe = False
            self.top_dodge = False
            self.settle_count = 0
            self.bait_ready = False
            self.bridge_ready = False
            self.layout = signature
        self.last_time = time
        surfaces = sorted(set(o['y'] for o in platforms), reverse=True)
        if not surfaces:
            return 11
        self.floor = min(self.floor, len(surfaces)-1)
        if self.climb is not None:
            if y <= surfaces[self.climb]-24:
                self.floor = self.climb
                self.climb = None
                self.route = None
                self.bait_ready = False
        for i,s in enumerate(surfaces):
            if y == s-24:
                self.floor = i
                if self.climb == i:
                    self.climb = None
                    self.route = None
                    self.bait_ready = False
        if y > 175:
            return 1

        if len(platforms)>4:
            if max(l['height'] for l in groups.get('Ladder',[{'height':0}]))>4:
                return self.third(groups,p)
            return self.stairs(groups,p)

        # Get out of the vertical path of a falling coconut while walking.
        coconuts = groups.get('FallingCoconut', [])
        if self.dodge is not None:
            cx, direction, age = self.dodge
            active = next((c for c in coconuts if abs(c['x']-cx)<6), None)
            if active and active['y'] < y+28 and age < 35:
                self.dodge = (cx,direction,age+1)
                return 11 if direction>0 else 12
            self.dodge = None
        for c in coconuts:
            if self.climb is None and self.route is None and x-5 <= c['x'] <= x+13 and y-55 <= c['y'] <= y+24:
                direction = 1 if x<75 else -1
                self.dodge = (c['x'],direction,0)
                return 11 if direction>0 else 12

        if self.climb is not None:
            return 10
        surface = surfaces[self.floor]
        if self.floor == len(surfaces)-1:
            child = groups.get('Child',[{'x':125}])[0]
            return 11 if x < child['x'] else 12
        ladders = [l for l in groups.get('Ladder',[]) if abs(l['y']+l['height']-(surface-4))<8]
        if ladders:
            ladder = min(ladders,key=lambda l: abs(l['x']-x))
            target = ladder['x']
            if self.route is None:
                self.route = (target, target > 80)
            target, safe = self.route
            if not safe:
                bait = target + (20 if target < 80 else -20)
                if not self.bait_ready and abs(x-bait)>4:
                    return 11 if x<bait else 12
                self.bait_ready=True
                if any(c['y']>=40 and abs(c['x']-x)<9 for c in coconuts):
                    self.route = (target,True)
                else:
                    if p.get('orientation') != 90:
                        return 11
                    shots = groups.get('ThrownCoconut',[])
                    if any(abs(c['x']-x)<35 and c['y']>=surface-10 for c in shots):
                        return 10
                    return 1
            if abs(x-target)<=2:
                self.climb = self.floor+1
                return 10
            return 11 if x<target else 12
        return 14 if x<80 else 15

    def stairs(self, groups, p):
        x,y=p['x'],p['y']
        if self.phase == 0:
            if x<118:
                return 14
            if y>100:
                return 10
            self.phase=1
        if self.phase == 1:
            if x>26:
                return 15
            if y>84:
                return 10
            self.phase=2
        if self.phase == 2:
            if y<=52 and x>=118 and p['height']==24:
                self.phase=3
            else:
                return 14 if x<133 else 10
        if self.phase == 3:
            if x>30:
                return 15
            if y>44:
                return 10
            self.phase=4
        if self.phase == 4:
            if x<126:
                return 14
            if y>4 or p['height']!=24:
                return 10
            self.phase=5
        child=groups.get('Child',[{'x':125}])[0]
        return 11 if x<child['x'] else 12

    def third(self,groups,p):
        x,y=p['x'],p['y']
        if self.phase==0:
            if x<128:
                return 14
            if y>140:
                return 10
            self.phase=1
        if self.phase==1:
            if x>78:
                return 15
            if y!=124 or p['height']!=24:
                return 1
            self.phase=2
        if self.phase==2:
            if x>60:
                return 12
            self.phase=3
        if self.phase==3:
            if x>38:
                return 15
            if abs(x-36)>2:
                return 11 if x<36 else 12
            if y>84:
                return 10
            self.phase=4
        if self.phase==4:
            if x<52:
                return 14
            if abs(x-58)>2:
                return 11 if x<58 else 12
            if y>76:
                return 10
            if not self.settled(p,76):
                return 1
            self.phase=5
        if self.phase==5:
            if x>34:
                return 15
            if x<30:
                return 11
            if y>68:
                return 10
            if not self.settled(p,68):
                return 1
            self.phase=6
        if self.phase==6:
            if x<40:
                return 11
            self.phase=7
        if self.phase==7:
            if x<58:
                return 14
            if abs(x-60)>2:
                return 11 if x<60 else 12
            if y>60:
                return 10
            if not self.settled(p,60):
                return 1
            self.phase=8
        if self.phase==8:
            if not self.bridge_ready:
                if x<68:
                    return 11
                self.bridge_ready=True
            if not self.top_safe:
                cs=groups.get('FallingCoconut',[])
                c=cs[0] if cs else None
                if self.top_dodge:
                    if c and c['y']<100:
                        return 12 if x>114 else 1
                    self.top_safe=True
                elif x<130:
                    return 14
                elif c and ((c['y']<33 and c['x']>=x-14) or (c['y']>=33 and c['x']>115)):
                    self.top_dodge=True
                    return 12
                else:
                    return 1
            if x<130:
                return 11
            if y>52 or p['height']!=24:
                return 10
            self.phase=9
        if self.phase==9:
            if abs(x-120)>2:
                return 11 if x<120 else 12
            if y>36 or p['height']!=24:
                return 10
            self.phase=10
        if self.phase==10:
            if abs(x-104)>2:
                return 11 if x<104 else 12
            if y>4:
                return 10
            self.phase=11
        child=groups.get('Child',[{'x':125}])[0]
        return 11 if x<child['x'] else 12

    def settled(self,p,ground):
        if p['y']==ground and p['height']==24 and self.prev==(p['x'],p['y']):
            self.settle_count+=1
        else:
            self.settle_count=0
        if self.settle_count>=2:
            self.settle_count=0
            return True
        return False
