# Lessons

Mechanism classes that held in more than one environment. A fact earns a line
here on its **second** game, not its first — until then it belongs in that
environment's `MECHANICS.md`.

**Capped at 25 lines of content. Adding a line means removing one.** This file
is read at the start of every run, and the cost of a stale or merely-plausible
line is paid by every future session.

- Death is not where it looks: the life counter lags the fatal contact by
  14-87 decisions. Shorter survival tests call dead branches alive. Maxima
  under real play: bankheist 14, kangaroo 16, frostbite 50, seaquest 64,
  venture 87. Random play under-measures badly (Venture: 24 vs 87), so measure
  with the policy you run. (`arcade.life`; `newenv --check --policy`)
- Several games report no terrain at all — no walls, no floors, nothing you
  stand on or are blocked by. Flood-fill the map offline with clone/restore and
  carry it as a constant; learning it online by bumping is too slow to survive.
  But a carried map is one level's or one town's, and both runs that built one
  ended not knowing whether instance 2 differs. (venture, bankheist)
- The manual usually holds the largest single lever, and runs reach it late:
  Venture's punch (IQM 200 → 711) came ninth of ten counterexamples,
  Frostbite's hideout sixth of eight. Re-read it at a plateau. (venture, frostbite)
- HUD counters may stop being drawn rather than show an extreme value, and may
  carry no value at all. Prefer the emulator's counter. (seaquest, frostbite)
- Reported boxes are not collision boxes and err in either direction: Seaquest
  overstated a lethal height, Frostbite's ice sits 8px right of its box.
  (seaquest, frostbite)
- Opening animations ignore input: kangaroo 35, seaquest 26, venture 15 (+13
  again on entering a room), frostbite 11, bankheist 0. (`Probe.wait_for_control`)
- One decision may move nothing; hold the action and read it against NOOP,
  because gravity moves the player under NOOP too. (seaquest, kangaroo,
  frostbite, venture; `action_effects(repeat=)`)
- Sticky actions are a mechanism: a repeated request carries you into states you
  never chose, worst next to an irreversible transition. (seaquest)
