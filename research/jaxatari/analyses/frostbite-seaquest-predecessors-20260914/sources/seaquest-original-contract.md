# Seaquest JAXAtari fresh learning run 01

One independent-context coding-agent run, starting from no inherited policy.
The user's current model configuration is retained: GPT-6 Astra, high reasoning.
Maximum learning wall time: two hours from the recorded launch; at most one
million native frames, including clone probes. Preparation is excluded. Agent
may finish early with an evidence-based reason; actual time/work are reported.
This is a first capability experiment, not a controlled replicated comparison.

## Regime

CPU, Python 3.12.13, JAX/jaxlib 0.11.1, pinned upstream c805a3db961c9d1a503af5791b320965d337b02c.
The narrow existing local asset shim is retained with replacement sprites.
No RGB is sent to the learner or policy. Public active object boxes plus exact
upstream public HUD scalars (oxygen, score, lives, collected divers), and decision
count. No internal timers, RNG, difficulty, flags or native state are exposed.
Orientation is uniformly null due to upstream public-helper inconsistencies.
HUD geometry is synthetic and explicitly declared. This sensor is JAX-specific;
it has not been demonstrated equivalent to OCAtari or screen-extracted HUD data.

Four native frames per action, sticky probability 0.25 independently on every
native frame, reward sum without clipping, native game-over, no automatic or
life-loss reset. Separate game/sticky PRNG streams. Learning clone restores both
streams, previous action and episode counters exactly; total work never rewinds.
Opaque handles are available only through the trusted broker. Probe branches
contain action sequences; they do not rewind or validate policy memory. A policy
repair must be tested from reset. Death/recent checkpoints stay available until
the next development evaluation starts.

Development uses seeds 0..7, at most two per request and 27,000 decisions per
episode. The separate 20-seed panel is in coordinator-only run-reservation.json.
Final evaluation starts only after learner termination and source/runtime freeze.
Each final episode has fresh policy memory, no clone interface, natural game-over
or a 200,000-decision guard, plus a 7,200-second operational timeout. Two CPU
workers run final episodes. Evaluation may outlast the learning phase. Every
failure, timeout and guard truncation remains visible; no replacement seeds.

## Information boundary and limits

The exported capsule contains only AGENTS.md, RUN.md and mailbox client lab.py.
The learner sees no coordinator history, previous policy or validation outcome.
Native Codex permission profile denies filesystem reads by default and permits
only its explicit capsule and minimal tool/system paths; temporary directories
are additionally denied by recursive patterns. Tool networking is disabled.
Automatic global/project instruction injection is disabled; the fresh prompt
explicitly reads the capsule. Built-in model knowledge cannot be removed.
The Codex transport itself uses the existing account to contact the model.

Candidate Python executes in a separate deny-default macOS Seatbelt process,
with stdlib imports only, no source/repository/site-packages access, no writes,
network or child processes. Observations and action responses are validated.
Per-action timeout: two seconds. RSS 512 MiB is checked between requests, not a
hard allocation cap. This is a tested practical boundary, not a proof against
all OS vulnerabilities or side channels.

The runtime freeze covers upstream tracked source, local runtime Python files,
assets, interpreter bytes and installed package metadata. It does not hash every
dependency file or the entire operating system. Do not change those runtime files
while a run is active. A mismatch refuses evaluation or invalidates its result.

## Operation and evidence

Implementation: learning_supervisor.py, learning_broker.py, learning_runtime.py,
policy_process.py and policy_worker.py. Supervisor owns deadlines, frame budget,
private candidate archive, policy freeze, final evaluation and result statistics.
Learning errors retain their full prior frame reservation conservatively.
Infrastructure evidence includes 392 runtime diagnostic frames and 224 broker
end-to-end frames on the reusable diagnostic seed 20260907, separate from all
learning and held-out seeds. Failed launch/sandbox attempts are retained.

Private live artifacts (ignored, local only):
`.local/jaxatari/learning/seaquest-fresh-01/` under this repository.
Read status.json for actual state; learner-events.jsonl and training-events.jsonl
for progress; frozen/ for the selected policy and identity; evaluation/ and
result.json for final outcomes. The capsule lives at
`.local/jaxatari/capsules/seaquest-fresh-01/`.

Main's panel ledger reserves this run before any development or final execution.
After completion, archive a curated outcome and policy on jaxatari and update
main's coordination/consumption records. The detached supervisor writes files;
it does not commit Git history automatically. Do not present the launch record
as a completed learning result or a reproduction of the ALE scores.
