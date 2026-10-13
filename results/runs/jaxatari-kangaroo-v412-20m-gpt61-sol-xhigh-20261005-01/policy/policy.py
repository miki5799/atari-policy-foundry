class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.climb = None
        self.last_lives = None
        self.last_y = None
        self.last_time = None
        self.respawn = 0
        self.stair_stage = 0
        self.signature = None
        self.transitioning = False

    def act(self, observation):
        action = self.choose(observation)
        p = next((o for o in observation['objects'] if o['category']=='Player'), None)
        if p is not None:
            threats = [o for o in observation['objects'] if o['category']=='Monkey' and abs(o['y']-(p['y']+9))<24 and abs(o['x']-p['x'])<22]
            if threats:
                m = min(threats,key=lambda o:abs(o['x']-p['x']))
                action = 11 if m['x']>p['x'] else 12
            else:
                return {1:0,10:2,11:3,12:4,13:5,14:6,15:7,16:8,17:9}.get(action,action)
        if observation['episode_step'] % 2:
            return {1:0,10:2,11:3,12:4,13:5,14:6,15:7,16:8,17:9}.get(action,action)
        return action

    def choose(self, observation):
        objects = observation['objects']
        player = next((o for o in objects if o['category'] == 'Player'), None)
        if player is None:
            return 1
        x, y = player['x'], player['y']
        ladders_all = [o for o in objects if o['category']=='Ladder']
        signature = tuple((o['x'],o['y'],o['height']) for o in ladders_all)
        if self.signature is not None and signature != self.signature:
            self.stair_stage = 0
            self.climb = None
            self.transitioning = True
        self.signature = signature
        if self.transitioning:
            if y > 120:
                self.transitioning = False
            else:
                return 1
        lives = next((o['value'] for o in objects if o['category'] == 'Lives'), None)
        time = next((o['value'] for o in objects if o['category'] == 'Time'), None)
        if self.last_lives is not None and lives < self.last_lives:
            self.climb = None
            self.respawn = 30
            self.stair_stage = 0
        if self.last_time is not None and time > self.last_time:
            self.climb = None
            self.respawn = 0
            self.stair_stage = 0
        if self.last_y is not None and y-self.last_y > 16:
            self.climb = None
        self.last_lives = lives
        self.last_y = y
        self.last_time = time
        if self.respawn:
            self.respawn -= 1
            return 1
        short_ladders = [o for o in objects if o['category']=='Ladder' and o['height'] < 12]
        if len(ladders_all) > 3:
            if self.stair_stage == 0:
                if x >= 125:
                    self.stair_stage = 1
                else:
                    return 14
            if self.stair_stage == 1:
                if x <= 37:
                    self.stair_stage = 2
                else:
                    return 15
            if self.stair_stage == 2:
                if y <= 84:
                    self.stair_stage = 3
                else:
                    return 10
            if self.stair_stage == 3:
                if x >= 61:
                    self.stair_stage = 4
                else:
                    return 14
            if self.stair_stage == 4:
                if x <= 40:
                    self.stair_stage = 5
                else:
                    return 15
            if self.stair_stage == 5:
                if x >= 132:
                    self.stair_stage = 6
                else:
                    return 14
            if self.stair_stage == 6:
                if y <= 52:
                    self.stair_stage = 7
                else:
                    return 10
            if self.stair_stage == 7:
                if x <= 120:
                    self.stair_stage = 8
                else:
                    return 15
            if self.stair_stage == 8:
                if y <= 36:
                    self.stair_stage = 9
                else:
                    return 10
            if self.stair_stage == 9:
                if x <= 104:
                    self.stair_stage = 10
                else:
                    return 15
            if self.stair_stage == 10:
                if y <= 4:
                    self.stair_stage = 11
                else:
                    return 10
            child=next((o for o in objects if o['category']=='Child'),None)
            return 11 if child is None or x<child['x'] else 12
        if short_ladders:
            if self.stair_stage == 0:
                if y <= 100 and x >= 123:
                    self.stair_stage = 1
                else:
                    return 14
            if self.stair_stage == 1:
                if x <= 24:
                    self.stair_stage = 2
                else:
                    return 15
            if self.stair_stage == 2:
                if y <= 84:
                    self.stair_stage = 3
                else:
                    return 10
            if self.stair_stage == 3:
                if x >= 126 and y <= 60:
                    self.stair_stage = 4
                else:
                    return 14
            if self.stair_stage == 4:
                if x <= 31:
                    self.stair_stage = 5
                else:
                    return 15
            if self.stair_stage == 5:
                if x >= 126:
                    self.stair_stage = 6
                else:
                    return 14
            return 10
        if self.climb is not None:
            target_y = self.climb['y'] - 32
            if y > target_y:
                return 10
            self.climb = None
        floor = min(range(4), key=lambda i: abs(y - (148 - 48*i)))
        if floor == 3:
            child = next((o for o in objects if o['category'] == 'Child'), None)
            if child:
                return 11 if x < child['x'] else 12
            return 1
        ladders = [o for o in objects if o['category'] == 'Ladder' and abs(o['y'] - (132 - 48*floor)) < 12]
        if not ladders:
            return 14 if x < 80 else 15
        ladder = min(ladders, key=lambda o: abs(x-o['x']))
        if abs(x-ladder['x']) <= 5:
            self.climb = ladder
            return 10
        return 11 if x < ladder['x'] else 12

def make_policy():
    return Policy()
