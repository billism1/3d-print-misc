# PCB Holder Extension

OpenSCAD project targeting FDM 3D printing. Source files in `src/`.

Miscellaneous models for the user's Bambu Lab P1S (0.4 mm nozzle, 4-color AMS, PLA). Use the
**fdm-design** skill (user-level) for all design work.

**This repo is public on GitHub**: whatever is committed and pushed is published. Before
committing a picture or model of someone else's logo or brand, or anything that identifies a
person or place, say so and let the user decide. Commit or push only when asked.

## Layout

| Path | What |
|---|---|
| `src/<model>.scad` | older single-file models |
| `src/<model>/` | newer models: the `.scad`, generated data (`<model>_*_trace.scad`), `reference/` pictures |
| `lib/flat_art.scad` | flat picture plaques: `rounded_prism()`, `chamfered_prism()`, traced pieces, color layers |
| `tools/` | `flat_trace.py` + `trace_<model>.py` (picture tracing), `export_model.py` (STL per color + 3MF, `MODELS`), `render_images.py` (Blender renders, `IMAGES`), copies of `mesh_check.py`, `stls_to_3mf.py`, `blender_render.py` |
| `publication/` | print files: STLs, 3MFs (newer models in `publication/<model>/`) |
| `images/` | renders and photos (newer models in `images/<model>/`) |
| `build/` | scratch output of the tools (git-ignored) |

The tools come from the sister repo `../3d-print-gingerbread-stuff`; look there for worked
examples, don't change it from here. They need OpenSCAD Nightly with `--enable=roof` (the tools
pass it); `render.ps1` / `render_all.ps1` only cover the older `src/*.scad` models. This PC
crashes at random under heavy load: the tools retry a crashed OpenSCAD or Blender run pinned to
one core; don't start heavy jobs in parallel.

## Flat picture prints

A flat-color picture (logo, mascot) made into a flat multi-color plaque printed picture face
down: use the **flat-picture-print** skill (`.claude/skills/flat-picture-print/`).
- Trace by script (`tools/trace_<model>.py`), never edit the `_trace.scad` data by hand.
- The picture face is on z = 0, mirrored left to right; `display = true` turns parts face up
  for renders. Exports are always face down.
- Colors fill the first `color_depth` mm (1.0: light colors over black need ~1 mm); the base
  color is the plaque minus every other color, so colors meet exactly.
- Regenerate with `python tools/trace_<model>.py`, `python tools/export_model.py --all`,
  `python tools/render_images.py`. Never overwrite the user's own Bambu Studio projects
  (`*-final.3mf`); after a model change, tell them to re-import the parts.

## Models

(One entry per newer model: file, what it is, and the user's settled decisions.)

### Cat mascot (`src/cat_mascot/cat_mascot.scad`, exports `publication/cat_mascot/`)

A black cat mascot as a flat picture (2026-12-08): `santa` and `plain` to wear in a hat (not
ornaments); `art_teacher_santa` an ornament.
- Designs, one picture each: `design = "santa"` (Santa hat; black, gold, white, red),
  `"plain"` (black, gold, white), `"art_teacher_santa"` (Santa hat, brush and paint palette;
  `cat_mascot_art_teacher_santa_reference.png`). Exported as `cat_mascot_<design>.3mf` +
  per-color STLs, rendered as `images/cat_mascot/cat_mascot_<design>.png`.
- Art teacher: every color of the picture is a part of its own (black, gold, white, red (the
  hat), brown, gray, brush_red, palette_red, yellow, blue, green; the brush's and the palette's
  red and the yellow paint blob are the hat's red and the outline's gold, split off by seeds,
  as the user asked) so the user can give any part any filament in Bambu Studio: on the 4-slot AMS they'll
  likely print brown/gray/blue/green as white; with more AMS slots, as their real colors. Don't
  merge colors in the model.
- Hanging loop: a param in the same `.scad` (`hanging_loop` auto/on/off, `loop_hole`,
  `loop_wall`); `auto` = on for `art_teacher_santa` only. Ring on the top edge straight above
  the center of area (`<P>_LOOP_PX` from the tracer), filleted on, face gold like the outline.
- The user corrected the `santa` and `plain` pictures (2026-12-08: an extra toe on the right
  most paw removed; the Santa picture was redrawn at a slightly different size). Trace from
  the pictures as they are; don't add or remove detail in the model.
- `export_model.py` leaves a 3MF that Bambu Studio saved alone and writes the new one to
  `build/export/`. When that happens, tell the user plainly that the published 3MF is still the
  old model, and ask whether to replace it (2026-12-08: the user saved the Santa 3MF in Bambu,
  missed that note, and chose to replace it; the old project went to `build/backup/`).
- As the user asked: same thickness as the gingerbread ornaments (5 mm), completely flat
  picture (no raised lines), printed picture face down on a smooth plate, the back all black.
  Size like the cookies: 120 mm wide by default (90-150).
- The pictures were renamed `cat_mascot_*` so no file names the school (this repo is public).
  Keep the school's name out of committed files. Whether to commit and push the mascot at all
  is the user's call.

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
