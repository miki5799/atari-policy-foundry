# Rootwrapper for the unchanged scripted checkpoint probe

Current main's AGENTS.md/AGENT_START.md/PROJECT_STATE.md remain the coordination
entry point. This older branch is a documentation/script host only. Its historical
runtime is not selected. The actual probe stays clean at
7252985f8f1aefed375e8a0d30fd37a66ad246f0, code27e9056 on c086; no probe/Common/public
bytes are edited or merged. Root alone controls reservation and execution.

The new stdlib-only wrapper closes one integration gap:725 checks every frozen
file's bytes but does not compare the complete current selected directory sets and
loader aliases before each arm. The wrapper loads exact Git bytes for the725
probe and87585956a85fe5298f0a2e0dcf86259b05bda6a0 loading helper. It wraps only
`probe.run_arm`: full gate, then original arm. After the entire run, including a
failure, it performs the same gate again. The two180-second original arm deadlines,
64-frame arm ceilings, repeated exploration seed, actions, replay, serializer,
budget, public API, private fingerprints and scoring are unchanged.

The fixed runtime freeze is
`/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/diagnostics/harness-seaquest-checkpoint-20261016/freeze01/runtime-freeze.json`,
SHA256 `b8771eb4f9f572a4184c56a3f971e57990647783137b8ac883f3469312d976e0`.
Each gate rechecks the wrapper/probe/helper source bytes, clean725 HEAD, same-byte
JSON seals, qualified four-tree/raw-directory-alias manifest, full current
resolved loading-file set,7 canonical external files and7 actual load aliases,
original venv invocation target and binary, pyvenv.cfg, all49 source files and all
18127 freeze paths. Execution also checks immutable Binding/Intent/Claim bytes
before both arms and after the run. A different venv invocation or installation
root with the same Python binary does not satisfy the binding/freeze identity.

The reused static closure covers selected-arm64 load commands and the selected
tree/package/data/source bytes. Computed dlopen, system/dyld images, arbitrary host
files and natural/unknown process lineage remain outside it. Checks are sequential
observations, not atomic host snapshots. This wrapper adds no allocator, policy,
model, CLI, JAX import or simulator work to `--check`.

## Authority without a hash cycle

Root creates a durable intent first, claims the registry against that intent's
hash, seals final Binding against the claimed registry and committed main ledger,
then writes final Claim. Registry does not bind the later Claim hash. Both files
must be regular absolute sealed JSON files outside the output directory. Additive
Root coordination fields are allowed.

Intent schema `scripted-seaquest-root-intent-v1` requires:

- `diagnostic_id`: `harness-seaquest-checkpoint-20261016`
- `source_commit`: full7252985 commit above
- `output_root`: the exact new absolute retained directory
- `runtime_freeze`: `{path, sha256}` equal to the fixed freeze

Intent must omit `binding` and `binding_sha256`; additive `final_binding_path` and
`final_claim_path` describe destinations without creating a content hash cycle.

Claim schema `scripted-seaquest-root-claim-v1` requires the same four fields plus:

- `execution_authorized: true`, `no_retry: true`
- `binding: {path, sha256}` and `root_intent: {path, sha256}`
- `wrapper`, `probe`, `loading_helper`: each `{path, sha256, source_commit}`

The wrapper identity names this actual script and its full immutable source
commit, the probe identity names the725 script and commit, and the helper identity
names the875 helper and commit. The Binding is validated by the unchanged exact
probe, then compared to the fixed freeze for source files, venv invocation,
binary and installation root. Canonical main ledger/registry/reservation approval
remains Root's responsibility; the wrapper only checks their sealed inputs through
the exact probe and does not mutate any of them.

## Entry points and retained failures

The absolute wrapper path is
`/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/harness-controlled-learning-20261015/research/jaxatari/analyses/seaquest-checkpoint-bytefreeze-20261016/root_wrapper.py`.

```
python3 -I -B <absolute-wrapper> --wrapper-source-commit <full-source-pin> \
  --binding <absolute-binding.json> --binding-sha256 <digest> --check
```

`--check` performs readonly source/binding/full-closure checks and prints a small
receipt. It neither creates output/attempt files nor calls run_probe/run_arm.
It does not itself grant execution authority.

```
python3 -I -B <absolute-wrapper> --wrapper-source-commit <full-source-pin> \
  --binding <absolute-binding.json> --binding-sha256 <digest> --execute \
  --root-claim <absolute-claim.json> --root-claim-sha256 <digest>
```

Execution requires a new output and report, and first consumes the deterministic
`<output_root>.attempt.json` with O_EXCL, fsync(file), fsync(parent). The attempt
remains even if partial creation, a gate, an arm, reporting or shutdown fails.
An existing attempt cannot be replaced, removed or retried by this interface.
The report is `<output_root>.wrapper-report.json`, also exclusive and outside the
probe output. It records pre-arm/post-run gate receipts and separate failures.
If the probe fails, postcheck/reporting failures become notes on the original
exception. A postcheck failure after successful arms prevents wrapper success;
the original gameplay evidence remains retained. A missing report is not proof
that an attempted arm did not execute. No automatic retries or replacement seeds.

Qualification is limited to targeted metadata/mocked-arm checks. Historical1883
Toy evidence and frozen runtime sources remain separately labeled; passing these
wrapper checks is not a new native or real-game checkpoint result.
