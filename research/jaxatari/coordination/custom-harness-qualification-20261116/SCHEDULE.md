# Qualification schedule

The adjusted Seaquest free interaction learner has a single launch window,
17 November 2026 from 08:00 to 08:15 Europe/Berlin. A native macOS LaunchAgent
triggers at 08:00. Keep the Mac awake and the user logged in for this window.
If the window is missed, the learner stays pending. The controller uses a
committed copy of the 512 KiB recipe, the pinned package and the installation
interpreter. It holds the original study scheduler lock and records a single
launch attempt before it calls the shared allocator.

1. Review the learner's tool continuation, async Train test and returned
   result, frame ledger, accepted submission and freeze against
   [QUALIFICATION.md](QUALIFICATION.md). When these pass, run the specified
   fresh held-out evaluation of that frozen policy.
2. A passing evaluation opens the synchronous trajectory check, followed
   by the scalar check under the same gates. Stop on the first failure and
   preserve the evidence. These later steps require review of the preceding
   artifacts before launch.
3. Review the outcome before planning a research batch or re-enabling S1.
   S1 retains its one frozen Seaquest policy and pending evaluation. S2
   remains behind S1 in the original plan.

The job label is `local.atari-foundry.custom-qualification-20261117`.
Its snapshot, attempt receipt and logs are under the installation's
`.runs/_studies/custom-qualification-20261117/`. The original study
scheduler and its prior retry windows remain disabled.
