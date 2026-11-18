# Custom counterpart to the first S1 learner

One fresh Seaquest free-interaction learner uses the same resolved scientific
contract as `s1-b1-seaquest-free-20261116-a02`: gpt-6.1-sol xhigh,
synchronous tests with learner-chosen horizons, trajectory feedback,
episode-return objective, the same Train and protected Validation panels,
7,200 seconds and 1,000,000 native learning frames. The frozen policy,
transcript and findings from the S1 run are coordinator evidence and never
enter the new capsule.

The custom backend uses the pinned `custom-harness-qualification-20261115-r1`
package, included account allowance and its own stateless conversation and
shell. The custom limits are 128 requests, 1 MiB per request, 2 MiB per streamed
response, 120 seconds and 48 KiB per shell call, and a 128 MiB transcript.
These constraints can end learning before either shared budget binds. This is
one system-to-system counterpart. No automatic retry or evaluation.

The native job writes `usage.json` beside its launch receipt after learner exit.
It sums provider-reported input, cached input and output, with uncached input
derived where both counts are known and reasoning listed as an output subset.
Missing fields and unpriced attempts are counted. The API-equivalent uses
[OpenAI standard pricing](https://developers.openai.com/api/docs/models/gpt-6.1-sol)
as of 16 November 2026, including the per-request adjustment above 272,000 input
tokens. Missing cache hit counts yield a price interval for otherwise priced
attempts. Cache-write charges are excluded because the transport does not
report cache writes. This estimate does not measure subscription charges.
