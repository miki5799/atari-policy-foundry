"""Clone-free, object-only H.E.R.O. policies.

The artifact policy never receives a seed or an environment reference.  Its
state is derived solely from public observations, rewards, termination signals,
and its own requested actions.
"""

from __future__ import annotations


class ConstantRightFirePolicy:
    """Development parent: continuously advance and cut/attack to the right."""

    def reset(self) -> None:
        pass

    def act(self, observation, reward: float = 0.0) -> str:
        del observation, reward
        return "RIGHTFIRE"


class MinerTargetPolicy:
    """Cut/advance until a miner is visible, then move toward the miner."""

    def reset(self) -> None:
        pass

    def act(self, observation, reward: float = 0.0) -> str:
        del reward
        player = next((obj for obj in observation.objects if obj.category == "Player"), None)
        miners = [obj for obj in observation.objects if obj.category == "EndNPC"]
        if player is not None and miners:
            miner = min(miners, key=lambda obj: abs(obj.x - player.x) + abs(obj.y - player.y))
            return "LEFTFIRE" if miner.x < player.x else "RIGHTFIRE"
        return "RIGHTFIRE"


class GapPlannerPolicy:
    """Navigate toward visible miners or the nearest traversable floor gap.

    Wall rectangles form closed intervals along the bottom floor.  Internal
    gaps at least as wide as the player are candidate downward exits.  The
    controller uses observed position on every decision, so sticky actions can
    cause delay or overshoot without invalidating an open-loop macro.
    """

    aligned_action = "FIRE"

    def reset(self) -> None:
        self.target_gap = None
        self.floor_signature = None

    @staticmethod
    def _floor_gaps(observation, player_width):
        floors = sorted(
            (obj.x, obj.x + obj.width)
            for obj in observation.objects
            if obj.category == "Wall" and obj.y >= 95 and obj.height >= 20
        )
        if len(floors) < 2:
            return (), tuple(floors)
        merged = []
        for left, right in floors:
            if merged and left <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(right, merged[-1][1]))
            else:
                merged.append((left, right))
        gaps = tuple(
            (left[1], right[0])
            for left, right in zip(merged, merged[1:])
            if right[0] - left[1] >= player_width
        )
        return gaps, tuple(merged)

    @staticmethod
    def _choose_gap(gaps, player):
        player_center = player.x + player.width / 2
        return min(
            gaps,
            key=lambda gap: abs((gap[0] + gap[1]) / 2 - player_center),
        )

    def act(self, observation, reward: float = 0.0) -> str:
        del reward
        player = next((obj for obj in observation.objects if obj.category == "Player"), None)
        if player is None:
            return "FIRE"

        miners = [obj for obj in observation.objects if obj.category == "EndNPC"]
        if miners:
            self.target_gap = None
            miner = min(miners, key=lambda obj: abs(obj.x - player.x) + abs(obj.y - player.y))
            return "LEFTFIRE" if miner.x < player.x else "RIGHTFIRE"

        gaps, signature = self._floor_gaps(observation, player.width)
        if signature != self.floor_signature:
            self.floor_signature = signature
            self.target_gap = None
        if gaps:
            if self.target_gap not in gaps:
                self.target_gap = self._choose_gap(gaps, player)
            left, right = self.target_gap
            if player.x < left:
                return "RIGHTFIRE"
            if player.x + player.width > right:
                return "LEFTFIRE"
            return self.aligned_action

        self.target_gap = None
        return "RIGHTFIRE"


class EnemyAwareGapPolicy(GapPlannerPolicy):
    """Add reactive laser alignment for enemies entering the player's band."""

    def act(self, observation, reward: float = 0.0) -> str:
        player = next((obj for obj in observation.objects if obj.category == "Player"), None)
        enemies = [obj for obj in observation.objects if obj.category == "Enemy"]
        if player is not None and enemies:
            player_center_y = player.y + player.height / 2
            enemy = min(enemies, key=lambda obj: abs(obj.y + obj.height / 2 - player_center_y))
            enemy_center_y = enemy.y + enemy.height / 2
            if abs(enemy_center_y - player_center_y) <= 24:
                player_center_x = player.x + player.width / 2
                enemy_center_x = enemy.x + enemy.width / 2
                return "LEFTFIRE" if enemy_center_x < player_center_x else "RIGHTFIRE"
        return super().act(observation, reward)


class EnemyOverlapGapPolicy(EnemyAwareGapPolicy):
    """Prefer a nearby exit whose horizontal corridor is not enemy-occupied."""

    def reset(self) -> None:
        super().reset()
        self.planning_enemies = ()

    def _choose_gap(self, gaps, player):
        player_center = player.x + player.width / 2

        def cost(gap):
            occupants = sum(
                enemy.x < gap[1] and enemy.x + enemy.width > gap[0]
                for enemy in self.planning_enemies
            )
            center = (gap[0] + gap[1]) / 2
            return (occupants, abs(center - player_center))

        return min(gaps, key=cost)

    def act(self, observation, reward: float = 0.0) -> str:
        self.planning_enemies = tuple(
            obj for obj in observation.objects if obj.category == "Enemy"
        )
        return super().act(observation, reward)


class HeroPolicy(EnemyOverlapGapPolicy):
    """Current artifact candidate; repaired during the learning run."""

POLICY_MANIFEST = {"imported": True, "grounded": False}


def make_policy() -> HeroPolicy:
    return HeroPolicy()
