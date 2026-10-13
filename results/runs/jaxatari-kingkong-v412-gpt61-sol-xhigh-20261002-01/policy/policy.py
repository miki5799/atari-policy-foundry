class Navigator:
    def __init__(self):
        self.reset()

    def reset(self):
        self.prev = None
        self.jump = 0
        self.walk_direction = 1
        self.last_action = 0
        self.pending_jump = False
        self.reason = 'startup'

    def act(self, observation):
        action=self.decide(observation)
        self.last_action=action
        return action

    def start_jump(self, reason):
        self.reason=reason
        if self.last_action==4:
            self.pending_jump=True
            return 0
        self.jump=14
        return 1

    def decide(self, observation):
        objects = observation['objects']
        p = next((o for o in objects if o['category'] == 'Player'), None)
        if p is None:
            self.prev = None
            self.jump = 0
            self.pending_jump=False
            return 0
        x, y = p['x'], p['y']
        platforms = [o for o in objects if o['category'] == 'Platform']
        floor = min({o['y'] for o in platforms}, key=lambda v: abs(v-15-y))
        if self.pending_jump:
            self.pending_jump=False
            self.jump=14
            return 1
        if self.jump:
            self.jump -= 1
            self.reason = 'air'
            self.prev = (x,y)
            return 0
        if abs(y-(floor-15)) > 1:
            self.reason = 'climbing'
            self.prev = (x,y)
            return 2
        ladders = [o for o in objects if o['category'] == 'Ladder'
                   and abs(o['y']+o['height']-floor) <= 4]
        if not ladders:
            self.reason = 'top'
            return 2
        ladder = min(ladders, key=lambda o: abs(o['x']+1.5-x))
        direction = self.walk_direction if abs(ladder['x']+1.5-x)<8 else (1 if ladder['x']+1.5>x else -1)
        target = ladder['x']+(3 if direction>0 else 0)
        if abs(target-x) <= 1:
            self.reason = 'ladder'
            self.prev = (x,y)
            return 2
        direction = 1 if target>x else -1
        segments = sorted((o['x'], o['x']+o['width']) for o in platforms if o['y']==floor)
        center = x+3
        for (_,a),(b,_) in zip(segments,segments[1:]):
            distance = a-center if direction>0 else center-b
            if 0 <= distance <= 6:
                self.prev = (x,y)
                return self.start_jump('hole')
        bombs = [o for o in objects if o['category'] in ('Bomb','MagicBomb')
                 and abs(o['y']-(y+2)) < 5 and abs(o['x']-(x+1)) < 17]
        if bombs:
            self.prev = (x,y)
            return self.start_jump('bomb')
        self.reason = 'walk'
        self.walk_direction = direction
        self.prev = (x,y)
        return 3 if direction>0 else 4

    def explain(self):
        return {'reason':self.reason}

def make_policy():
    return Policy()

class Policy(Navigator):
    def reset(self):
        super().reset()
        self.farming=False
        self.base_y=188
        self.last_player_y=None
        self.last_bombs=[]

    def act(self, observation):
        p=next((o for o in observation["objects"] if o["category"]=="Player"),None)
        if p is None:
            self.farming=False
            return super().act(observation)
        x,y=p["x"],p["y"]
        if self.farming and y<=44:
            self.farming=False
            self.jump=0
            self.pending_jump=False
        if self.farming:
            return self.farm_action(observation,p)
        if y in (212,188) and x<142:
            self.walk_direction=1
            self.last_action=3
            return 3
        if y==188 and x>=142:
            self.farming=True
            self.base_y=y
            self.last_player_y=y
            self.last_bombs=[]
            return 1
        return super().act(observation)

    def farm_action(self,observation,p):
        x,y=p['x'],p['y']
        if y in (212,188,164,140,116,92,68,44) and (self.last_player_y is None or y>=self.last_player_y):
            self.base_y=y
        self.last_player_y=y
        bombs=[o for o in observation['objects'] if o['category'] in ('Bomb','MagicBomb')]
        delay=False
        for b in bombs:
            old=min((a for a in self.last_bombs if a[0]==b['category']),
                key=lambda a:abs(a[1]-b['x'])+abs(a[2]-b['y']),default=None)
            vx=b['x']-old[1] if old else 0
            if old and 0<vx<=8 and abs(b['y']-old[2])<=5 and abs(b['y']-self.base_y-2)<=5:
                contact=(x-b['x']-4)/vx
                if 9<=contact<=17:
                    delay=True
        self.last_bombs=[(b['category'],b['x'],b['y']) for b in bombs]
        return 0 if y==self.base_y and delay else 1
