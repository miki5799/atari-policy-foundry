"""Grounded Pitfall route, mechanically ported from RGB to public objects.

The route state machine and searched timings are the historical 9.5k
capability frontier.  Helper predicates accept `PolicyObservation` and map
OCAtari boxes into the former visual concepts.  The mapping has not yet been
replayed, so the original RGB score is evidence about the source policy, not a
claim about this port.
"""

from __future__ import annotations

import numpy as np


HEAD_RGB = np.array([228, 111, 111], dtype=np.uint8)
POLICY_MANIFEST = {"imported": True, "grounded": True}


def _objects(observation, categories):
    return [
        obj for obj in getattr(observation, "objects", ())
        if not obj.hud and obj.category in categories
    ]


def rightmost_head_x(pixels) -> float | None:
    """Locate the current/rightmost copy of Harry's pink head in RGB."""
    players = _objects(pixels, {"Player"})
    if getattr(pixels, "objects", None) is not None:
        return (
            max(float(obj.x + obj.width) for obj in players)
            if players else None
        )
    ys, xs = np.where(np.all(pixels == HEAD_RGB, axis=2))
    valid = xs[(ys >= 70) & (ys <= 125)]
    return float(valid.max()) if len(valid) else None


def player_head_xy(pixels) -> tuple[float, float] | None:
    players = _objects(pixels, {"Player"})
    if getattr(pixels, "objects", None) is not None:
        if not players:
            return None
        player = max(players, key=lambda obj: obj.x)
        return float(player.x + player.width), float(player.y + player.height / 2)
    ys, xs = np.where(np.all(pixels == HEAD_RGB, axis=2))
    valid = (ys >= 70) & (ys <= 180)
    if not np.any(valid):
        return None
    xs = xs[valid]
    ys = ys[valid]
    right = xs.max()
    selected_y = ys[xs >= right - 2]
    return float(right), float(selected_y.mean())


def ladder_x(pixels) -> float | None:
    ladders = _objects(pixels, {"Stair", "Ladder"})
    if getattr(pixels, "objects", None) is not None:
        if not ladders:
            return None
        ladder = max(ladders, key=lambda obj: obj.height)
        return float(ladder.x + ladder.width / 2)
    ladder = np.all(pixels == np.array([134, 134, 29], dtype=np.uint8), axis=2)
    counts = ladder[115:180].sum(axis=0)
    peak = int(counts.max())
    if peak < 20:
        return None
    return float(np.flatnonzero(counts == peak).mean())


def black_surface_gaps(pixels) -> list[tuple[int, int]]:
    hazards = _objects(
        pixels, {"Pit", "StairPit", "Tarpit", "Waterhole", "Quicksand"}
    )
    if getattr(pixels, "objects", None) is not None:
        return sorted(
            (round(obj.x), round(obj.x + obj.width)) for obj in hazards
        )
    black = np.all(pixels[122] == 0, axis=1)
    xs = np.flatnonzero(black)
    runs: list[tuple[int, int]] = []
    if not len(xs):
        return runs
    start = previous = int(xs[0])
    for raw_x in xs[1:]:
        x = int(raw_x)
        if x != previous + 1:
            if 5 <= previous - start + 1 <= 80 and start > 7:
                runs.append((start, previous))
            start = x
        previous = x
    if 5 <= previous - start + 1 <= 80 and start > 7:
        runs.append((start, previous))
    return runs


def compact_black_hazards(pixels) -> list[tuple[int, int]]:
    hazards = _objects(pixels, {"Snake", "Scorpion"})
    if getattr(pixels, "objects", None) is not None:
        return sorted(
            (round(obj.x), round(obj.x + obj.width)) for obj in hazards
        )
    # Open holes begin at y=122; compact sprites such as snakes extend above it.
    occupied = np.any(np.all(pixels[114:122] == 0, axis=2), axis=0)
    xs = np.flatnonzero(occupied)
    runs: list[tuple[int, int]] = []
    if not len(xs):
        return runs
    start = previous = int(xs[0])
    for raw_x in xs[1:]:
        x = int(raw_x)
        if x != previous + 1:
            if 2 <= previous - start + 1 <= 12 and start > 7:
                runs.append((start, previous))
            start = x
        previous = x
    if 2 <= previous - start + 1 <= 12 and start > 7:
        runs.append((start, previous))
    return runs


def warm_surface_hazards(pixels) -> list[tuple[int, int]]:
    """Locate animated fires/logs by their two orange surface colors."""
    hazards = _objects(pixels, {"Fire", "Logs", "Log"})
    if getattr(pixels, "objects", None) is not None:
        return sorted(
            (round(obj.x), round(obj.x + obj.width)) for obj in hazards
        )
    area = pixels[115:132]
    occupied = (
        np.all(area == np.array([236, 200, 96], dtype=np.uint8), axis=2)
        | np.all(area == np.array([252, 188, 116], dtype=np.uint8), axis=2)
    ).any(axis=0)
    xs = np.flatnonzero(occupied)
    if len(xs) < 3:
        return []
    return [(int(xs.min()), int(xs.max()))]


def vine_right_x(pixels) -> int | None:
    ropes = _objects(pixels, {"Rope", "Vine"})
    if getattr(pixels, "objects", None) is not None:
        return round(max(obj.x + obj.width for obj in ropes)) if ropes else None
    brown = np.all(pixels[70:108] == np.array([72, 72, 0], dtype=np.uint8), axis=2)
    column_counts = brown.sum(axis=0)
    thin_columns = (column_counts > 0) & (column_counts < 15)
    xs = np.flatnonzero(thin_columns)
    return int(xs.max()) if len(xs) else None


def has_blue_pond(pixels) -> bool:
    if getattr(pixels, "objects", None) is not None:
        return bool(_objects(pixels, {"Waterhole", "Crocodile"}))
    blue = np.all(pixels[115:132] == np.array([45, 109, 152], dtype=np.uint8), axis=2)
    return int(blue.sum()) > 100


def croc_dark_pixels(pixels) -> int:
    if getattr(pixels, "objects", None) is not None:
        # OCAtari reports emerged crocodiles and commonly omits submerged ones.
        return 0 if _objects(pixels, {"Crocodile"}) else 100
    dark = np.all(pixels[112:132] == np.array([20, 60, 0], dtype=np.uint8), axis=2)
    return int(dark.sum())


def gray_treasure_range(pixels) -> tuple[int, int] | None:
    treasures = _objects(
        pixels,
        {"MoneyBag", "SilverBar", "GoldenBar", "GoldBar", "DiamondRing"},
    )
    if getattr(pixels, "objects", None) is not None:
        if not treasures:
            return None
        treasure = max(treasures, key=lambda obj: obj.x)
        return round(treasure.x), round(treasure.x + treasure.width)
    gray = np.all(pixels[115:135] == np.array([111, 111, 111], dtype=np.uint8), axis=2)
    ys, xs = np.where(gray)
    if len(xs) < 20:
        return None
    return int(xs.min()), int(xs.max())


class PulseLeftPolicy:
    """Run left and create a new jump with a brief periodic fire press."""

    def __init__(self, period: int = 8):
        if period < 2:
            raise ValueError("period must allow at least one fire-release step")
        self.period = period
        self.steps = 0

    def reset(self) -> None:
        self.steps = 0

    def act(self, pixels, reward: float = 0.0) -> str:
        # pixels is deliberately part of the deployable interface even though
        # this first robust baseline only needs its policy-owned action clock.
        del pixels, reward
        action = "LEFTFIRE" if self.steps % self.period == 0 else "LEFT"
        self.steps += 1
        return action


class VineReleasePolicy(PulseLeftPolicy):
    """Pulse-jump left, but visually detect swinging and release leftward."""

    def __init__(self, period: int = 8, release_x: float = 54):
        super().__init__(period)
        self.release_x = release_x
        self.reset()

    def reset(self) -> None:
        super().reset()
        self.previous_x: float | None = None
        self.rightward_streak = 0
        self.on_vine = False
        self.release_count = 0

    def act(self, pixels, reward: float = 0.0) -> str:
        del reward
        x = rightmost_head_x(pixels)
        dx: float | None = None
        if x is not None and self.previous_x is not None:
            dx = x - self.previous_x
            if 0.5 < dx < 15:
                self.rightward_streak += 1
            elif dx < -0.5:
                self.rightward_streak = 0
            if self.rightward_streak >= 3:
                self.on_vine = True

        if self.on_vine and x is not None and dx is not None and dx < -0.5 and x <= self.release_x:
            action = "DOWNLEFT"
            self.on_vine = False
            self.rightward_streak = 0
            self.release_count += 1
        else:
            action = "LEFTFIRE" if self.steps % self.period == 0 else "LEFT"

        if x is not None:
            # A screen wrap is progress, not rightward swinging.
            if self.previous_x is not None and x - self.previous_x > 80:
                self.on_vine = False
                self.rightward_streak = 0
            self.previous_x = x
        self.steps += 1
        return action


class NavigationPolicy(VineReleasePolicy):
    """Vine-aware runner that visually climbs out after an open-hole fall."""

    def reset(self) -> None:
        super().reset()
        self.climb_steps = 0
        self.ladder_exits = 0
        self.climbing = False
        self.climbing_age = 0
        self.exit_steps = 0
        self.exit_jump_pending = False
        self.exit_right_jump_pending = False
        self.exit_right_steps = 0
        self.underground_active = False
        self.underground_previous_x: float | None = None
        self.underground_wraps = 0
        self.underground_screens = 0

    def act(self, pixels, reward: float = 0.0) -> str:
        position = player_head_xy(pixels)
        if self.climbing:
            if position is not None and position[1] <= 120:
                self.climbing = False
                self.ladder_exits += 1
                self.exit_steps = 23
                self.steps += 1
                return "LEFTFIRE"
            if self.climbing_age < 40:
                self.steps += 1
                self.climb_steps += 1
                self.climbing_age += 1
                return "UP"
            self.climbing = False
        if self.exit_right_jump_pending:
            self.exit_right_jump_pending = False
            self.exit_right_steps = 11
            self.steps += 1
            return "RIGHTFIRE"
        if self.exit_right_steps:
            self.exit_right_steps -= 1
            if self.exit_right_steps == 0:
                self.exit_jump_pending = True
            self.steps += 1
            return "RIGHT"
        if self.exit_jump_pending:
            self.exit_jump_pending = False
            self.exit_steps = 11
            self.steps += 1
            return "LEFTFIRE"
        if self.exit_steps:
            action = "LEFTFIRE" if self.exit_steps % 8 == 0 else "LEFT"
            self.exit_steps -= 1
            self.steps += 1
            return action
        if position is not None and position[1] > 125:
            if not self.underground_active:
                self.underground_active = True
                self.underground_previous_x = position[0]
                self.underground_wraps = 0
            elif (self.underground_previous_x is not None
                  and position[0] - self.underground_previous_x > 80):
                self.underground_wraps += 1
                self.underground_screens += 1
            self.underground_previous_x = position[0]

            target = ladder_x(pixels)
            if target is not None:
                x = position[0]
                if x > target + 3:
                    action = "LEFT"
                elif x < target - 3:
                    action = "RIGHT"
                else:
                    action = "UP"
                    self.climb_steps += 1
                    self.climbing = True
                    self.climbing_age = 1
                self.steps += 1
                # Do not feed underground motion into the vine detector.
                self.previous_x = None
                self.rightward_streak = 0
                self.on_vine = False
                return action
        elif position is not None:
            self.climbing = False
            self.underground_active = False
            self.underground_previous_x = None
            self.underground_wraps = 0
        return super().act(pixels, reward)


class VisionPolicy(NavigationPolicy):
    """Add edge-timed jumps for visually segmented open-hole screens."""

    def __init__(self, period: int = 8, release_x: float = 54,
                 wide_stage_x: float = 119, wide_tip_x: int = 100,
                 wide_hold_action: str = "LEFTFIRE", blue_stage_x: float = 115,
                 croc_wait_limit: int = 60, croc_pulse_period: int = 9):
        self.wide_stage_x = wide_stage_x
        self.wide_tip_x = wide_tip_x
        self.wide_hold_action = wide_hold_action
        self.blue_stage_x = blue_stage_x
        self.croc_wait_limit = croc_wait_limit
        self.croc_pulse_period = croc_pulse_period
        super().__init__(period=period, release_x=release_x)

    def reset(self) -> None:
        super().reset()
        self.gap_jump_cooldown = 0
        self.gap_jumps = 0
        self.in_gap_sequence = False
        self.object_jump_cooldown = 0
        self.object_jumps = 0
        self.wide_gap_started = False
        self.wide_gap_mode = False
        self.wide_gap_jumps = 0
        self.wide_jump_age = 0
        self.remembered_narrow_right: int | None = None
        self.remembered_middle_right: int | None = None
        self.remembered_left_right: int | None = None
        self.croc_wait_steps = 0
        self.blue_vine_seen = False
        self.rendezvous_has_vine = False
        self.treasure_walk_steps = 0
        self.surface_scene = 0
        self.timed_pit_phase = "idle"
        self.timed_pit_cross_age = 0
        self.timed_pit_crossings = 0

    def act(self, pixels, reward: float = 0.0) -> str:
        position = player_head_xy(pixels)
        # Let the navigation state machine own underground and ladder exits.
        if (self.climbing or self.exit_right_jump_pending or self.exit_right_steps
                or self.exit_jump_pending or self.exit_steps
                or (position is not None and position[1] > 125)):
            return super().act(pixels, reward)

        wrapped = (position is not None and self.previous_x is not None
                   and position[0] - self.previous_x > 80)
        if wrapped:
            self.surface_scene += 1
            self.wide_gap_mode = False
            self.wide_gap_started = False
            self.remembered_narrow_right = None
            self.remembered_middle_right = None
            self.remembered_left_right = None
            self.croc_wait_steps = 0
            self.blue_vine_seen = False
            self.rendezvous_has_vine = False
            self.timed_pit_phase = (
                "stage"
                if self.surface_scene in (3, 17, 24, 25, 27, 35, 36, 37, 38, 39,
                                          49, 53)
                else "idle"
            )
            self.timed_pit_cross_age = 0

        treasure = gray_treasure_range(pixels)
        if position is not None and treasure is not None:
            x = position[0]
            if treasure[1] < x and x - treasure[1] <= 45:
                self.steps += 1
                self.treasure_walk_steps += 1
                self.previous_x = x
                return "LEFT"

        warm_objects = warm_surface_hazards(pixels)
        priority_objects: list[tuple[int, int]] = []
        if (warm_objects and vine_right_x(pixels) is not None
                and has_blue_pond(pixels)):
            priority_objects.extend(warm_objects)
        if self.surface_scene == 28:
            priority_objects.extend(compact_black_hazards(pixels))
        if position is not None and priority_objects:
            x, y = position
            ahead = [item for item in priority_objects if item[1] < x]
            if ahead:
                nearest = max(ahead, key=lambda item: item[1])
                distance = x - nearest[1]
                if distance <= 28:
                    if self.object_jump_cooldown:
                        self.object_jump_cooldown -= 1
                    if y >= 103 and distance <= 24 and not self.object_jump_cooldown:
                        action = "LEFTFIRE"
                        self.object_jump_cooldown = 10
                        self.object_jumps += 1
                    else:
                        action = "LEFT"
                    self.steps += 1
                    self.previous_x = x
                    self.rightward_streak = 0
                    self.on_vine = False
                    return action

        gaps = black_surface_gaps(pixels)
        if self.timed_pit_phase != "idle" and position is not None:
            x = position[0]
            wide_visible = (has_blue_pond(pixels)
                            or any(right - left + 1 > 20 for left, right in gaps))
            if self.timed_pit_phase == "stage":
                # These late closing pits have a shorter right lip than the
                # earlier variants, so the usual rendezvous is unreachable.
                stage_x = 135 if 36 <= self.surface_scene <= 39 else 119
                if x > stage_x:
                    action = "LEFT"
                else:
                    self.timed_pit_phase = "wait_open"
                    action = "NOOP"
            elif self.timed_pit_phase == "wait_open":
                if wide_visible:
                    self.timed_pit_phase = "wait_close"
                action = "NOOP"
            elif self.timed_pit_phase == "wait_close":
                if wide_visible:
                    action = "NOOP"
                else:
                    self.timed_pit_phase = "cross"
                    self.timed_pit_cross_age = 1
                    self.timed_pit_crossings += 1
                    action = "LEFTFIRE"
            else:
                dx = (x - self.previous_x
                      if self.previous_x is not None else None)
                if dx is not None:
                    if 0.5 < dx < 15:
                        self.rightward_streak += 1
                    elif dx < -0.5:
                        self.rightward_streak = 0
                    if self.rightward_streak >= 3:
                        self.on_vine = True
                if (self.on_vine and dx is not None and dx < -0.5
                        and x <= self.release_x):
                    action = "DOWNLEFT"
                    self.on_vine = False
                    self.rightward_streak = 0
                    self.release_count += 1
                    self.timed_pit_phase = "idle"
                else:
                    action = (
                        "LEFTFIRE"
                        if self.timed_pit_cross_age % self.period == 0
                        else "LEFT"
                    )
                    self.timed_pit_cross_age += 1
            self.steps += 1
            self.previous_x = x
            return action
        if position is not None:
            wide_ahead = [gap for gap in gaps
                          if gap[1] - gap[0] + 1 > 20 and gap[1] < position[0]]
            if wide_ahead:
                nearest_wide = max(wide_ahead, key=lambda gap: gap[1])
                if position[0] - nearest_wide[1] <= 60:
                    self.wide_gap_mode = True
            if has_blue_pond(pixels):
                self.wide_gap_mode = True
                if vine_right_x(pixels) is not None:
                    self.blue_vine_seen = True
        if self.wide_gap_mode and self.wide_gap_started:
            blue_crossing = has_blue_pond(pixels) and not self.rendezvous_has_vine
            hold_limit = 40 if blue_crossing else 10
            if self.wide_jump_age < hold_limit:
                if blue_crossing:
                    action = ("LEFTFIRE"
                              if self.wide_jump_age % self.croc_pulse_period == 0
                              else "LEFT")
                else:
                    action = self.wide_hold_action
                self.wide_jump_age += 1
                self.steps += 1
                if position is not None:
                    self.previous_x = position[0]
                return action
            return super().act(pixels, reward)
        if self.wide_gap_mode and position is not None:
            dx = (position[0] - self.previous_x
                  if self.previous_x is not None else None)
            if not self.wide_gap_started and dx is not None:
                if 0.5 < dx < 15:
                    self.rightward_streak += 1
                elif dx < -0.5:
                    self.rightward_streak = 0
                if self.rightward_streak >= 3:
                    self.on_vine = True
                if self.on_vine and dx < -0.5 and position[0] <= self.release_x:
                    self.on_vine = False
                    self.rightward_streak = 0
                    self.release_count += 1
                    self.wide_gap_mode = False
                    self.steps += 1
                    self.previous_x = position[0]
                    return "DOWNLEFT"
            blue_pond = has_blue_pond(pixels)
            stage_x = (self.blue_stage_x
                       if blue_pond and not self.blue_vine_seen
                       else self.wide_stage_x)
            if position[0] > stage_x:
                action = "LEFT"
            elif (blue_pond and not self.blue_vine_seen
                  and croc_dark_pixels(pixels) > 90
                  and self.croc_wait_steps < self.croc_wait_limit):
                self.croc_wait_steps += 1
                action = "NOOP"
            elif ((not blue_pond or self.blue_vine_seen)
                  and (vine_right_x(pixels) or -1) < self.wide_tip_x):
                action = "NOOP"
            elif position[1] >= 103:
                self.wide_gap_started = True
                self.rendezvous_has_vine = self.blue_vine_seen
                self.wide_gap_jumps += 1
                self.wide_jump_age = 1
                action = "LEFTFIRE"
            else:
                action = "NOOP"
            self.steps += 1
            self.previous_x = position[0]
            return action
        objects = compact_black_hazards(pixels) + warm_objects
        if position is not None and objects:
            x, y = position
            ahead = [item for item in objects if item[1] < x]
            if ahead:
                nearest = max(ahead, key=lambda item: item[1])
                distance = x - nearest[1]
                if distance <= 28:
                    if self.object_jump_cooldown:
                        self.object_jump_cooldown -= 1
                    if y >= 103 and distance <= 6 and not self.object_jump_cooldown:
                        action = "LEFTFIRE"
                        self.object_jump_cooldown = 10
                        self.object_jumps += 1
                    else:
                        action = "LEFT"
                    self.steps += 1
                    self.previous_x = x
                    self.rightward_streak = 0
                    self.on_vine = False
                    return action
        visible_narrow = (len(gaps) == 1 and self.gap_jumps >= 6
                          and gaps[0][1] - gaps[0][0] + 1 <= 15)
        if visible_narrow:
            self.remembered_narrow_right = max(
                self.remembered_narrow_right or 0, gaps[0][1])
        effective_gaps = gaps
        if self.surface_scene == 44:
            middle = [gap for gap in gaps if 65 <= gap[0] <= 90]
            if middle:
                self.remembered_middle_right = max(gap[1] for gap in middle)
            if (self.remembered_middle_right is not None and position is not None
                    and position[0] > self.remembered_middle_right
                    and not any(left <= self.remembered_middle_right <= right
                                for left, right in effective_gaps)):
                effective_gaps = effective_gaps + [
                    (self.remembered_middle_right - 7,
                     self.remembered_middle_right)
                ]
            leftmost = [gap for gap in gaps if gap[0] < 65]
            if leftmost:
                seen_left_right = max(gap[1] for gap in leftmost)
                self.remembered_left_right = max(
                    self.remembered_left_right or 0, seen_left_right)
            if (self.remembered_left_right is not None and position is not None
                    and position[0] > self.remembered_left_right
                    and not any(left <= self.remembered_left_right <= right
                                for left, right in effective_gaps)):
                effective_gaps = effective_gaps + [
                    (self.remembered_left_right - 11,
                     self.remembered_left_right)
                ]
        if (not gaps and self.remembered_narrow_right is not None
                and position is not None and position[0] > self.remembered_narrow_right):
            effective_gaps = [(self.remembered_narrow_right - 7,
                               self.remembered_narrow_right)]
        narrow_route_gap = (len(effective_gaps) == 1 and self.gap_jumps >= 6
                            and effective_gaps[0][1] - effective_gaps[0][0] + 1 <= 15)
        gap_screen = len(effective_gaps) >= 2 or narrow_route_gap
        if not gap_screen:
            self.in_gap_sequence = False
        elif self.gap_jumps >= 3:
            self.in_gap_sequence = True
        if position is not None and gap_screen:
            x, y = position
            ahead = [gap for gap in effective_gaps if gap[1] < x]
            if ahead:
                nearest = max(ahead, key=lambda gap: gap[1])
                distance = x - nearest[1]
                if distance > 12 and not self.in_gap_sequence:
                    return super().act(pixels, reward)
                if self.gap_jump_cooldown:
                    self.gap_jump_cooldown -= 1
                trigger_distance = (8 if narrow_route_gap or self.surface_scene == 44
                                    else 5)
                if self.surface_scene == 44:
                    trigger_distance = 12
                if (103 <= y <= 107 and distance <= trigger_distance
                        and not self.gap_jump_cooldown):
                    action = "LEFTFIRE"
                    self.gap_jump_cooldown = (
                        8 if self.surface_scene == 44 else 10
                    )
                    self.gap_jumps += 1
                    self.in_gap_sequence = True
                else:
                    action = "LEFT"
                self.steps += 1
                self.previous_x = x
                self.rightward_streak = 0
                self.on_vine = False
                return action
        return super().act(pixels, reward)


def make_policy(name: str = "vision", *, period: int = 8, release_x: float = 51):
    if name == "pulse-left":
        return PulseLeftPolicy(period=period)
    if name == "vine-release":
        return VineReleasePolicy(period=period, release_x=release_x)
    if name == "navigation":
        return NavigationPolicy(period=period, release_x=release_x)
    if name == "vision":
        return VisionPolicy(period=period, release_x=release_x)
    raise ValueError(f"unknown policy: {name}")
