"""Reactive King Kong policy that farms bomb jumps from safe platforms."""


class Policy:
    def __init__(self):
        self.jump_y = None
        self.jump_started = False

    def reset(self):
        self.jump_y = None
        self.jump_started = False

    def act(self, observation):
        player = None
        bombs = []
        for obj in observation["objects"]:
            category = obj["category"]
            if category == "Player":
                player = obj
            elif category == "Bomb" or category == "MagicBomb":
                bombs.append(obj)

        if player is None:
            self.jump_y = None
            return 0

        x = player["x"]
        y = player["y"]

        if self.jump_y is not None:
            if not self.jump_started:
                # Sticky input can swallow the first FIRE, so repeat it until
                # vertical motion confirms that the jump actually started.
                if y == self.jump_y:
                    return 1
                self.jump_started = True
            # A magic bomb lands the player one floor higher instead of back
            # at the launch height.
            if y == self.jump_y or y <= self.jump_y - 20:
                self.jump_y = None
            else:
                return 0

        player_center = x + player["width"] / 2
        for bomb in bombs:
            # A grounded bomb is two pixels below the player's semantic anchor.
            if abs(bomb["y"] - (y + 2)) <= 4:
                bomb_center = bomb["x"] + bomb["width"] / 2
                if abs(bomb_center - player_center) <= 25:
                    self.jump_y = y
                    self.jump_started = False
                    return 1

        # Recenter within the current solid platform segment.  A magic boost
        # can land on an outer segment of a broken floor; never cross a hole
        # merely to return to the screen centre.
        target = 75
        if y == 164:
            target = 30 if x < 56 else 128 if x > 100 else 75
        elif y == 116:
            target = 24 if x < 40 else 136 if x > 116 else 75
        elif y == 68:
            target = 30 if x < 52 else 130 if x > 104 else 75

        if x < target:
            return 3
        if x > target:
            return 4
        return 0
