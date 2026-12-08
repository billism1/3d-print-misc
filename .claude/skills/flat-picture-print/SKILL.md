---
name: flat-picture-print
description: Turn a flat-color picture (a logo, a mascot, clip art, a drawing) into a flat multi-color plaque for the AMS, printed picture face down so the picture is as smooth as the plate, in the 3d-print-misc repo. Traces the picture into one polygon set per color, builds an OpenSCAD model with a part per filament, exports STLs and a one-object 3MF, and renders it. Use when the user wants a picture, logo, badge, sign, magnet, pin or "2D print" of an image made printable in several colors, even if they only say "make this image printable" or "print this logo flat".
---

# Flat picture print

A picture becomes a plaque of even thickness: the picture's colors fill the first ~1 mm on the
plate side, and the base color (usually the darkest, the color that fills the figure) runs on
to the back. Printed face down on a smooth plate, the picture comes out flat and glossy, with
no raised lines. The worked example is the cat mascot (`src/cat_mascot/`). Load the
**fdm-design** skill too: install paths, FDM rules, slicing, mesh check. Repo conventions are in
`CLAUDE.md`.

The techniques come from the sister repo `../3d-print-gingerbread-stuff` (photo tracing into
`<model>_trace.scad` data in picture pixels, `rounded_prism()`, one STL per color, the 3MF
builder, Blender renders). Look there for more examples; don't change it from here.

## 1. Pin down the job

Ask only what changes the design:
- Size: width in mm (the gingerbread cookies are 90-120 mm wide, 5 mm thick).
- Which colors, and which is the base (fills the figure and the back). Each color is an AMS slot
  (four at most) and a `part` value.
- Variants (e.g. with and without a Santa hat): one model with a `design` selector, one trace
  per picture.
- Someone else's logo or brand, or a picture that identifies a person or place: this repo is
  **public on GitHub**. Say so before anything is committed or pushed; the user decides.

## 2. Reference pictures

`src/<model>/reference/<model>_<variant>_reference.png` (snake_case). Moving pictures in from
elsewhere: copy, compare hashes, then remove the original.

Find the palette (the picture's flat colors) with k-means:

```python
import cv2, numpy as np
img = cv2.imread(path); lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
_, lbl, cent = cv2.kmeans(lab[::7], 6, None, (3, 20, 1.0), 3, cv2.KMEANS_PP_CENTERS)
# print each centre as RGB with its pixel count; the small clusters are anti-aliasing blends
```

## 3. Trace

Copy `tools/trace_cat_mascot.py` to `tools/trace_<model>.py`: one config per picture with
`palette` (RGB as in the picture), `background`, `base`, `order` (traced colors, lowest
priority first), `prefix` (variable names in the data file), `image`, `data`. The steps are in
`tools/flat_trace.py` (its docstring lists every setting). Run with `--check` and **look** at
`build/<name>/check.png` (picture and trace side by side), and crop and enlarge the fine parts
(face, small text) to compare closely.

- Anti-aliased edges are blends of two colors (gold into black is brown, nearer red than
  gold): the tracer matches every pixel to the line between each pair of palette colors, so
  they go to the nearer end. If slivers of a wrong color still show, check the palette values.
- "Narrow places" are parts of a color under ~0.45 mm at the smallest width: the tips of
  tapering strokes are expected (the slicer shortens them). Worry about narrow gaps that
  separate two pieces of one color: they close up in print.
- Enclosed background (a gap under a tail that the outline closes): `holes_px` seeds make it
  a hole. Otherwise background-colored areas inside the figure stay that color.
- Never edit the data file by hand: change the config and rerun.

## 4. Model

Copy `src/cat_mascot/cat_mascot.scad`: it includes `lib/flat_art.scad` and both trace files.
- The face is on z = 0, **mirrored left to right**, so the picture reads correctly when the
  print is turned over. `part = "preview"` and `display = true` show it face up.
- Colors are cut clear of the ones above them (`order`), the base is the plaque minus all of
  them, so colors meet exactly with no hairline of base between them.
- `color_depth` 1.0 mm by default: light colors (white, yellow) over black need about 1 mm
  to look solid. `face_chamfer` 0.4 mm (45 degrees, no elephant's-foot lip), `back_round`
  1.0 mm (`rounded_prism()`, a true sloped round).
- Parts: `preview`, `all` (one-color body, for the mesh check), one per color.

## 5. Export, render, check

- Add the variants to `MODELS` in `tools/export_model.py` and `IMAGES` in
  `tools/render_images.py`, then `python tools/export_model.py --all` (or one model, see its
  docstring) and `python tools/render_images.py <name>` (`--preview` for a quick look).
- Look at the renders. The 3MF's mesh check should give the same volume as the `all` body
  (colors partition it). A few "edges on 3+ faces" from `roof()` are normal.
- Estimate: `slice.py build/export/<name>_all.stl --plate smooth` gives single-color time and
  grams; the AMS swaps on the picture layers add to it.

## 6. Hand off

Print settings to give with it:
- Picture face down on a smooth plate (smooth PEI / High Temp plate), clean, no glue where the
  picture goes: the plate's finish is the picture's finish. The textured plate gives a matte
  textured picture instead.
- 0.20 mm layers (layer height doesn't change the face: fewer picture layers = fewer swaps).
- **Bottom shell layers at least color_depth / layer height** (5 for 1.0 mm at 0.2): otherwise
  the picture layers past the bottom shell print as sparse infill and the black shows through.
- Load the 3MF, assign a filament to each part. No supports.

Record the model's settled decisions under "Models" in `CLAUDE.md`.
