# Bounded custom learner qualification plan

Use the designated macOS Foundry installation and package
`custom-harness-qualification-20261115-r1` at
`74f23333288416a83f52bdc17afa62b35aecf33c`. First close account attribution and
complete the bounded transport probe. The framework guide's example is a
different recipe. Use the two committed inputs below.

## Account setup and access probe

Run the packaged sign-in entry point with the isolated SIWC environment.
Consent is an interactive operation in the account owner's browser, with a
three-minute callback window.

```sh
export FOUNDRY_SIWC_HOME="$HOME/.config/atari-policy-foundry/siwc"
package="$HOME/dev/atari_policy_foundry_mirror/.local/jaxatari/packages/custom-harness-qualification-20261115-r1"
"$FOUNDRY_SIWC_HOME/venv/bin/python" -B "$package/tools/siwc.py" sign-in
```

Check the intended account/workspace, included allowance and disabled credit
fallback in [ChatGPT Settings → Usage](https://chatgpt.com/settings/usage).
Once the account attribution requirement is met, from the topic checkout:

```sh
probe_home=$(mktemp -d /private/tmp/foundry-access-probe.XXXXXX)
"$FOUNDRY_SIWC_HOME/venv/bin/python" -I -B \
  research/jaxatari/coordination/custom-harness-qualification-20261115/access_probe.py \
  "$package" "$probe_home/evidence"
```

The probe queries the account catalog once with a ten-second deadline.
The inference exchange is limited to two 30-second requests within 60 seconds.
Each request is at most 16 KiB and received SSE at most 64 KiB, with up to 1 MiB
of private evidence. It validates the original returned tool call and continues
with a clearly synthetic result. It executes no shell command. The limits are
local, and interrupted attempts can have unknown provider usage.

## One Seaquest learner and one independent evaluation

- [Learning input](pilot-learning.json). Fresh capsule, `free` offer and one
  fixed Train start. 300 seconds, 16,000 native learning frames, 4,000-frame
  asynchronous tests and a 4,000-frame horizon-return objective. The route is
  SIWC Responses with `gpt-6.1-sol` on low reasoning. Limits are 20 attempted
  model requests, 256 KiB per serialized request, 64 KiB received SSE per
  attempt, 12 seconds and 16 KiB per shell call, and 8 MiB private transcript.
  The normal storage and telemetry checks apply before allocation.
- [Evaluation input](pilot-evaluation.json). Only after an accepted submission,
  verified freeze and at least one completed real policy test with accounted
  native frames, evaluate the same frozen policy on one freshly allocated start.
  Score horizon return over at most 4,000 action frames plus up to 30 startup
  no-ops. Use the same source package and unchanged scientific interpreter,
  packages, simulator and assets. Apply a five-minute evaluator interrupt
  deadline. The normal evaluator's owned episode-group cleanup applies on
  interrupt. The framework's internal per-episode timeout is 7,200 seconds.
- Use one new learning ID and one new evaluation ID through the shared run
  registry. Stop on access, isolation, transport, accounting, freeze or runtime
  failure. Keep any consumed claims and observed evidence. This pilot permits
  zero automatic retries or additional discoveries.
- Acceptance requires a completed provider tool continuation, successful
  isolation preflight, admitted real-game policy test, settled frame accounting,
  accepted policy submission, matching immutable artifact hash and a terminal
  held-out result. Report score, test/interaction frames, usage, request
  attempts, termination and evidence paths, including failure stages. There is
  no score threshold or condition comparison.

From the topic checkout, the common launchers bind the two receipts to the
immutable package and the scientific interpreter. Run the evaluation commands
only after verifying the learning acceptance conditions above.

```sh
installation="$HOME/dev/atari_policy_foundry_mirror"
scientific="$installation/.local/jaxatari/venv/bin/python"
qualification=research/jaxatari/coordination/custom-harness-qualification-20261115
tag=custom-harness-qualification-20261115-r1
learning_id=seaquest-custom-qualification-20261115-01
evaluation_id=seaquest-custom-qualification-eval-20261115-01

"$scientific" -B tools/run.py --package "$tag" start "$qualification/pilot-learning.json" \
  --run-id "$learning_id" --python "$scientific"

"$scientific" -B tools/evaluate.py --package "$tag" reserve "$qualification/pilot-evaluation.json" \
  --run "$installation/.runs/seaquest/$learning_id" --evaluation-id "$evaluation_id" --python "$scientific"
JAXATARI_INSTALLATION_ROOT="$installation" gtimeout --signal=INT 300s \
  "$scientific" -B "$package/tools/evaluate.py" execute "$installation/.runs/seaquest/$evaluation_id"
```

The full learning and evaluation recipe SHA-256 values are
`30eeae69ceb581ba67760e2ad4cb6d99c5c393bc04297695583838d6d5a04481` and
`3b3559d70112bf402ebdeb6b1c9ee6f5c7e83c088bb4b4921b8a288b95df89a1`.
