# One frozen policy evaluated across 20 batched seeds

[28 October follow-up: single-process cost decomposition and recovered CPU/GPU evidence](SINGLE_PROCESS_20261028.md).

27 October 2026. Coordinator source/evidence review; user clarified that the
target is **one policy across 20 different seeds**. No benchmark, simulator
import, policy execution, reservation or production change was made.

**Recommendation:** prepare a final-evaluation backend that keeps 20 environment
states in one trusted JAX process and advances them with `jit(vmap(...))`, while
retaining a fresh sandboxed Python policy process for each episode. Treat batch
width, simultaneous policy calls and simultaneous JAX evaluators as three
different resource controls. This is a credible optimization, but neither a
20× speedup nor a reduction in total CPU work is established locally.

## What runs today

| Evaluator | Scheduling | Environment execution | Policy execution |
|---|---|---|---|
| Maintained common core on main | Final seeds run sequentially; a fresh subprocess per seed | One CPU JAX runtime/kernel per episode | Fresh Seatbelt process per episode; synchronous JSON request per decision |
| Installed paper route, source `397cb59f` | Same sequential final-episode design | Same scalar transition structure | Same process boundary |
| Historical A3.2, `5bf7f669` | At most two final episode subprocesses per supervisor | Independent JAX interpreters and compilation | One fresh policy process per episode |
| Historical v4.1.2, `8076d878`, and selected v4.1.2-20M snapshot `67180a1e` | At most two final episode subprocesses per supervisor | Independent JAX interpreters and compilation | One fresh policy process per episode |
| Development evaluations in the reviewed families | Two background episode threads per broker, shared pure compiled kernel through `Runtime.fork()` | Each thread calls a scalar transition; independent mutable states | Fresh policy process per episode; bounded acknowledged history delivery |

The common core explicitly chooses sequential finals to avoid multiplying JAX
compilation memory. The standard installed route remains a separate pinned
historical supervisor (`62443a57`, two final workers), not an automatic alias for
main's evaluator. Route
selection and an active run's source identity determine which implementation
actually executes. The current Frostbite/Ms. Pac-Man mod-transfer diagnostic
also declares one active episode across its queue; it is a separate frozen run.

Source entry points:

- [Common final evaluator](../../../../src/jaxatari_harness/evaluation.py):
  `final_episode`, `SubprocessFinalEvaluator.evaluate`, `summarize`.
- [Common runtime](../../../../src/jaxatari_harness/environments/runtime.py):
  `RuntimeState`, `make_advance`, `reset`, `step`, `fork`.
- [Development scheduler](../../../../src/jaxatari_harness/capabilities/evaluations.py).
- [A3.2 supervisor](https://github.com/miki5799/atari-policy-foundry/blob/385edb09a86f6dda70ea70d53bfd8f6bcc27c3c4/implementations/baseline-a32/research/jaxatari/scaffolds/common/supervisor.py) (`385edb09`)
  and [v4.1.2-20M supervisor](https://github.com/miki5799/atari-policy-foundry/blob/385edb09a86f6dda70ea70d53bfd8f6bcc27c3c4/implementations/jaxatari-v412-20m/research/jaxatari/scaffolds/common/supervisor.py) (`385edb09`).
- [Policy transport](../../../../src/jaxatari_harness/policies/policy_process.py)
  and [worker](../../../../src/jaxatari_harness/policies/policy_worker.py).

One scalar decision currently follows this chain:

1. Validate the public object dictionary, serialize JSON and ask `Policy.act`.
2. Validate the returned action and construct a JAX int32 scalar.
3. Run an already compiled four-native-frame transition, stopping within the
   repeat on native termination; project the approved sensor inside JAX.
4. Convert the packed output with `np.asarray`, synchronizing the required
   result; decode Python objects for the next policy request.

The JIT already contains the repeat-four loop. It does **not** compile every
decision anew. The missing opportunity is combining independent episodes in
one invocation, not increasing action repeat. Each episode still needs its own
actions and observations. A3.2 and v4.1.2 ordinarily use sticky 0/no startup NOOPs;
main parameterizes these features for other contracts.

Ordinary A3.2/v4.1.2 profiles cap finals at 200,000 decisions (800,000 native
frames) per episode; the reviewed 20M variant permits 5,000,000 decisions
(20M native frames) per episode. Twenty episodes can therefore cost up to 16M
or 400M native frames respectively, separately from learning. Actual run configs
and deterministic-panel exceptions control these limits. Batching changes their
execution cost, not the declared number of trajectories or simulated frames.

## JAXtari supports the required environment batching

The installed upstream checkout is clean at `c805a3db961c9d1a503af5791b320965d337b02c`,
with JAX/jaxlib 0.11.1 package metadata. Its native reset/step functions operate
on explicit state pytrees. Its README demonstrates vmapped reset/step and
scanned rollouts. The current public README describes the same mechanism under
the renamed `jaxtari` import. This review does not require updating our installed
package or changing existing source identities.
[Upstream vectorization example](https://github.com/k4ntz/JAXtari#vectorized-stepping),
[JAX vectorization](https://docs.jax.dev/en/latest/automatic-vectorization.html).

For our contract the useful transformation is conceptually:

```python
# Design sketch only: states/actions contain independent lanes.
# Add explicit inactive-lane handling around the scalar transition.
advance_batch = jax.jit(jax.vmap(advance_one))
states, packed_outputs = advance_batch(states, actions)
host_outputs = np.asarray(packed_outputs)
```

`advance_one` should retain the existing action map, repeat-four kernel,
termination semantics and approved projection. **Do not substitute the default
upstream wrapper stack.** In the installed `wrappers.py`, `AtariWrapper`
defaults to sticky 0.25, life-loss termination, initial FIRE, random startup
NOOPs and a 108K-frame horizon. `ObjectCentricWrapper` defaults to reward
clipping and four-frame observation stacking, and automatically resets on
native game-over/truncation. Its frame-skip scan also differs from our
stop-within-repeat rule. These are changes to the evaluated task and sensor.

The installed upstream throughput script is especially easy to misinterpret:
`_build_given_action_scanned_rollout` batches a **constant action** across a
whole compiled scan; its configuration selects GPU and large batch sizes.
The separate PPO evaluator batches a JAX-native neural policy inside `scan`.
Neither measures our Python object decoding, sandbox transport or arbitrary
stateful Python policies. Upstream accelerator throughput cannot be used as
a local evaluator forecast.

Our `Runtime.step` includes Python validation, mutable counters, NumPy conversion
and dictionary decoding, so wrapping that method itself in `vmap` is unsuitable.
Batch its pure transition and keep host bookkeeping outside it. Likewise a
whole closed-loop episode cannot simply be put in `lax.scan` while an arbitrary
external Python policy supplies each next action. Compiling the policy would
be a separate execution contract and a much larger project.

## Relevant local evidence

The historical sources and exact file hashes are indexed in
[EVIDENCE.json](EVIDENCE.json). Original measurements were read, not rerun.

| Date and retained source | Observation | What it establishes |
|---|---|---|
| 7 September, installation `37d227a2`, `research/jaxatari/installation_2026-09-07/RESULT.md` | CPU Seaquest JIT+vmap reset and one step passed at batch 4, using one replicated diagnostic seed; cold batch operation 2.80 s | Local native batching works for that smoke; no warmed scaling or policy benchmark |
| 7 September, [v3.0.1 report](https://github.com/miki5799/atari-policy-foundry/blob/385edb09a86f6dda70ea70d53bfd8f6bcc27c3c4/research/jaxatari/scaffold_v3_0_1_2026-09-07/REPORT.md) at `385edb09` | Four 512-decision episodes, two reversed rounds: Pong 1.019 s with one new worker versus 0.816 s with two; Frostbite 2.755 s versus 2.959 s | Thread concurrency improved Pong throughput about 1.25× and reduced Frostbite throughput about 7%; this was not vmap |
| 14 September, [v4.1 consolidation](https://github.com/miki5799/atari-policy-foundry/blob/385edb09a86f6dda70ea70d53bfd8f6bcc27c3c4/research/jaxatari/coordination/ocatari-aligned-v41-20260914/CONSOLIDATION.md) at `385edb09` | Two-worker synthetic scheduler throughput changed about −1% to +3% after consolidation | Scheduler regression evidence only; no JAX/Atari instantiation |
| 28 September, `a5a6f762`, `research/jaxatari/maintenance/execution-verification-20260928/RESULT.md` | Raw JIT/vmap/scan probes across 54 games; object/pixel wrapper batch 2 parity and scans passed for eight primary games | Stronger native batching evidence, on another Python/JAX installation; Berzerk had a small floating-point parity discrepancy |
| 5 October, `analysis/v412-20m-evaluator-20261005`, `REPORT.md` | Long runs on the reported 8-core/8 GiB host were slower than short probes under concurrent activity; each final episode compiled separately | Contention and cold-start costs are relevant, but not causally separated |
| 6–8 October, same analysis branch, runtime/priority/parallel audit directories | Small host-side optimizations, explicit QoS/load comparisons and IPC/decode audits; detailed qualifications below | Useful bottleneck/resource evidence; no end-to-end batched evaluator measurement |

The September 28 installation was `/Users/mikaelhailu/dev/JAXAtari`, Python 3.11.16,
JAX 0.10.2, not the shared research Python 3.12/JAX 0.11.1 installation. Native and
training-wrapper parity does not establish equivalence of our full evaluator or
long stateful-policy trajectories. In particular, batching is not universally
bit-identical merely because a game is JAX-compatible.

### Where existing CPU time goes

The October 5 profile, under concurrent work, reported typical median `act` / `step`
latencies of 194/393 µs for Kangaroo,332/515 µs for Frostbite and 183/371 µs for
Seaquest. These medians are not an exact additive decomposition. `act` includes
validation, JSON, IPC and policy work; `step` includes boxing, synchronized JAX
execution and object decoding. Thus optimizing the environment alone leaves a
substantial host-side workload.

The October 6 short paired prototypes reduced warmed act+step time about 20–24%
across those three games by combining cached action scalars, `tolist` decoding
and a write-first IPC prototype. The October 8 audit found an unsafe fork binding
in the benchmark monkeypatch and a stale-deadline issue in that IPC prototype.
Class-method caching and narrow float32 decode conversion were judged suitable
candidates; corrected IPC timing remained mixed. These are historical candidates,
not deployed guarantees. Main still constructs `jnp.int32(action)` and decodes
NumPy rows directly.

The October 8 synthetic IPC measurements also show why Ms. Pac-Man needs separate
attention: requests around 4 KB/40 objects took roughly 94–110 µs in the original
transport blocks; around 99 KB/1000 objects took about 1.62–1.63 ms. These were
instrumented synthetic fixtures, not actual Ms. Pac-Man performance numbers.
Our Ms. Pac-Man projection includes 252 pellet slots plus walls and sprites,
so a native-only speedup can leave serialization/decoding dominant.

### Resource effects and missing evidence

The October 7 original Kangaroo evaluator averaged 0.498 ms/decision at normal
sampled priority without added load, 1.031 ms with four CPU competitors, and 4.360 ms
with those competitors plus a utility clamp approximating PRI 20. Those are short
sequential condition blocks, not a causal multiplier or sustained forecast.
The subsequent audit corrected the claim that every burner began at PRI 31:
one sampled PRI 46. Thermal state, historical App Nap, swap and the cause of the
reported automatic priority downgrade were not established.

The October 8 audit found 42 thread rows in retained JAX-process snapshots, many
sleeping. That demonstrates a potential process-pool multiplier, not 42 runnable
CPUs. Two workers were capped **per supervisor/broker**, not host-wide; several
runs plus synchronous learning experiments could multiply native workloads.
The planned equal-work real C1/C2 evaluator comparison was explicitly left
unexecuted/unreserved. No local 20-lane end-to-end scaling or aggregate peak-RSS/
swap study was located in the reviewed records.

The practical inference is that sharing one JAX process should avoid repeated
interpreter/compiler/pool overhead, but 20 policy processes still consume memory
and cause wakeups. No numeric RSS saving or profitable batch width is established.
The runtime explicitly selects CPU. Metal experimentation was previously retired
at the user's request after step-compilation failures; this analysis requires no
accelerator revival. The historical 8-core/8 GiB description is retained evidence,
not a new hardware measurement; a read-only sysctl query was denied in this
session's sandbox.

## Proposed minimal final-evaluation backend

Use one frozen policy, game, sensor, control contract and runtime identity per
batch. Twenty lanes represent 20 reserved native seeds. A seed is not a process
count and batch width does not change the panel size.

1. **Reset exactly as scalar evaluation does.** Construct `PRNGKey(seed)` for
   each reserved seed, then apply its declared `v4-split-first` or direct mapping.
   Do not replace the panel with `random.split(PRNGKey(master),20)`: that creates
   different keys. Preserve each lane's sticky stream and any independent startup
   NOOP stream, action map, initial projection and zero-based policy step.
2. **Keep a fresh policy process for every lane.** Same source bytes, namespace,
   constructor and optional reset, same public fields and validation. A single
   process containing 20 policy instances can share module globals, caches and
   Python RNG and is not equivalent for arbitrary policies. Do not send other
   seeds' observations, lane IDs or native state into a policy.
3. **Separate batch width B from policy-call concurrency C.** B=20 does not
   require 20 simultaneous CPU-heavy policy calls. A simple first version can
   collect actions serially using the unchanged transport; then evaluate bounded
   overlap through a small dispatcher. Existing `_request` is synchronous, so
   simultaneous sends require explicit orchestration. Preserve each request's
   own deadline; do not give 20 sequential requests one shared 2 s allowance.
4. **Advance all active lanes together.** Transfer one action vector and obtain
   one packed batch output; decode each public observation identically. Keep
   per-lane rewards, frames, decisions and outcomes. Stop policy calls immediately
   when its episode finishes, fails or reaches its declared guard/deadline.
5. **Mask entire inactive lanes, including counters and sticky state.** Native
   terminal masking inside repeat 4 already exists, but is not enough for outer
   inactive lanes: the scalar kernel increments `episode_step` on invocation.
   Preserve only work performed before termination within a repeat. No autoreset
   into another episode and no returns from later episodes.
6. **Persist bounded output.** Retain per-seed checkpoints, failures/censors,
   policy/recipe/evaluator identity and original summary rules. Avoid storing an
   entire time×batch native-state trace. Every lane's failure remains explicit;
   a batch infrastructure failure preserves completed prefixes and cannot silently
   rerun the panel. State the changed timeout/startup accounting for a shared
   process before qualification.

Fixed batch width avoids compilation for every shrinking active count. However,
[JAX documents that vmapped `cond` becomes `select`](https://docs.jax.dev/en/latest/_autosummary/jax.lax.cond.html):
a correct mask is not proof that inactive computation is skipped. Native
data-dependent branches may also expand batched work. Many short episodes plus
one long survivor can therefore waste padded compute. Start with fixed lanes;
only consider a few precompiled smaller widths or safe refilling if measured
tail waste warrants the extra scheduling logic. Even discarded computations
must be well-defined for terminal states.

Keep initial rollout scope to frozen finals. Changing learning evaluation speed
under a wall-clock budget can change which experiments a learner completes;
per-episode parity would not prove an unchanged learning experiment. Historical
scaffolds, currently running queues and their source identities stay frozen.

## How much could this save?

For B active lanes a serial-policy collector has approximately:

`batch time = batched environment transition + sum(policy transport + decode) + coordination`.

Batching amortizes JAX dispatch, action construction, host synchronization and
compiler/process setup. It does not remove the per-lane Python policy/JSON work;
the environment's arithmetic still has to cover the active states. Overlapping
policy requests might improve wall time but introduces CPU competition. A fully
JAX-native policy would remove more host barriers, but is outside this minimal
backend. There is no defensible numeric full-evaluator speedup yet.

Wall-clock reduction and compute saving must be reported separately: compare
panel makespan, aggregate CPU seconds and memory pressure for the **same 20
trajectories**, rather than single-episode latency or env-only steps/s. Finished
lanes and ignored padded work must not inflate useful-frames throughput.

Kangaroo needs a special warning: its pinned reset ignores its key and the
reviewed game has no random draws. Under deterministic policy/sticky 0/fixed
start, 20 seeds repeat the same trajectory. Existing versions already have a
one-trajectory exception. Do not expand that contract back to 20 merely to fill
a batch. Other stochastic games still merit 20 distinct native seeds.

## Smallest useful next qualification

This is a proposed follow-up, not an executed/reserved experiment.

- First use synthetic pure transitions and stateful policy fixtures to check
  lane isolation, exact key mapping, middle-of-repeat termination, inactive
  counters, per-lane timeouts and batch failure output. This answers correctness
  questions without game frames.
- Under a frozen diagnostic contract, compare identical 20-task workloads using
  (a) existing fresh-process scalar finals, (b) one persistent scalar JAX process
  with fresh policy processes, and (c) the batch backend. This separates process/
  JIT reuse from vectorization. B=2/4/8 can be follow-up candidates if B=20 loses;
  changing batch width must not change the 20 tasks or frame allowance.
- Start with a representative Frostbite policy and a large-observation
  Ms. Pac-Man policy. Reuse recorded diagnostic evidence for unchanged native
  features; reserve any new gameplay before execution through the authoritative
  installation registry. Bound frames, retain failures and compare actual public
  traces/actions/rewards plus full native final state for the tested prefixes.
- Report both cold panel makespan and synchronized warmed throughput, per-process
  and aggregate CPU time, peak process-tree RSS, host pressure/swap, observed PRI,
  policy latency tails and timeouts. Record other active native work and avoid
  mixing QoS/load changes into the implementation comparison. Include compilation
  and per-lane startup as separate measurements.
- Preserve the original aggregation: natural-only, bounded complete panel or
  legacy completed-episode mean as declared. For stochastic policies whose RNG
  is not reproducibly controlled by the original contract, distinguish simulator
  parity from unavailable exact policy-trajectory parity.

JAX timings must await real results; our needed NumPy conversion already does
that. Cold compilation and host transfer costs are material at small batches.
[JAX benchmarking guidance](https://docs.jax.dev/en/latest/benchmarking.html).

## Scope and evidence limitations

Source inspection and retained diagnostics support feasibility, not adoption.
No 20-environment benchmark was run, no source route was changed, no active run
was modified and no seed was allocated. Main's ledger receives a zero-consumption
analysis pointer. `EVIDENCE.json` records source/report hashes and immutable Git
locations so branch-local historical analyses can be retrieved without treating
their scope as a current qualification.
