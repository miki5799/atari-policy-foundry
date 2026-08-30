# Mechanics: <game>

The world model. **Persists across sessions; the main thing a later session
inherits.** It grows as counterexamples force it -- a young file is short by
design, and an `assumed` rule is a queue entry, not a debt.

Do not try to map the game exhaustively. Establish the bootstrap below, write a
policy, and let its failures tell you which rule to chase next.

`python -m arcade.mechanics knowledge/<game>/MECHANICS.md` checks the format and
prints the open queue. Every rule needs `evidence` and `confidence`; add `scope`
and `exceptions` the moment a rule turns out to hold only in some mode, and
`anomaly` for an observation that contradicts it and you cannot yet explain.
Correct a rule by marking it `status: superseded` with `superseded-by`, not by
deleting it -- what you used to believe is useful.

Evidence: `probe` | `trace` | `statistical` | `manual` (from the game text,
unverified) | `ram` (privileged; instrument validation -- see below) |
`assumed`.

## Bootstrap

Three questions before the first policy. Nothing else up front.

- **rule**: <what my actions do -- the movement grid, from `wait_for_control` then `action_effects(repeat=8)`, read as `vs_noop`>
  - id: control.grid
  - evidence: probe
  - confidence: high
  - source: `Probe.action_effects`

- **rule**: <what kills me>
  - id: death.cause
  - evidence: probe
  - confidence: medium
  - source: `forensics.classify` over a few episodes

- **rule**: <what pays, and how much relative to everything else>
  - id: score.dominant
  - evidence: trace
  - confidence: medium
  - source: <reward attribution over one complete episode>

## Discovered under counterexample

<Everything else lands here, one rule per failure that forced it. Group it
however the game wants: geometry, collision, resources, state machine,
difficulty ramp, extraction caveats.>

## Extraction caveats

<Categories whose reported box is not the collision box, sentinel coordinates,
tracks that churn, HUD counters that stop being drawn. These bite hard and are
cheap to record.>

## Privileged evidence

RAM is available on `ProbeEnvironment.ram()` and nowhere else. Use it to check
that a *general instrument* is honest -- that a life detector fires on the right
decision, that a tracker has not swapped two objects. Prefer not to use it to
source a rule: a fact known only from RAM may describe state the policy cannot
see, and a controller built on it will not survive the artifact boundary. If you
do, tag it `evidence: ram` and record the public-observation counterpart before
relying on it.

## Open questions

<A rule you need but have not established, and the probe that would settle it.>
