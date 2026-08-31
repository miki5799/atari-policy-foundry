# Lessons

Mechanism classes that held in more than one environment. A fact earns a line
here on its **second** game, not its first — until then it belongs in that
environment's `MECHANICS.md`.

**Capped at 25 lines of content. Adding a line means removing one.** This file
is read at the start of every run, and the cost of a stale or merely-plausible
line is paid by every future session.

- Death is not where it looks: the life counter lags the fatal contact by
  14-40 decisions while the sprite freezes, vanishes, or just carries on being
  drawn. Survival tests shorter than that lag report dead branches as alive.
  Measured: bankheist 14, kangaroo 16, seaquest 23, frostbite 30,
  venture 40+.
  (all five; `arcade.life`, and `arcade.newenv --check` measures it)
- The walk-back only works when there is an animation to cross. Frostbite's last
  life ends before the sprite is removed, and the attribution then lands on the
  counter's own step, 7 decisions late. (frostbite; `Impact.animated`)
- HUD counters can stop being drawn rather than show their extreme value, and
  may carry no value at all. Prefer the emulator's own counter.
  (seaquest, frostbite)
- Reported object boxes are not always collision boxes, and the error can be
  large and category-specific -- in either direction. Seaquest's overstated a
  lethal height; Frostbite's ice sprite sits 8px right of its reported box and
  the footing it gives is wider than both. (seaquest, frostbite)
- Games ignore input during an opening animation: kangaroo 35, seaquest 26,
  venture 15 (and 13 more on entering a room), frostbite 11, bankheist 0.
  Probes that start at reset measure the animation.
  (all five; `Probe.wait_for_control`)
- A single decision may move nothing; hold an action to see what it does, and
  read the effect against NOOP rather than absolutely, because gravity moves the
  player under NOOP too. (seaquest, kangaroo, frostbite, venture; `action_effects(repeat=)`)
- Sticky actions are a mechanism, not just noise: a repeated request carries the
  agent into states it never chose, and that matters most next to an
  irreversible transition. (seaquest)