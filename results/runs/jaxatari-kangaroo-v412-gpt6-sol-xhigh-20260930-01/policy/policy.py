class Policy:
    def __init__(self):
        self.room=None
        self.stage=0
        self.count=0
        self.wait=0
        self.stage4_last_fire=False
        self.prev_lives=None

    def reset(self):
        self.__init__()

    def act(self, observation):
        objects=observation['objects']
        player=next(z for z in objects if z['category']=='Player')
        x,y=player['x'],player['y']
        lives=next(z['value'] for z in objects if z['category']=='Lives')
        time=next(z['value'] for z in objects if z['category']=='Time')
        nplat=sum(z['category']=='Platform' for z in objects)
        room=1 if nplat==4 else 2 if nplat==18 else 3
        if room!=self.room:
            self.room=room
            self.stage=0
            self.count=0
            self.wait=0
            self.stage4_last_fire=False
            self.recover=False
        elif self.prev_lives is not None and lives<self.prev_lives:
            self.stage=0
            self.count=0
            self.wait=0
            self.stage4_last_fire=False
            self.recover=True
        self.prev_lives=lives
        if self.recover:
            if x<=30 and y>=140 and time>=1900:
                self.recover=False
            else:
                return 'NOOP'

        if room==1:
            fire=observation['episode_step']%4==0
            if self.stage==0:
                if x>=130:self.stage=1
                else:return 'RIGHTFIRE' if fire else 'RIGHT'
            if self.stage==1:
                if y<=88:self.stage=2
                else:return 'UPFIRE' if fire else 'UP'
            if self.stage==2:
                if x<=35:self.stage=20
                else:return 'LEFTFIRE' if fire else 'LEFT'
            if self.stage==20:
                self.wait+=1
                if self.wait>=20:self.stage=21
                return 'UPFIRE' if fire else 'UP'
            if self.stage==21:
                if x<=24:self.stage=3
                else:return 'LEFTFIRE' if fire else 'LEFT'
            if self.stage==3:
                if y<=40:self.stage=4
                else:return 'UPFIRE' if fire else 'UP'
            if self.stage==4:
                if x>=131:self.stage=5
                else:
                    ahead=[z['x']-x for z in objects if z['category']=='Monkey' and z['x']>=x and abs(z['y']-y)<=12]
                    shoot=bool(ahead and min(ahead)<=12 and not self.stage4_last_fire)
                    self.stage4_last_fire=shoot
                    return 'RIGHTFIRE' if shoot else 'RIGHT'
            if self.stage==5:
                if y<=4:self.stage=6
                else:return 'UPFIRE' if fire else 'UP'
            return 'LEFTFIRE' if fire else 'LEFT'

        if room==2:
            i=self.count
            self.count+=1
            if i<90:return 'UPRIGHT'
            if i<190:return 'UPLEFT'
            if i<270:return 'UPRIGHT'
            if i<344:return 'UPLEFT'
            if i<359:return 'UP'
            if i<394:return 'UPRIGHT'
            if i<399:return 'UP'
            if i<434:return 'UPLEFT'
            if i<449:return 'UP'
            return 'UPRIGHT'

        i=self.count
        self.count+=1
        if i<101:return 'UPRIGHT'
        if i<201:return 'UPLEFT'
        if i<217:return 'RIGHT'
        if i<292:return 'UPRIGHT'
        return 'UPLEFT'

def make_policy():
    return Policy()
