# Common runtime

`tools/run.py` selects immutable source, then `configuration.py` resolves the
experiment. `capsules.py` exports public game resources and generates conditions
and English instructions from that contract. `tool_offers.py` drives both the
public client and the broker's allowed operations. An adapter adds the private
learner environment. Storage and telemetry capacities derive from the frame
budget where their runtime is used.

`preparation.py` binds the experiment and source to the existing registry.
`launcher.py` runs the registered lifecycle through `autonomous.py` or the
retained S/R controller. The broker admits experiments and sends synchronous
and background policy tests through the same job implementation. The
supervisor closes work and freezes the selected source. `assessments.py` then
owns the independent evaluation reservation and `evaluation.py` executes it.

Learned policy bytes and result evidence stay in the installation's `.runs/`
tree. Generated metadata and terminal reporting feed existing readers.
Historical source selections and result readers retain original provenance.

See [developer workflow](../AGENT_START.md), [configuration](RUN_CONFIGURATION.md),
[supported conditions](SUPPORTED_CONDITIONS.md) and [storage](RUN_STORAGE.md).
