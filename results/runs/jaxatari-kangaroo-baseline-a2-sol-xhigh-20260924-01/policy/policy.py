"""Object-driven Kangaroo controller."""


class Policy:
    def __init__(self):
        self.last_x = None
        self.last_y = None
        self.stuck = 0
        self.evade = 0
        self.screen_two_phase = 0
        self.was_screen_two = False
        self.screen_three_phase = 0
        self.was_screen_three = False

    def reset(self):
        self.last_x = None
        self.last_y = None
        self.stuck = 0
        self.evade = 0
        self.screen_two_phase = 0
        self.was_screen_two = False
        self.screen_three_phase = 0
        self.was_screen_three = False

    @staticmethod
    def _objects(observation, category):
        return [
            obj
            for obj in observation.get("objects", ())
            if obj.get("category") == category
        ]

    def act(self, observation):
        players = self._objects(observation, "Player")
        if not players:
            return 1
        player = players[0]
        x, y = player["x"], player["y"]
        pulse = observation.get("episode_step", 0) % 3 == 0

        # Screen two is recognizable by its many short, stair-stepped logs.
        # Its route alternates a rightward super-leap ascent with a leftward
        # traverse on each of the two main shelves.
        platforms = self._objects(observation, "Platform")
        ladders_on_screen = self._objects(observation, "Ladder")
        screen_two = len(platforms) >= 10 and len(ladders_on_screen) == 3
        if screen_two:
            if not self.was_screen_two:
                self.screen_two_phase = 0
            self.was_screen_two = True

            times = self._objects(observation, "Time")
            timer = times[0].get("value") if times else None
            if x < 40 and y >= 140 and timer == 2000:
                self.screen_two_phase = 0

            phase = self.screen_two_phase
            if phase == 0:
                if x >= 100 and y == 116 and player["height"] == 24:
                    self.screen_two_phase = 5
                else:
                    return 14 if pulse else 6
            if self.screen_two_phase == 5:
                if y <= 100:
                    self.screen_two_phase = 1
                elif x < 115:
                    return 11 if pulse else 3
                elif x > 124:
                    return 12 if pulse else 4
                else:
                    return 10 if pulse else 2
            if self.screen_two_phase == 1:
                if x <= 28 and 96 <= y <= 104:
                    self.screen_two_phase = 7
                else:
                    return 12 if pulse else 4
            if self.screen_two_phase == 7:
                if y <= 84:
                    self.screen_two_phase = 2
                elif x < 21:
                    return 11 if pulse else 3
                elif x > 27:
                    return 12 if pulse else 4
                else:
                    return 10 if pulse else 2
            if self.screen_two_phase == 2:
                if x >= 104 and y == 52 and player["height"] == 24:
                    self.screen_two_phase = 3
                else:
                    return 14 if pulse else 6
            if self.screen_two_phase == 3:
                if x <= 30 and y == 52 and player["height"] == 24:
                    self.screen_two_phase = 4
                else:
                    return 12 if pulse else 4
            if self.screen_two_phase == 4:
                if x >= 116 and y == 20 and player["height"] == 24:
                    self.screen_two_phase = 6
                else:
                    return 14 if pulse else 6
            if self.screen_two_phase == 6:
                if y <= 4:
                    self.screen_two_phase = 9
                elif x < 125:
                    return 11 if pulse else 3
                elif x > 131:
                    return 12 if pulse else 4
                else:
                    return 10 if pulse else 2
            children = self._objects(observation, "Child")
            if children and x + player["width"] < children[0]["x"]:
                return 11 if pulse else 3
            return 10 if pulse else 2
        self.was_screen_two = False

        screen_three = len(platforms) >= 10 and len(ladders_on_screen) >= 5
        if screen_three:
            if not self.was_screen_three:
                self.screen_three_phase = 0
            self.was_screen_three = True
            times = self._objects(observation, "Time")
            timer = times[0].get("value") if times else None
            if x < 30 and y >= 144 and timer == 2000:
                self.screen_three_phase = 0

            # On the upper shelves, step out from under a falling coconut
            # while it is still high enough to clear the narrow ladder.
            if y <= 68:
                for coconut in self._objects(observation, "FallingCoconut"):
                    if (
                        x - 3 <= coconut["x"] <= x + player["width"] + 16
                        and coconut["y"] < y
                        and y - coconut["y"] <= 36
                    ):
                        return 12 if pulse else 4

            if self.screen_three_phase == 0:
                if x >= 126:
                    self.screen_three_phase = 1
                else:
                    return 11 if pulse else 3
            if self.screen_three_phase == 1:
                if x <= 30 and y <= 70:
                    self.screen_three_phase = 4
                else:
                    return 15
            if self.screen_three_phase == 4:
                if x >= 120 and y == 68 and player["height"] == 24:
                    self.screen_three_phase = 5
                elif x >= 120 and y < 68:
                    # Brake while the leap settles onto the narrow shelf;
                    # continuing right can skip the exact landing row.
                    return 12 if pulse else 4
                else:
                    return 14 if pulse else 6
            if self.screen_three_phase == 5:
                if y <= 52:
                    self.screen_three_phase = 6
                elif x < 128:
                    return 11 if pulse else 3
                elif x > 134:
                    return 12 if pulse else 4
                else:
                    return 10 if pulse else 2
            if self.screen_three_phase == 6:
                if y <= 36:
                    self.screen_three_phase = 7
                elif x < 116:
                    return 11 if pulse else 3
                elif x > 122:
                    return 12 if pulse else 4
                else:
                    return 10 if pulse else 2
            if self.screen_three_phase == 7:
                if y <= 4:
                    self.screen_three_phase = 8
                elif x < 99:
                    return 11 if pulse else 3
                elif x > 101:
                    return 12 if pulse else 4
                else:
                    return 10 if pulse else 2
            if self.screen_three_phase == 8:
                children = self._objects(observation, "Child")
                if children and x + player["width"] < children[0]["x"]:
                    return 11 if pulse else 3
                return 10 if pulse else 2
            if self.screen_three_phase == 2:
                if y <= 84:
                    self.screen_three_phase = 3
                elif x < 33:
                    return 11 if pulse else 3
                elif x > 39:
                    return 12 if pulse else 4
                else:
                    return 10 if pulse else 2
            return 0
        self.was_screen_three = False

        if self.last_x == x and self.last_y == y:
            self.stuck += 1
        else:
            self.stuck = 0
        self.last_x, self.last_y = x, y

        # Stop walking long enough to land a full punch when a monkey reaches
        # Mother's platform.  Walking-fire does not reliably finish its punch
        # animation before the two sprites meet.
        for monkey in self._objects(observation, "Monkey"):
            vertical_overlap = not (
                monkey["y"] + monkey["height"] < y + 2
                or monkey["y"] > y + player["height"] - 2
            )
            distance = (monkey["x"] + monkey["width"] // 2) - (
                x + player["width"] // 2
            )
            facing_toward = (
                distance >= 0 and player.get("orientation") == 90
            ) or (distance < 0 and player.get("orientation") == 270)
            if vertical_overlap and abs(distance) <= 50 and facing_toward:
                if distance > 0 and x >= 108:
                    return 14
                return 10

        # A ladder serving the current platform overlaps Mother vertically.
        ladders = self._objects(observation, "Ladder")
        usable = [
            ladder
            for ladder in ladders
            if ladder["y"] - 4 <= y + player["height"]
            and ladder["y"] + ladder["height"] + 4 >= y
        ]
        if usable:
            ladder = min(usable, key=lambda item: abs((item["x"] + 3) - (x + 4)))
            delta = (ladder["x"] + 3) - (x + 4)
            if delta > 3:
                return 11 if pulse else 3
            if delta < -3:
                return 12 if pulse else 4
            return 10 if pulse else 2

        # At the top, close on the baby while punching continuously.
        children = self._objects(observation, "Child")
        if children:
            child = children[0]
            delta = (child["x"] + child["width"] // 2) - (x + player["width"] // 2)
            if delta > 3:
                return 11 if pulse else 3
            if delta < -3:
                return 12 if pulse else 4
            return 10 if pulse else 2

        # Transitional frames occasionally omit the destination object.
        return 10 if pulse else 2
