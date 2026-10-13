# Observation contract: semantic objects v1

Coordinator document. Export only the corresponding short SCHEMA.md into TOOLS.md.

All adapters produce the old scaffold's eight object fields plus
episode_step. This fixes the actor interface, not the simulator or sensor
semantics. The adapter is trusted perception code; the learner cannot import it.
Only enumerated fields are projected. No raw info dictionary, object.state,
native velocity, hidden timer, PRNG key, collision map, future event, room ID or
global room state crosses the actor boundary. Learning also uses this interface,
with opaque environment clones and public reward/termination reports added.

| Game | Native input | Explicit additions / transformations |
|---|---|---|
| Pong | Player, enemy, ball boxes, two scores | Semantic category names; integer boxes; full ALE action IDs mapped to six native indices |
| Frostbite | Bailey, obstacles, bear, progress, temperature, score, lives | Current obstacle sprite type; moving ice segment boxes, wrap/clipping and white/blue category from renderer geometry/color inputs; omit coarse ice_grid, level and jumping flag |
| Kangaroo | Player, platforms, ladders, fruits, bell, child, coconuts, monkeys | HUD score modulo six digits, remaining life icons (0..5), nonnegative four-digit time; native player orientation retained; omit monkey modes, coconut charging states and fruit stage IDs |
| Montezuma | Player, enemies, items, conveyors, doors, ropes, dynamic platforms | Current sprite categories, approximate ladder boxes, displayed score/lives/inventory; gate dark background fixtures, hidden/flickering gems and disappearing platforms; no full map |

Sources are pinned JAXAtari `c805a3db961c9d1a503af5791b320965d337b02c`:
`games/jax_{pong,frostbite,kangaroo,montezumarevenge}.py`, and Montezuma's
`games/montezuma_revenge/{core,renderer}.py`. Mapping is in common/projection.py.
Supplementary values come from the quantities used for current rendering,
not from discovered policy behavior, learned trajectories or historical notes.

## Limits of the perception abstraction

This is a declared **semantic object sensor**, not a demonstrated pixel-only
extractor or a byte-for-byte OCAtari replacement. It retains approximate native
boxes and active semantics, including some animation intervals. HUD values are
readable semantic values even while a HUD animation flashes. Geometry/colors
come from current state; tests do not prove complete equivalence to every frame
of a rendered video. Actor isolation is an OS boundary plus an explicit projection,
not a proof that every permitted feature can be inferred from one RGB frame.

Frostbite's ice height is a seven-pixel semantic approximation. Rendering uses
sprite masks and two geometry paths; no full high-level/wrap/occlusion audit is
claimed. Obstacle classes are richer than native Observation, whose generic
boxes do not identify edible fish. The current adapter retains native obstacle
box coordinates, which can differ from sprite animation offsets.

Montezuma coordinates remain playfield-relative (RGB adds 47 to y). Ladder boxes
approximate the visible structure, not exact special-room rail masks. Native
Platform objects describe dynamic platforms; static background floors/walls and
lasers are absent. This is a material navigation/perception limit. Do not call
this complete OCAtari feature parity. A future background/laser extractor should
be a separately versioned sensor, qualified before learning; never expose the
collision map or global room table as a shortcut. Dark-room fixture and gem
visibility receives explicit filtering because native Observation alone leaks
some hidden objects. Current platform visibility is gated by its rendered phase;
the phase counter itself is never exposed.

Displayed life conventions differ by game. A decrease can locate a useful
diagnostic window; it is not an exact causal impact timestamp. Rewards and game
termination remain in public histories; the learner selects diagnostic windows.

## Comparison and future regimes

Use these semantic-object runs as a common experimental family and report game,
sensor version, budget, model, substrate, outcome and censoring explicitly.
Clone restores environment state, previous executed action, sticky PRNG and
counters exactly. Work accounting never rewinds. Branches share the saved random
continuation by default; restore(sticky_seed=...) changes only the future sticky
stream. Policy instance memory can be attached/copied in the learner capsule.
Observation-prefix conditioning of a changed policy does not establish that it
would reach the same state; complete episodes remain necessary validation.
Do not multiply local success rates into an episode
success probability.

A raw-native diagnosis arm, a richer current-screen extractor, and an RGB arm are
separate future contracts. The default prepared branches enable none of those
implicitly. Agent tools and in-run memory may evolve freely inside the capsule;
the supervisor protects budget, observation contract and final panel. Learning
tools may span files, while the current isolated final-policy transport still
requires one standard-library Python file. This packaging limit is explicit.

## Ms. Pac-Man addition

The pinned native JaxPacman observation supplies positions/actions, fruit type
and pellet grids, not ObjectObservation boxes, walls or HUD values. The trusted
sensor converts positions to clipped sprite envelopes using renderer mask sizes
and its y-minus-one anchor. Actions/orientations are omitted. Ordinary pellet
rectangles use renderer placement; power pellets follow its visible blink phase.
Ghost categories match the renderer's current ordinary/blue/white sprite, without
exporting distinct chase, scatter, returning or jailed modes. Public objects are
sorted by category and geometry so array order does not disclose frightened-ghost
identity. Fruit is emitted only while its sprite is drawn; its HUD icon is omitted.
Score uses the renderer's digit capacity; Lives counts reserve icons.

Wall rectangles losslessly cover wall-colored pixels of the currently selected
renderer background. Precomputation stays private: neither other maze layouts nor
level IDs, DOF_MAZES, collision/navigation tables, ghost targets, timers, future
fruit events or random keys are exported. These are semantic background fixtures
plus sprite envelopes, not an occlusion-aware pixel detector or a guarantee of
physical collision correspondence. Current-background coverage is tested.
Sources: pinned games/jax_mspacman.py and its renderer-generated MAZE_BACKGROUNDS.
The upstream source and shared sprites are not modified by this addition.
