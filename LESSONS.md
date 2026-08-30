# Lessons

Mechanism classes that held in more than one environment. A fact earns a line
here on its **second** game, not its first — until then it belongs in that
environment's `MECHANICS.md`.

**Capped at 25 lines of content. Adding a line means removing one.** This file
is read at the start of every run, and the cost of a stale or merely-plausible
line is paid by every future session.

- Death is not where it looks: after a fatal contact the player sprite is often
  drawn, frozen, for many decisions while the rest of the world keeps moving.
  Survival tests shorter than the freeze report dead branches as alive.
  (seaquest; `arcade.life` exists for this)
- HUD counters can stop being drawn at their extreme value rather than showing
  it. Prefer the emulator's own counter for ground truth. (seaquest)
- Reported object boxes are not always collision boxes, and the error can be
  large and category-specific. (seaquest)
- Games ignore input during an opening animation — 30 decisions in Seaquest, 35
  in Kangaroo. Probes that start at reset measure the animation.
  (seaquest, kangaroo; `Probe.wait_for_control`)
- A single decision may move nothing; hold an action to see what it does, and
  read the effect against NOOP rather than absolutely, because gravity moves the
  player under NOOP too. (seaquest, kangaroo; `action_effects(repeat=...)`)
- Sticky actions are a mechanism, not just noise: a repeated request carries the
  agent into states it never chose, and that matters most next to an
  irreversible transition. (seaquest)
