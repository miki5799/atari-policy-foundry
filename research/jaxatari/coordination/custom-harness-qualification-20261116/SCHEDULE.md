# Qualification schedule

The adjusted Seaquest free interaction learner has an immediate one-shot launch
on 16 November 2026, replacing the 17 November 08:00 calendar trigger. The
controller uses a committed copy of the 512 KiB recipe, the pinned package and
the installation interpreter. It holds the original study scheduler lock and
records a single launch attempt before it calls the shared allocator.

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

The immediate job label is `local.atari-foundry.custom-qualification-now-20261116`.
Its snapshot, attempt receipt and logs are under the installation's
`.runs/_studies/custom-qualification-20261117/` directory, shared with the
superseded calendar schedule to enforce one attempt. The original study
scheduler and its prior retry windows remain disabled.
