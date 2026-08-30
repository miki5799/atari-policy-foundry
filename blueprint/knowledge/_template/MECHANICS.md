# Mechanics: <game>

The world model. **Persists across sessions.** It grows as counterexamples force
it, so a young file is short by design and an `assumed` entry is a queue item,
not a debt.

`python -m arcade.mechanics <this file>` checks the format and prints what is
still open. Each rule needs `evidence` and `confidence`. The optional fields
earn their keep when a rule turns out to be conditional: `scope` (where it
holds), `exceptions` (rule ids that override it), `anomaly` (an observation that
contradicts it and you cannot yet explain), and `status: superseded` +
`superseded-by` for a correction — what you used to believe is worth keeping.

Evidence: `probe` | `trace` | `statistical` | `manual` (from the game text,
unverified) | `ram` (privileged; for validating instruments) | `assumed`.

- **rule**: <the claim, in one line>
  - id: <dotted.name>
  - evidence: probe
  - confidence: high
  - source: <the probe or trace window behind it>

Group the rest however the game wants — geometry, collision, resources, state
machine, difficulty ramp. Two sections tend to pay for themselves:

## Extraction caveats

<Categories whose reported box is not the collision box, sentinel coordinates,
tracks that churn, HUD counters that stop being drawn.>

## Open questions

<A rule you need but have not established, and the probe that would settle it.>
