# Tools

- `run.py` inspects, starts and resumes learning runs from committed local `main`
  (or `--commit REF`). See the [README](../README.md) and the
  [framework guide](../docs/framework/README.md).
- `evaluate.py` evaluates a frozen policy locally, on a GitHub-hosted runner or on
  Colab. See [setup](../docs/SETUP.md).
- `maintain_runs.py <run-dir>...` or `--pending` compresses finished runs and, if
  configured, uploads their archives. `run.py` starts it in the background after
  each completed run; see [run storage](../docs/RUN_STORAGE.md).
- `export_dataset.py .runs OUT_DIR` writes a scrubbed public copy of run records
  (frozen policies, evaluation results, readable transcripts).
- `siwc.py sign-in|refresh|disconnect` manages the Sign in with ChatGPT account of
  the Radix learner; see [Radix](../docs/framework/07-radix-learner.md).

Machine setup helpers live in [`scripts/`](../scripts).
