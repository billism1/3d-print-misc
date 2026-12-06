
Tiny Trophy
===========

Yep, another over-engineered version of something small or simple. Somehow that's the fun part for me. Modeling it in code, exposing every parameter, engineering it beyond all reason. Useful? No idea.

A parametric cup-style trophy designed for small-object FDM printing and finicky filaments like silk/metallic PLA. Built in OpenSCAD from revolved profiles and boolean-assembled parts, the model generates the cup, rim, and optional handles from a few base parameters so you can scale or swap bases without hand-editing shapes. The tiny final print size is achieved by scaling the output in the `tiny_trophy.3mf` file, while the OpenSCAD source provides the core geometry and proportions.

Published on MakerWorld: https://makerworld.com/en/models/2835847-tiny-trophy#profileId-3160648

![Tiny Trophy OpenSCAD render](../images/tiny_trophy/tiny_trophy_openscad_01.png)

Shout-out
---------

Thanks to makerworld.com user 5er for the inspiration; their "World's Smallest Trophy" is delightful: https://makerworld.com/en/models/1765359-you-tried-here-s-a-trophy-world-s-smallest

What this is
------------

A parametric tiny trophy (cup + optional handles) designed to be forgiving at small scales. I observed common problems with similar tiny trophies: nasty overhangs in the cup/handle join, and engraved letters printing as tiny unsupported islands. This project rethinks the parts for robustness so even silk/metallic PLA comes out tidy.

What's included
--------------

- `trophy_cup.scad`: parametric cup script (revolved outer/inner profiles, handles, cavity).
- A set of interchangeable base files (`trophy_base_*.scad`). Include one at the top of the script to assemble the full trophy.
- `publication/trophy_cup_makerworld.scad`: generated single-file version for MakerWorld's Parametric Model Maker, with the active base inlined (MakerWorld can't load custom includes). Regenerate with `python build_makerworld.py` after editing any of the `.scad` files above; never edit it by hand.

Design choices
------------

- Parametric OpenSCAD design: scale by changing the included base's `base_width` and `total_height`.
- Reduced overhangs in the handles to improve small-scale printability.
- Handles designed to be printable without extra support for most filaments.
- Gentler curvature on the bottom of the cup means less overhang in that transition, avoiding the gnarly artifacts silk PLA tends to leave there.
- Simplified, bolder letterforms and an embedded letter depth in the included 3MF file, applied in Bambu Studio to avoid tiny floating strokes.
- Text is positioned on the base skirt and pushed into the model; this gives each character a solid backing, preventing overhangs and fragile isolated extrusion paths.

Print tips
----------

- Filaments tested (all printed with excellent results):
    - Creality Hyper PLA
    - Elegoo Silk PLA
    - Bambu Wood PLA
    - Bambu Silk+
    - Bambu Sparkle Classic Gold
    - SUNLU Meta PLA
- If you use silk/metallic PLA: slow print speed, slightly lower nozzle temps, and active part cooling help reduce stringing and sheen-related artifacts.
- If your slicer preview shows rough overhangs around the ~100–110 layer range, try reducing scale slightly, increasing cooling for that layer band, or adding a small brim.
- Orientation: the script is assembled to sit on the included base; use `show_base = false` to export the cup alone.

Usage
-----

- Open `trophy_cup.scad` in OpenSCAD. Select the base you want by toggling the `include` line near the top.
- Toggle `show_base` to render only the cup for separate exporting.
- The OpenSCAD source defines the full design, but the final tiny print scale is applied in `tiny_trophy.3mf`.
- For automated renders, use the included `render.ps1` script on Windows.

Suggested base text
-------------------

Choose the engraving text in the included 3MF file. The options below are sized for the trophy base and should fit well on the skirt.

Encouraging

- WELL DONE
- NICE TRY
- GOOD JOB
- YAY YOU

Cheeky

- OH WELL
- FIRST LOSER
- 2ND PLACE
- 3RD PLACE

Mildly rude

- WELL SHIT
- #1 LOSER
- IF U AINT 1st UR LAST *(yes, that Talladega Nights line; split across base facets as: "IF U", "AINT", "1st UR", "LAST")*

Family-friendly

- BEST MOM
- BEST DAD
- BEST BOSS

Notes
-----

With all respect to 5er: their trophy has an excellent silhouette. This version is my compromise to keep the tiny charm while being more forgiving to metallic/silk filaments and small printers.
