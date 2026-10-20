# OpenCode backend port

`OpenCodeBackend(executable, python, forbidden_paths, auth_file=None)` implements
`prepare(recipe, capsule, private)` / `run(recipe, capsule, private, broker)`.
It uses the shared installation resolver, explicit selected executable paths,
per-run private host state, Python 3.12 and the historical pinned OpenCode
1.18.30. The source model variants remain Sol/Terra/Luna at xhigh. Import and
preparation make no model requests. Optional credentials require an explicit
caller-selected file and enter only the isolated private host at launch.

Profile selection is explicit:

```json
{"backend": "opencode", "backend_options": {"transport": "shell"}}
```

Native transport additionally requires `backend_options.bridge_contract`:

```json
{
  "operations": ["status", "evaluate", "evaluation_job", "history", "probe",
                 "validate_submission", "write_stop"],
  "folds": ["exploration", "model-validation", "promotion"],
  "exploration_seeds": [0, 1, 2, 3, 4, 5, 6, 7],
  "required_research_artifacts": ["MODEL.md", "FRONTIERS.md"],
  "stop_rule": "v4-voluntary"
}
```

The declaration is public-only. No private recipe, source provenance, final
panel, runtime path or credentials are placed in it. Fold names pass through
unchanged. Launch requires `broker.public_contract` with `folds` and `rpc`
(`op -> list of methods`, including JSON null for methodless RPC). This is an
interface advertisement; root integration must validate actual implementation.
`contracts.required_rpc` returns the operations needed by the selected tools.
Integrated context also needs methodless status RPC.

Shell transport exposes only `capsule_shell`. Native tools execute their
immutable bridge inside that same Seatbelt shell transport, never by importing
learner Python in the host. Native transport currently accepts single-file
policies. Existing core broker RPC/folds must be integrated before a matching
native profile is enabled; unsupported interfaces fail before learner launch.

## Separate journal contract

Journal is not a transport. `research_extension` is available only if explicitly
included in `operations`, with `research_methods` selecting `declare`, `result`,
`context`, `submit`. It requires broker research RPC and all three advertised
`journal_hooks`: `append-only-research-records`, `exact-source-submission`,
`accepted-source-freeze`. These hooks are not implemented by this package.
Private durable receipts, execution ordering, exact validated-fold/source
matching, accepted-source freezing and accepted-submission termination remain
broker/supervisor responsibilities. Advertising the hook names alone is not a
functional qualification or authorization to enable a profile.

`backend_options.context_profile` defaults to `legacy` (the integrated source's
public budget/note context). `full`/`compact` use the optimized source's stable
system instruction plus append-only tool-result snapshots and require the
separate journal context method. Shell transport cannot select them. Submission
converts a capsule-local policy file to its exact source before research RPC;
it does not create or accept journal evidence in the transport layer.

## Evidence and limits

`PROVENANCE.json` records exact source commits/paths/hashes. The adaptations
rename package assets, add explicit public bridge/tool contracts, share the
installation resolver and lifecycle protocol, freeze the selected Python, and
connect owned process/tool cleanup. No old-root path injection or implicit
registry initialization is used.

Five targeted tests cover catalogs/isolation/freeze, fold/RPC/journal refusal,
exact-source public requests, lifecycle error cleanup, and actual Node-to-Python
inline bridge execution. The latter writes a public STOP certificate without a
mailbox/provider/game. OpenCode itself, live Seatbelt behavior, OAuth/provider
compatibility, model inference and game execution were not requalified. Source
process observation is not universal descendant containment; scientific
completion and whole-writer archival readiness remain separate.
