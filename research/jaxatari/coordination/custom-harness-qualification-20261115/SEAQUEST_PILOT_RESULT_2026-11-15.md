# Custom learner Seaquest pilot — 15 November 2026

The single authorized learner reaches live Seaquest interaction through the
sandbox and broker. Its fifth model exchange reaches the 64 KiB SSE receive
limit before a terminal response. The run records `completed_with_limitations`
and `no_evaluable_policy`. It ends without an accepted submission or frozen
policy, so the held-out evaluation gate remains unmet.

## Execution identity

- Run: `.runs/seaquest/seaquest-custom-qualification-20261115-01`.
  The shared registry retains the learning claim. The planned evaluation
  ID remains unclaimed.
- Package: `custom-harness-qualification-20261115-r1`, source
  `74f23333288416a83f52bdc17afa62b35aecf33c`, manifest SHA-256
  `cbfac7997178b06b10311ad0a4de6e1f75067e981dc8882569c3ffbd1961da0e`.
- [Grouped learning input](pilot-learning.json) SHA-256
  `30eeae69ceb581ba67760e2ad4cb6d99c5c393bc04297695583838d6d5a04481`.
  Recompilation reproduces the stored resolved recipe and its hash
  `adc53bde26c26e001fb7ad5f547a49b84cef70933947409ee75f642b6a8e163d`,
  which matches the reservation and registry. All 12 original capsule assets
  match their manifest.
- Simulator: clean `c805a3db961c9d1a503af5791b320965d337b02c`. Scientific
  Python 3.12.14 SHA-256
  `30b2a6bf9706029b609327ca5db722cd458239df96efc87e1f8e37beed49db2e`.
  Recorded runtime identity digest
  `75f35778c9a7181a2acc5f622bde912078744e990495593ec3a2900471ae6b74`.

## Observed learning and stop

The [pilot plan](PILOT_PLAN.md) supplies one fixed Train start, the `free`
offer, 4,000-frame asynchronous tests and a 4,000-frame horizon-return
objective. The run uses SIWC Responses with `gpt-6.1-sol`, low reasoning,
and ends after approximately 41.7 seconds of its 300-second learning
budget. The account owner confirms the included allowance with disabled
credit fallback in the [access probe record](ACCESS_PROBE_RESULT_2026-11-15.md).

Seatbelt preflight passes its protected-file and network checks. Four
completed provider streams lead to four sandboxed shell calls, all with
exit code 0 and closure receipts. The private transcript verifies that all
four exact tool results and original output items reach their next request.
The broker records 147 allowed experiment effects (2 opens, 2 resets,
141 step calls and 2 closes). All 143 ledger reservations settle. Charged,
completed, observed and independently summed public history agree at 622
native frames. The policy-test table has zero results. The broker has no
closure or telemetry error. The command session exits and a targeted
post-run host check finds zero processes matching this run or its transport
worker. The cleanup claim covers the owned groups and observed descendants.

| Model attempt | Request bytes | Received SSE bytes | Input tokens | Output tokens | Total tokens |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 958 | 13,425 | 202 | 33 | 235 |
| 2 | 4,545 | 14,059 | 1,042 | 34 | 1,076 |
| 3 | 15,796 | 20,170 | 3,449 | 56 | 3,505 |
| 4 | 18,352 | 38,675 | 4,324 | 118 | 4,442 |
| 5 | 30,554 | 65,536 | unknown | unknown | unknown |

Attempts 1–4 report 9,258 tokens in total, including 28 reasoning output
tokens within attempt 4. Attempt 5 has HTTP 200 and no terminal usage
event. Its retained 65,536 bytes contain 218 complete function-argument
delta events. These events occupy 54,854 wire bytes and carry 640
decoded argument bytes. The 54,214 bytes of framing, JSON metadata and
encoding within those events account for 82.7% of the entire receive
limit. Other complete events account for 10,632 bytes and the next
partial delta for 50 bytes. The stream contains no argument-done or
response-terminal event, so the next command is never executed. The
completed response size and usage remain unknown.

Evidence stays under the run directory. The private transcript is 354,824
bytes with SHA-256
`406877a7916d1508934cc1b9c505321112a8fdd196716c4847415061835a6acd`.
Frame accounting is checked independently from `budget-ledger.sqlite`
and `public-history.sqlite`. Closure and terminal status are recorded in
`private/telemetry-v2/events.jsonl`, `private/learner-status.json`,
`private/result.json` and `terminal-report.json`.

## Qualification boundary

The attempt provides live evidence for multi-turn continuation, sandboxed
tool delivery, real interaction and settled accounting. Async policy testing,
successful submission, freeze and held-out scoring remain unqualified on the
live custom path. This is a technical result with no policy score or
condition comparison.

A separately authorized follow-up could use a new run ID and change only
the pilot's receive cap to the existing backend default of 512 KiB. Keep the
same model, 20-request ceiling, 300-second learning budget, 16,000 native
learning frames, transcript bound and gated evaluation. The captured prefix
supports raising the cap as a targeted change. It does not establish that the
default completes a longer stream or a full run. No follow-up is allocated
by this record.
