# Historical tracking and action-belief variants

These source selections preserve two separate August 2026 branches of the
generic policy-discovery substrate. They extend public-object tracking,
sticky-action beliefs and local motion models. The original diagnostic adapters
use private emulator fields to score those components; policies and generic
belief construction receive public observations and requested actions.

| Selection | Exact source tag and commit | Files | Bytes |
|---|---|---:|---:|
| [Seaquest](seaquest/README.md) | `archive/nudge/seaquest-component-variant-2026-08-30` at `4b9bf67e9709eef21e9692dcbb53a2e7ac7af95f` | 12 | 116,628 |
| [Frostbite](frostbite/README.md) | `archive/nudge/frostbite-component-variant-2026-08-30` at `7b8ceef45d3126f4f6ae241e6cb66c3d1c4a1b1c` | 9 | 88,610 |

Each count includes the original root MIT license. Each selection has its own
`SOURCE_MANIFEST.json` with the full source commit, original repository-relative
paths, Git blob IDs, byte sizes and SHA-256 hashes. Source bytes were copied
without edits on 13 October 2026. NUDGE files and Git history remain unchanged.

The reports identify the initial substrate `b773e459b018655c4644c42b44a0d03cc31b035a`
as their comparison parent. The [existing component archive](../components/README.md)
comes from the separately frozen framework snapshot `3f3bb88`. Read the three
selections as distinct historical states: the Seaquest and Frostbite variants
are not a cumulative merged implementation or replacements for that baseline.
No current Foundry scaffold or runtime adopted these variants during this import.

The retained reports and measurement files describe historical diagnostics and
behavior checks. They add no new gameplay, evaluation or revised current result.
The selections include the reports, original component guides, diagnostic
adapters, relevant revised generic modules and available small measurement
records. Other substrate modules, tests, external policy/environment sources,
dependencies and bulk runtime stores remain at their original locations.
These selections are for source reading and provenance, not runnable packages.

NUDGE's logic policies, human repair teachers, blame studies, PPO and optimizer
campaigns are outside these selections. `symbolic-ce-repair` remains independent.
