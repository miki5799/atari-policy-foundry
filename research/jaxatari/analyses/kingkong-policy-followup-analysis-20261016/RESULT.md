# Independent King Kong followup analysis

The retained two-case followup is internally consistent: **8192 charged, observed
and completed native frames**,0 uncertainty;2048 settled and checkpointed ledger
rows,2050 public-history rows and2054 completed public receipts. Both cases
finish at the declared4096-frame/1024-decision horizon; the existing protected
guards100001801/100001802 have no fold claims. No new game execution occurred
during analysis.

| Diagnosed start | Original policy | Fixed chronological replay | Difference | First differing action | First differing public observation |
| --- | ---: | ---: | ---: | ---: | ---: |
| A100001799 |450 |0 |450 |338 |340 |
| B100001800 |350 |50 |300 |354 |356 |

Action indices are zero based. Each pair has1024 decisions and the same public
prefix through the input to the first differing action. Comparators are exactly
prior case3 `replay-A` and case5 `replay-B`; no phase was chosen by its score.
The journal records20.455347s and15.241850s inside the original120s case bounds,
with no pending effect. Root/Host/Client/SQL/Journal totals agree; terminal receipts
record eight observed lifetimes and an empty known process group. These are
retained lifecycle records, not a new process-closure qualification.

Two avoidable analyzer assumptions failed before the final SQL confirmation.
Attempt01 on713483c used direct JSON parsing for compressed5eef receipts. The
separately authorized SQL-only attempt02 on5d541f5 corrected the exact PREFIX and
bounded zlib decoding, then incorrectly looked for reset/steps in `op` rather
than `method`. Both failures are preserved byte for byte in `evidence/`. Their
consequent reconciliation KeyErrors are analysis dependency failures and do not
indicate uncertain native gameplay costs. Before the final attempt the complete
selected public request/reply, history and receipt chain was reviewed statically
against5eef Git bytes; `SOURCE_SCHEMA_REVIEW.json` binds those sources.

Exactly one further separately authorized SQL/reconciliation-only attempt03 on
1b2596d passed. It binds the same16 raw inputs and inherits the seven successful
authority/case/journal/comparison/Registry stages from the exact Attempt01 hash.
This is a staged evidence assembly; no jointly passing whole-stage rerun is
claimed. Each attempt retained stable raw input bytes; all three together used
0 native frames,0 runtime/policy workers,0 models/auth and0 tests.

Registry bytes were hashed under the existing shared lock before and after the
first full analysis, both `ed06b6724174a379971af8a47f560ea874c12efcec50217e0f843e4c349db057`.
Neither targeted SQL attempt reread or parsed that Registry. Root's reported old
allocation fields (`state=reserved-unused`, `native_frames=0`,
`runtime_started=false`) are allocation snapshots, not terminal accounting.
Any later Root metadata CAS is a separate event; the terminal receipt remains
historically bound to ed06.

The result describes two deliberately reused development paths. The original
policy versus fixed reference-R actions is the intervention; differences in
actions and returns alone do not prove beneficial bomb adaptation or isolate a
mechanism. These runs happened at different times, so scheduling and operational
clocks limit causal interpretation. There is no fresh-start, independent-learner
or final superiority claim. No seed, policy, claim or original run was repeated.

`RESULT.json`, `RAW_INPUT_REFERENCES.json` and `evidence/attempt01..03.json` give
source and raw-file hashes. Only derived metadata is exported; original SQLite
files, trajectory payloads, private native checkpoints and authentication remain
outside this component evidence.
