import math

# All state is reconstructed from public semantic observations.
class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.previous = []
        self.facing = 1
        self.surfacing = False
        self.last_lives = 3
        self.info = {}

    def act(self, observation):
        objects = observation['objects']
        hud = {o['category']: o['value'] for o in objects if o['hud']}
        p = next((o for o in objects if o['category'] == 'Player'), None)
        if p is None:
            return 1
        x, y = p['x'], p['y']
        oxygen = hud.get('OxygenBar', 64)
        count = hud.get('CollectedDivers', 0)
        lives = hud.get('Lives', 3)
        if lives < self.last_lives:
            self.surfacing = False
        self.last_lives = lives
        if count >= 6 or (oxygen < 9 and count > 0):
            self.surfacing = True
        if y <= 46 and oxygen >= 64:
            self.surfacing = False
        enemies = []
        for o in objects:
            if o['category'] not in ('Shark', 'Submarine', 'EnemyMissile', 'SurfaceSubmarine'):
                continue
            matches = [q for q in self.previous if q['category'] == o['category'] and abs(q['y']-o['y']) < 8 and abs(q['x']-o['x']) < 18]
            old = min(matches, key=lambda q: abs(q['x']-o['x'])+abs(q['y']-o['y'])) if matches else None
            vx = o['x']-old['x'] if old else (1.5 if o['x']<80 else -1.5)
            enemies.append((o, vx))
        self.previous = [dict(o) for o in objects if not o['hud']]
        divers = [o for o in objects if o['category'] == 'Diver']
        patrol = next((o for o in objects if o['category']=='SurfaceSubmarine'),None)
        def surface_risk(tx, arrival):
            if patrol is None:
                return 0
            start = patrol['x']-arrival
            end = start-34
            return 1 if tx+20 >= end and tx-4 <= start+8 else 0
        if self.surfacing:
            gx, gy = x, 44
            if patrol is not None:
                candidates = list(range(21,135,4))+[x,134]
                def surface_cost(tx):
                    arrival = max((y-46)/4, abs(tx-x)/4)
                    return 1000*surface_risk(tx,arrival)+abs(tx-x)
                gx = min(candidates,key=surface_cost)
        elif divers and count < 6:
            target = min(divers, key=lambda o: max(abs(o['x']-x)/4, abs(o['y']-y)/4)+abs(o['y']-y)/12)
            gx, gy = target['x']-3, target['y']-(7 if target['y']>=135 else 3)
        else:
            gx, gy = 76, 93
        if y <= 46 and oxygen < 64:
            return 1
        options = [(1,0,0),(10,0,-1),(13,0,1),(11,1,0),(12,-1,0),(14,1,-1),(15,-1,-1),(16,1,1),(17,-1,1)]
        best, best_score = 1, -float('inf')
        for action, dx, dy in options:
            nx = min(134, max(21,x+dx*4))
            ny = min(141, max(46,y+dy*4))
            if not self.surfacing and ny < 54:
                ny = max(ny,54)
            score = -0.9*abs(nx-gx)-1.1*abs(ny-gy)
            if self.surfacing and ny <= 50 and surface_risk(nx,max(0,(ny-46)/4)):
                score -= 600
            if not self.surfacing and y <= 50 and dy <= 0:
                score -= 100
            face = dx or self.facing
            for o,vx in enemies:
                for t in (1,2,4):
                    px = min(134,max(21,x+dx*4*t))
                    py = min(141,max(46,y+dy*4*t))
                    ex = o['x']+vx*t
                    gapx = max(ex-(px+16),px-(ex+o['width']),0)
                    gapy = max(o['y']-(py+11),py-(o['y']+o['height']),0)
                    if gapx < 3 and gapy < 3:
                        score -= 450/t
                    elif gapx < 12 and gapy < 4:
                        score -= (12-gapx)*3/t
                if abs(o['y']+o['height']/2-(ny+7))<5 and (o['x']-nx)*face>8:
                    score += 16 if abs(o['x']-nx)<60 else 5
            if score > best_score:
                best,best_score = action,score
        chosen = next(q for q in options if q[0] == best)
        if chosen[1]:
            self.facing = chosen[1]
        self.info = {'goal':[gx,gy], 'surfacing':self.surfacing,'oxygen':oxygen,'divers':count}
        return best

    def explain(self):
        return self.info

def make_policy():
    return Policy()
