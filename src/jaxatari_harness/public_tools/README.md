# Public learner tools

The v4.1.3 `discovery` module keeps its declared utility/cost selection with
pairwise disagreement, novelty and the selected-group discount. Its bounded
`explore` uses caller-supplied drivers, public descriptors and persisted coverage.
The independent v4.1.4 `hypotheses` module forecasts before continuation, evaluates
intervals and rankings, and uses actual optional decision callbacks for regret.
A profile must expose its chosen modules explicitly; v4.1.4 does not select the
v4.1.3 heuristic by inheritance.

Bind the public client to the learner capsule:

```python
from jaxatari_harness.public_tools import Environment, MailboxClient
from jaxatari_harness.public_tools import discovery, hypotheses, repair

client = MailboxClient(capsule_path)
with Environment(client) as env:
    env.reset(0)
    # Pass env to the chosen profile's public tools.
```

`Environment` accepts a client with `request(method=None, *, op="experiment",
**data)` and `local_path(value)`. `MailboxClient` implements the historical
sequential request/envelope protocol and confines paths to its explicit capsule.
For direct integration, its optional `transport` receives the request dictionary
and returns the existing `{ok, result}` or `{ok, error}` envelope.
`status(client)`, `limits(client)` and
`submit_evaluation(..., client=client, seeds=...)` use the same explicit binding.
Checkpoint and evaluation handles retain their originating client.

All simulation, native frames, history, checkpoints, budgets and source execution
remain broker-owned. Callbacks execute in the learner. This package requires the
standard-library-only shared `policies.policy_bundle` module for source capture;
a standalone export must provide that dependency or adapt the imports. The
current source-faithful capsule exports are untouched by this port.

`PROVENANCE.json` records exact source pins, byte hashes, adaptations and scope of
verification. The four algorithm modules preserve the original AST after import
and explicit source-path-binding normalization. Historical tests remain dated
source evidence; three focused current checks cover the changed integration.
