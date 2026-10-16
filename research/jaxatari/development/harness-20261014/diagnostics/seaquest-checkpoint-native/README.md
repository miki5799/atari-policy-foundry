# Seaquest committed-prefix checkpoint — reservation only

One newly reserved pair on source7252985 (diagnostic code27e9056, unchanged
c086 Runtime/Common/API). Exactly128 native-frame ceiling,64 per arm; fresh
exploration100001803 intentionally reused, two protected seeds unused. No native
run has started at this snapshot. The canonical allocation receipt is retained.

The finite source/runtime/four-tree/loader bytefreeze and freshness analyses are
under research/jaxatari/analyses/seaquest-checkpoint-{bytefreeze,freshness}-20261016.
Root verified both portable manifests and their raw byte copies; Ops independently
reviewed source/failure accounting and allocator. A concrete before-each-arm full
file-set/alias gate is being bound in a narrow Root wrapper; existing725 probe
alone checks only listed file bytes. No Common/runtime merge or new kernel scan.

Before execution: committed Main reservation, durable Root intent, registry
consumed-before-attempt, final binding sealing that registry and committed ledger,
and final claim sealing binding/wrapper/intent. These are ordered without a
backwards hash cycle. Registry/ledger remain constant across both arms. A failure
is retained, never automatically retried or replaced. This component tests actual
game checkpoint continuation; full O17/CLI+game and unknown-lineage closure stay
outside its claim.
