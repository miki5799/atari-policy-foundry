# Mechanics: bankheist

A maze game whose maze is not in the object stream. The objects are the car,
the banks, the cops, the dynamite and two HUD items; there is no wall object at
all, so the town has to be probed or learned.

## Bootstrap

- **rule**: the game responds from the first decision -- there is no opening animation
  - id: control.animation
  - evidence: probe
  - confidence: high
  - source: `Probe.wait_for_control` returns 0
- **rule**: the car does not move under NOOP; a direction is a standing request and the car travels 2px per decision while it is held
  - id: control.speed
  - evidence: probe
  - confidence: high
  - source: `tools/probe2.py`
- **rule**: the car steers like a maze game: a request perpendicular to the corridor does nothing until the next junction, and the car carries on to that junction before it turns
  - id: control.junction
  - evidence: probe
  - confidence: high
  - source: `tools/probe2.py` -- pressing UP at (20,78) ends at (24,62), four pixels further right and then up
- **rule**: FIRE drops a Dynamite object behind the car and is orthogonal to the stick: every FIRE variant moves exactly as its non-FIRE twin
  - id: control.dynamite
  - evidence: probe
  - confidence: high
  - source: `Probe.action_effects`, `new_categories=('Dynamite',)`
- **rule**: the town wraps on x -- driving off one side reappears on the other
  - id: geometry.wrap
  - evidence: probe
  - confidence: high
  - source: holding LEFT from x=12 puts the car at x=140

## Geometry

- **rule**: town 1 is a fixed maze over x 10..140, y 46..166 on a 2px lattice, identical on every seed
  - id: town.map
  - evidence: probe
  - confidence: high
  - source: `tools/mapper.py`, flood-filled with clone/restore, 1506 fine cells and the same set on seeds 0, 1 and 2
  - scope: town 1 of level 1; the other towns are near-identical but not equal
- **rule**: a flood fill that holds a direction for a fixed number of decisions records only endpoints and misses most of the maze, because the car slides to a junction before it turns; holding until the position stops changing and recording every position passed through is what gives a usable map
  - id: town.fill
  - evidence: probe
  - confidence: high
- **rule**: the carried map has single-cell gaps, and the corridors are one cell wide, so an ungapped copy is required for the graph to stay connected
  - id: town.gaps
  - evidence: trace
  - confidence: high
  - source: every death on the probe panel was in the no-route mode; dilating the map by one cell lifted median 360 -> 500

## The robbery loop

- **rule**: robbing a bank removes it and adds a cop, to a maximum of three; the banks come back only when a cop is destroyed
  - id: loop.banks
  - evidence: manual
  - confidence: medium
  - source: the booklet; the object stream agrees -- long stretches with no Bank at all and three Police
- **rule**: with no bank on the screen there is nothing to drive at, and a controller that keeps running from the cops empties the tank and loses a car
  - id: loop.stranded
  - evidence: trace
  - confidence: high
  - source: `tools/deaths.py` -- 20 of 20 deaths in the no-route mode with the nearest cop 36-40px away
- **rule**: a clearance around a cop large enough to keep the car off it also fences off every cell a route to it would pass through, so hunting a cop has to target a ring around it
  - id: loop.ring
  - evidence: probe
  - confidence: high
  - source: `tools/probe5.py` -- the search returned no path from a car 70px away with the cop as the goal
- **rule**: banks pay 10, 20, ... 90 in the order robbed; a cop pays 10, 30 or 50 by how many are chasing; leaving a town after nine banks pays 93/186/279/372 on level 1
  - id: score.values
  - evidence: manual
  - confidence: medium
  - source: the booklet's own tables; the returns seen are consistent with the bank ladder

## Fuel

- **rule**: the Gas_Tank HUD object reports the level in its box: height falls from 25 by one unit roughly every hundred decisions, and its y rises to match
  - id: fuel.readable
  - evidence: probe
  - confidence: high
  - source: `tools/probe4.py` -- (8,25) at reset, (8,24) at decision 127, (8,23) at 223
- **rule**: running out of gas costs a car, and it is the only death this controller has been observed to suffer
  - id: fuel.death
  - evidence: trace
  - confidence: medium
  - source: the manual, plus impact frames with no hazard within 36px

## Extraction caveats

- There is no wall object. Everything about where the car may drive is probed.
- `Gas_Tank` and `Life` carry no `value`; the gas level is in the box height
  and the spare cars are the number of `Life` objects drawn.
- Police objects are sometimes reported at the same coordinates twice.

## Open questions

- The upper-right passage leaves for the next town, refills the tank and pays a
  bonus if nine banks were robbed. Nothing in this run has deliberately used
  it, and it is the largest scoring mechanism in the manual that the controller
  ignores. A probe would need to find the exit cell.
- How different are towns 2, 3 and 4? A fill from a state inside town 2 would
  settle whether one carried map is enough or four are needed.
- Nothing has measured whether the dynamite actually destroys cops, or how
  often it destroys the car instead. `FUSE` was swept and is flat.
