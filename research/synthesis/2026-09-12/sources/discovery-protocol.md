# Repeatable agentic discovery pilot

Status: execution protocol, not an evaluated method. No new discovery or policy
evaluation was run to prepare this branch. The canonical home is the foundry
mirror; the two foundry lineages remain on separate branches. Keep the live
Seaquest repository available for existing Claude Code sessions.

## Research decision

Run a small failure → structural repair → cheap comparison → retained commit
loop before building another general framework. Perception, temporal state,
dynamics and policy code are all editable. Preserve cumulative improvements
within each run, including rejected hypotheses and regression evidence.

The coordinator's historical motivation is concrete: Asterix's RGB run replaced
the median of all yellow pixels with the largest connected yellow component
for player localization. Its memory records seed 1 improving from 21,400 to
415,500. The final separate fresh five-seed panel averaged 763,900, with all
episodes reaching the declared 27,000-decision target horizon. These are saved
historical results, not a controlled causal study or fresh replication.

Sources: `asterix_discovery` commit
`d9bd756` (`MEMORY.md`, `INTERFACE.md`); archived six-game donor complete tag
`archive/2026-09-07/discovery-six-rgb-runs-complete` at
`671109742f6d22b838d003d062ce788ed4371416`. The donor includes Beam Rider and
River Raid RGB runs even though they were not imported into the object suite.
The archive index is `/Users/mikaelhailu/dev/_atari_archive_2026-09-07/README.md`.
These sources inform protocol design; do not give game-specific findings or
this historical paragraph to independent discovery agents.

## First comparison: three independent Asterix runs

Use three fresh agent contexts, one game, the same frozen capsule and identical
budgets. Asterix is a bounded replication target with known useful behavior;
success here does not establish cross-game generality. Use the archived public
RGB interface and evaluator, but provide no prior policy, memory, diagnostic
tools carrying game strategy, results, or commit history. A coordinator builds
and hashes this sanitized starting capsule before starting any run. Commit a
minimal baseline (for example NOOP) only if all three receive it; otherwise all
begin with no policy. Do not expose historical target scores as tuning goals.

The verified pre-solution source is Asterix commit `93b9720`:
`cold-start-inputs.json` lists the exact five original source hashes. Its memory
is empty, and `environment.py` supplies `AsterixEnv.run_episode`; no perception
implementation exists at that commit. The included `capsule/` exports those
sources plus a neutral evaluator, search panel and independent-run contract.
`coordinator.py export <destination>` copies that capsule without Git history.
Fill the execution prompt as `RUN.md`, then initialize and commit its own Git
repository. The original `.venv` symlink and later solution are excluded.
See `OPERATIONS.md` for exact commands and the completed runtime smoke check.

The coordinator can inspect history for consolidation. Execution agents can
read only their own run and the exact permitted input manifest. They must not
have this conversation in their context. Fresh contexts and declared access
boundaries establish procedural independence, not a security sandbox.

| Resource | Default cap per run |
| --- | --- |
| Discovery elapsed wall time | 7,200 seconds from first input access |
| CPU | At most two emulator workers; record available CPU telemetry |
| Accelerator | None |
| Agent usage | Pin model/settings; record available token telemetry including delegates |
| Emulator interaction | 10,800,000 emulated frames, including probes, retries and failed candidates |
| Search panel | Eight identical coordinator-assigned seeds; explicitly reusable |
| Final validation | One frozen candidate, 20 common unseen seeds per run |

Budgets are batch configuration, not hardcoded runtime behavior. For a cheaper
30-minute feasibility pilot, use 1,800 wall seconds and 2,700,000 frames per run,
retaining the same permissions and worker
cap. Label it separately; do not pool it with two-hour runs. Two replicates can
check feasibility if explicitly selected, but the default comparison uses
three. Fill the chosen profile in `run-template.json` and the prompt before
launch. No batch has been launched by this protocol change.

Stop search at the first exhausted wall/frame cap. These are pilot defaults, not historical
budget estimates: two hours bounds iteration cost, the frame cap permits up to
100 full 108,000-frame episodes, and three replicates expose run variance. Pin
one model/version, reasoning setting, hardware allocation and tool set for the
batch. Count cached input tokens where telemetry is available. Unavailable
token or CPU telemetry is explicitly null, not zero. Equal wall time, frames and
worker caps do not establish equal compute or agent-token use. Log actual
available usage and the binding cap. Infrastructure installation and a neutral
interface smoke check happen once before the budget; game-specific exploration,
diagnostics, debugging and agent pauses after start all count. Serial runs on
the same machine avoid contention; randomize order. A crash does not reset a
budget. A common infrastructure fault requires a documented whole-batch restart.

The contract for this pilot is RGB plus self-constructed action/reward/outcome
history for both learner and deployed policy. No RAM, semantic object labels,
emulator introspection, saved states or clone/restore, including during search.
This deliberately differs from the object foundry's learning-time probe access:
use `EXECUTION_PROMPT.md`, not the default `RUN_PROMPT.md` / `AGENT_START.md`.
A later object-observation or clone-assisted arm needs a separate preregistered
comparison with identical permissions within that arm; do not pool its scores
with this pilot as if it had the same information budget.

## The loop

1. Make a playable candidate and record its exact source. Run short episodes on
   reusable seeds. Capture small RGB windows around a death, missed reward,
   impossible state estimate or idle interval. A missed opportunity is useful
   even when return rises; write what the policy believed and what was observed.
2. Form one falsifiable hypothesis. Identify whether perception, remembered
   state, dynamics or action selection caused it. Allow replacing components,
   changing representation and adding temporal features, not just tuning knobs.
3. Implement the smallest informative candidate. Use saved public observations
   for perception/state checks and paired search seeds for short behavioral
   checks. Synthetic or offline checks do not substitute for end-to-end runs.
4. Compare with the retained candidate on the same fixed search panel and
   dynamics. Keep a change when its targeted failure metric improves without
   a material observed regression in return, survival or another known case;
   record the actual thresholds before viewing that comparison. Mixed evidence
   can justify another bounded probe, not a retrospective success definition.
5. Commit each accepted candidate and compact evidence. Record rejections with
   hashes and reasons. Periodically run complete search episodes so locally
   attractive repairs cannot hide end-to-end regressions. Restore the previous
   accepted version when rejecting a candidate. Stop at budget; freeze that
   retained version, even if it is weak or no improvement was found.

## Freeze and validation

The coordinator reserves seeds outside the union of all search, diagnostic and
validation seeds used across both foundry histories, discovery archives and
related local runs for this game. An omitted seed in a summary is not evidence
of freshness. Keep the reserved panel outside execution-agent inputs; record
its commitment hash, inventory provenance and reservation before any episode.
Unknown consumption must be marked unknown and excluded from freshness claims.

Freeze all three candidates before revealing any validation outcomes. Use one
common panel for paired comparison of the three frozen candidates; reserve it
for the whole batch in advance. No candidate may change or see intermediate
results. All 60 scheduled episodes belong to that one evaluation batch. A
partially failed batch consumes its exposed panel too; missing or aborted
episodes remain in the report, never silently dropped or replaced.

Hash the policy and all transitive local code/data, perception, wrappers,
evaluator, game configuration, dependencies and ROM identity. Record the commit,
dirty-file manifest (prefer clean), interpreter, packages and resolved symlink
targets. Prove the artifact restores and imports in an isolated checkout before
validation. No dependency may silently resolve to a mutable sibling checkout.

Use the frozen capsule's documented end-to-end evaluator. For the Asterix pilot:
native sticky probability 0.25, frameskip 4, full action space, native target
108,000 emulated frames / 27,000 decisions. Natural termination and native
target truncation are complete; an additional safety guard, error or manual
abort is censored. Persist raw per-seed returns, lengths and outcome reasons.
Allocate a separate equal validation allowance of 20 native-horizon episodes
per run; report actual validation CPU/wall usage separately. Operational timeouts
must be declared before launch, based on a search-only runtime check, and any
timeout makes that episode censored. Never substitute shorter guarded scores.

At base `567bb8d`, `arcade.promote` hashes only the entrypoint, stores burn state
per branch, and records consumption after evaluation. Its `status` and `rotate`
alone do not establish cross-repository freshness or dependency completeness.
Use a verified consolidated reservation/freeze path, or coordinator-owned
manifests and ledger, before execution. This document does not claim to implement
that mechanism. An RGB capsule also needs its own observation contract enforced;
do not feed RGB policies through the object evaluator by assumption.

The canonical branch `consolidation/canonical-foundry-2026-09-07` holds the
consolidation records. Integrate or reference its verified ledger explicitly
when instantiating a run; do not infer that this separate protocol branch
already contains another branch's implementation.

Report every run, including no-policy and failed runs. The preregistered primary
summary is the median of the three per-run validation mean returns; also show
each distribution, median, minimum, complete/censored counts, opportunity metrics
and actual budgets. Pair comparisons by seed and keep run-to-run variation
visible; three runs provide limited precision. The common final panel estimates
the batch, not an unbiased performance claim for a winner selected on it. A
selected winner requires a separately reserved fresh confirmation panel.

## Cumulative successors and other directions

Only after the independent batch, create successor branches from accepted
snapshots with inherited source, mechanics, traces and all consumed-panel
history explicitly recorded. Their incremental budget and total ancestry cost
are both reported. They measure cumulative improvement, not independent discovery.
Retain the original RGB implementations and alternate directions on distinct
branches; do not overwrite them with object ports.

Immediate order: finish canonical branch/ref and evaluation-ledger consolidation;
establish the existing Seaquest planner's missing dependency-complete frozen
validation; prepare and preregister the pilot capsule; execute the three runs;
review repeated bottlenecks before adding shared infrastructure. Montezuma and
Kangaroo remain focused capability experiments under their documented limits.
Student/teacher historical arms stay archived with no active priority. Resume
logic compression or distillation only when a frozen teacher has complete
fresh validation under its declared observation/clone contract and actually
demonstrates the useful behavior the student is intended to retain.
