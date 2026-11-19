# Custom learner access probe — 15 November 2026

The account owner completed Sign in with ChatGPT for Atari Policy Foundry and
confirmed that the app uses the intended included allowance with credit
fallback disabled. This is account-owner confirmation from the usage settings.
The probe reports provider token counts and has no independent billing
receipt. [OpenAI’s open-source SIWC usage documentation](https://developers.openai.com/siwc/token-sharing-open-source/profiles-and-sessions#tracking-usage)
describes the shared five-hour plan allowance for Plus.

## Provider exchange

The account owner ran the [bounded probe](PILOT_PLAN.md#account-setup-and-access-probe)
on the designated local installation using `gpt-6.1-sol` at low reasoning and
immutable tag `custom-harness-qualification-20261115-r1`. Source commit
`74f23333288416a83f52bdc17afa62b35aecf33c`, manifest SHA-256
`cbfac7997178b06b10311ad0a4de6e1f75067e981dc8882569c3ffbd1961da0e`.
Both attempts report HTTP 200 and a completed Responses stream.

| Attempt | Input tokens | Output tokens | Total tokens | Request bytes | SSE bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 182 | 34 | 216 | 819 | 13,292 |
| 2 | 243 | 11 | 254 | 1,234 | 11,613 |

Both attempts report zero cached input and reasoning output tokens. Total
reported usage is 470 tokens. Offline verification of the observed stream
confirms that the second request carries the original ordered output items and
the synthetic result paired to the returned tool call ID. The second response
returns the expected acknowledgment and requests no further tool. The probe
executes no learner shell command, allocates no seeds, and starts no game.

The raw transcript remains private in the local temporary probe directory
`/private/tmp/foundry-access-probe.MWOoh9/evidence/`. Its size is 36,172 bytes
and its SHA-256 is
`8e3ea2f63c1e39fa0bd409e88ed6d517ad982ef09c8ebb47247890a5b67add0c`.
Only these nonsecret projections and the evidence fingerprint are recorded here.
The result qualifies this two-request exchange. Real tool execution, capsule
isolation, context capacity and game-policy production require game evidence.
