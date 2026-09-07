> Prüfbericht von `jaxatari-scaffold-v3@093297b`. Relative Belegpfade beziehen
> sich auf `research/jaxatari/scaffolds/revision_v3_checks/` dieses Branches.

# Scaffold v3 — implementation checks

Implementation branch `jaxatari-scaffold-v3`, source commit `fa4b132`, based on
v2 `0a4315b`. Native reservation recorded on main in `223e69c` before execution.
No learner/model call, no held-out panel, no learned-policy performance result.

## Results

- **32 tests passed, no skips/failures** with real isolated workers enabled:
  `isolated-01.log`. Includes 15 new public experiment tests and 17 existing v2
  tests. New tests cover stochastic exact replay including previous action,
  nonrewinding accounting, persistent/nested checkpoints, cross-session
  isolation, long paginated histories, policy-instance/RNG copies, explicit
  observation-prefix conditioning, adaptive stops, quotas, error charging,
  public annotations, and actual mailbox dispatch/error redaction.
- **Four exported capsule profiles passed**: `public-python-01/result.json`.
  Both python names, stdlib, actual lab help, public environment import,
  and denied reads of broker, private file, selected game source and JAX source.
  These are direct CLI sandbox invocations, not model-driven learning sessions.
- **Four native CPU checks passed**, 120 frames/game, **480 total**:
  `native-01/result.json`, with **4,214 pinned files unchanged**.
  Pong, Frostbite, Kangaroo, Montezuma: exact action replay, session separation,
  saved history stability, controlled sticky continuation replay, correct
  frame accounting and an isolated four-decision final-path guard.
  The latter is a deliberate substrate guard, not a natural gameplay outcome.
- `git diff --check` passed; source Python files parsed successfully.

Native execution used previously public development seed 0, explicitly reused
for diagnostic testing. The main reservation allowed 1,024 frames in total.
No result is fresh held-out evidence. Fixed actions near reset do not validate
long-game mechanics, learning quality, throughput or memory/disk scaling.
Pinned files are selected source/assets; this is not a complete OS/runtime image.

## Retained preliminary failure

`synthetic-01.log`: the new mailbox test used the unresolved macOS temporary
path alias. Existing mailbox protection correctly rejected that path.
The fixture now resolves its directory; `synthetic-02.log` passed 27 tests with
five isolated-worker checks skipped. The later `isolated-01.log` ran all 32
successfully. These attempts executed zero native frames.
No native attempt failed or was discarded.

## Reproduction

From this branch's worktree, use the shared pinned Python installation:

```
RUN_SEATBELT_TESTS=1 TEST_MAIN_VENV_PYTHON=<installation>/venv/bin/python <installation>/venv/bin/python -B -m unittest discover -s research/jaxatari/scaffolds/common -p 'test_*.py' -v
<installation>/venv/bin/python -B research/jaxatari/scaffolds/common/check_public_python.py --output <absent-output>
<installation>/venv/bin/python -B research/jaxatari/scaffolds/common/check_v3_native.py --output <absent-output>
```

Actual sandbox checks require running outside an enclosing tool sandbox, because
workers/CLI install their own boundaries. There is no unsandboxed policy fallback.
Reserve/record any subsequent native attempt before execution; never overwrite
these evidence directories. Exported check capsules are retained fixtures, not
fresh inputs for a learner. Export again for a new reserved learning run.

## Contract limits

No generic diagnosis toolkit or privileged inspection is exported. The new
Environment API removes the legacy CLI's experiment restrictions; compatibility
CLI evaluate/probe retains v2 behavior. Instance deepcopy is not a whole-process
snapshot; globals/external state are excluded. Alternative policies conditioned
on old observations did not necessarily generate that trajectory. Sticky
resampling does not resample native game randomness. Checkpoints do not survive
arbitrary broker restarts. Resource quotas and per-step IPC remain explicit.

Historical v2 checks remain unchanged at `../revision_v2_checks/RESULT.md`.
