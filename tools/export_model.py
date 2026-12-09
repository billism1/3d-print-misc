"""Export a multi-color model's print files into publication/<folder>/.

    python tools/export_model.py src/cat_mascot/cat_mascot.scad --name cat_mascot_santa \
        -D 'design="santa"' --colors black,gold,white,red
    python tools/export_model.py --all          # every model in MODELS below
    python tools/export_model.py cat_mascot_art_teacher_santa   # one model in MODELS

Writes, for an export named <name>:
  publication/<folder>/<name>_<color>.stl   one STL per color (part = "<color>"); colors the
                                            model doesn't use come out empty and are skipped
  publication/<folder>/<name>.3mf           the colors as one object with parts, ready to assign
                                            filaments in Bambu Studio (tools/stls_to_3mf.py:
                                            OpenSCAD's own 3MF export never gives that)
then runs tools/mesh_check.py on the one-color body (part = "all": watertight, bed contact,
overhangs), written to build/ (it's only checked, not published).
<folder> is the model's folder under src/ (src/cat_mascot/x.scad -> cat_mascot), or --folder.

Never write over a Bambu Studio project the user made (plates, filaments, settings): a 3MF that
Bambu Studio saved is left alone and the new one goes to build/export/ instead. Give a project a
name of its own, e.g. <name>-final.3mf, and re-import the parts into it after a change.
Adapted from the 3d-print-gingerbread-stuff repo. Needs OpenSCAD Nightly (roof feature).
"""
import argparse
import subprocess
import sys
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
from render_images import COLORS, export_part, find_openscad  # noqa: E402

# export name -> model, -D overrides, colors: what `--all` exports
MODELS = {
    "cat_mascot_santa": {"scad": "src/cat_mascot/cat_mascot.scad", "defines": {"design": "santa"},
                         "colors": ["black", "gold", "white", "red"]},
    "cat_mascot_plain": {"scad": "src/cat_mascot/cat_mascot.scad", "defines": {"design": "plain"},
                         "colors": ["black", "gold", "white"]},
    # an ornament (hanging loop): every color of the picture a part of its own
    "cat_mascot_art_teacher_santa": {"scad": "src/cat_mascot/cat_mascot.scad",
                                     "defines": {"design": "art_teacher_santa"},
                                     "colors": ["black", "gold", "white", "red", "brown", "gray",
                                                "brush_red", "yellow", "palette_red", "blue",
                                                "green"]},
}


def export_model(openscad, scad, name, colors, defines, folder=None, var="part", check=True):
    scad = Path(scad).resolve()
    if not scad.exists():
        sys.exit(f"{scad}: not found")
    folder = folder or (scad.parent.name if scad.parent.parent == ROOT / "src" else scad.stem)
    out_dir = ROOT / "publication" / folder
    print(f"{scad.relative_to(ROOT).as_posix()} {defines} -> publication/{folder}/{name}_*")

    parts = []
    for color in colors:
        stl = out_dir / f"{name}_{color}.stl"
        if export_part(openscad, scad, var, color, stl, defines):
            parts.append(f"{stl}:{COLORS[color]}" if color in COLORS else str(stl))
    if not parts:
        sys.exit("Nothing exported: does the model have a part selector with these colors?")

    three_mf = out_dir / f"{name}.3mf"
    if is_slicer_project(three_mf):
        three_mf = ROOT / "build" / "export" / f"{name}.3mf"
        three_mf.parent.mkdir(parents=True, exist_ok=True)
        print(f"  publication/{folder}/{name}.3mf is a Bambu Studio project (saved plates and "
              f"settings): left alone, the 3MF goes to {three_mf.relative_to(ROOT)}")
    p = subprocess.run([sys.executable, str(TOOLS / "stls_to_3mf.py"), str(three_mf), *parts, "--name", name],
                       capture_output=True, text=True)
    if p.returncode != 0:
        print(p.stdout, p.stderr)
        sys.exit("stls_to_3mf.py failed")
    print(f"  3MF: {three_mf.relative_to(ROOT)} ({len(parts)} parts)")

    if check:
        body = ROOT / "build" / "export" / f"{name}_all.stl"
        if export_part(openscad, scad, var, "all", body, defines):
            print("mesh check (one-color body):")
            subprocess.run([sys.executable, str(TOOLS / "mesh_check.py"), str(body)])


def is_slicer_project(path):
    """True if path is a 3MF that Bambu Studio saved as a project (not one stls_to_3mf.py wrote)."""
    try:
        with zipfile.ZipFile(path) as z:
            return "Metadata/project_settings.config" in z.namelist()
    except (FileNotFoundError, zipfile.BadZipFile):
        return False


def parse_define(d):
    """'design="plain"' -> ("design", "plain"); 'width=100' -> ("width", 100); true/false -> bool."""
    k, v = (s.strip() for s in d.split("=", 1))
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
        return k, v[1:-1]
    if v in ("true", "false"):
        return k, v == "true"
    try:
        return k, int(v)
    except ValueError:
        try:
            return k, float(v)
        except ValueError:
            return k, v


def main():
    sys.stdout.reconfigure(line_buffering=True)        # keep our lines in order with the subprocesses
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scad", nargs="?", help="the model, e.g. src/cat_mascot/cat_mascot.scad, or a name in MODELS")
    ap.add_argument("--all", action="store_true", help="export every model in MODELS")
    ap.add_argument("--name", help="export name (default: the file name)")
    ap.add_argument("--colors", default=",".join(COLORS), help=f"parts to export (default: {','.join(COLORS)})")
    ap.add_argument("--folder", help="publication/<folder>/ (default: the model's folder under src/)")
    ap.add_argument("--var", default="part", help='the variable that picks a part (default "part")')
    ap.add_argument("-D", dest="defines", action="append", default=[],
                    help="OpenSCAD -D override, e.g. -D 'design=\"plain\"' (repeatable)")
    ap.add_argument("--no-check", action="store_true", help="skip the mesh check of the one-color body")
    args = ap.parse_args()

    openscad = find_openscad()
    if args.all:
        for name, m in MODELS.items():
            export_model(openscad, ROOT / m["scad"], name, m["colors"], m["defines"], check=not args.no_check)
        return
    if not args.scad:
        ap.error("give a model, or --all")
    if args.scad in MODELS:
        m = MODELS[args.scad]
        export_model(openscad, ROOT / m["scad"], args.scad, m["colors"], m["defines"], check=not args.no_check)
        return
    defines = dict(parse_define(d) for d in args.defines)
    export_model(openscad, args.scad, args.name or Path(args.scad).stem,
                 [c.strip() for c in args.colors.split(",") if c.strip()], defines,
                 args.folder, args.var, not args.no_check)


if __name__ == "__main__":
    main()
