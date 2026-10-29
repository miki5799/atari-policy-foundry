# Public learner tools

Profiles expose instruments, repair cases and active hypothesis tests. The
hypothesis tools forecast before continuation, evaluate intervals and rankings,
and use optional decision callbacks to report local regret.

```python
from jaxatari_harness.public_tools import Environment, MailboxClient
from jaxatari_harness.public_tools import hypotheses, instruments, repair

client = MailboxClient(capsule_path)
with Environment(client) as env:
    env.reset(0)
```

`Environment` binds requests and source paths to its learner capsule. Checkpoint
and evaluation handles retain their originating client. The broker owns
simulation, frame accounting, history, checkpoints and budgets; callbacks execute
in the learner. Source capture uses `policies.policy_bundle`.
