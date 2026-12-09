"""Trace the cat mascot's pictures (Santa hat, plain, art teacher in a Santa hat) for
src/cat_mascot/cat_mascot.scad.

    python tools/trace_cat_mascot.py           # writes src/cat_mascot/cat_mascot_<design>_trace.scad
    python tools/trace_cat_mascot.py --check   # also build/cat_mascot_<design>/check.png
    python tools/trace_cat_mascot.py cat_mascot_art_teacher_santa   # only that picture

The pictures are clean flat-color art on white: a black cat with a gold outline and gold
markings, white eyes and teeth (and the hat's red, with white fur; the art teacher also has a
brush and a palette of paints). The steps are in tools/flat_trace.py; the settings for each
picture are below.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from flat_trace import run  # noqa: E402

COMMON = {
    "tracer": "cat_mascot",
    "background": "white",
    "base": "black",               # the cat's body, and the whole back
    "min_width_mm": 90,            # smallest width the model allows; narrow places checked at it
}

CONFIGS = [
    {
        **COMMON,
        "name": "cat_mascot_santa",
        "title": "Cat mascot in a Santa hat",
        "prefix": "SANTA",
        "image": "src/cat_mascot/reference/cat_mascot_santa_reference.png",
        "data": "src/cat_mascot/cat_mascot_santa_trace.scad",
        # colors as they are in the picture (k-means of its pixels)
        "palette": {"black": (0, 0, 0), "gold": (253, 182, 2), "white": (254, 254, 254),
                    "red": (192, 1, 0)},
        "order": ["gold", "white", "red"],
    },
    {
        **COMMON,
        "name": "cat_mascot_plain",
        "title": "Cat mascot",
        "prefix": "PLAIN",
        "image": "src/cat_mascot/reference/cat_mascot_plain_reference.png",
        "data": "src/cat_mascot/cat_mascot_plain_trace.scad",
        "palette": {"black": (0, 0, 0), "gold": (253, 188, 4), "white": (254, 254, 254)},
        "order": ["gold", "white"],
    },
    {
        **COMMON,
        "name": "cat_mascot_art_teacher_santa",
        "title": "Cat mascot as an art teacher in a Santa hat",
        "prefix": "ART_SANTA",
        "image": "src/cat_mascot/reference/cat_mascot_art_teacher_santa_reference.png",
        "data": "src/cat_mascot/cat_mascot_art_teacher_santa_trace.scad",
        # every color of the picture gets a part of its own, so each can be given any filament
        "palette": {"black": (0, 1, 0), "gold": (254, 188, 3), "white": (254, 254, 254),
                    "red": (191, 3, 1), "brown": (119, 48, 1), "gray": (184, 184, 185),
                    "blue": (0, 121, 253), "green": (14, 147, 15)},
        # parts of their own all the same: the yellow paint blob on the palette (the outline's
        # gold), and the red of the brush and of the palette's paint blob (the hat stays "red")
        "split": {"yellow": ("gold", [(965, 565)]),
                  "brush_red": ("red", [(560, 430)]),
                  "palette_red": ("red", [(1055, 495)])},
        # brush: red paint over the brown bristles, gray ferrule over the handle; paint over palette
        "order": ["gold", "white", "brown", "gray", "red", "brush_red", "yellow", "palette_red",
                  "blue", "green"],
    },
]

if __name__ == "__main__":
    for cfg in CONFIGS:
        print(f"== {cfg['name']}")
        run(cfg)
