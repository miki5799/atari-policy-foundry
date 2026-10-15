# Bounded-return scoring consumer qualification

This isolated consumer revision starts at dashboard `5addebfe0c5a5819a8e354c8d78d14e10fc6beec`.
It implements the `CONSUMER_HANDOFF.json` from Foundry scoring revision
`0e7c8b3a382503daec9ab9a6e9d1966e4a71bdec`. The original dashboard checkout remains
at `501169d057a89eb8289541abf4b828c30782d510` and was not changed, restarted or deployed.

## Consumer behavior

- `server.scoring_stats` recognizes the full, exact
  `jaxatari-bounded-raw-return-v1` contract, including its four semantic fields.
  It retains the reported `scoring` object and `scoring_contract` independently
  of the dashboard's `scoring_validation` consistency decision. Unknown,
  missing or contradictory declarations fail closed, without legacy fallback.
- A primary value requires `scoring.status == complete`, the typed, distinct,
  predeclared panel, every denominator/count, eligible consistent episodes and
  a matching finite mean. Natural returns may finish before the horizon;
  horizon returns require both exact native-frame and decision bounds. A final
  natural partial decision is allowed. Technical errors and operative prefixes
  do not become complete returns. Explicit policy/runtime change flags reject
  a complete-primary claim. Reporting errors remain a separate dimension. A separately exposed `gameplay_score_eligible` allows the narrowly checked case of `state=failed` plus explicit reporting failure and a complete valid new-contract gameplay panel; `state` and lifecycle `successful` remain unchanged. Failed lifecycles without that evidence are not promoted.
- `primary_mean` and the new revision's compatibility `recorded_mean` are null
  when incomplete; `median` is also withheld from score fallback paths.
  `available_case_mean` / `available_case_median`, natural conditional means,
  original reported counts and excluded prefix/error evidence remain separate
  diagnostics. Development response records follow the same no-fallback gate.
- Episode and prefix records retain `scoring_contract`, `scoring_eligible`,
  `scoring_errors`, `bounded_return`, `observed_prefix_return`,
  `prefix_accounting_complete`, `prefix_scope`, reporting/cleanup/error fields
  and result-v1 execution/end/censor evidence. An additive
  `consumer_scoring_eligible` flag does not replace original producer evidence.
- Focus and Classic use the valid new primary mean for run scores, tables,
  comparisons and exported analysis charts. Historical records continue to use
  their labelled final median. The final distribution remains a distribution
  of valid episode returns, with its median as a secondary statistic. Failed
  prefixes appear in a separate diagnostic disclosure. New contract/panel
  identities separate comparison groups; mixed contracts do not create one
  global best-score tile when a new scoring revision is involved.

## Checks and reproduction

`test_result_contract.py` has nine passing checks, including a three-start
complete panel whose primary mean is 200 and median is 100; an incomplete
panel with a 9000 error prefix; malformed full-horizon/panel/revision/semantics
claims; preserved complete gameplay despite reporting failure; and historical
result-v1 behavior. `test_result_contract.js` checks Focus and Classic against
tempting incomplete mean/median/episode fallbacks, labels and comparison
eligibility. Existing relevant server, views, games, workspace and Classic
checks also pass; commands and final source hashes are in `checks.json`.

`check_scoring_pipeline.py` executes actual pinned *pure* source functions and
actual exporter whitelist/`prepare_run`, followed by dashboard adapters and the actual HTTP-free payload metadata scan:

1. Full natural-100 + horizon-500 panel: primary **300** throughout.
2. Natural-100 + failed-9000 prefix: primary **null** throughout; valid subset
   100, prefix 9000 and planned denominator 2 remain visible.
3. Same complete panel with a reporting error and `state=failed`: primary **300** remains valid through the actual metadata-summary scan; lifecycle `successful=false` and separate `gameplay_score_eligible=true` remain visible.

The driver verifies selected source bytes against Foundry `0e7c8b3` and
exporter `a6aee9f1b82dbda7f4f8477079aa277fc0b8625d` before import. `pipeline.json`
records exact hashes and outcomes. To reproduce, set paths to those pinned
checkouts and run:

```sh
python3 check_scoring_pipeline.py --scoring-repo "$SCORING_REPO" --exporter-repo "$EXPORTER_REPO" --output /tmp/scoring-pipeline.json
python3 -m unittest test_result_contract -v
node test_result_contract.js
```

The first temporary fixture attempt used a macOS `/var` alias while the exporter
requires resolved source paths. It stopped before reading/exporting a source
record. The driver now resolves the temporary source root; no exporter change
or retained-data retry was needed.

## Limits

All inputs are synthetic and temporary. There are zero simulator frames,
provider calls, learner starts, panel reservations, production UI changes or
historical snapshot rewrites. Existing server tests use isolated ephemeral
loopback fixtures, not the running dashboard. The pipeline check covers
exporter preparation/whitelisting and consumer adapters, not direct portable
artifact discovery, a production HTTP deployment or browser visual acceptance.
The consumer's consistency checks do not authenticate frozen code, policy,
runtime, capsule or ledger identity. This revision demonstrates plumbing for a
future scoring contract; it does not measure policy quality, a causal incentive
change, generalization or independent learner benefits.
