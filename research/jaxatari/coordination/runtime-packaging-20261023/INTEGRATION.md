# Root review and main integration — 23 October 2026

Implementation commits 1835a66c and 426119a3 adopted on main as 33b228a7
and 0a5a85b1. Root inspected package export/verification, source resolution,
reservation identity, installation context, dispatcher and source integration.
Six focused runtime-package tests independently passed before integration;
main tools/run_scaffold.py --list passed after integration. Existing targeted
agent evidence is retained in STEP1.md and STEP3_4.md, not rerun wholesale.

No blocking defect found within this scope. Production profile selection remains
open pending experiment-recipe design. No routing/pin/registry changes, model
calls, game frames or reservations. No production package activation. The real
example package is technical evidence only. Historical original runtimes retain
their own Git assumptions; shared Python compatibility is not universally proven.

Historical synthesis: maintained core packages need actual selected profile
assets and trusted context files, not historical Research trees. Four adapters
have no production consumers and were removed with test imports migrated.
Historical replay dependencies remain separate. See COMPATIBILITY.md for scope.

Next: agree onboarding edits with user before applying. Preserve concurrently
modified docs/CORE_CONSOLIDATION.md, docs/PAPER_SCAFFOLDS.md and
 docs/RESEARCH_ENVIRONMENT_ACCEPTANCE.md; these were already dirty at review start.
