"""Printability check for an STL or 3MF mesh, as it sits (z up, bed at the lowest point).

    python mesh_check.py part.stl
    python mesh_check.py part.3mf --overhang 50 --json
    python mesh_check.py part.stl --bed 256x256x256

Reports
  - size, and whether it fits the build volume (Bambu P1S: 256 x 256 x 256 mm)
  - watertight / manifold: open (boundary) edges, edges shared by 3+ faces, flipped faces
  - volume and solid mass (an upper bound: real prints are walls + infill)
  - separate bodies (shells), and any that float above the bed (need support, or a mistake)
  - bed contact area vs. footprint (adhesion and tipping risk)
  - overhang regions steeper than --overhang degrees from vertical (default 45), grouped into
    connected patches with z range and xy extent. Horizontal "ceilings" are listed apart:
    each is either a bridge (fine if short and supported at both ends) or needs support.

It is a heuristic screen, not a slicer. A flagged overhang can be fine (a short bridge, a
chamfered edge, a hole top under ~8 mm); an unflagged model can still fail (thin walls are
not detected). Read the regions against the renders, then decide.

Exit code: 0 = no blocking problems, 1 = blocking problems (not watertight, doesn't fit,
floating bodies), 2 = could not read the file.
"""
import argparse
import json
import math
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import numpy as np

DENSITY = {'PLA': 1.24, 'PETG': 1.27, 'PCTG': 1.27, 'PLA-CF': 1.22, 'ASA': 1.05,
           'ASA-CF': 1.02, 'ABS': 1.04}
BED_TOL = 0.02     # mm: faces within this of the lowest z count as touching the bed


# ---------------------------------------------------------------- loading

def load_stl(path):
    data = Path(path).read_bytes()
    if len(data) >= 84:
        n = struct.unpack_from('<I', data, 80)[0]
        if 84 + 50 * n == len(data):
            rec = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
            tri = np.frombuffer(data, dtype=rec, count=n, offset=84)['v'].astype(np.float64)
            return tri
    txt = data.decode('utf-8', errors='replace')
    nums = re.findall(r'vertex\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)', txt)
    if not nums or len(nums) % 3:
        raise ValueError('not a readable STL')
    return np.array(nums, dtype=np.float64).reshape(-1, 3, 3)


def _ns(tag):
    return tag.split('}', 1)[1] if '}' in tag else tag


def load_3mf_parts(path):
    """Triangles of every mesh in every build item, with transforms and components resolved."""
    # Streamed with iterparse: building the whole element tree of a big slicer 3MF (hundreds
    # of thousands of triangles) takes gigabytes and crashed the parser.
    z = zipfile.ZipFile(path)
    models = [n for n in z.namelist() if n.lower().endswith('.model')]
    objects = {}      # (part, id) -> dict(mesh=(V,F) or None, comps=[(part, id, M)])
    root_part = None
    build = []
    for part in models:
        partname = '/' + part.lstrip('/')
        items, cur, verts, tris, comps = [], None, [], [], []
        with z.open(part) as fh:
            for ev, el in ET.iterparse(fh, events=('start', 'end')):
                tag = _ns(el.tag)
                if ev == 'start':
                    if tag == 'object':
                        cur, verts, tris, comps = el.get('id'), [], [], []
                    continue
                if tag == 'vertex':
                    verts.append((float(el.get('x')), float(el.get('y')), float(el.get('z'))))
                elif tag == 'triangle':
                    tris.append((int(el.get('v1')), int(el.get('v2')), int(el.get('v3'))))
                elif tag == 'component':
                    comps.append((_path_attr(el) or partname, el.get('objectid'), _matrix(el.get('transform'))))
                elif tag == 'item':
                    items.append((el.get('objectid'), el.get('transform'), _path_attr(el)))
                elif tag == 'object':
                    mesh = None
                    if tris:
                        mesh = (np.array(verts, dtype=np.float64).reshape(-1, 3),
                                np.array(tris, dtype=np.int64).reshape(-1, 3))
                    objects[(partname, cur)] = {'mesh': mesh, 'comps': comps}
                    verts, tris = [], []
                if tag in ('vertex', 'triangle', 'component', 'item', 'object', 'metadata'):
                    el.clear()
        if items and (root_part is None or '3dmodel' in part.lower()):
            root_part, build = partname, items

    def tris(part, oid, M, depth=0):
        if depth > 16:
            return []
        e = objects.get((part, oid))
        if e is None:
            return []
        out = []
        if e['mesh'] is not None:
            V, F = e['mesh']
            Vt = V @ M[:3, :3].T + M[:3, 3]
            out.append(Vt[F])
        for cpart, cid, CM in e['comps']:
            out += tris(cpart, cid, M @ CM, depth + 1)
        return out

    parts = []        # (build item index, triangles) for every mesh (part) of every build item
    for k, (oid, tr, p) in enumerate(build):
        for t in tris(p or root_part, oid, _matrix(tr)):
            parts.append((k, t))
    if not parts:     # no build section: take every mesh as is
        for k, e in enumerate(objects.values()):
            if e['mesh'] is not None:
                V, F = e['mesh']
                parts.append((k, V[F]))
    if not parts:
        raise ValueError('no meshes in 3MF')
    return parts


def load_3mf(path):
    """One triangle array per build item (a slicer object), its parts concatenated."""
    by_item = {}
    for k, t in load_3mf_parts(path):
        by_item.setdefault(k, []).append(t)
    return [np.concatenate(v) for _, v in sorted(by_item.items())]


def _path_attr(el):
    for k, v in el.attrib.items():
        if _ns(k) == 'path':
            return v
    return None


def _matrix(s):
    M = np.eye(4)
    if s:
        a = [float(x) for x in s.split()]
        if len(a) == 12:   # 3MF: m00 m01 m02 m10 m11 m12 m20 m21 m22 m30 m31 m32 (row vectors)
            R = np.array(a[:9]).reshape(3, 3)
            M[:3, :3] = R.T
            M[:3, 3] = a[9:12]
    return M


def load(path):
    """Mesh plus the build-item index of every face (STL: all 0). Each part (mesh) of a 3MF is
    welded on its own, so colour parts that touch don't count as non-manifold."""
    p = str(path).lower()
    parts = load_3mf_parts(path) if p.endswith('.3mf') else [(0, load_stl(path))]
    Vs, Fs, items, off = [], [], [], 0
    for k, t in parts:
        V, F = weld(t)
        Vs.append(V)
        Fs.append(F + off)
        items.append(np.full(len(F), k))
        off += len(V)
    return np.concatenate(Vs), np.concatenate(Fs), np.concatenate(items)


def point_in_tris(P, T):
    """For 2D points P (n,2) and triangles T (m,3,2): bool (n,) = inside any triangle."""
    if len(P) == 0 or len(T) == 0:
        return np.zeros(len(P), bool)
    a, b, c = T[:, 0], T[:, 1], T[:, 2]

    def side(p, u, v):
        return (v[None, :, 0] - u[None, :, 0]) * (p[:, None, 1] - u[None, :, 1]) - \
               (v[None, :, 1] - u[None, :, 1]) * (p[:, None, 0] - u[None, :, 0])
    d1, d2, d3 = side(P, a, b), side(P, b, c), side(P, c, a)
    eps = 1e-9
    neg = (d1 < -eps) | (d2 < -eps) | (d3 < -eps)
    pos = (d1 > eps) | (d2 > eps) | (d3 > eps)
    return (~(neg & pos)).any(axis=1)


def weld(tri):
    pts = tri.reshape(-1, 3)
    q = np.round(pts / 1e-5).astype(np.int64)
    _, first, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    V = pts[first]
    F = inv.reshape(-1, 3)
    return V, F


# ---------------------------------------------------------------- helpers

class DSU:
    def __init__(self, n):
        self.p = np.arange(n)

    def find(self, x):
        p = self.p
        r = x
        while p[r] != r:
            r = p[r]
        while p[x] != r:
            p[x], x = r, p[x]
        return r

    def union_pairs(self, a, b):
        for x, y in zip(a.tolist(), b.tolist()):
            rx, ry = self.find(x), self.find(y)
            if rx != ry:
                self.p[ry] = rx

    def labels(self):
        return np.array([self.find(i) for i in range(len(self.p))])


def components(n, a, b):
    """Connected-component label per node for an undirected graph given as edge arrays."""
    try:
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        g = coo_matrix((np.ones(len(a), dtype=np.int8), (a, b)), shape=(n, n))
        return connected_components(g, directed=False)[1]
    except ImportError:
        d = DSU(n)
        d.union_pairs(a, b)
        return d.labels()


def edge_table(F):
    """Undirected edges with the faces that use them."""
    nv = int(F.max()) + 1 if len(F) else 0
    a = F[:, [0, 1, 2]].reshape(-1)
    b = F[:, [1, 2, 0]].reshape(-1)
    face = np.repeat(np.arange(len(F)), 3)
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    key = lo * nv + hi
    dkey = a * nv + b
    return key, dkey, face


# ---------------------------------------------------------------- analysis

def _fits(size, bed):
    return bool((size[0] <= bed[0] and size[1] <= bed[1] or size[1] <= bed[0] and size[0] <= bed[1])
                and size[2] <= bed[2])


def analyse(V, F, item=None, overhang_deg=45.0, bed=(256, 256, 256), material='PLA'):
    rep = {'warnings': [], 'blocking': []}
    if item is None:
        item = np.zeros(len(F), int)
    degenerate = (F[:, 0] == F[:, 1]) | (F[:, 1] == F[:, 2]) | (F[:, 0] == F[:, 2])
    rep['degenerate_faces'] = int(degenerate.sum())
    F, item = F[~degenerate], item[~degenerate]
    tri = V[F]
    lo, hi = tri.reshape(-1, 3).min(0), tri.reshape(-1, 3).max(0)
    size = hi - lo
    rep['triangles'] = int(len(F))
    rep['bbox_min'] = lo.round(3).tolist()
    rep['bbox_max'] = hi.round(3).tolist()
    rep['size_mm'] = size.round(2).tolist()

    # fit: per build item (a 3MF can hold several objects or plates), then the whole set
    item_sizes = []
    for i in np.unique(item):
        t = tri[item == i].reshape(-1, 3)
        item_sizes.append(t.max(0) - t.min(0))
    rep['build_items'] = len(item_sizes)
    worst = max(item_sizes, key=lambda s: max(s[0], s[1], s[2]))
    rep['fits_build_volume'] = all(_fits(s, bed) for s in item_sizes)
    if not rep['fits_build_volume']:
        rep['blocking'].append(f'Too big for the {bed[0]:g}x{bed[1]:g}x{bed[2]:g} mm build volume: '
                               f'{worst[0]:.1f} x {worst[1]:.1f} x {worst[2]:.1f} mm. Split it or reorient.')
    elif not _fits(size, bed):
        rep['warnings'].append(f'Every object fits, but all {len(item_sizes)} together span '
                               f'{size[0]:.0f} x {size[1]:.0f} mm: several plates, or a set to arrange.')
    elif max(size[0], size[1]) > bed[0] - 6:
        rep['warnings'].append('Within 6 mm of the bed edge in X or Y: leaves no room for a brim or skirt.')
    if abs(lo[2]) > 0.01:
        rep['warnings'].append(f'Lowest point is at z = {lo[2]:.3f}, not 0. The slicer drops it to the bed, '
                               'but check the orientation in the source is the one you intend.')

    # manifold
    key, dkey, face = edge_table(F)
    ukeys, ucount = np.unique(key, return_counts=True)
    boundary = int((ucount == 1).sum())
    nonmani = int((ucount > 2).sum())
    _, dcount = np.unique(dkey, return_counts=True)
    flipped = int((dcount > 1).sum())
    rep['open_edges'] = boundary
    rep['nonmanifold_edges'] = nonmani
    rep['inconsistent_edges'] = flipped
    rep['watertight'] = boundary == 0
    rep['manifold'] = boundary == 0 and nonmani == 0 and flipped == 0
    if boundary:
        rep['blocking'].append(f'{boundary} open edges: the mesh has holes (not watertight).')
    if nonmani:
        rep['warnings'].append(f'{nonmani} edges shared by 3+ faces (bodies touching along an edge, '
                               'or coincident faces). Overlap them by 0.01 mm or separate them.')
    if flipped:
        rep['warnings'].append(f'{flipped} edges with inconsistent winding (flipped faces).')

    # volume
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area2 = np.linalg.norm(cross, axis=1)
    area = area2 / 2
    vol = float(np.einsum('ij,ij->i', tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() / 6.0)
    rep['surface_area_mm2'] = round(float(area.sum()), 1)
    rep['volume_cm3'] = round(abs(vol) / 1000, 3)
    if vol < 0:
        rep['warnings'].append('Signed volume is negative: normals point inward (inside-out mesh).')
    rep['solid_mass_g'] = {m: round(abs(vol) / 1000 * d, 1) for m, d in DENSITY.items()}
    rep['material'] = material

    # bodies
    vlab = components(len(V), np.concatenate([F[:, 0], F[:, 1]]), np.concatenate([F[:, 1], F[:, 2]]))
    flab = vlab[F[:, 0]]
    bodies = []
    for lab in np.unique(flab):
        m = flab == lab
        t = tri[m].reshape(-1, 3)
        bv = float(np.einsum('ij,ij->i', tri[m][:, 0], np.cross(tri[m][:, 1], tri[m][:, 2])).sum() / 6.0)
        bodies.append({'label': int(lab), 'triangles': int(m.sum()), 'zmin': round(float(t[:, 2].min()), 3),
                       'zmax': round(float(t[:, 2].max()), 3),
                       'xy_min': t[:, :2].min(0).round(2).tolist(), 'xy_max': t[:, :2].max(0).round(2).tolist(),
                       'volume_cm3': round(bv / 1000, 4)})
    bodies.sort(key=lambda b: -abs(b['volume_cm3']))
    rep['bodies'] = len(bodies)
    def overlaps_xy(b, o):
        return (b['xy_min'][0] < o['xy_max'][0] and o['xy_min'][0] < b['xy_max'][0] and
                b['xy_min'][1] < o['xy_max'][1] and o['xy_min'][1] < b['xy_max'][1])

    # above the bed: either resting on another body (multi-colour parts, an assembly exported
    # together) or truly in mid-air. Negative volume = a void inside another body, not a part.
    floating, resting = [], []
    for b in bodies:
        if b['zmin'] <= lo[2] + 0.05 or b['volume_cm3'] <= 0:
            continue
        under = [o for o in bodies if o is not b and o['zmin'] < b['zmin'] - 0.01
                 and o['zmax'] >= b['zmin'] - 0.05 and overlaps_xy(b, o)]
        (resting if under else floating).append(b)
    rep['body_list'] = bodies[:12]
    rep['floating_bodies'] = floating
    rep['resting_bodies'] = len(resting)
    if floating:
        rep['blocking'].append(f'{len(floating)} body/bodies start above the bed (lowest at z = '
                               f'{min(b["zmin"] for b in floating):.2f}) with nothing under them: they print '
                               'in mid-air. Join them to the part (overlap 0.01+ mm) or support them.')
    if resting:
        rep['warnings'].append(f'{len(resting)} body/bodies sit on top of another body instead of being unioned '
                               'with it. Right for multi-colour parts loaded as one object; otherwise union them.')
    elif len(bodies) > 1 and not floating:
        rep['warnings'].append(f'{len(bodies)} separate bodies. Fine if they are meant to be separate parts '
                               '(or a multi-colour set); otherwise something is not unioned.')

    # bed contact
    n = cross / np.where(area2[:, None] == 0, 1, area2[:, None])
    nz = n[:, 2]
    on_bed = (tri[:, :, 2].max(1) <= lo[2] + BED_TOL) & (nz < -0.999)
    contact = float(area[on_bed].sum())
    foot = float(size[0] * size[1])
    rep['bed_contact_mm2'] = round(contact, 1)
    rep['footprint_mm2'] = round(foot, 1)
    if contact < 1.0:
        rep['blocking'].append('Nothing sits flat on the bed (no downward faces at the lowest z). '
                               'Add a flat base, or cut a flat on the part.')
    else:
        slender = size[2] / math.sqrt(contact)
        if contact < 0.05 * foot and size[2] > 10:
            rep['warnings'].append(f'Small bed contact ({contact:.0f} mm2) for its footprint ({foot:.0f} mm2): '
                                   'adhesion risk. Consider a flatter base, a brim, or another orientation.')
        if slender > 6:
            rep['warnings'].append(f'Tall and narrow (height / sqrt(contact) = {slender:.1f}): may wobble or '
                                   'snap off at the top. Widen the base or add a brim.')

    # overhangs: angle from vertical = asin(-nz) for downward faces
    with np.errstate(invalid='ignore'):
        ang = np.degrees(np.arcsin(np.clip(-nz, -1, 1)))
    over = (ang > overhang_deg + 0.5) & ~on_bed & (area > 0)   # +0.5: exact 45 deg chamfers are fine
    rep['overhang_threshold_deg'] = overhang_deg
    rep['overhang_area_mm2'] = round(float(area[over].sum()), 1)
    regions = []
    rest_area = 0.0
    up = nz > 0.02
    tz_lo, tz_hi = tri[:, :, 2].min(1), tri[:, :, 2].max(1)

    def resting_on_other(fi):
        """Downward faces (flat or sloped) lying on an upward face of a different body: a
        multi-colour detail sitting in its pocket, a part stacked on another. Samples points on
        the region and looks for another body's upward surface 0-0.1 mm directly below each."""
        pts = tri[fi].mean(1)
        if len(pts) > 200:
            pts = pts[np.linspace(0, len(pts) - 1, 200).astype(int)]
        zlo, zhi = pts[:, 2].min() - 0.15, pts[:, 2].max() + 0.05
        cand = up & (flab != flab[fi[0]]) & (tz_hi >= zlo) & (tz_lo <= zhi)
        if not cand.any():
            return False
        T = tri[cand]
        hit = np.zeros(len(pts), bool)
        for s in range(0, len(T), 3000):
            Tc = T[s:s + 3000]
            a, b, c = Tc[:, 0], Tc[:, 1], Tc[:, 2]
            # barycentric coordinates of every point in every candidate triangle (xy)
            v0, v1 = b[:, :2] - a[:, :2], c[:, :2] - a[:, :2]
            den = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]
            ok = np.abs(den) > 1e-12
            v2 = pts[:, None, :2] - a[None, :, :2]
            with np.errstate(divide='ignore', invalid='ignore'):
                u = (v2[..., 0] * v1[:, 1] - v1[:, 0] * v2[..., 1]) / den
                w = (v0[:, 0] * v2[..., 1] - v2[..., 0] * v0[:, 1]) / den
            inside = ok & (u >= -1e-6) & (w >= -1e-6) & (u + w <= 1 + 1e-6)
            zt = a[:, 2] + u * (b[:, 2] - a[:, 2]) + w * (c[:, 2] - a[:, 2])
            gap = pts[:, None, 2] - zt
            hit |= (inside & (gap >= -0.02) & (gap <= 0.1)).any(axis=1)
        return hit.mean() >= 0.8

    if over.any():
        idx = np.nonzero(over)[0]
        # union overhang faces that share an edge
        order = np.argsort(key, kind='stable')
        ks, fs = key[order], face[order]
        same = ks[1:] == ks[:-1]
        fa, fb = fs[:-1][same], fs[1:][same]
        both = over[fa] & over[fb]
        labs = components(len(F), fa[both], fb[both])[idx]
        for lab in np.unique(labs):
            fi = idx[labs == lab]
            ar = float(area[fi].sum())
            if ar < 1.0:
                continue
            t = tri[fi].reshape(-1, 3)
            flat = ang[fi] > 89.0
            if resting_on_other(fi):
                rest_area += ar
                continue
            regions.append({
                'area_mm2': round(ar, 1),
                'z': [round(float(t[:, 2].min()), 2), round(float(t[:, 2].max()), 2)],
                'xy_min': t[:, :2].min(0).round(1).tolist(),
                'xy_max': t[:, :2].max(0).round(1).tolist(),
                'max_angle': round(float(ang[fi].max()), 1),
                'kind': 'ceiling/bridge' if flat.mean() > 0.9 else 'sloped overhang',
            })
    regions.sort(key=lambda r: -r['area_mm2'])
    rep['overhang_area_mm2'] = round(float(area[over].sum()) - rest_area, 1)
    rep['resting_on_other_body_mm2'] = round(rest_area, 1)
    rep['overhang_regions'] = regions[:10]
    rep['overhang_region_count'] = len(regions)
    for r in regions[:10]:
        if r['kind'] == 'ceiling/bridge':
            span = min(r['xy_max'][0] - r['xy_min'][0], r['xy_max'][1] - r['xy_min'][1])
            r['shorter_span_mm'] = round(span, 1)
            if span > 30:
                rep['warnings'].append(f'Horizontal ceiling at z = {r["z"][0]} spans {span:.0f} mm on its short '
                                       'side: long bridge, or unsupported if not held at both ends.')
    steep = [r for r in regions if r['kind'] == 'sloped overhang' and r['max_angle'] > 60 and r['area_mm2'] > 20]
    if steep:
        rep['warnings'].append(f'{len(steep)} sloped overhang region(s) steeper than 60 deg from vertical with '
                               '20+ mm2: likely to need support or a redesign (chamfer, teardrop, reorient).')

    rep['ok'] = not rep['blocking']
    return rep


def print_report(path, r):
    print(f'Mesh check: {path}')
    s = r['size_mm']
    print(f'  size        {s[0]} x {s[1]} x {s[2]} mm   ({r["triangles"]} triangles)')
    print(f'  fits bed    {"yes" if r["fits_build_volume"] else "NO"}')
    print(f'  watertight  {"yes" if r["watertight"] else "NO"}  ({r["open_edges"]} open edges)')
    print(f'  manifold    {"yes" if r["manifold"] else "no"}  ({r["nonmanifold_edges"]} edges on 3+ faces, '
          f'{r["inconsistent_edges"]} flipped)')
    print(f'  volume      {r["volume_cm3"]} cm3   solid {r["material"]} = '
          f'{r["solid_mass_g"].get(r["material"], "?")} g (upper bound; the slicer gives the real figure)')
    extra = []
    if r['floating_bodies']:
        extra.append(f'{len(r["floating_bodies"])} floating')
    if r['resting_bodies']:
        extra.append(f'{r["resting_bodies"]} resting on another body')
    print(f'  bodies      {r["bodies"]}' + (f'  ({", ".join(extra)})' if extra else '')
          + (f' in {r["build_items"]} objects' if r['build_items'] > 1 else ''))
    print(f'  bed contact {r["bed_contact_mm2"]} mm2 of {r["footprint_mm2"]} mm2 footprint')
    print(f'  overhangs   {r["overhang_area_mm2"]} mm2 steeper than {r["overhang_threshold_deg"]} deg from vertical, '
          f'{r["overhang_region_count"]} region(s)'
          + (f'; {r["resting_on_other_body_mm2"]} mm2 more rests on other bodies (ignored)'
             if r['resting_on_other_body_mm2'] else ''))
    for g in r['overhang_regions']:
        extra = f', short span {g["shorter_span_mm"]} mm' if 'shorter_span_mm' in g else ''
        print(f'     - {g["kind"]:15s} {g["area_mm2"]:8.1f} mm2  z {g["z"][0]}..{g["z"][1]}  '
              f'x {g["xy_min"][0]}..{g["xy_max"][0]}  y {g["xy_min"][1]}..{g["xy_max"][1]}  '
              f'max {g["max_angle"]} deg{extra}')
    for b in r['blocking']:
        print(f'  BLOCKING  {b}')
    for w in r['warnings']:
        print(f'  warning   {w}')
    print('  RESULT    ' + ('OK' if r['ok'] else 'PROBLEMS - fix the BLOCKING items'))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mesh')
    ap.add_argument('--overhang', type=float, default=45.0, help='degrees from vertical (default 45)')
    ap.add_argument('--bed', default='256x256x256', help='build volume WxDxH mm (default P1S)')
    ap.add_argument('--material', default='PLA', type=str.upper, choices=sorted(DENSITY))
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    try:
        V, F, item = load(a.mesh)
    except (OSError, ValueError, zipfile.BadZipFile, ET.ParseError) as e:
        print(f'Cannot read {a.mesh}: {e}', file=sys.stderr)
        sys.exit(2)
    bed = tuple(float(x) for x in a.bed.lower().split('x'))
    r = analyse(V, F, item, a.overhang, bed, a.material)
    for b in r['body_list']:
        b.pop('label', None)
    for b in r['floating_bodies']:
        b.pop('label', None)
    if a.json:
        print(json.dumps(r, indent=2))
    else:
        print_report(a.mesh, r)
    sys.exit(0 if r['ok'] else 1)


if __name__ == '__main__':
    main()
