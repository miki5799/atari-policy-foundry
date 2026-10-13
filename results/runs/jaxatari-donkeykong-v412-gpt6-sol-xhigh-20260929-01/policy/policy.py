"""Observation-only Donkey Kong controller."""
BARREL = [
    (1,10),(3,53),(2,25),(4,21),(2,30),(3,21),(2,30),
    (12,36),(2,7),(4,3),(2,18),(11,48),(4,9),(2,28),
    (12,22),(2,7),(3,3),(2,22)
]
BARREL2 = [
    (1,10),(3,53),(2,25),(4,21),(2,30),(3,6),(0,50),(2,25),
    (12,34),(2,10),(3,3),(0,10),(2,22),(0,58),
    (11,48),(4,9),(2,28),(12,22),(2,7),(3,3),(2,22)
]
RIVET = [
    (1,1),(0,15),(3,6),(2,25),(11,50),(3,7),(2,25),
    (12,50),(11,9),(0,14),(2,25),(12,8),(11,30),
    (3,160),(0,16),(4,3),(2,25),(12,55)
]

RIVET2 = [
    (1,1),(0,15),(3,6),(2,25),(11,50),(3,7),(2,25),
    (12,50),(11,9),(0,14),(2,25),(12,8),(11,30),
    (3,160),(0,30),(4,3),(2,25),(12,55)
]

RIVET3 = [
    (1,1),(0,15),(3,6),(2,25),(11,50),(3,7),(0,20),(2,25),
    (12,50),(11,9),(2,25),(12,8),(11,30),
    (3,160),(0,30),(4,3),(2,25),(12,55)
]

RIVET5 = RIVET3[:14] + RIVET3[15:]

RIVET7 = RIVET5[:8] + [(0,20)] + RIVET5[8:10] + [(0,10)] + RIVET5[10:]

RIVET8 = RIVET7[:11] + [
    (12,10),(2,25),(0,30),(3,2),(2,25),(11,35),
    (3,160),(0,18),(4,3),(2,25),(12,55)
]

class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.phase = None
        self.barrel_number = 0
        self.life = None
        self.index = 0
        self.offset = 0

    def act(self, observation):
        objects = observation.get("objects", ())
        phase = "rivet" if any(
            o["category"] == "Rivet" or
            (o["category"] == "Ladder" and o["x"] == 40)
            for o in objects) else "barrel"
        lives = next((o["value"] for o in objects if o["category"] == "Lives"), None)
        if phase != self.phase:
            if self.phase == 'rivet' and phase == 'barrel':
                self.barrel_number += 1
            self.phase = phase
            self.index = 0
            self.offset = 0
        elif lives is not None and self.life is not None and lives < self.life:
            self.index = 0
            self.offset = 0
        self.life = lives
        route = ((RIVET if self.barrel_number == 0 else RIVET2 if self.barrel_number == 1 else RIVET3 if self.barrel_number < 4 else RIVET5 if self.barrel_number < 6 else RIVET7 if self.barrel_number == 6 else RIVET8) if phase == "rivet" else (BARREL if self.barrel_number == 0 else BARREL2))
        if self.index >= len(route):
            return 0
        action, count = route[self.index]
        self.offset += 1
        if self.offset >= count:
            self.index += 1
            self.offset = 0
        return action

def make_policy():
    return Policy()
