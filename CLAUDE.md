# PCB Holder Extension

OpenSCAD project targeting FDM 3D printing. Source files in `src/`.

## MakerWorld single-file builds

MakerWorld's Parametric Model Maker cannot load custom `include` files, so
`build_makerworld.py` generates single-file copies of the models listed in its
`TARGETS` (for example `src/trophy_cup.scad` -> `publication/trophy_cup_makerworld.scad`).

- A PostToolUse hook (`.claude/settings.json`) regenerates them after every
  Edit/Write of a `.scad` under `src/`.
- After changing `.scad` sources any other way (shell commands, git checkout or
  merge, an external editor), run `python build_makerworld.py` yourself.
- Before committing `.scad` changes, run `python build_makerworld.py --check`
  (exit 1 = stale) and commit the regenerated file together with its sources.
- Never edit `publication/*_makerworld.scad` by hand: edit the sources and regenerate.
- A new `include`-based model meant for MakerWorld: add it to `TARGETS`.
- After changing the generator, a model's include structure or its Customizer
  parameters, run `python build_makerworld.py --verify`: source and output must
  render the same mesh and export the same Customizer parameters.
- Customizer parameters live in the visible groups at the top of
  `trophy_cup.scad`; everything else goes under `/* [Hidden] */`. Each visible
  parameter needs a one-line `//` description directly above it and a
  `[min:step:max]` range whose every value passes the asserts. A failed
  top-level `assert` prints `ERROR` but OpenSCAD still exits 0, so check the
  output, not the exit code. Use only `//` comments before the first module:
  the Customizer reads every `/* */` comment as a group marker.

@.github/prompts/openscad-3dprint-fdm-general.prompt.md
