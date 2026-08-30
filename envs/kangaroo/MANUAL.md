# Kangaroo

Mother Kangaroo climbs a sequence of platforms to rescue her captured child.
Monkeys obstruct the route and throw projectiles from platforms above and
across the screen. The player can move, climb ladders, jump between levels and
punch nearby threats. A rescue advances to another screen with a different
platform-and-ladder arrangement.

This is a concise concept inventory from the original game instructions and
the public object vocabulary. Geometry, collision timing and scoring should be
established through interaction rather than assumed from the prose.

## Objectives and progression

The primary objective on each screen is to reach the visible Child before the
Time counter expires. Screens are spatially partitioned platform layouts, so a
useful policy must identify its current layout and make progress through its
own observation history. Rescuing the child awards a large bonus and advances
the game. Later screens increase navigational and hazard complexity.

Fruit can be collected for points. The Bell is an optional objective associated
with bonus fruit. These rewards must not replace progress toward the child when
judging an end-to-end policy.

## Controls

The joystick moves Mother Kangaroo horizontally, climbs ladders and performs
jumps, including diagonal jumps. The fire button punches. The target ALE
environment exposes all eighteen standard joystick/fire combinations, uses an
action repeat of four and keeps sticky actions enabled with probability 0.25.

Exact jump arcs, ladder alignment, platform support and the effect of holding
an action are operational mechanics to measure. A requested diagonal is not a
guaranteed displacement under sticky actions.

## Hazards

Visible Monkey objects move on platforms and can collide with the player.
Thrown and falling projectiles are separate visible object categories. Punching
can remove a nearby monkey or projectile when range and timing are correct;
jumping, ducking, retreating or waiting may be safer in other states.

The player loses a life after a lethal collision or fall. Death and respawn
animations can lag the causal impact, so identify the actual failure decision
before learning a safety rule.

The manual describes goals and available concepts, not a route. Discover which
screen layouts, objects and action effects are actually relevant to return.
