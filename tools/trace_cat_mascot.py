"""Trace the cat mascot's two pictures (Santa hat, plain) for src/cat_mascot/cat_mascot.scad.

    python tools/trace_cat_mascot.py           # writes src/cat_mascot/cat_mascot_<design>_trace.scad
    python tools/trace_cat_mascot.py --check   # also build/cat_mascot_<design>/check.png

Both pictures are clean flat-color art on white: a black cat with a gold outline and gold
markings, white eyes and teeth (and the hat's red, with white fur). The steps are in
tools/flat_trace.py; the settings for each picture are below.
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
        "palette": {"black": (0, 1, 0), "gold": (250, 181, 16), "white": (253, 253, 253),
                    "red": (205, 11, 3)},
        "order": ["gold", "white", "red"],
    },
    {
        **COMMON,
        "name": "cat_mascot_plain",
        "title": "Cat mascot",
        "prefix": "PLAIN",
        "image": "src/cat_mascot/reference/cat_mascot_plain_reference.png",
        "data": "src/cat_mascot/cat_mascot_plain_trace.scad",
        "palette": {"black": (0, 1, 0), "gold": (250, 194, 9), "white": (253, 253, 253)},
        "order": ["gold", "white"],
    },
]

if __name__ == "__main__":
    for cfg in CONFIGS:
        print(f"== {cfg['name']}")
        run(cfg)
