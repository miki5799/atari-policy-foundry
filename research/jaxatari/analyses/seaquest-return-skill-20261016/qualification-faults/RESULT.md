# O13: three targeted collector fault groups

Corrected source `47dfea900c668865ccde4c707f4f4a5cf0b669a6`, based on
`40786dfbf43ae2ceb391d3915a3658a60e769469`, ran exactly once with the original
Python3.12.14 `-I -B`. Three test groups passed in0.009s; the captured invocation
lasted0.131300875s. These are four short canned-collector calls, no actual
Runtime/PolicyProcess/SDK/native game/model/auth/Registry/Authority effects.

The historical11-check source1834bac and curation67478ec remain unchanged.
Peer7539ead's three findings are addressed here; this is no full-suite rerun or
new gameplay comparison.

- A Runtime ArithmeticError remains the same primary object while both stream
  closes are attempted, trace then progress. Both additional OSErrors survive
  separately; pending canned cost remains0 confirmed / upper4 unknown.
- Pure worker-close failure retains eligible Return7 and the confirmed terminal
  repeat. Technical and cleanup status fail; reporting is pending its write ACK,
  rather than incorrectly called a reporting failure.
- The writer first completed its full JSON write/fsync/close and then raised.
  The stored JSON is parseable but always has next_case_allowed=false and pending
  Rootcommit/write ACK. The original OSError survives; the fallback records failed
  technical reporting and false ACK, and the next-case factory is not called.
  A healthy two-unit canned reference in that group produces valid gzip with two
  JSON rows and an ACK only after writer return plus actual-byte readback. A
  synthetic unallocated Rootreceipt passes schema/readback, while nonzero child
  exit and changed result bytes fail. It creates no real authority.

The leaf cannot persist a positive successor marker. Actual external Root must
capture child exit0, known worker closure, result/write-ACK bytes and source/loading
postfreeze before issuing its own consumed-case receipt. Unknown Root IO/exit
blocks successors; metadata flags alone do not prove that Root performed this.
No universal filesystem/powerloss guarantee is asserted.

All seven selected family source files and the entire scaffolds tree remain
byte-identical to40786df. Policy, exact current-x ablation and observer bytes also
remain unchanged from1834. The disabled declaration has no allocation or native
execution approval. Independent source review and an actual Root loading/isolation/
reservation/authority package still precede any four-case gameplay study. These
pure components do not establish empirical utility or complete O13.
