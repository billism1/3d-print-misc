"""Combine per-colour STLs into one 3MF: a single object whose parts are the STLs.

    python stls_to_3mf.py out.3mf cookie.stl white.stl red.stl green.stl
    python stls_to_3mf.py out.3mf body.stl:#b06e36 icing.stl:#f4f1ea --name "Gingerbread knife"
    python stls_to_3mf.py out.3mf a.stl b.stl --separate        # separate objects instead of parts
    python stls_to_3mf.py out.3mf a.stl b.stl --separate --arrange   # ... laid out side by side

Why: the multi-colour workflow exports one STL per filament (part selector) so that each colour
is its own body. Loading them in Bambu Studio as "one object with parts" is a manual step every
time. This writes that object directly: open the 3MF and assign a filament to each part (part
names come from the file names; the colour, ":#rrggbb", is a display hint).

It also sidesteps OpenSCAD's own 3MF export, which crashes on some complex meshes in the 2026
Nightly while STL export of the same geometry works.

Parts keep their coordinates, so STLs exported from one .scad line up as designed. With
--arrange, separate objects (e.g. a cookie cutter, its stamp and handle, all modelled at the
origin) are moved into rows on a 256 mm plate instead, so they don't overlap.
"""
import argparse
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import mesh_check  # noqa: E402

PALETTE = ['#b06e36', '#f4f1ea', '#c8141a', '#1f8a3a', '#2b6cb0', '#1a1a1a', '#805ad5', '#dd6b20']

CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
 <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
 <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
</Types>
"""
RELS = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>
"""


def mesh_xml(V, F):
    vs = ''.join(f'<vertex x="{x:.5f}" y="{y:.5f}" z="{z:.5f}"/>' for x, y, z in V.tolist())
    ts = ''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in F.tolist())
    return f'<mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh>'


def arrange(parts, gap, plate=256.0):
    """Move the parts' meshes into rows (biggest first), the layout centred on the origin.
    Rows wrap at the plate width; a layout bigger than the plate is left for the slicer to split."""
    order = sorted(range(len(parts)), key=lambda i: -float(np.ptp(parts[i][2][:, 1])))
    rows, row, width = [], [], 0.0
    for i in order:
        w = float(np.ptp(parts[i][2][:, 0]))
        if row and width + gap + w > plate - 10:
            rows.append(row)
            row, width = [], 0.0
        width += (gap if row else 0) + w
        row.append(i)
    rows.append(row)
    heights = [max(float(np.ptp(parts[i][2][:, 1])) for i in r) for r in rows]
    y = (sum(heights) + gap * (len(rows) - 1)) / 2
    for r, h in zip(rows, heights):
        x = -(sum(float(np.ptp(parts[i][2][:, 0])) for i in r) + gap * (len(r) - 1)) / 2
        for i in r:
            V = parts[i][2]
            lo = V.min(axis=0)
            V += [x - lo[0], y - h - lo[1], -lo[2]]
            x += float(np.ptp(V[:, 0])) + gap
        y -= h + gap


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('out')
    ap.add_argument('stls', nargs='+', help='STL files, optionally path:#rrggbb')
    ap.add_argument('--name', help='object name (default: the output file name)')
    ap.add_argument('--separate', action='store_true', help='one object per STL instead of one object with parts')
    ap.add_argument('--arrange', action='store_true', help='with --separate: lay the objects out side by side')
    ap.add_argument('--gap', type=float, default=8, help='gap between arranged objects (mm, default 8)')
    a = ap.parse_args()
    if a.arrange and not a.separate:
        sys.exit('--arrange needs --separate (parts of one object keep their coordinates)')

    parts = []
    for i, spec in enumerate(a.stls):
        path, col = spec.rsplit(':#', 1) if ':#' in spec else (spec, '')
        col = ('#' + col) if col else PALETTE[i % len(PALETTE)]
        V, F = mesh_check.load(path)[:2]
        if len(F) == 0:
            sys.exit(f'{path}: empty mesh')
        parts.append((Path(path).stem, col.upper() + 'FF', V, F))

    if a.arrange:
        arrange(parts, a.gap)
    name = a.name or Path(a.out).stem
    mats = ''.join(f'<base name="{escape(n)}" displaycolor="{c}"/>' for n, c, _, _ in parts)
    objs = []
    for i, (n, _, V, F) in enumerate(parts):
        objs.append(f'<object id="{i + 2}" type="model" name="{escape(n)}" pid="1" pindex="{i}">{mesh_xml(V, F)}</object>')
    if a.separate:
        build = ''.join(f'<item objectid="{i + 2}"/>' for i in range(len(parts)))
    else:
        top = len(parts) + 2
        comps = ''.join(f'<component objectid="{i + 2}"/>' for i in range(len(parts)))
        objs.append(f'<object id="{top}" type="model" name="{escape(name)}"><components>{comps}</components></object>')
        build = f'<item objectid="{top}"/>'
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n'
             '<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
             f'<metadata name="Title">{escape(name)}</metadata>\n'
             f'<resources><basematerials id="1">{mats}</basematerials>{"".join(objs)}</resources>\n'
             f'<build>{build}</build>\n</model>\n')

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', CONTENT_TYPES)
        z.writestr('_rels/.rels', RELS)
        z.writestr('3D/3dmodel.model', model)
    tris = sum(len(p[3]) for p in parts)
    kind = 'objects' if a.separate else 'parts of one object'
    print(f'Wrote {out}  ({len(parts)} {kind}, {tris} triangles, {out.stat().st_size / 1024:.0f} KB)')
    for n, c, V, F in parts:
        print(f'  {n:40s} {c[:7]}  {len(F)} triangles')


if __name__ == '__main__':
    main()
