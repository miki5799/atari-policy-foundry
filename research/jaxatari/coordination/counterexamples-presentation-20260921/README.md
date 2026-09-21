# Counterexample presentation audit — 21 September 2026

Evidence and editable presentation are on `jaxatari-scaffold-v4.1.4` at
`64514ec94314b4f95dbfc6267ce651507a5f4a62`, under
`research/jaxatari/analysis/counterexamples-20260921/`.

Retrospective review of three selected cases in two historical runs:
Seaquest v4.1.4 20260915-01 and Ms. Pac-Man v4 20260908-01.
Transcripts, copied source/result files and public SQLite trajectories checked.
Seaquest's declared interval fails; both 80-step branches retain three lives.
The broad comparison contains four better/two worse natural pairs and two
higher guard-censored candidate returns. It is not eight complete pairs or an
isolated facing ablation. Ms. Pac-Man baseline stationary prefix verified;
v9/v12 both lose a life at step 287 but diverge at step 285.
Ten slides (eight main, two appendix), speaker text, source hashes and portable
selected-evidence bundle. All episode scores accompanied by descriptive HNS.
No causal method-effect or formal verification claim. No game/model calls,
no panel use, no run/runtime modifications, shared registry unchanged.
