# Frostbite evaluation fully stopped — 5 October 2026

User requested complete evaluation termination, completed run status and a comment
attributing the hang to JAXAtari. Seven exact owned processes (wrapper, supervisor,
awake worker, two episodes and their policy workers) stopped via SIGKILL after
pausing dispatch. All owned processes verified absent; launchd job removed.
No restart. Two running seeds100001461/462 retained as user-cancelled censors,
with last persisted checkpoints. Seeds100001463/464 never started.
Eight natural completed episodes, nine censored episodes and one separate policy
failure preserved.18 episode records from20 originally reserved seeds.

Run status/lifecycle completed by explicit user acceptance; final_panel_incomplete
remains true. Dashboard API verified completed and shows the JAXAtari error note.
Partial results remain excluded from successful complete-panel comparisons. The
known pinned-upstream c805a3d Frostbite igloo-entry/bear-collision deadlock was
established by earlier replay/intervention evidence, not newly profiled here.
The separate policy timeout is not attributed to that environment defect.
Full-panel aggregate contains only original observed episode records. No new
frames, no fabricated missing episodes, no policy/runtime modifications; all20
original reserved seeds remain consumed/quarantined. Prior cancellation/failure
records retained. Exact process and prior status evidence: record.json.
