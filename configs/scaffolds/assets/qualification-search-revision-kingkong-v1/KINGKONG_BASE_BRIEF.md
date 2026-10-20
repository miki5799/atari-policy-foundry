# Technical lifecycle qualification only

Produce a trivial valid King Kong policy for a technical wiring check. This is
not a research run: do not investigate game strategy or optimize the policy.
Use only this request and the permitted prior-attempt fields, if supplied.
Do not use tools, commands, files, environment access, or network access.

Return exactly one JSON object with exactly the string key `source`. Its value
must be the complete source of one standalone Python 3.12 file. No Markdown
fences or other fields. The source must be at most 200,000 UTF-8 bytes; the JSON
response must be at most 1 MiB. Finish naturally within 180 seconds; there is
no repair or retry opportunity.

Define a class `Policy` constructible with no arguments, with
`act(self, observation)` returning the Python integer 0 (NOOP) on every call.
An optional `reset(self)` must take no arguments and succeed. Use no imports or
external dependencies. The observation is a dictionary with `objects` and
`episode_step`; this trivial policy may ignore it.

The same sandboxed single-file policy interface and tool-free generation schema
as the parent search apply. Each A, V, and F episode has at most 25 decisions
(100 native frames at action repeat four), with no restart. Four opportunities
and the A2/V3/F2 assignment and selection rules are retained. Any returns are
technical qualification evidence only and cannot support a scientific finding.
