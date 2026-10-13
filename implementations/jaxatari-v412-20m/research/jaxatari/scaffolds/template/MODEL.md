# Predictive model

This is a falsifiable model registry, not a diary. Keep only decision-relevant
claims. A compact state machine or table is preferable to an elaborate model
that predicts less accurately.

## Validation summary

Record the tested arrival/history split, action continuations, horizons and
aggregate errors. Never call construction trajectories validation data.

## Entries

Copy this block for each supported or rejected mechanism:

### MODEL-ID — short name

- Status: hypothesis | supported | rejected | superseded
- Observable state: public variables and required history
- Action or action sequence:
- Prediction: future state, reward, death/termination or phase event
- Horizons:
- Scope and known exclusions:
- Evidence: history/checkpoint/result references used to construct it
- Counterexamples:
- Validation: unused arrivals/windows and measured errors
- Confidence and next falsification:
- Policy dependency: which behavior relies on this prediction
