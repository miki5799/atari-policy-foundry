# Lessons

Mechanism classes that held in more than one environment. A fact earns a line
here on its **second** game, not its first — until then it belongs in that
environment's `MECHANICS.md`.

**Capped at 25 lines of content. Adding a line means removing one.** This file
is read at the start of every run, and the cost of a stale or merely-plausible
line is paid by every future session.

- Death is not where it looks: the counter lags the fatal contact by 14-87
  decisions, so shorter survival tests call dead branches alive, and random play
  under-measures the lag (Venture: 24 vs a true 87). The animation may freeze
  the sprite, vanish it, or *move* it — Kangaroo falls it to the floor, 90px
  from the monkey that caused it. Set `control_speed` when it moves.
  (`newenv --check --policy`)
- Several games report no terrain at all. Flood-fill it offline and carry it;
  record every cell passed through, not endpoints, or you get a holed graph.
  A carried map is one level's or one town's. (venture, bankheist)
- Clearance is what strands you: the score comes from engaging, not margin.
  Venture's gains were shooting the monsters rather than fleeing; Bank Heist's
  largest repair cut cop clearance 24px → 12; Kangaroo's was punching monkeys on
  its row. Every widening measured flat or worse. (venture, bankheist, kangaroo)
- HUD counters may stop being drawn rather than show an extreme value, and may
  carry no value at all; prefer the emulator's. (seaquest, frostbite)
- Reported boxes are not collision boxes and err in either direction: Seaquest
  overstated a lethal height, Frostbite's ice sits 8px right of its box.
  (seaquest, frostbite)
- Opening animations ignore input: kangaroo 35, seaquest 26, venture 15 (+13
  again entering a room), frostbite 11, bankheist 0. (`Probe.wait_for_control`)
- One decision may move nothing, and physics differs between views — hold the
  action, read it against NOOP, and re-measure in every view. (seaquest,
  kangaroo, frostbite, venture; `action_effects(repeat=)`)
- Sticky actions are a mechanism: a repeated request carries you into states you
  never chose, worst next to an irreversible transition. (seaquest)
