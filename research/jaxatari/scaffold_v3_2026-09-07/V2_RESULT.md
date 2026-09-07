> Historischer Originalbericht von `jaxatari-scaffold-v2@0a4315b`. Relative
> Belegpfade beziehen sich auf `research/jaxatari/scaffolds/revision_v2_checks/`
> dieses Branches. Die folgenden Prüfaussagen gelten für v2.

# Next-run scaffold revision

Prepared on `jaxatari-scaffold-v2` from `bdfdf8d`, 7 September 2026.
No learner, model call, JAX environment step, development panel or held-out
evaluation was executed: **zero native frames**, including failed checks.
Active Frostbite/Kangaroo worktrees, the shared installation, coordinator
documents and the running recovery driver were not edited.

The four approved diagnostic files from `78be59d` were imported: common broker,
checkpoint tests, template client and TOOLS.md. Defaults remain checkpoint
spacing 50 and first eight reward/terminal events; spacing 1..50 and latest
eight events remain optional, with at most 136 retained handles across two seeds.

The three repairs are implemented:

- `lab.py` prints a bounded summary by default, including with `--output`.
  `--verbose` prints the complete response. Named outputs and mailbox responses
  retain every JSON value and use compact storage. Errors remain JSON with
  `ok:false`; the client now exits nonzero on failed broker responses.
- Exported configs explicitly select the existing main-venv Python. Before the
  learning clock starts, the supervisor resolves and hashes that interpreter,
  adds capsule-local `python`/`python3` launchers, and executes both names under
  the exact generated CLI permission profile. It refuses launch on failure.
  The same PATH/profile options enter `codex exec`, with non-login shell tools
  selected to prevent login startup files from changing PATH. The launch
  manifest records interpreter identity, launcher hashes, profile and proof.
- A disposable isolated worker compiles, constructs, checks callable
  `act(observation)` and its signature, and runs optional reset before any
  frame reservation. No policy code runs in the trusted broker and no actor
  observation/action is sampled for validation. Empty/syntax/interface/init/
  reset/timeout failures return stable, actionable categories without private
  paths. Actual execution failures retain their reservation. Real episodes use
  fresh workers per seed; validation consumes wall time from the same deadline.

The generic RUN.md prompt is byte-identical to `bdfdf8d`. Observation fields,
rewards, RNG behavior, seeds, frame ceilings and final-evaluation access remain
unchanged. `frostbite_recovery.py` is unchanged.

## Interpreter boundary and evidence

Selected path: `/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/venv/bin/python`.
It resolves to Python 3.12.13, binary SHA-256
`fe46716a94d8efa4514feb3c39ba3e270deee2187556986f6ddcff54aba7bb9a`.
Let `P` be
`/opt/homebrew/Cellar/python@3.12/3.12.13_2/Frameworks/Python.framework/Versions/3.12`.
The only additional readable paths beyond the existing minimal system/tool
profile are `P/bin/python3.12`, `P/Python`, and `P/lib/python3.12`.
`P/lib/python3.12/site-packages` is explicitly denied. No read grant is added
for the venv, upstream, simulator repository, private run files or native package
source. Launchers invoke the resolved binary with `-S -B`, preserving capsule
imports while excluding site initialization and installed package access.

[All four exported-capsule checks](exported-python-final/result.json) passed:
Pong, Frostbite, Kangaroo and Montezuma; both Python command names, standard
library imports, actual `lab.py --help`, and capsule-local `import lab`.
Each profile denied reads of the broker runtime, a private coordinator file,
actual upstream game source and installed JAX source. These were direct CLI
Seatbelt subprocesses, not an LLM run. The options match the supervisor's
generated profile/environment; sources were unchanged during that check.
The CLI setting semantics are documented in the
[official configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference#allow_login_shell).

[Final isolated tests](isolated-tests-final-02/result.json): **22 passed**, zero
skips/errors/failures. They cover output preservation and size, checkpoint
lifetime/bounds, validation categories and zero reservations, initialization
and reset timeouts, two-seed memory reset, execution failure charging, supervisor
failure before clock/broker/learner start, and existing OS isolation checks for
source reads, outside writes, networking, subprocesses and fork.

Retained failures: `python-attempt-01` rejected an unsupported sandbox-only
`--strict-config` option; `python-attempt-02` could not execute the venv symlink;
`python-attempt-03` passed using its resolved binary. The first combined final
test run had one fixture error: its upstream path assumed an installation
inside the worktree. [Diagnosis](isolated-tests-final/security-path-diagnosis.json)
confirmed that the actual shared source was denied; the test now requires that
the targeted source exists. The corrected final suite passed. All attempts
executed zero native frames.

## Migration and remaining limits

Use this branch only for a newly exported/reserved run. Do not apply it to a
running or frozen learner. Export with `scaffolds/prepare.py` as before; new
configs include required `learner_python`. Six sanitized public input files are
exported; the supervisor adds two generic runtime launchers before recording its
final capsule-input manifest. Older configs need a fresh export, not an in-place
run upgrade. Existing analysis that parses full stdout should use `--verbose`
or read the full `--output` JSON file instead.

Reproduce the profile checks outside an enclosing sandbox with the shared venv:

```sh
python research/jaxatari/scaffolds/common/check_public_python.py --output ABSENT_OUTPUT_DIRECTORY
```

Fast tests: `python3 -m unittest discover -s research/jaxatari/scaffolds/common -p 'test_*.py' -v`.
Set `RUN_SEATBELT_TESTS=1` and `TEST_MAIN_VENV_PYTHON` to the selected interpreter
to enable the real isolated-worker tests outside an enclosing sandbox.
The existing `test_policy_process` suite must likewise use that shared
`policy_process.DEFAULT_PYTHON` when launched from a worktree.

The Python proof is host/CLI-specific and reruns before every launch. An explicit
custom nested login shell or deliberate PATH change can still replace the
learner's own environment. Installed third-party analysis packages are not
exposed by these standard-library launchers. Validation cannot prove an action
will work on actual observations, so later action failures remain chargeable.
Each validation adds an isolated process and bounded startup/reset time. Compact
JSON reduces duplication but is not a disk quota; repeated full artifacts or
explicit verbose output can still consume substantial storage. No new native
gameplay or performance result is claimed.

Follow-up review: each supervisor launch now probes the selected game's native
`jax_<game>.py` source instead of always probing Pong. A targeted
`test_revision.SupervisorPreflightTests` run passed with Frostbite and asserts
that its native source path reaches the isolated interpreter check. No broad
suite was repeated and no native frames were executed for this one-line fix.
