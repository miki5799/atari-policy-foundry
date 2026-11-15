# Custom learner synthetic qualification — 15 November 2026

The custom learner passes the synthetic discovery, submission, freeze and
independent evaluation path. Live status at this checkpoint is pending account
consent and attribution. Provider inference requests, real game starts and
shared registry reservations each total zero.

## Source and checks

- Local, unpublished branch `work/custom-harness-20261115`. Main implementation
  `2b78f6432a71593587cbcc9d4385519a28320c21` builds on
  `23f02191ee980c9aecbeccce09d70f3ce8a495da`. The separate access and
  horizon-study proposals are at `dd7f177e`.
- The initial package's regular launcher resolves the recipes, but its
  isolated credential worker fails before authorization. The backend package
  eagerly imports the scientific runtime, which needs an installation context
  that the clean worker environment omits. Commit
  `74f23333288416a83f52bdc17afa62b35aecf33c` defers that import and adds a
  regression covering the isolated worker's actual entry point.
- Corrected immutable local tag `custom-harness-qualification-20261115-r1`
  contains 134 files (829,716 logical bytes), with manifest SHA-256
  `cbfac7997178b06b10311ad0a4de6e1f75067e981dc8882569c3ffbd1961da0e`. Packaged
  `tools/run.py inspect` and `export` resolve the bounded Seaquest input and
  produce the 12 expected capsule files. Packaged `tools/evaluate.py inspect`
  resolves the held-out evaluation input. The packaged sign-in entry point
  starts in the isolated Python environment, and the actual transport worker
  returns an authorization failure with a temporary unregistered account
  directory, before a provider connection is attempted.
- The first engineer ran the consolidation suite on the integrated
  implementation (38 discovered, 37 passed, one RSA test skipped,
  29.540 s). The original command and terminal result were checked in the
  local engineering session. It uses the designated macOS installation
  and existing Python 3.12.14, with native Seatbelt and fixture registries.
  The same command after the package fix discovers 39, with 38 passes and
  one RSA skip in 33.094 s. From `tests/consolidation`:

  ```sh
  PYTHONPATH=../../src:. /Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/venv/bin/python -B -m unittest discover
  ```

- On the separate pinned SIWC fixture environment, the original six account
  tests pass (0.228 s), including actual RSA signature verification and a
  simulated authorization browser on loopback. After the package fix this
  suite passes all seven tests (0.954 s). From the same test directory:

  ```sh
  PYTHONPATH=../../src:. /private/tmp/foundry-siwc-fixture.QsUJZc/venv/bin/python -B -m unittest test_siwc
  ```

  The pins are PyJWT 2.15.1, cryptography 50.0.2, cffi 2.1.1 and
  pycparser 3.12. The temporary environment can be rebuilt from the
  [requirements](../../../../src/jaxatari_harness/backends/custom/siwc-requirements.txt).
  The owner-only local setup environment is prepared separately and passes
  `pip check`.
- The last integration regression verifies that a one-second shell timeout
  prevents a delayed write during a synchronous policy test while all
  11 admitted synthetic frames settle. The broader scripted test exercises
  preserved reasoning/tool history, actual Seatbelt shell and public mailbox,
  accepted policy freeze and separate evaluation of the frozen source.

The clean package uses its own complete branch contract. At this checkpoint
local main is `dce3c480` and GitHub main is `8f1b19b3`. Their later changes
include removal of the classic probe, learner-facing text and journal ordering,
retired search/policy fields, and simplified telemetry guards. This qualification
uses the pinned package's `free` offer and `python-bundle` policy contract.
Compatibility with an implementation integrated into newer main remains open.

## Account attribution and remaining gates

OpenAI's open-source SIWC docs describe [direct OAuth inference and account-specific models](https://developers.openai.com/siwc/token-sharing-open-source/models-and-inference).
Their [Accounts and sessions – Tracking usage](https://developers.openai.com/siwc/token-sharing-open-source/profiles-and-sessions#tracking-usage)
section states that Plus shares one five-hour plan allowance across apps,
including private and open-source clients. Pro does not have that five-hour
limit. The [ChatGPT help page for plan sharing](https://help.openai.com/en/articles/20001542-using-your-chatgpt-plan-in-other-apps-and-sites)
identifies the included ChatGPT Work and Codex allowance and applicable credits.
The per-app usage settings distinguish allowance from credit fallback. The
actual registration's account or workspace, applicable limits, and credit
settings require separate confirmation.

The account owner completes browser consent for Atari Policy Foundry on the
intended account/workspace and checks that the app is enabled to use the
included allowance with credit fallback disabled in
[ChatGPT Settings → Usage](https://chatgpt.com/settings/usage). Record only the
nonsecret confirmation and any unresolved limit semantics. If those controls
cannot establish the required attribution, stop before inference.

After that gate, the [access probe](ACCESS_PROBE_PROPOSAL.md) uses at most two
bounded requests and a synthetic tool result to check transport continuity.
Scripted exchanges verify ordered continuation and immediate stop at a 429
usage-limit outcome with no retry.
The [real-game qualification plan](PILOT_PLAN.md) specifies one separate
learning and evaluation pair. Observed process cleanup covers the owned group
and observed descendants. The Seatbelt evidence protects the frozen bytes and
the closed broker boundary from the learner. Universal orphan-free execution,
live context capacity, and reliable policy production remain open. The
[horizon-choice protocol](../../studies/custom-harness-horizon/PROTOCOL.md) is
a proposal for a separate study.
