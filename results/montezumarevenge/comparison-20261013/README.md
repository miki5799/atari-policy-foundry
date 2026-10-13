# Montezuma recorded-route comparison — 13 October 2026

Three existing videos cover the same fixed native-frame window, **0–4628**,
ending at the new JAXAtari policy's entry into room23. Each arm replays its own
previously recorded original-policy actions in its frozen environment. The old
arm is not a replay of the ALE action sequence. These are diagnostic recordings,
not a new evaluation or a controlled common-action comparison.

| Original MP4 | Environment identity | Return at the boundary | Total lives | Room |
|---|---|---:|---:|---:|
| [ALE reference](ale.mp4) | ALE 0.12.1 | 5,900 | 4 | 23 |
| [Old JAXAtari](old.mp4) | `montezuma-fidelity@433b5750` | 2,900 | 3 | 21 |
| [New JAXAtari](new.mp4) | `montezuma-fidelity@a7dad812` | 5,900 | 4 | 23 |

The original videos are 480 × 704, H.264, 30 fps, approximately 77.17 seconds,
with no audio. Room23 is not continued. No frames, actions, rendering or overlays
were regenerated for this preservation.

![Final comparison frame for the ALE, old JAXAtari and new JAXAtari recordings](final-contact-sheet.png)

At the final room-change tick, ALE still displays the outgoing-room background
while new JAXAtari displays room23. Matching player, reward and life records do
not establish matching rendering; the image/initialization timing remains a
separate unresolved observation in the source report.

The [original report](https://github.com/miki5799/atari-policy-foundry/blob/b528d72dcda96730597ed324e53a79532bb3d452/research/evaluations/montezuma-comparison-videos-20261013/README.md)
and [recorded result](https://github.com/miki5799/atari-policy-foundry/blob/b528d72dcda96730597ed324e53a79532bb3d452/research/evaluations/montezuma-comparison-videos-20261013/result.json)
are pinned at Foundry commit `b528d72dcda96730597ed324e53a79532bb3d452`.
[PRESERVATION.json](PRESERVATION.json) records exact media bytes and hashes;
[SOURCE_RESULT.json](SOURCE_RESULT.json) retains a portable metadata selection
with repository-relative paths. Raw input traces remain in the local run store.

All three copied videos match the original recorded SHA-256 values and sizes.
The contact sheet is an unchanged copy of the existing image. This operation
only preserves existing artifacts and adds no learning, policy evaluation,
fresh panel or broader simulator-fidelity claim.
