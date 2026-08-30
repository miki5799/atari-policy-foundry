# Mechanics: frostbite

The world model. Everything here was forced by a probe or by reading frames
around a failure; the manual's own claims are marked `evidence: manual` until
one of those confirmed them.

## Geometry

- **rule**: The screen is a five-rung ladder. The player stands at y = 56 on the shore and at y = 82, 108, 134, 160 on ice rows 1-4; anything else is mid-jump or sinking.
  - id: geometry.rows
  - evidence: probe
  - confidence: high
  - source: `action_effects` from reset, then a scripted descent

- **rule**: An ice row's FloatingBlock objects sit 14px below the player standing on them: row k's plates are reported at y = 96, 122, 148, 174 for k = 1..4.
  - id: geometry.plate_offset
  - evidence: probe
  - confidence: high

- **rule**: A plate supports the player while player.x is in [plate.x - 5, plate.x + plate.width - 3]; at -6 and at +22 on a 24px plate he falls.
  - id: collision.support
  - evidence: probe
  - confidence: high
  - source: walking off both ends of one plate and reading the last standing x

- **rule**: Plates in a row are evenly spaced -- three of width 24 at spacing 32, or six of width 16 at spacing 16 from level 4 -- so the whole row's position is one number, x mod spacing.
  - id: geometry.lattice
  - evidence: probe
  - confidence: high
  - source: the OCAtari extractor's own arithmetic, confirmed against frames

- **rule**: A plate's white pixels start 8px right of its reported x and run 16 wide, so the reported box is 8px wider on the left than the sprite. The support envelope is wider still than the sprite, so the reported box is the better predictor of footing.
  - id: extraction.plate_box
  - evidence: probe
  - confidence: medium
  - source: `getScreenRGB` scanlines at y = 96 against the reported boxes

## Control

- **rule**: DOWN and UP are jumps to the adjacent rung. The arc takes 7 decisions from the press to standing again; the player may be steered laterally throughout at 1px a decision, for a total reach of about -6 to +7.
  - id: control.jump
  - evidence: probe
  - confidence: high

- **rule**: A jump can be pressed on the very decision the player lands, so the ladder can be descended at 7 decisions a rung with no cooldown. Holding DOWN re-triggers the jump.
  - id: control.no_cooldown
  - evidence: probe
  - confidence: high

- **rule**: On the ground the player walks at 2px a decision relative to the plate, which is four times faster than mid-air steering; the plate's own drift adds to that in screen coordinates.
  - id: control.walk
  - evidence: probe
  - confidence: high

- **rule**: The player rides the plate he stands on: with no input his offset within the plate does not change.
  - id: control.riding
  - evidence: trace
  - confidence: high

- **rule**: FIRE reverses the floe under the player and costs an igloo block. The policy never presses it and nothing here measures it.
  - id: control.fire
  - evidence: manual
  - confidence: low

## Scoring and the igloo

- **rule**: Landing on a row whose ice is white pays 10 * level and adds a block; the row then turns blue. When all four rows are blue they all turn white again, so a full traversal of the ladder is worth four blocks.
  - id: scoring.blocks
  - evidence: manual
  - confidence: medium
  - source: manual, and the +10 seen on each of the first four landings

- **rule**: The igloo needs 16 blocks. It is drawn from the first block on and grows in eight discrete sizes, so House.width, House.height and House.y are a coarse public read on progress; the Door object appearing is the exact signal that it is finished.
  - id: scoring.igloo
  - evidence: probe
  - confidence: high

- **rule**: The finished igloo is entered by pressing UP while standing with player.x in [Door.x - 3, Door.x + 4]. UP is a no-op everywhere else on the shore, walking RIGHT passes underneath the igloo without entering, and DOWN from the shore is a jump into the sea.
  - id: scoring.entry
  - evidence: probe
  - confidence: high
  - source: a 1px scan of standing x against UP, from two seeds

- **rule**: Entering pays the igloo bonus plus 10 * degrees_remaining * level, awarded in visible increments. Measured 340 at level 1 with the temperature still high and 70 with it nearly gone, so speed is worth about as much as an extra igloo's worth of blocks.
  - id: scoring.temperature_bonus
  - evidence: probe
  - confidence: high

- **rule**: The temperature falls throughout a level and reaching zero kills the player. Waiting is therefore never free, and a policy that parks somewhere safe still dies there.
  - id: resources.temperature
  - evidence: manual
  - confidence: medium
  - source: manual; deaths while standing safely on the shore are consistent with it

## Hostiles

- **rule**: Bird, Crab and Clam ride the ice rows at exactly the player's standing y, one or two per row, the second 32px right of the first and at the same speed. GreenFish shares those slots and is worth points rather than a life.
  - id: hostiles.rows
  - evidence: probe
  - confidence: high

- **rule**: Contact is fatal at |dx| <= 7 with the player standing on the row; player and hostile are both 8px wide.
  - id: hostiles.envelope
  - evidence: statistical
  - confidence: medium
  - source: the hostile offset at the impact decision over 20 contact deaths

- **rule**: Hostiles only take the player when both feet are planted, so a jump is a dodge.
  - id: hostiles.airborne
  - evidence: manual
  - confidence: low
  - anomaly: one contact death was attributed at player y = 132, two pixels above the row -- either the claim is false at the very end of a fall or the attribution is off by one decision

- **rule**: The Bear appears from level 4, walks the shore right to left at 1.5px a decision, stops near x = 20 and is then removed and re-enters from the right. It is only ever on the shore.
  - id: hostiles.bear
  - evidence: probe
  - confidence: high

- **rule**: Standing at x = 0 on the shore is out of the bear's reach: it survives indefinitely with the bear 18px away, while x = 4 dies on the next decision. It is not a refuge from the temperature.
  - id: hostiles.hideout
  - evidence: probe
  - confidence: high
  - source: parking at 13 shore positions with the bear closing; the manual predicted this one

## Extraction caveats

- **rule**: Only three plates per row are reported (six from level 4), computed modulo the screen width. Real ice exists outside that set: a plate drifting off the left edge leaves the object stream while the player is still standing on it, shrinks, and vanishes. Any standing position with no reported plate under it is ice that is about to stop existing.
  - id: extraction.missing_plates
  - evidence: probe
  - confidence: high
  - source: 22 decisions of a player standing at x = 9 with the nearest reported plate at 83, read against `getScreenRGB`

- **rule**: A drowning freezes the whole world except the player, who keeps sinking one pixel a decision for about twenty decisions. `arcade.life.locate_impact` walks back over an absent or frozen *player*, finds neither, and lands ~20 decisions after the cause. Anchoring on the last decision at which anything else moved lands on the jump that failed.
  - id: extraction.drowning_freeze
  - evidence: probe
  - confidence: high
  - source: `envs/frostbite/tools/deaths.py`, against frame dumps of the same deaths

- **rule**: A death by hostile contact does not freeze the world at all: the player is carried along by the thing that hit him for tens of decisions. Neither walk-back works there, and the impact is the first decision at which the player's offset from that hostile stops changing.
  - id: extraction.contact_drag
  - evidence: trace
  - confidence: medium

- **rule**: Object identity is not stable enough to difference: a hostile's velocity keyed by its own x jumps whenever a copy enters or leaves. Track the row, not the object.
  - id: extraction.identity
  - evidence: trace
  - confidence: high

- **rule**: The ALE episode does not end at game over. The score RAM freezes, lives resets to 4 and play continues for the rest of the 27000-decision budget, earning nothing. Return is unaffected, but `outcome: truncated` on a Frostbite panel means "died out and kept walking", not "ran out of time".
  - id: extraction.demo_mode
  - evidence: ram
  - confidence: high
  - source: seed 2 ran 23000 decisions past its last point with lives = 4

## Open questions

- Is `hostiles.airborne` actually true? A `primitive_survival` comparison from a
  state with a hostile one decision away would settle it, and it would license
  jumping *into* a contact rather than waiting it out.
- GreenFish is worth 200 points -- 20 blocks at level 1 -- and the policy walks
  past them. What does a fish actually cost in temperature?
- What does FIRE do to a row's colour and to the igloo, exactly? A block is
  expensive but reversing a row could remove most of the waiting.
- Refusing to land on a plate that is about to leave the reported set cuts
  drownings from 20 to 5 and costs 2600 points a seed -- the jumps it removes
  are needed more than the drownings cost. Something about that trade is not
  understood; the escape rule ("no footing, jump now") apparently already
  covers the cases that matter.
- The temperature is only visible to a policy as the Temperature HUD box
  switching from 18px wide to 10px wide at 9 degrees. Is that enough to be
  worth acting on?
