# Essential run artifacts

Portable evidence exported **2026-10-13**, alongside the unchanged central-run
catalog snapshot of **2026-10-08**. This collection contains
76 runs, 65 verified frozen policy sets and
11 runs without a recorded frozen policy.
It includes completed, failed, cancelled and recorded active/unknown states;
these labels are snapshots, not live process checks.

[Machine-readable artifact index, exact policy hashes and original record checksums](../run-artifacts.json)
· [Exploratory selected cohort](../README.md).

Each run contains compact configuration, freeze/stop identity and complete available
final episode records. Failed-run episode files are preserved even when no aggregate
result was produced. Kangaroo's original reduced panel and Frostbite's retained
evaluation revisions are separate from their effective final panels. Missing fields
and episodes are not reconstructed. Frozen source bytes are checked before copying.

Raw conversations, full development histories, environments and runtime installations
remain local. Source paths are relative symbolic references. This package is a reading
and preservation surface, not a complete execution base or a new experiment.

The generator [export_run_artifacts.py](../../tools/export_run_artifacts.py) only writes
this directory and the artifact index. Existing run snapshots remain byte-identical;
changed evidence gets a new snapshot. Authored game/result pages and the catalog are
never overwritten. No game or policy is imported or executed.

| Run | Recorded state | Frozen source files |
| --- | --- | ---: |
| [jaxatari-donkeykong-a2-gpt6-sol-xhigh-20260929-01](jaxatari-donkeykong-a2-gpt6-sol-xhigh-20260929-01/README.md) | completed | 1 |
| [jaxatari-donkeykong-a2-gpt61-sol-xhigh-20261001-01](jaxatari-donkeykong-a2-gpt61-sol-xhigh-20261001-01/README.md) | completed | 1 |
| [jaxatari-donkeykong-a2-sol-xhigh-20260928-01](jaxatari-donkeykong-a2-sol-xhigh-20260928-01/README.md) | completed | 1 |
| [jaxatari-donkeykong-a3-sol61-xhigh-20261001-01](jaxatari-donkeykong-a3-sol61-xhigh-20261001-01/README.md) | completed | 1 |
| [jaxatari-donkeykong-a32-sol61-xhigh-20261006-01](jaxatari-donkeykong-a32-sol61-xhigh-20261006-01/README.md) | completed | 1 |
| [jaxatari-donkeykong-a32-sol61-xhigh-20261006-02](jaxatari-donkeykong-a32-sol61-xhigh-20261006-02/README.md) | completed | 1 |
| [jaxatari-donkeykong-a32-sol61-xhigh-20261006-03](jaxatari-donkeykong-a32-sol61-xhigh-20261006-03/README.md) | completed | 1 |
| [jaxatari-donkeykong-v4-sol-xhigh-20260928-01](jaxatari-donkeykong-v4-sol-xhigh-20260928-01/README.md) | completed | 1 |
| [jaxatari-donkeykong-v412-20m-gpt61-sol-xhigh-20261007-01](jaxatari-donkeykong-v412-20m-gpt61-sol-xhigh-20261007-01/README.md) | completed | 1 |
| [jaxatari-donkeykong-v412-gpt6-sol-xhigh-20260929-01](jaxatari-donkeykong-v412-gpt6-sol-xhigh-20260929-01/README.md) | completed | 1 |
| [jaxatari-donkeykong-v412-gpt61-sol-xhigh-20261001-01](jaxatari-donkeykong-v412-gpt61-sol-xhigh-20261001-01/README.md) | completed | 1 |
| [jaxatari-donkeykong-v412-sol-xhigh-20260928-01](jaxatari-donkeykong-v412-sol-xhigh-20260928-01/README.md) | completed | 1 |
| [jaxatari-donkeykong-v412-sol-xhigh-20261001-01](jaxatari-donkeykong-v412-sol-xhigh-20261001-01/README.md) | cancelled-by-user | 0 |
| [jaxatari-frostbite-a2-gpt61-sol-xhigh-20261001-01](jaxatari-frostbite-a2-gpt61-sol-xhigh-20261001-01/README.md) | completed | 1 |
| [jaxatari-frostbite-a2-sol-xhigh-20261001-01](jaxatari-frostbite-a2-sol-xhigh-20261001-01/README.md) | completed | 1 |
| [jaxatari-frostbite-a3-sol61-xhigh-20261002-01](jaxatari-frostbite-a3-sol61-xhigh-20261002-01/README.md) | completed | 1 |
| [jaxatari-frostbite-a31-sol61-xhigh-20261004-01](jaxatari-frostbite-a31-sol61-xhigh-20261004-01/README.md) | completed | 1 |
| [jaxatari-frostbite-a32-sol56-high-20261005-01](jaxatari-frostbite-a32-sol56-high-20261005-01/README.md) | completed | 1 |
| [jaxatari-frostbite-a32-sol61-xhigh-20261005-01](jaxatari-frostbite-a32-sol61-xhigh-20261005-01/README.md) | completed | 1 |
| [jaxatari-frostbite-baseline-a-sol-high-20260923-01](jaxatari-frostbite-baseline-a-sol-high-20260923-01/README.md) | completed | 1 |
| [jaxatari-frostbite-baseline-a2-sol-high-20260923-01](jaxatari-frostbite-baseline-a2-sol-high-20260923-01/README.md) | completed | 1 |
| [jaxatari-frostbite-v412-20m-gpt61-sol-xhigh-20261004-01](jaxatari-frostbite-v412-20m-gpt61-sol-xhigh-20261004-01/README.md) | cancelled_by_user | 0 |
| [jaxatari-frostbite-v412-20m-gpt61-sol-xhigh-20261005-01](jaxatari-frostbite-v412-20m-gpt61-sol-xhigh-20261005-01/README.md) | completed | 1 |
| [jaxatari-frostbite-v412-gpt61-sol-xhigh-20261001-01](jaxatari-frostbite-v412-gpt61-sol-xhigh-20261001-01/README.md) | completed | 1 |
| [jaxatari-frostbite-v412-gpt61-sol-xhigh-20261001-02](jaxatari-frostbite-v412-gpt61-sol-xhigh-20261001-02/README.md) | completed | 1 |
| [jaxatari-kangaroo-a2-gpt61-sol-xhigh-20261001-01](jaxatari-kangaroo-a2-gpt61-sol-xhigh-20261001-01/README.md) | completed | 1 |
| [jaxatari-kangaroo-a3-sol61-xhigh-20261001-01](jaxatari-kangaroo-a3-sol61-xhigh-20261001-01/README.md) | completed | 1 |
| [jaxatari-kangaroo-a31-sol61-xhigh-20261004-01](jaxatari-kangaroo-a31-sol61-xhigh-20261004-01/README.md) | completed | 1 |
| [jaxatari-kangaroo-a32-sol61-xhigh-20261005-01](jaxatari-kangaroo-a32-sol61-xhigh-20261005-01/README.md) | completed | 1 |
| [jaxatari-kangaroo-baseline-a2-sol-xhigh-20260923-01](jaxatari-kangaroo-baseline-a2-sol-xhigh-20260923-01/README.md) | failed | 0 |
| [jaxatari-kangaroo-baseline-a2-sol-xhigh-20260924-01](jaxatari-kangaroo-baseline-a2-sol-xhigh-20260924-01/README.md) | completed | 1 |
| [jaxatari-kangaroo-v412-20m-gpt61-sol-xhigh-20261004-01](jaxatari-kangaroo-v412-20m-gpt61-sol-xhigh-20261004-01/README.md) | cancelled_by_user | 0 |
| [jaxatari-kangaroo-v412-20m-gpt61-sol-xhigh-20261005-01](jaxatari-kangaroo-v412-20m-gpt61-sol-xhigh-20261005-01/README.md) | completed | 1 |
| [jaxatari-kangaroo-v412-gpt6-luna-max-20260930-01](jaxatari-kangaroo-v412-gpt6-luna-max-20260930-01/README.md) | completed | 1 |
| [jaxatari-kangaroo-v412-gpt6-sol-xhigh-20260930-01](jaxatari-kangaroo-v412-gpt6-sol-xhigh-20260930-01/README.md) | completed | 1 |
| [jaxatari-kangaroo-v412-gpt61-sol-xhigh-20261001-01](jaxatari-kangaroo-v412-gpt61-sol-xhigh-20261001-01/README.md) | completed | 1 |
| [jaxatari-kingkong-a2-gpt61-sol-xhigh-20261002-01](jaxatari-kingkong-a2-gpt61-sol-xhigh-20261002-01/README.md) | completed | 1 |
| [jaxatari-kingkong-a3-sol61-xhigh-20261004-01](jaxatari-kingkong-a3-sol61-xhigh-20261004-01/README.md) | completed | 1 |
| [jaxatari-kingkong-a32-sol61-xhigh-20261006-01](jaxatari-kingkong-a32-sol61-xhigh-20261006-01/README.md) | completed | 1 |
| [jaxatari-kingkong-a32-sol61-xhigh-20261006-02](jaxatari-kingkong-a32-sol61-xhigh-20261006-02/README.md) | completed | 1 |
| [jaxatari-kingkong-a32-sol61-xhigh-20261006-03](jaxatari-kingkong-a32-sol61-xhigh-20261006-03/README.md) | completed | 1 |
| [jaxatari-kingkong-baseline-a2-sol-xhigh-20260924-01](jaxatari-kingkong-baseline-a2-sol-xhigh-20260924-01/README.md) | completed | 1 |
| [jaxatari-kingkong-v4-sol-xhigh-20260924-01](jaxatari-kingkong-v4-sol-xhigh-20260924-01/README.md) | completed | 1 |
| [jaxatari-kingkong-v412-20m-gpt61-sol-xhigh-20261007-01](jaxatari-kingkong-v412-20m-gpt61-sol-xhigh-20261007-01/README.md) | completed | 1 |
| [jaxatari-kingkong-v412-gpt61-sol-xhigh-20261002-01](jaxatari-kingkong-v412-gpt61-sol-xhigh-20261002-01/README.md) | completed | 1 |
| [jaxatari-montezuma-v301-sol-xhigh-20260908-01](jaxatari-montezuma-v301-sol-xhigh-20260908-01/README.md) | failed | 1 |
| [jaxatari-mspacman-a2-gpt6-luna-max-20260930-01](jaxatari-mspacman-a2-gpt6-luna-max-20260930-01/README.md) | completed | 1 |
| [jaxatari-mspacman-a2-gpt61-sol-medium-20260930-01](jaxatari-mspacman-a2-gpt61-sol-medium-20260930-01/README.md) | failed | 0 |
| [jaxatari-mspacman-a2-gpt61-sol-medium-20260930-02](jaxatari-mspacman-a2-gpt61-sol-medium-20260930-02/README.md) | completed | 1 |
| [jaxatari-mspacman-a2-gpt61-sol-xhigh-20260930-01](jaxatari-mspacman-a2-gpt61-sol-xhigh-20260930-01/README.md) | failed | 0 |
| [jaxatari-mspacman-a2-gpt61-sol-xhigh-20260930-02](jaxatari-mspacman-a2-gpt61-sol-xhigh-20260930-02/README.md) | completed | 1 |
| [jaxatari-mspacman-a3-sol61-xhigh-20261002-01](jaxatari-mspacman-a3-sol61-xhigh-20261002-01/README.md) | completed | 1 |
| [jaxatari-mspacman-baseline-a-sol-xhigh-20260923-01](jaxatari-mspacman-baseline-a-sol-xhigh-20260923-01/README.md) | completed | 1 |
| [jaxatari-mspacman-baseline-a2-sol-xhigh-20260923-01](jaxatari-mspacman-baseline-a2-sol-xhigh-20260923-01/README.md) | failed | 0 |
| [jaxatari-mspacman-baseline-a2-sol-xhigh-20260924-01](jaxatari-mspacman-baseline-a2-sol-xhigh-20260924-01/README.md) | completed | 1 |
| [jaxatari-mspacman-opencode-v4-sol-xhigh-20260912-01](jaxatari-mspacman-opencode-v4-sol-xhigh-20260912-01/README.md) | completed | 1 |
| [jaxatari-mspacman-v301-sol-xhigh-20260908-01](jaxatari-mspacman-v301-sol-xhigh-20260908-01/README.md) | completed | 1 |
| [jaxatari-mspacman-v302-sol-xhigh-cont-20260908-02](jaxatari-mspacman-v302-sol-xhigh-cont-20260908-02/README.md) | completed | 1 |
| [jaxatari-mspacman-v412-20m-gpt61-sol-xhigh-20261007-01](jaxatari-mspacman-v412-20m-gpt61-sol-xhigh-20261007-01/README.md) | completed | 1 |
| [jaxatari-mspacman-v412-gpt6-luna-max-20260930-01](jaxatari-mspacman-v412-gpt6-luna-max-20260930-01/README.md) | learning | 0 |
| [jaxatari-mspacman-v412-gpt6-luna-max-20260930-02](jaxatari-mspacman-v412-gpt6-luna-max-20260930-02/README.md) | completed | 1 |
| [jaxatari-mspacman-v412-gpt6-sol-xhigh-20260930-01](jaxatari-mspacman-v412-gpt6-sol-xhigh-20260930-01/README.md) | completed | 1 |
| [jaxatari-mspacman-v412-gpt61-sol-medium-20260930-01](jaxatari-mspacman-v412-gpt61-sol-medium-20260930-01/README.md) | learning | 0 |
| [jaxatari-mspacman-v412-gpt61-sol-medium-20260930-02](jaxatari-mspacman-v412-gpt61-sol-medium-20260930-02/README.md) | completed | 1 |
| [jaxatari-mspacman-v412-gpt61-sol-xhigh-20260930-01](jaxatari-mspacman-v412-gpt61-sol-xhigh-20260930-01/README.md) | learning | 0 |
| [jaxatari-mspacman-v412-gpt61-sol-xhigh-20260930-02](jaxatari-mspacman-v412-gpt61-sol-xhigh-20260930-02/README.md) | completed | 1 |
| [jaxatari-seaquest-a2-gpt61-sol-xhigh-20261001-01](jaxatari-seaquest-a2-gpt61-sol-xhigh-20261001-01/README.md) | completed | 1 |
| [jaxatari-seaquest-a2-sol-xhigh-20261001-01](jaxatari-seaquest-a2-sol-xhigh-20261001-01/README.md) | completed | 1 |
| [jaxatari-seaquest-a3-sol61-xhigh-20261002-01](jaxatari-seaquest-a3-sol61-xhigh-20261002-01/README.md) | completed | 1 |
| [jaxatari-seaquest-a31-sol61-xhigh-20261004-01](jaxatari-seaquest-a31-sol61-xhigh-20261004-01/README.md) | completed | 1 |
| [jaxatari-seaquest-a32-sol56-xhigh-20261005-01](jaxatari-seaquest-a32-sol56-xhigh-20261005-01/README.md) | completed | 1 |
| [jaxatari-seaquest-a32-sol61-xhigh-20261005-01](jaxatari-seaquest-a32-sol61-xhigh-20261005-01/README.md) | completed | 1 |
| [jaxatari-seaquest-baseline-a2-sol-xhigh-20260923-01](jaxatari-seaquest-baseline-a2-sol-xhigh-20260923-01/README.md) | failed | 1 |
| [jaxatari-seaquest-v412-20m-gpt61-sol-xhigh-20261004-01](jaxatari-seaquest-v412-20m-gpt61-sol-xhigh-20261004-01/README.md) | cancelled_by_user | 0 |
| [jaxatari-seaquest-v412-20m-gpt61-sol-xhigh-20261005-01](jaxatari-seaquest-v412-20m-gpt61-sol-xhigh-20261005-01/README.md) | completed | 1 |
| [jaxatari-seaquest-v412-gpt61-sol-xhigh-20261001-01](jaxatari-seaquest-v412-gpt61-sol-xhigh-20261001-01/README.md) | completed | 1 |
