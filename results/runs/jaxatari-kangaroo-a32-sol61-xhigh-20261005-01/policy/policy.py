"""Observation-driven routes for the three Kangaroo screens."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.climb_to = None
        self.last_step = -1
        self.room = None
        self.phase = 0
        self.last_y = 148

    def act(self, observation):
        a = self.route(observation)
        # Punch from a safe distance instead of walking into a monkey.
        if a in (11, 12):
            p = next((o for o in observation['objects'] if o['category'] == 'Player'), None)
            direction = 1 if a == 11 else -1
            if p and any(o['category'] == 'Monkey' and
                         0 < (o['x'] - p['x']) * direction <= 16 and
                         abs(o['y'] + o['height'] / 2 - p['y'] - 12) < 12
                         for o in observation['objects']):
                a = 1
        # Releasing FIRE between punches allows another punch to start.
        if observation['episode_step'] % 2:
            return {1:0,10:2,11:3,12:4,13:5,14:6,15:7,16:8,17:9}.get(a,a)
        return a

    def route(self, observation):
        objects = observation['objects']
        p = next((o for o in objects if o['category'] == 'Player'), None)
        if p is None:
            return 1
        x,y = p['x'],p['y']
        platforms = [o for o in objects if o['category']=='Platform']
        room=tuple((o['x'],o['y'],o['width']) for o in platforms)
        if room!=self.room or y > 150 or (x<30 and y>125 and self.last_y<120) or observation['episode_step'] <= self.last_step:
            self.climb_to = None
            self.phase=0
        self.room=room
        self.last_y=y
        self.last_step = observation['episode_step']
        all_ladders=[o for o in objects if o['category']=='Ladder']
        if len(all_ladders)>3:
            # Third screen: alternate leaps across the lower stair platforms,
            # then climb the short ladders on the right.
            if self.phase==0:
                if x>=116 and y<=140:
                    self.phase=1
                else:
                    return 14
            if self.phase==1:
                if x<=80 and y<=124:
                    self.phase=2
                else:
                    return 15
            if self.phase==2:
                if x>=128 and y<=100:
                    self.phase=3
                else:
                    return 14
            if self.phase==3:
                if x<=48 and y<=84:
                    self.phase=4
                else:
                    return 15
            if self.phase==4:
                if x>=128 and y<=52:
                    self.phase=5
                else:
                    return 14
            if self.phase==5:
                if y<=36:
                    self.phase=6
                else:
                    return 14 if x<116 else (15 if x>123 else 10)
            if y>4:
                return 14 if x<100 else (15 if x>108 else 10)
            child=next(o for o in objects if o['category']=='Child')
            return 11 if x<child['x'] else 12
        if len(platforms)>10:
            # Second screen: zigzag up the broken platforms.
            if self.phase==0:
                if x>=116 and y<=100:
                    self.phase=1
                else:
                    return 14
            if self.phase==1:
                if x<=28 and y<=84:
                    self.phase=2
                else:
                    return 15
            if self.phase==2:
                if x>=120 and y<=60:
                    self.phase=3
                else:
                    return 14
            if self.phase==3:
                if x<=48 and y<=44:
                    self.phase=4
                else:
                    return 15
            if y>4:
                if x<125:
                    return 14
                if x>131:
                    return 15
                return 10
            child = next(o for o in objects if o['category']=='Child')
            return 11 if x<child['x'] else 12
        if self.climb_to is not None:
            if y > self.climb_to:
                return 10
            self.climb_to = None
        # First screen: traverse each branch and climb its end ladder.
        floor = min((148,100,52,4), key=lambda b: abs(y-b))
        if floor == 4:
            child = next(o for o in objects if o['category'] == 'Child')
            return 11 if x < child['x'] else 12
        ladders = [o for o in objects if o['category'] == 'Ladder' and abs(o['y']+16-floor)<4]
        if not ladders:
            return 14
        target = min(ladders,key=lambda l: abs(l['x']-x))
        dx = target['x'] - x
        fruits = [o for o in objects if o['category'] == 'Fruit' and floor-20 <= o['y'] < floor and abs(o['x']-x) < 16]
        if fruits and abs(dx)>10:
            return 14 if dx > 0 else 15
        if abs(dx) > 4:
            return 11 if dx > 0 else 12
        self.climb_to = floor - 48
        return 10
