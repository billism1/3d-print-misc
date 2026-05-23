# Tiny Trophy

## Forgiving Tiny Cup Trophy for Silk/Metallic PLA

Yep, another over-engineered version of something tiny and simple. Somehow that's the fun part: modeling it in code, exposing every parameter, engineering it beyond all reason. Useful? No idea.

This is a tiny cup-style trophy designed to print *cleanly* at small scale, even on finicky silk and metallic PLA. It was built in OpenSCAD from revolved profiles and boolean-assembled parts, then exported and scaled down to its tiny final size for printing. The print file here gives you the finished, ready-to-slice model.

## What this is

A tiny cup trophy with optional handles, reworked to be forgiving at small scale. Two problems I hit on a similar model:

- Nasty overhangs where the cup meets the handles.
- Engraved letters printing as tiny unsupported islands that blob or fail with some of the more unforgiving filaments.

So this version rethinks the parts for robustness. The goal: keep the tiny charm, but make it forgiving for metallic/silk filament and small printers.

## What makes this one print well

- **Reduced overhangs in the handles**, printable without extra support for most filaments.
- **Bolder, simplified letterforms** with embedded letter depth, so characters get a solid backing instead of fragile floating strokes.
- **Text sits on the base skirt and is pushed into the model**, so every character has solid backing, no isolated extrusion paths, no overhangs.
- Proportions tuned so the cup, rim, and base read clearly even at this tiny scale.

## Print tips

- **Filaments tested:** Bambu Silk+ Gold PLA and Creality Hyper Series Yellow PLA. Both printed much cleaner with these tweaks.
- **Silk/metallic PLA:** slow the print speed, drop nozzle temp slightly, and use active part cooling to cut stringing and sheen artifacts.
- If your slicer preview shows rough overhangs around the ~100-110 layer band, try a touch more cooling there, a small brim, or scaling down slightly.
- Prints flat on its base, no supports needed for most filaments.
- **Print time:** ~17.5 minutes for the single-color (non-AMS) version; ~1 hour 11 minutes for the AMS multi-color version, depending on filament used.

## Base text options

The trophy base is engraved with text. Pick the vibe that fits; these are sized to fit the base skirt:

**Encouraging:** WELL DONE / NICE TRY / GOOD JOB / YAY YOU

**Cheeky:** OH WELL / FIRST LOSER / 2ND PLACE / 3RD PLACE

**Mildly rude:** WELL SHIT / #1 LOSER / IF U AINT 1st UR LAST *(yes, the Talladega Nights line)*

**Family-friendly:** BEST MOM / BEST DAD / BEST BOSS

## Source

OpenSCAD source and project files: https://github.com/billism1/3d-print-misc

## Shout-out

Thanks to MakerWorld user **53r** for the inspiration; their "You Tried, Here's a Trophy (World's Smallest)" is delightful: https://makerworld.com/en/models/1765359-you-tried-here-s-a-trophy-world-s-smallest

All respect to 53r: their trophy has an excellent silhouette. This version is my compromise to keep the tiny charm while being more forgiving to metallic/silk filament and small printers.
