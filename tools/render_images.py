"""Render a model's images into images/<folder>/ (Blender, from the model's per-color STLs).

    python tools/render_images.py                          # every image, full quality
    python tools/render_images.py --preview                # quick look: half size, few samples
    python tools/render_images.py cat_mascot_santa         # only the named image(s)
    python tools/render_images.py --list                   # names of the images

For each image, OpenSCAD exports the model as one STL per color into build/render/, then
Blender renders them (tools/blender_render.py: Cycles, matte plastic, shadow floor).
Full renders go to images/<folder>/<name>.png; --preview renders go to build/render/.

Needs OpenSCAD Nightly (for the roof feature) and Blender 4.x. If they aren't in their usual
Program Files folders, set OPENSCAD and/or BLENDER to the executables. Runs from any folder.
Adapted from the 3d-print-gingerbread-stuff repo. To add an image, add an entry to IMAGES.
"""
import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
WORK = ROOT / "build" / "render"

# Render color of each filament (part name -> hex), in the order they're passed to Blender
COLORS = {"black": "#202020", "gold": "#f2b01e", "white": "#f4f1ea", "red": "#c62a22",
          "brown": "#7a3410", "gray": "#a9aaad", "yellow": "#ffcc1a", "blue": "#1f78f0",
          "green": "#1e9a2a", "brush_red": "#c62a22", "palette_red": "#c62a22"}

# name -> how to make it
#   scad:      model file, relative to the repo; exported once per color with -D <var>="<color>"
#   folder:    images/<folder>/ for the full render
#   var:       the variable that picks one color (default "part")
#   colors:    render colors to use instead of COLORS
#   defines:   extra -D overrides for the model
#   render:    blender_render.py camera/size options (python tools/blender_render.py -h)
IMAGES = {
    # flat plaques are rendered face up (display=true), as they're seen, not as they print
    "cat_mascot_santa": {
        "scad": "src/cat_mascot/cat_mascot.scad",
        "folder": "cat_mascot",
        "colors": {k: COLORS[k] for k in ("black", "gold", "white", "red")},
        "defines": {"design": "santa", "display": True},
        "render": ["--size", "1400x1150", "--azimuth", "-10", "--elevation", "60", "--layer-height", "0", "--exposure", "0.6"],
    },
    "cat_mascot_plain": {
        "scad": "src/cat_mascot/cat_mascot.scad",
        "folder": "cat_mascot",
        "colors": {k: COLORS[k] for k in ("black", "gold", "white")},
        "defines": {"design": "plain", "display": True},
        "render": ["--size", "1400x1050", "--azimuth", "-10", "--elevation", "60", "--layer-height", "0", "--exposure", "0.6"],
    },
    "cat_mascot_art_teacher_santa": {
        "scad": "src/cat_mascot/cat_mascot.scad",
        "folder": "cat_mascot",
        "colors": {k: COLORS[k] for k in ("black", "gold", "white", "red", "brown", "gray", "brush_red", "yellow",
                                               "palette_red", "blue", "green")},
        "defines": {"design": "art_teacher_santa", "display": True},
        "render": ["--size", "1300x1400", "--azimuth", "-10", "--elevation", "60", "--layer-height", "0", "--exposure", "0.6"],
    },
}

# Exit codes of a crashed process (segfault / access violation), not a design error
CRASH_CODES = {139, -11, 3221225477, -1073741819}


def find_openscad():
    if os.environ.get("OPENSCAD"):
        return os.environ["OPENSCAD"]
    nightly = Path(r"C:\Program Files\OpenSCAD (Nightly)\openscad.com")
    if nightly.exists():
        return str(nightly)
    found = shutil.which("openscad")
    if not found:
        sys.exit("OpenSCAD not found: install OpenSCAD Nightly or set OPENSCAD")
    return found


def pin_to_one_core():
    """This PC crashes at random under heavy load; single-core runs have been reliable.
    Child processes inherit this process's affinity."""
    if os.name == "nt":
        import ctypes
        k32 = ctypes.windll.kernel32
        k32.SetProcessAffinityMask(k32.GetCurrentProcess(), 4)


def run(cmd, what, attempts=3):
    """Run cmd; on a crash, retry pinned to one core."""
    for attempt in range(1, attempts + 1):
        p = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
        if p.returncode not in CRASH_CODES:
            return p
        print(f"  {what}: crashed (exit {p.returncode}), retrying on one core")
        pin_to_one_core()
    return p


def scad_value(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str) and v not in ("true", "false"):
        return f'"{v}"'
    return str(v)


def export_part(openscad, scad, var, part, out, defines):
    """Export one part as a binary STL; False if the model has nothing in that part."""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    cmd = [openscad, "--enable=roof", "--export-format", "binstl", "-o", str(out), "-D", f'{var}="{part}"']
    for k, v in defines.items():
        cmd += ["-D", f"{k}={scad_value(v)}"]
    cmd.append(str(scad))
    t = time.time()
    p = run(cmd, f"OpenSCAD {part}")
    text = p.stdout + p.stderr
    if "top level object is empty" in text.lower():          # Nightly prints it on stdout
        print(f"  {part}: nothing in this part, skipped")
        return False
    if p.returncode != 0 or not out.exists() or "ERROR" in text:
        print(text[-2000:])
        sys.exit(f"OpenSCAD failed on {part} (exit {p.returncode})")
    for line in p.stderr.splitlines():
        if "WARNING" in line:
            print(f"  {line.strip()}")
    print(f"  {part}: {time.time() - t:.0f} s -> {out.relative_to(ROOT)}")
    return True


def render(name, spec, parts, preview):
    out = WORK / f"{name}_preview.png" if preview else ROOT / "images" / spec["folder"] / f"{name}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, str(TOOLS / "blender_render.py")]
    cmd += [f"{stl}:{hexcol}" for stl, hexcol in parts]
    cmd += spec.get("render", []) + ["--out", str(out)]
    if preview:
        cmd.append("--preview")
    t = time.time()
    p = run(cmd, "Blender")
    if p.returncode != 0 or not out.exists():
        print(p.stdout[-2000:], p.stderr[-2000:])
        sys.exit(f"Blender render failed (exit {p.returncode})")
    print(f"  rendered in {time.time() - t:.0f} s -> {out.relative_to(ROOT)}")


def main():
    ap = argparse.ArgumentParser(description="Render the model images.")
    ap.add_argument("names", nargs="*", help="images to render (default: all)")
    ap.add_argument("--preview", action="store_true", help="half size, few samples, into build/render/")
    ap.add_argument("--list", action="store_true", help="list the image names and stop")
    args = ap.parse_args()

    if args.list:
        print("\n".join(IMAGES))
        return
    unknown = [n for n in args.names if n not in IMAGES]
    if unknown:
        sys.exit(f"Unknown image(s): {', '.join(unknown)}. Known: {', '.join(IMAGES)}")

    openscad = find_openscad()
    for name in args.names or IMAGES:
        spec = IMAGES[name]
        print(f"{name}:")
        parts = []
        for color, hexcol in spec.get("colors", COLORS).items():
            stl = WORK / f"{name}_{color}.stl"
            if export_part(openscad, ROOT / spec["scad"], spec.get("var", "part"), color, stl,
                           spec.get("defines", {})):
                parts.append((stl, hexcol))
        render(name, spec, parts, args.preview)


if __name__ == "__main__":
    main()
