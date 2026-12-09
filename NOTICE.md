# Sources and release scope

The original code, documentation and result summaries in this repository are
released under the [MIT License](LICENSE), with the exceptions below.

- The environment dependency is [JAXtari](https://github.com/k4ntz/JAXtari), used
  through the author's fork pinned in `uv.lock`. Historical object-based
  experiments used [OCAtari](https://github.com/k4ntz/OC_Atari) and ALE. None of
  these, Atari ROMs or game sprites are bundled.
- The vendored Codex installer keeps its [own license](vendor/codex/LICENSE).
- The manuscript page's stylesheets: `manuscript/static/css/bulma.min.css` is
  [Bulma](https://bulma.io) 0.9.1 (MIT), and `manuscript/static/css/template.css` is
  adapted from the [Academic Project Page Template](https://github.com/eliahuhorwitz/Academic-project-page-template),
  itself adapted from the [Nerfies](https://nerfies.github.io) page, under
  [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
- The game manuals (`configs/games/*/GAME.md`) are excerpts of the original
  booklets as transcribed by AtariAge. They remain the copyright of their
  publishers and are not covered by the MIT License. Sources are listed in
  [configs/games/README.md](configs/games/README.md).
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
