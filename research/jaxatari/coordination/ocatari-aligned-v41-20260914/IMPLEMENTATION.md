# v4.1-ocatari.1: public experiment instruments

14 September 2026. Branch `jaxatari-scaffold-v4.1-ocatari`, original base v4.2
`179d639`; this revision builds on `1d31ac3`. Historical v4.1 `f9a970f` is
unchanged. This is a parallel redesign, not a historical predecessor of v4.2.

## Research scope

The user explicitly keeps exact restore as a deliberate abstraction for branching
through simulated world models. The question concerns the potential of
counterexample-oriented experimentation with this capability supplied. Removing
restore or proving a no-restore variant is not a requirement of this v4.1.
An exact simulator is the supplied experimental substrate; this does not establish
performance with an imperfect learned model. Public observation access remains
fixed. Privileged diagnostic access and diagnostic-access ablations stay excluded.

## Implemented

The original preparation added multi-file Python policies, `make_policy()` or
`Policy()`, action names, immutable source capture and source-complete final freeze.
The shorter research brief permits changes to memory, models, planning and policy
architecture. MODEL.md and FRONTIERS.md remain optional.

This revision adds `instruments.py` and its on-demand `INSTRUMENTS.md` reference:

- Bounded public state search with a caller-supplied driver and predicate. Initial
  and last-step conditions are checked, and found policy memory is copied.
- Local SkillContract tests with explicit hypotheses, public success/violation
  predicates, horizons and downstream handoff checks. Results distinguish pass,
  fail and unknown; no death/survival heuristic is imposed.
- Paired policy branches, sequential natural-arrival comparisons and explicit
  action-sequence comparisons against a caller-chosen reference. Policy memory
  provenance is required; no silent reset or invented compatible memory.
- Public event indices with merged windows, repeated-tag counts, bounded scans,
  explicit continuation cursors, coverage metadata and on-demand raw windows.
- Compact report representations, JSON save/load and bounded UTF-8 detail pages.
  Large rows are not silently split or skipped. Original public history remains.
- Existing prediction tests now mark unreached horizons unknown without scoring
  shorter prefixes or calling custom measurements on them. Invalid declarations
  fail before execution. A compact report wrapper exposes paginated details.
- RUN.md explicitly asks for a falsifiable expectation and observable success
  criterion, and points to the instruments without forcing every reference into
  the starting context. The exporter now supplies 13 sanitized public files.

All helper callbacks run in the learner capsule over the same broker API.
The helpers contain no game controller, native-state access, life-counter oracle,
impact attribution, collision heuristic, successful route or learned mechanics.
They add no final-policy permissions. All executed branches remain charged.

## Evidence and interpretation

Policy tags and memory-provenance strings in local reports are caller declarations,
not verified source hashes. Preserve the sources alongside experiment records.
Final/sandboxed submissions retain their existing immutable source guarantees.

Exact repeated branches are not independent arrivals. Caller-generated arrivals
and whole episodes test whether local findings transfer. Local returns may cover
unequal durations; comparison tools do not automatically promote a candidate.
Callback or execution exceptions propagate and leave executed history in the
broker; they are not converted into scientific failures or automatic passes.

Saved reports contain public history references, not serialized emulator state.
The broker's histories/checkpoints are live-run resources. Save selected raw
public evidence for longer-lived use. Byte bounds are explicit output controls,
not a measured token or gameplay improvement.

## Deliberate limits

JAX observations remain dictionaries; old OCAtari attribute-based policies need
an adapter. Packed policy source remains at most 200 KB and 128 Python files,
with standard-library/local Python only. Existing multi-file freeze validation,
OS isolation and single-file continuation inheritance remain unchanged.

No automatic scientifically ranked case selection, executable counterexample
regression service, capability portfolio or new strategic exploration system is
implemented. These remain in [IDEENKATALOG.md](IDEENKATALOG.md). Public event
indexing is distinct from ranking scientific importance or proving causation.

Native controls, sensors, manuals, protected folds, 20 final episodes, 7200s/1M
budget and STOP semantics remain fixed. The five existing game profiles export;
the later Seaquest binding and OpenCode/storage-retention changes are not ported.
Historical mixed completed-record return aggregation is unchanged; separate
natural episodes and guard censors when reporting scores and HNS.

## Verification and navigation

[verification.json](verification.json) records the current checks; the original
76-test preparation snapshot remains at
[verification-core.json](verification-core.json).
The new tests use the actual public broker/history protocol with toy dynamics,
not Atari games. No learner, game frame, final panel or performance claim.

[Tool reference](INSTRUMENTS.md) ·
[Adoption assessment](OCATARI_UEBERNAHMEN.md) ·
[Research assessment](FORSCHUNGSFRAGE.md).
