class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.stage = 0
        self.bombs = []

    def track(self, observation):
        tracked = []
        used = set()
        for o in observation['objects']:
            if o['category'] not in ('Bomb','MagicBomb'):
                continue
            x,y=o['x'],o['y']
            matches=[(abs(x-b[0])+abs(y-b[1]),i,b) for i,b in enumerate(self.bombs)
                     if i not in used and b[2]==o['category'] and abs(x-b[0])<=5 and abs(y-b[1])<=8]
            if matches:
                _,i,b=min(matches)
                used.add(i)
                vx,vy=x-b[0],y-b[1]
                if vx==0 and vy==0:
                    vx,vy=b[3],b[4]
            else:
                vx,vy=0,0
            tracked.append((x,y,o['category'],vx,vy))
        self.bombs=tracked

    def act(self, observation):
        self.track(observation)
        p = next((o for o in observation['objects'] if o['category'] == 'Player'), None)
        if p is None:
            self.stage = 0
            return 0
        x, y = p['x'], p['y']
        if self.stage == 0:
            if x < 141:
                return 3
            self.stage = 1
        if self.stage == 1:
            if y > 188:
                return 2
            self.stage = 2
        if self.stage == 2:
            if x < 145:
                return 3
            self.stage = 3
        if y in (212,188,164,140,116,92,68,44):
            foot=x+2
            safe_now=all(abs(by-y)>18 or abs(bx+4-foot)>10 for bx,by,_,vx,vy in self.bombs)
            if safe_now:
                for bx,by,category,vx,vy in self.bombs:
                    if category=='MagicBomb' and abs(by-(y-22))<3 and vx>0 and not vy:
                        crossing=(foot-(bx+4))/vx
                        if 7<crossing<25:
                            return 0
                ladders=[o['x'] for o in observation['objects'] if o['category']=='Ladder' and abs(o['y']+o['height']-(y+13))<6]
                for bx,by,_,vx,vy in self.bombs:
                    if abs(by-(y+2))<3 and vx and not vy:
                        for t in (13,14,15,16):
                            future=bx+vx*t
                            while future<8 or future>144:
                                future=16-future if future<8 else 288-future
                            if abs(future+4-foot)<9:
                                return 0
                    if abs(by-(y-22))<3 and vx and not vy:
                        for ladder in ladders:
                            crossing=(ladder-bx)/vx
                            if -1<=crossing<=16:
                                for t in (13,14,15,16):
                                    dt=t-crossing
                                    if dt<0:
                                        continue
                                    future_y=min(y+2,by+4*dt)
                                    future_x=ladder+vx*max(0,dt-6)
                                    while future_x<8 or future_x>144:
                                        future_x=16-future_x if future_x<8 else 288-future_x
                                    if abs(future_y-y)<18 and abs(future_x+4-foot)<9:
                                        return 0
        return 1
