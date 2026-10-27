# Asterix 20M selected-seed restart, 27 October 2026

User explicitly requested restarting the interrupted evaluation. This is one
new execution from frame zero on already-consumed selected strong seed 850019,
with unchanged frozen policy, original v2 sensor/runtime, repeat4/sticky0.25,
5,000,000 decisions / 20,000,000 native frames, and natural game-over early stop.
The prior failed attempt remains unchanged (22,746,500 at3,997,928frames).

The only policy-client behavior changes are operational:30-second response
budget and pause-aware waiting, which preserves the outstanding request across
observed host scheduling/sleep gaps. It does not resend actions or reset/replace
the policy. The original Seatbelt worker and action validation remain intact.
Fake-clock tests cover normal ready, genuine stall, monotonic-advancing pause,
and monotonic-excluding sleep. A real isolated reset/action check passed with
zero gameframes. All original runtime files still match the previous attempt.

The same episode must reproduce4,563,000 at800,000frames, and22,531,000 at
3,960,000frames, before continuing. These are score checkpoints, not resumable
native-state snapshots. They do not create fresh held-out evidence.

Canonical onboarding:main coordinates; only this local research installation
may execute; the shared authoritative registry is consulted and locked before
execution; no new seeds allocated. Shared evidence lives in.runs/, independent
of worktrees. No historical source files or production routes are edited.

Main had unrelated unresolved PROJECT_STATE/CONSUMED_PANELS conflicts during
reservation. They were resolved independently before evidence synchronization;
this restart did not edit or resolve them. Canonical pointers are now recorded.
