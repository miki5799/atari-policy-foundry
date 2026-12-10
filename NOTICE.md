# Sources and release scope

The original code, documentation and result summaries in this repository are
released under the [MIT License](LICENSE), with the exceptions below.

- The environment dependency is [JAXtari](https://github.com/k4ntz/JAXtari), v1.0.0, with
  one earlier commit for historical runs (see `uv.lock`). Historical object-based
  experiments used [OCAtari](https://github.com/k4ntz/OC_Atari) and ALE. None of
  these, Atari ROMs or game sprites are bundled.
- The vendored Codex installer keeps its [own license](vendor/codex/LICENSE).
- The project page uses [STIX Two Text](docs/assets/project/STIX-Two-Text-LICENSE.txt)
  and [DM Sans](docs/assets/project/DM-Sans-LICENSE.txt), both under the SIL
  Open Font License 1.1.
- The game manuals (`configs/games/*/GAME.md`) are excerpts of the original
  booklets as transcribed by AtariAge. They remain the copyright of their
  publishers and are not covered by the MIT License. Sources are listed in
  [configs/games/README.md](configs/games/README.md). They are included for
  research use; their redistribution has not been cleared with the rights
  holders, and they will be removed on request (open an issue).
- Images and animations of third-party games are not covered by the MIT License.
  Game names and depicted games belong to their respective rights holders.
- Material removed from the current tree keeps its original notices at the
  published commits where it remains: NUDGE author material at
  [`32f24def`](https://github.com/miki5799/atari-policy-foundry/tree/32f24def43c638ed712a70247b07219a3529e55c/archive/nudge-foundry),
  earlier JAXAtari fidelity patches at
  [`8f1b19b3`](https://github.com/miki5799/atari-policy-foundry/tree/8f1b19b3d9c0ecf4c76575761fb6e660796b8b06/archive/source-workspaces/jaxatari-fidelity).

Open release questions, including the manuals' license and third-party material
in historical branches, are tracked in
[issue #50](https://github.com/miki5799/atari-policy-foundry/issues/50).
