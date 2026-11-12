# OpenCode backend

Select `learner.backend: "opencode"` with `transport: "shell"` or `"native"`.
Both use the same public capsule, client and broker. Shell provides
`capsule_shell`. Native transport also exposes operations derived from
`tool_offers.py` and invokes the capsule's `lab.py` under the same Seatbelt
boundary. The broker owns rights, policy capture, accounting and submission.

The retained OpenCode 1.18.30 adapter expects macOS Seatbelt, Python 3.12, and
its qualified GPT-5.6 Sol/Terra/Luna models at `xhigh`. Private credentials and
runtime records stay outside the capsule. Structured journal commands work
independently of transport.

For native transport, `learner.context_view: "snapshot"` attaches a small
summary of the last budget and retrieval references observed in successful
native tool results. The snapshot can be stale. It lives in the plugin process
and uses the existing public client output. Shell results are outside the
automatic snapshot and the same details are available through the shell client.
The default is `"off"`.

`PROVENANCE.json` records historical OpenCode source selections. The new native
presentation has synthetic and static evidence only.
