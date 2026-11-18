# Cross-game OCAtari fidelity audit — 26 September 2026

Scope: recorded training, discovery and imported policies in this repository,
not a claim to inventory every external experiment. Read-only retrospective;
no new game execution for this audit. The separately requested live Montezuma
viewers are viewing replays, recorded separately from this analysis.

## Main conclusion

The recurring pattern is a mismatch between interfaces, perception, controls
and event semantics, not evidence that authentic-looking sprites establish ALE
fidelity. Montezuma provides the clearest causal evidence: both an asset-dependent
collision defect and later control/reward differences with original-like assets.
For the other games we mostly have explicit sensor limitations, action-binding
fixes and uncontrolled performance comparisons. Absence of a documented mismatch
must not be read as proof of parity. Montezuma received substantially more direct
comparison effort, so apparent cross-game severity is affected by inspection bias.

## What “sprites enabled” means in these records

The early JAX installation used the upstream replacement asset package, described
as colored geometric placeholders. It did not simply disable rendering.
On 8 September at 09:57:47 UTC, the shared package was replaced with original-like
assets: 3,353 sprite files changed, 36 added, and 69 state files downloaded.
No paired policy evaluation accompanied that installation. Original-like refers
to the installed asset mode, not a certified pixel or physics match to ALE.

Montezuma's start-room collision NPY changed from 17,280 occupied pixels to 6,264
and then matched the bundled PNG. Earlier gameplay diagnosis found an impassable
center-ladder/conveyor exit under the old assets. Thus this package switch could
change dynamics, not only appearance. The installation check itself used zero
frames and did not establish full-game correctness. No old shared-asset backup
was made; only recoverable retained freezes/artifacts can support a controlled
old/new replay. Never toggle the shared installation during active runs.

Asset-era labels below come from run dates against that recorded switch and
explicit configuration notes. Exact per-run manifest equality has not been
re-audited here; an asset experiment must verify those hashes first.

## Game inventory and evidence

| Game | Recorded JAX asset eras | What was actually noted | Interpretation |
|---|---|---|---|
| Montezuma's Revenge | Replacement and original-like | Old start-room collision blockade; incomplete semantic sensor. With original-like assets, direct transfer reveals sword reward 1000 vs ALE 100, different ladder-entry/release behavior, timing/landing differences, and enemy persistence questions. Original policy stalled at 400; public-observation adaptations reach 4000 but remain censored at a rope frontier. | Confirmed asset-dependent defect plus persistent runtime/adapter differences. Recovery failure is confirmed in the policy; exact ALE-vs-JAX death/respawn equivalence is not yet isolated. |
| Frostbite | Replacement and original-like | Seven-pixel ice-height approximation, render-derived wrapped ice segments/colors, native obstacle boxes potentially offset from sprite animation; enriched fish/goose/crab/clam categories. Historical JAX and OCAtari scores differ, with unmatched budgets/models/priors. | Perception geometry is explicitly not certified equivalent. No controlled asset or ALE physics comparison found. |
| Ms. Pac-Man | Replacement (early Sept 8) and original-like | Native observation lacks the complete object interface; adapter adds sprite envelopes, blinking power pellets, ghost appearance categories, reserve-life HUD and renderer-background wall rectangles. Documentation explicitly does not guarantee those wall pixels correspond to physical collision geometry. | Rendering, sensor geometry and navigation are coupled; no demonstrated cross-engine collision bug in these records. Paired sticky ablation did not reproduce the weak-policy collapse, so stickiness alone does not explain that result. |
| Kangaroo | Replacement and original-like runs recorded | Public adapter normalizes HUD score/life/time, retains native orientation, excludes hidden modes. JAX policy cycles layouts; historical high-score OCAtari policy farms monkeys without solving screen 2. | Score and task-progress objectives differ; score gaps are not fidelity evidence. No isolated asset-dependent or cross-engine physics defect established. |
| Seaquest | Replacement and original-like | JAX uses its own semantic projection: native actor/projectile boxes, scalar oxygen, score, lives, diver count; documents disclaim ALE-equivalent sensing. Historical independent JAX and inherited OCAtari runs differ in learner, policy, budget and runtime. | Observation/HUD contracts differ; high or low JAX returns do not establish game equivalence. No paired sprite or mechanics audit found. |
| Pong | Replacement in the located completed run | Full 18-action interface translated to six native actions. JAX median 18.5 versus a user-reported OCAtari 13.5; raw old comparison artifact unavailable. | Action mapping needs explicit validation. Reported score difference is uncontrolled and cannot identify a simulator defect. No post-switch paired replay found. |
| Asterix | Replacement in the located completed run | Instance-local compact-action decoder correction; shared upstream unchanged. Eighteen of twenty JAX finals hit the 200,000-decision guard; historical RGB/ALE comparison used 27,000 decisions and another sensor. | Concrete integration mismatch and major censoring/horizon confound. Million-point totals are not proof that assets or physics make JAX easier. No paired sprite replay found. |
| King Kong | Original-like era | A2/v4 learners launched Sept 24; explicit six-action mapping, 15 platform segments, 6 gaps, 12 ladders; documented geometry under occlusion and nominal dynamic boxes. No located OCAtari comparator. | New sensor qualification, not demonstrated ALE equivalence. No confirmed cross-engine defect or sprite comparison found. |

Additional recorded games: **Bank Heist, H.E.R.O., Pitfall!, Private Eye and
Venture** have ALE/OCAtari or imported RGB policy evidence, but no corresponding
JAX training/equivalence experiment was located. They cannot support a claim
about JAX sprite effects. Pitfall explicitly distinguishes displayed starting
score from accumulated reward and contains unvalidated mechanical ports; H.E.R.O.
also includes a reward-to-score interface translation. These are useful reminders
about measurement/porting contracts, not JAX defects.

## Pattern and strength of inference

1. **Visual resemblance is not environment equivalence.** Assets can affect
   collision maps or derived observation geometry; authentic-looking images also
   coexist with control and reward differences in Montezuma.
2. **Adapters frequently add semantics absent from native observations.** They
   are a separate source of differences: boxes, categories, occlusion, blinking,
   lives and inventory. Some of our own adapter bugs were fixed during transfer.
3. **Action IDs and units are recurring integration hazards.** Pong, Asterix and
   King Kong require mapping attention. Historical v5 NOOP counts were decisions
   (0–30 decisions = 0–120 native frames), whereas the recent Montezuma request
   was exactly 12 native frames. Settings with similar names are not sufficient.
4. **Long policies amplify small differences.** A changed ladder catch or one
   landing pixel can alter hazard phase and trigger a brittle state transition.
   Geometry-heavy games are therefore a plausible higher-risk category, but this
   is a hypothesis, not a demonstrated ranking across games.
5. **Training scores confound several causes.** Model/prompt/budget/selection,
   sticky settings, asset versions, horizons and censors vary. Ms. Pac-Man's
   paired sticky-off test is a counterexample to a simple “no stickiness causes
   weak results” account. It was not a JAX-vs-ALE or sprite experiment.

## Minimal next analysis

Do not begin with more learning runs or broad policy tuning.

1. **Freeze a small comparison manifest.** Pin source, assets, action map,
   native-frame repeat, sticky probability, exact NOOP frames, reward and life
   definitions. Keep ALE, JAX original-like and any recoverable replacement
   assets in isolated roots. If the old package cannot be reconstructed, mark
   that condition unavailable rather than approximate it silently.
2. **Use a few short deterministic probes.** Sticky=0, native-frame logging,
   explicit action meanings. First a Pong action-map sanity check; then
   Montezuma ladder/death/reward, Frostbite jump/ice landing, and Ms. Pac-Man
   wall/turning events. Two or three 5–10-second clips per game are enough for
   a first pass; stop at the first divergence. Same seeds across engines do not
   guarantee the same random state, so compare aligned visible event states.
3. **Record three layers together:** RGB, public object boxes/HUD, and
   coordinator-only native movement/collision/reward/termination telemetry.
   Classify first divergence as rendering, sensor, action binding, dynamics,
   event timing, or scoring. This avoids fixing the policy around an adapter bug.
4. **Turn confirmed differences into tiny regressions/issues.** One failing
   sequence and expected/actual behavior per issue. Expand to remaining games
   only after these representative probes separate asset effects from runtime
   effects. Re-run frozen policies last, with identical horizons and explicit
   censoring, to measure practical impact rather than diagnose from score alone.

No full asset A/B matrix or new independent learner is justified by the current
records alone. The immediate high-value deliverable is a handful of reproducible
first-divergence cases, not another cross-game score chart.

## Sources

source-index.json pins reviewed Git/local records and content hashes. Principal
sources are main PROJECT_STATE.md and consolidation/README.md; the September 8
asset report/record; common SENSOR.md and projection.py; historical Pong/Asterix/
Kangaroo reports; Ms. Pac-Man sticky-ablation report; King Kong preparation and
sensor contract; imported-game evidence; and the September 24 Montezuma diagnosis.
“OCAtari-aligned” scaffold names refer to research-tool adoption, not certification
of simulator or sensor fidelity. This audit did not consult changing upstream
web documentation or claim findings about untested newer JAXAtari releases.
