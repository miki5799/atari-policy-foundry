# Private Eye

Pierre Touche drives through city streets, parks, alleys, secret passages,
dead ends and one-way routes to gather a case against Henri Le Fiend before
the statute of limitations expires. This is a concise paraphrase of the
original Activision instructions supplied with this experiment. The printed
map is intentionally incomplete: useful passages and route direction must be
discovered and remembered.

## Cases

Every ordinary case has the same three-part structure:

1. find one piece of evidence and verify it at its place of origin;
2. recover one stolen item and return it to its owner;
3. find Le Fiend and book him at Police Headquarters.

Evidence and stolen property may be handled in either order, but only one item
can be carried at once.

| Case | Evidence / verification | Property / return | Limit | Locale |
|---|---|---|---:|---:|
| 1, Safecracker Suite | gun / gunstore | money / bank | 3 min | Uptown, 32 blocks |
| 2, Closed on Mondays | button / tailor | vase / museum | 2 min | Upper midtown, 32 blocks |
| 3, Dealing in Diamonds | comb / barbershop | necklace / gemstore | 4 min | Midtown, 64 blocks |
| 4, Rare Stamp Roulette | shoe sole / shoe store | stamp / stampstore | 10 min | Downtown, 120 blocks |
| 5, The Big Sweep | all evidence from cases 1-4 | all four stolen items | 20 min | Entire city, 248 blocks |

Case 5 combines the first four cases and books Le Fiend once at the end, but
some secret passages differ from their versions in the individual cases. The
target ALE reset selects its configured case; a deployable policy should infer
task progress only from its public observation and memory.

## Controls and movement

Left and right accelerate the car along a street. Up enters an alley or park
lane. Fire makes the specially equipped car jump, potentially as high as two
stories. The car can make 90-degree turns and the original cartridge offers
fast or slow cruise control and two jump-control modes. The target environment
uses its configured difficulty settings and exposes the full standard ALE
action set.

The case timer begins when the player first moves. Striped obstacles are
detours; solid yellow obstacles are roadblocks. Secret passages can connect
distant blocks, be bidirectional, be one-way, or terminate in a dead end.

## Items, characters and hazards

Questionable characters appear at windows. Jumping to reach one earns points
and may reveal the currently sought evidence, stolen item, or Le Fiend. If the
player already carries an item and finds another, the character switches the
items and the newly found item becomes the carried one.

After the first item is returned, thugs begin throwing daggers from steps and
bushes. A dagger hit drops the carried item. Other road hazards include
potholes, bricks, flowerpots, rats and birds. The manual recommends jumping to
avoid thrown objects and learning detours, roadblocks and passage topology.

## Merit system

The score begins at 1,000 merit points.

| Event | Merit change |
|---|---:|
| car on a pothole | -1 |
| hit by a brick | -100 |
| hit by a flowerpot | -200 |
| hit by a rat | -300 |
| hit by a bird | -400 |
| hit by a dagger | -1,000 |
| catch an empty-handed questionable character | +100 |
| find evidence | +5,000 |
| find stolen property | +15,000 |
| verify evidence | +10,000 |
| return stolen property | +20,000 |
| catch Le Fiend | +25,000 |
| book Le Fiend and close the case | +25,000 |

## Designer hints

The original designer recommends discovering, separately for each case, the
better initial travel direction and whether evidence or stolen property should
be sought first. Case 5 reuses the broad city but changes some passage links.
These are hypotheses about useful concepts, not operational routes: verify
geometry, timing, scoring and collision behavior through the environment.
