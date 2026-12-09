# 3D Print Miscellaneous

Miscellaneous 3D models too small to warrant their own repository. Each model lives in `src/` with publication-ready STL and/or 3MF files in `publication/`.

## Models

| Model | Source | Output |
|-------|--------|--------|
| Flashlight shim / tail holder | [flashlight_holder.scad](src/flashlight_holder.scad) | [flashlight_holder.stl](publication/flashlight_holder.stl) |
| Beer can koozy — interior negative | [beer_can_koozy_negative.scad](src/beer_can_koozy_negative.scad) | [beer_can_koozy_negative.stl](publication/beer_can_koozy_negative.stl) |
| Beer can koozy — basic body example | [beer_can_koozy_negative.scad](src/beer_can_koozy_negative.scad) (`show_koozy=true`) | [beer_can_koozy_example_basic.stl](publication/beer_can_koozy_example_basic.stl) |
| Beer can koozy — basic, sliced | — | [basic_beer_can_coozy.3mf](publication/basic_beer_can_coozy.3mf) |
| Trophy cup (on selected base) | [trophy_cup.scad](src/trophy_cup.scad) | [trophy_cup.stl](publication/trophy_cup.stl) |
| Trophy cup — MakerWorld single-file `.scad` (generated) | [trophy_cup.scad](src/trophy_cup.scad) + base | [trophy_cup_makerworld.scad](publication/trophy_cup_makerworld.scad) |
| Trophy base — ogee, minimal | [trophy_base_ogee_minimal.scad](src/trophy_base_ogee_minimal.scad) | [trophy_base_ogee_minimal.stl](publication/trophy_base_ogee_minimal.stl) |
| Trophy base — ogee | [trophy_base_ogee.scad](src/trophy_base_ogee.scad) | [trophy_base_ogee.stl](publication/trophy_base_ogee.stl) |
| Trophy base — scotia | [trophy_base_scotia.scad](src/trophy_base_scotia.scad) | [trophy_base_scotia.stl](publication/trophy_base_scotia.stl) |
| Tiny Trophy — single-color, sliced | [trophy_cup.scad](src/trophy_cup.scad) + base | [tiny_trophy_pla.3mf](publication/tiny_trophy_pla.3mf) |
| Tiny Trophy — multi-color (AMS), sliced | [trophy_cup.scad](src/trophy_cup.scad) + base | [tiny_trophy_pla_ams.3mf](publication/tiny_trophy_pla_ams.3mf) |
| Cat mascot — flat picture, Santa hat (AMS, 4 colors) | [cat_mascot.scad](src/cat_mascot/cat_mascot.scad) (`design="santa"`) | [cat_mascot_santa.3mf](publication/cat_mascot/cat_mascot_santa.3mf) |
| Cat mascot — flat picture, plain (AMS, 3 colors) | [cat_mascot.scad](src/cat_mascot/cat_mascot.scad) (`design="plain"`) | [cat_mascot_plain.3mf](publication/cat_mascot/cat_mascot_plain.3mf) |
| Cat mascot — art teacher ornament, Santa hat (AMS, 11 color parts) | [cat_mascot.scad](src/cat_mascot/cat_mascot.scad) (`design="art_teacher_santa"`) | [cat_mascot_art_teacher_santa.3mf](publication/cat_mascot/cat_mascot_art_teacher_santa.3mf) |

## Cat mascot

A flat multi-color plaque of a black cat mascot, traced from a picture, printed picture face
down on a smooth plate so the picture is flat and smooth; the back is plain black. 120 x 95 mm
(Santa hat) or 120 x 85 mm (plain), 5 mm thick, by default. The art teacher (brush and paint
palette, Santa hat) is an ornament: 120 x 132 mm with its hanging loop (`hanging_loop`), and
every color is a part of its own (the hat's, the brush's and the palette's red too), so
brown, gray, blue and green can be printed in white on a 4-slot AMS or in their own colors with
more.

![Cat mascot in a Santa hat](images/cat_mascot/cat_mascot_santa.png)
![Cat mascot as an art teacher, ornament](images/cat_mascot/cat_mascot_art_teacher_santa.png)

- Print: PLA, 0.20 mm layers, smooth PEI (High Temp) plate, no supports, **bottom shell
  layers 5** (so the 1 mm picture layer prints solid). Load the 3MF and give each part its
  filament: black, gold, white (and red; for the art teacher, any of the four for each of
  brown, gray, brush_red, yellow, palette_red, blue, green).
- Regenerate: `python tools/trace_cat_mascot.py` (trace the pictures), then
  `python tools/export_model.py --all` (STLs + 3MF) and `python tools/render_images.py`
  (renders). Needs OpenSCAD Nightly (roof feature), Python 3 with OpenCV, NumPy, SciPy, and
  Blender 4.x for the renders.

## Tiny Trophy

Parametric cup-style trophy designed for small-object FDM printing and finicky filaments (silk/metallic PLA). Built in OpenSCAD from revolved profiles and boolean-assembled parts, scaled in the 3MF file for tiny final print size.

- Build notes: [src/trophy_cup.md](src/trophy_cup.md)
- MakerWorld publication copy: [publication/trophy_cup_makerworld.md](publication/trophy_cup_makerworld.md)
- MakerWorld single-file OpenSCAD (generated, base inlined): [publication/trophy_cup_makerworld.scad](publication/trophy_cup_makerworld.scad). See [MakerWorld single-file builds](#makerworld-single-file-builds)
- Published on MakerWorld: https://makerworld.com/en/models/1765359-you-tried-here-s-a-trophy-world-s-smallest (inspiration credit: user 53r)

## Repository Layout

- `src/` — editable source/design files (OpenSCAD scripts, model notes); newer models in a folder each (`src/<model>/`, with `reference/` pictures)
- `lib/` — shared OpenSCAD library (`flat_art.scad`)
- `tools/` — Python tools: picture tracing, exports, renders, mesh check
- `publication/` — publication-ready STL and sliced 3MF files
- `images/` — renders and photos referenced by docs

## Rendering

Both scripts require [OpenSCAD](https://openscad.org/) installed (found automatically
in `C:\Program Files\OpenSCAD\` or on `PATH`). STLs are written to `publication/`,
overwriting any existing file of the same name.

### Render one model

```powershell
powershell -ExecutionPolicy Bypass -File render.ps1 <scad-file>
```

The argument may be a bare name, a name with extension, or a path:

```powershell
powershell -ExecutionPolicy Bypass -File render.ps1 trophy_cup
powershell -ExecutionPolicy Bypass -File render.ps1 src\flashlight_holder.scad
```

### Render all models

```powershell
powershell -ExecutionPolicy Bypass -File render_all.ps1
```

Renders every `src/*.scad` file. Some files emit multiple variants — e.g.
`beer_can_koozy_negative.scad` produces both `beer_can_koozy_negative.stl`
(negative only) and `beer_can_koozy_example_basic.stl` (full koozy body).

## MakerWorld single-file builds

MakerWorld's Parametric Model Maker runs one uploaded `.scad` file and cannot
load custom `include <...>` files. `trophy_cup.scad` includes its base file, so
[build_makerworld.py](build_makerworld.py) generates a self-contained copy with
every local include inlined:

| Source | Generated (upload this to MakerWorld) |
|--------|---------------------------------------|
| [src/trophy_cup.scad](src/trophy_cup.scad) + the base it includes | [publication/trophy_cup_makerworld.scad](publication/trophy_cup_makerworld.scad) |

**Rerun the build after every change to a `.scad` in `src/`** (the cup or any base file),
and commit the regenerated file with its sources. Never edit the generated
file by hand. Requires Python 3 (standard library only).

```powershell
python build_makerworld.py            # regenerate all targets
python build_makerworld.py --check    # exit 1 if any generated file is stale; writes nothing
python build_makerworld.py --verify   # regenerate, then render source + output in OpenSCAD and compare meshes
```

Notes:

- The generated file uses the base that is active (uncommented) in
  `trophy_cup.scad`. To publish a different base, switch the `include` line in
  the source and rebuild.
- The Customizer shows the same parameters for the source and the generated
  file: the ones in the visible groups at the top of `trophy_cup.scad`
  (`show_base`, `wall`, `seat_depth`, `handles_on`, `handle_low_t`,
  `handle_rim_overlap`). Everything else, including all of the inlined base's
  variables, sits in the `[Hidden]` group. To expose another parameter, move it
  above `/* [Hidden] */` in the source with a one-line description above it
  and a `[min:step:max]` range checked against the asserts.
- The included file's modules and top-level geometry are moved to the end of
  the generated file. The Customizer stops reading parameters at the first
  module, so this keeps the layout working if parameters ever follow the
  `include`. The model itself is unchanged.
- `--verify` checks both: the source and the generated file must render the
  same mesh and export the same Customizer parameters (needs OpenSCAD Nightly
  for the parameter export).
- To add another model, append its `(source, output)` pair to `TARGETS` at the
  top of the script.
- Claude Code runs the build automatically: a PostToolUse hook in
  [.claude/settings.json](.claude/settings.json) regenerates the outputs whenever
  Claude edits a `src/` `.scad`, and warns if it edits a generated file.
  Edits made outside Claude still need a manual run (or `--check` before committing).
