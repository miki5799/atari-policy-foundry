# Custom learner account-access probe

Proposed, 15 November 2026. This document authorizes no sign-in or provider call.
It makes the next access check reviewable after the implementation is committed
and its synthetic checks pass. It is a component qualification, not policy
learning, game evaluation, or evidence of a scientific effect.

## Gate 1: account attribution

Use the separate local SIWC setup to register Atari Policy Foundry with the
user's intended account/workspace. The user reviews the browser consent and
ChatGPT usage controls. Confirm that this route uses the existing allowance the
user means by Codex usage. The documented fact that SIWC uses a ChatGPT plan does
not by itself prove identity with a particular Codex quota bucket. If the UI or
service evidence cannot establish the requirement, keep this gate unresolved;
do not silently reinterpret it or dispatch inference to discover a different
billing route. No Platform API key, alternate provider, account substitution,
credit purchase, or quota reset is permitted.

Retain only a short nonsecret account-attribution conclusion and its limits in
the qualification record. Do not publish screenshots containing account details,
tokens, email addresses, or copied credential files.

## Gate 2: bounded protocol exchange

After a separate explicit mandate and gate 1 acceptance:

- Use one committed immutable implementation on the designated local machine.
- Read the account-specific model catalog once. Request `gpt-6.1-sol` with
  `reasoning: low` only if that exact model is available; otherwise stop and
  report the incompatibility without substitution.
- Make at most two inference requests, with no automatic retries: at most
  30 seconds and 64 KiB received SSE per request, and 60 seconds total for the
  exchange. Keep the probe request history below 16 KiB and private evidence
  below 1 MiB. These are local limits, not provider-enforced token/billing caps;
  a canceled request can have unreported usage.
- First request: ask for one call to the production namespaced `capsule_shell`
  tool to print a fixed probe marker. Validate the complete terminal response
  with the production parser. Execute no returned command.
- Append that response's original ordered items and a clearly synthetic tool
  result containing the fixed marker, using the actual returned call ID.
  Make one continuation request asking for a short completion acknowledgment.
  Require a completed assistant response and no further tool call.
- On malformed, incomplete, failed, oversized or interrupted output, stop. Keep
  observed usage and unknown consumption distinct. An auth refresh may precede
  dispatch but must not replay inference after an uncertain outcome.

Use a temporary probe directory outside the shared run store. Allocate no seeds,
reserve no research run, import no simulator, and expose no project history or
credentials as model input. The deliberate synthetic tool result tests transport
continuity; it must never be reported as real shell execution.

## Evidence and next boundary

Record source/package identity, nonsecret model/route/settings, attempted request
count, terminal outcomes, original-item continuity, observed usage and the
account-attribution evidence. Keep raw payloads private and credentials absent.
Success qualifies this particular access/protocol exchange only. A separate
bounded real-game discovery, freeze and independent evaluation remains necessary
before claiming the custom backend is live-qualified. Define that run's recipe,
source, runtime, evaluation and allowance before requesting its mandate.
