# v4.1-ocatari.2: minimal public instruments

Branch `jaxatari-scaffold-v4.1-ocatari`, based on v4.2 `179d639`.
This revision simplifies `f82ed4b`; historical v4.1 `f9a970f` is unchanged.

## Scope and implementation

Exact restore remains a deliberately supplied abstraction for experimenting
through simulated world models. Privileged diagnosis remains excluded.

- Modular Python policies, make_policy()/Policy(), action names and immutable
  source-complete freeze remain implemented. The bundle collector is 140 lines;
  its source validation and final sandbox protect the actual evaluation boundary.
- Public state search, local success/violation tests with handoffs, paired policy
  and action comparisons, merged event windows and bounded evidence pages remain.
- Contracts and test context use dictionaries. Multiple natural arrivals use an
  ordinary loop over the same comparison. Prediction tests use Environment's
  existing API, with unknown outcomes for unreached horizons.
- One four-line Report class keeps printing compact while behaving as a normal
  JSON dict. Standard JSON/file operations replace custom save/load/hash methods.
  Page and history_page share one bounded reader; no skipped oversized records.
- Four dataclasses, the EventIndex subclass and duplicate Environment/prediction/
  arrival wrappers were removed. There is no compatibility layer for the unused
  .1 convenience API; [INSTRUMENTS.md](INSTRUMENTS.md) documents .2.

The instrument module shrank from 441 to 211 lines; its focused tests from 283
lines/21 methods to 145 lines/8 methods. The reference shrank from 177 to 101 lines.
This is structural simplification, not relocating implementation into other files.
Eight tests cover search boundaries, contract outcomes, memory/accounting in
paired arrivals, action comparisons, incomplete predictions, event evidence,
scan continuation and byte-bounded pages. Existing budget, isolation, protocol,
fold and source-freeze tests remain. Tests and coordinator evidence are not exported.

## Experimental limits

Callers supply public predicates, compatible policy memory and provenance.
Provenance is a declaration, not a source verifier. Exact replays are not new
independent arrivals; local returns can cover different durations. Complete
policies still require whole-episode evaluation. Errors preserve executed broker
history and propagate; they do not become scientific failures or automatic passes.
Saved history references expire with the broker; retain selected raw public rows
for durable evidence. Byte bounds do not establish measured token savings.

The fresh capsule still has 13 files, with the instrument reference read on demand.
Controls, sensors, manuals, 7200s/1M budget, protected folds, 20 final episodes,
STOP and final policy sandbox remain unchanged. Policies remain limited to 200 KB,
128 Python files and standard-library/local modules. Later Seaquest and OpenCode/
storage bindings are not ported. Separate natural returns from guard censors and
report Atari scores with HNS. Automatic scientific case ranking and regression
remain [catalogue ideas](IDEENKATALOG.md).

[Current verification](verification.json) records tests and source identity.
Earlier evidence retains its original scope: `f82ed4b` for the 97-test .1 revision
and [the original core snapshot](verification-core.json).
No learner, game frames, new panel or performance claim belongs to this refactor.
