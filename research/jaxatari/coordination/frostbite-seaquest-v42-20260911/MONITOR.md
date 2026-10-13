# Frostbite and Seaquest v4.2 — observation handoff

This is coordinator-only operational context, not a discovery capsule.
The user explicitly requested two fresh v4.2 runs and a NEW task for scheduled
observations. All future scheduled reports belong to that task; do not send
results back to the originating Ms. Pac-Man task. The user will transfer them.

Read canonical main PROJECT_STATE.md and consumption ledger for onboarding.
The live launch registry is:
/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/coordination/frostbite-seaquest-v42-20260911/launch.json
Its state starts as preparing. The launch coordinator owns all source work,
reservations, preflights and starting the two supervisors. The observer must
never launch a learner, alter source/capsules, send gameplay hints, rerun games,
repair a failed result or reopen earlier experiments.

After state learning, run each record_directory/monitor.py --report with the
shared Python from that run's worktree. Read compact snapshots/status first;
inspect only relevant recent public learner artifacts when useful. Distinguish
candidate development scores, protected folds, selected hash and final scores.
Decision guards/timeouts are censored; NEVER report their returns as natural
complete-episode means. The original v4 final summary can include guard records
in completed_returns_mean: derive natural-only statistics from episode outcomes
and retain a separate guarded/censored summary. Do not silently fix evaluator
semantics after launch. Never interpret a stale evaluating status as a live process.

Scheduled observation every five minutes, quiet while unchanged or non-actionable.
Notify only on meaningful capabilities/results, terminal completion, failures or
required user action. This task is the sole report destination. A heartbeat is
the intended mechanism, not a standalone cron task. Launch coordinator will
configure it once the new task id is ready; do not create a duplicate heartbeat.

At each terminal result preserve raw records, failures and original STOP outcome.
Audit policy/runtime freeze, all final episode records and actual CLI usage; use
the already retained v4.2 archive.py patterns as reference, not blindly hardcoded
Ms. Pac-Man seed ranges or game-specific claims. Archive on each appropriate run
branch, then update canonical main through the existing coordination-main-v42
worktree. Handle one commit/write sequence at a time and preserve unrelated work.
Do not commit from an outdated new-task checkout onto main. No additional game
frames or discovery calls for archival. If genuinely blocked, report what remains.
Pause this heartbeat after BOTH runs have been archived (or terminal failures
preserved). Final results and report links go only to this new observation task.

User reporting preference, 11 September 2026: accompany every reported score with
HNS percent = 100 * (score - random)/(human - random). Frostbite: random 65.2,
human 4334.7; Seaquest: random 68.4, human 42054.7. Source: Google DeepMind
https://github.com/google-deepmind/dqn_zoo/blob/master/dqn_zoo/atari_data.py .
This is an original-Atari reference scale, not equal JAX/ALE conditions. Keep
censored scores/HNS separate. Seaquest is archived at b665953f5edd20942328d25766b0b35c9fbbfe98;
continue observation and terminal archival for Frostbite only.

Terminal update: both runs are archived. Frostbite 2f9aa025ce638a9378c774a3ac1be6ae4595d5ed;
Seaquest b665953f5edd20942328d25766b0b35c9fbbfe98. Both 20-seed final panels
were consumed with all episodes natural and zero final errors/censors.
Pause the existing heartbeat; no automatic restart or further game execution.

Closure verified: existing heartbeat ms-pac-man-v4-2-beobachten is PAUSED.
Live registry marks both runs archived. No further scheduled observation required.
