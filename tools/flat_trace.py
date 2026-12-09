"""Trace flat-color artwork (a logo, a mascot, clip art) into colored polygons for a flat
multi-color plaque printed picture face down.

Used by the tools/trace_<model>.py scripts: each holds one picture's settings and calls run().
Adapted from the photo tracing in the 3d-print-gingerbread-stuff repo (tools/cookie_trace.py),
for clean digital art instead of photos of cookies:

  1. every pixel is given the nearest color of the palette (Lab distance), after a small median
     blur that removes JPEG noise;
  2. the silhouette is everything except background-colored pixels joined to the picture's
     border (so white inside the figure, eyes and teeth, stays white); holes_px seeds mark
     enclosed background (a gap under a tail) that should be a hole instead;
  3. the colors are smoothed as one partition (each color's indicator blurred, every pixel takes
     the strongest), so neighbors keep sharing their boundary; specks smaller than speck_px are
     given to the color round them; "split" seeds then give chosen pieces of a color a color
     name of their own (a paint blob that's the same gold as the outline, so it can be given a
     filament of its own);
  4. narrow places are reported: parts of a color narrower than min_feature_mm at the smallest
     size the model allows (the slicer drops what's narrower than about one 0.42 mm line);
  5. each color except the base is traced as polygons (rings: outline, then holes), sub-pixel,
     smoothed and simplified. The base color (the body: it fills everything else and the whole
     back) isn't traced: the model makes it the silhouette minus the other colors.
     Colors meet exactly: each color's polygons are grown underlap_px under the colors above it
     in "order" (and out past the silhouette), and the model cuts every color clear of the ones
     above it and clips all of them to the outline. So no hairline of base color can open up
     between two colors that touch, nor between a color and the edge.
     The silhouette's long, nearly level (or upright) edges that lie on one line, like flat
     paw bottoms standing on one ground line, are snapped exactly onto it: the model's sloped
     edges (roof()) fail on edges that are almost, but not quite, in line, and leave a step.

The data file defines, with the setting "prefix" (e.g. SANTA) in front of each name:
  <P>_WIDTH_PX, <P>_HEIGHT_PX   the silhouette's size in the picture
  <P>_ORIGIN_PX                 the center of its bounding box: the model's origin
  <P>_LOOP_PX                   where a hanging loop goes: the top edge straight above the
                                silhouette's center of area, so an ornament hangs straight
  <P>_MIN_WIDTH                 the smallest width (mm) the detail was checked at
  <P>_OUTLINE                   the silhouette (one ring)
  <P>_<COLOR>                   pieces of each traced color: each a list of rings, outline first
Coordinates stay in picture pixels (x right, y down); the model maps them to mm.

--check writes build/<name>/check.png: the picture, and the traced colors with narrow places
marked in magenta, side by side.
"""
import argparse
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy import ndimage

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
UP = 4                     # contours are traced on the mask scaled up this much, for sub-pixel edges

DEFAULTS = {
    "palette": {},             # color name -> (r, g, b) as it appears in the picture
    "background": "white",     # palette color of the background round the figure
    "base": "black",           # the body color: not traced, it fills the rest and the back
    "order": [],               # traced colors, lowest priority first: where two meet, the
                               # later one keeps the boundary
    "min_width_mm": 90,        # smallest model width; narrow places are reported at this size
    "min_feature_mm": 0.45,    # narrower than this is reported (about one extrusion line)
    "median_px": 3,            # median blur before classifying (JPEG noise)
    "solid_rgb": 24,           # pixels this close (RGB distance) to a palette color take it
                               # before blends between two colors are considered
    "sigma_px": 1.0,           # smoothing of the color boundaries
    "outline_sigma_px": 2.0,   # smoothing of the silhouette
    "speck_px": 25,            # bits of a color smaller than this (px area) join their neighbors
    "holes_px": [],            # (x, y) seeds in enclosed background that should be holes
    "split": {},               # new color -> (palette color, [(x, y) seeds]): the pieces of the
                               # palette color under the seeds become the new color (add it to
                               # "order"); for a piece that's the same color as another but
                               # should get a filament of its own
    "underlap_px": 3,          # how far a color's polygons run under the colors above it
}


def disk(d):
    d = int(round(d)) | 1
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d, d))


def fill_holes(m):
    """A 0/1 mask with its holes filled (every blob)."""
    cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    f = np.zeros(m.shape, np.uint8)
    cv2.drawContours(f, cs, -1, 1, -1)
    return f


def largest(m):
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
    if n < 2:
        return m.astype(np.uint8)
    return (lab == 1 + np.argmax(st[1:, 4])).astype(np.uint8)


def contours(fmask, sigma_px, eps_px, offset=(0, 0)):
    """Rings (outer first, then holes) of the 0.5 level of a float mask, traced at UP x
    resolution, smoothed along the contour and simplified. Picture pixel coordinates.
    (From the gingerbread repo's cookie_trace.py.)"""
    big = cv2.resize(fmask, None, fx=UP, fy=UP, interpolation=cv2.INTER_LINEAR)
    b = (big > 0.5).astype(np.uint8)
    cs, hier = cv2.findContours(b, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    if not cs:
        return []
    hier = hier[0]
    out = []
    for i, c in enumerate(cs):
        if hier[i][3] != -1:
            continue                                       # holes are collected with their parent
        group = [c] + [cs[j] for j in range(len(cs)) if hier[j][3] == i]
        rings = []
        for k, g in enumerate(group):
            p = g[:, 0, :].astype(np.float64)
            if len(p) < 12:
                continue
            s = sigma_px * UP
            if s > 0:
                r = min(int(3 * s), len(p) // 2 - 1)
                w = np.exp(-0.5 * (np.arange(-r, r + 1) / s) ** 2)
                w /= w.sum()
                pp = np.concatenate([p[-r:], p, p[:r]])
                p = np.stack([np.convolve(pp[:, 0], w, "valid"), np.convolve(pp[:, 1], w, "valid")], 1)
            a = cv2.approxPolyDP(p.astype(np.float32).reshape(-1, 1, 2), eps_px * UP, True)[:, 0, :]
            if len(a) < 3:
                continue
            a = a / UP + np.array(offset) + (0.5 / UP - 0.5)    # pixel centers
            area = cv2.contourArea(a.astype(np.float32))
            if area < 4:
                if k == 0:
                    break
                continue
            rings.append(a)
        if rings:
            out.append(rings)
    return out


def level_edges(ring, tol_deg=1.0, tol_px=1.5, min_len_px=15):
    """The ring with its long, nearly level or upright edges snapped exactly level or upright,
    and those that lie on one line (within tol_px) onto the same line."""
    r = np.array(ring, np.float64)
    nxt = np.roll(np.arange(len(r)), -1)
    for ax in (1, 0):                                  # level edges share y, upright edges share x
        d = r[nxt] - r
        length = np.hypot(d[:, 0], d[:, 1])
        along = np.abs(d[:, 1 - ax])
        edges = [i for i in range(len(r)) if length[i] >= min_len_px
                 and np.degrees(np.arctan2(np.abs(d[i, ax]), along[i])) < tol_deg]
        edges.sort(key=lambda i: r[i, ax])
        groups = []
        for i in edges:
            if groups and abs(r[i, ax] - np.mean([r[j, ax] for j in groups[-1]])) <= tol_px:
                groups[-1].append(i)
            else:
                groups.append([i])
        for g in groups:
            pts = sorted({k for i in g for k in (i, nxt[i])})
            r[pts, ax] = np.mean(r[pts, ax])
    return r


def fmt_ring(r):
    return "[" + ",".join(f"[{x:.1f},{y:.1f}]" for x, y in r) + "]"


def classify(img, palette, median_px, solid_rgb=0):
    """Index of a palette color for every pixel. Edge pixels are blends of two neighbors
    (anti-aliasing: gold into black gives brown, nearer red than gold), so each pixel is matched
    to the nearest point on the line between every pair of palette colors (RGB) and takes
    whichever end of that line it's nearer to. A pixel within solid_rgb of a palette color
    takes that color first: a mid-tone color can lie on the blend line of two others (gray is
    on the line from black to white) and would otherwise be read as a blend of them."""
    if median_px > 1:
        img = cv2.medianBlur(img, int(median_px) | 1)
    p = img[:, :, ::-1].reshape(-1, 3).astype(np.float32)
    pal = np.array(list(palette.values()), np.float32)
    best = np.full(len(p), np.inf, np.float32)
    out = np.zeros(len(p), np.int64)
    for i in range(len(pal)):
        for j in range(i, len(pal)):
            a, v = pal[i], pal[j] - pal[i]
            t = np.clip((p - a) @ v / max(float(v @ v), 1e-6), 0, 1) if j > i else np.zeros(len(p), np.float32)
            d = ((p - (a + t[:, None] * v)) ** 2).sum(1)
            pick = d < best
            best[pick] = d[pick]
            out[pick] = np.where(t[pick] < 0.5, i, j)
    if solid_rgb > 0:
        dp = ((p[:, None, :] - pal[None, :, :]) ** 2).sum(2)
        near = dp.min(1) < solid_rgb ** 2
        out[near] = dp[near].argmin(1)
    return out.reshape(img.shape[:2])


def silhouette(cls, bg, c):
    """Everything but background-colored pixels joined to the border (and holes_px seeds)."""
    bgm = (cls == bg).astype(np.uint8)
    n, lab = cv2.connectedComponents(bgm, connectivity=4)
    outside = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    for (x, y) in c["holes_px"]:
        if lab[y, x] == 0:
            print(f"  warning: hole seed {(x, y)} is not on background color")
        outside.add(int(lab[y, x]))
    out = np.isin(lab, list(outside)).astype(np.uint8)
    sil = largest(cv2.morphologyEx(1 - out, cv2.MORPH_OPEN, disk(5)))
    if not c["holes_px"]:
        sil = fill_holes(sil)
    sil = (cv2.GaussianBlur(sil.astype(np.float32), (0, 0), c["outline_sigma_px"]) > 0.5).astype(np.uint8)
    return sil


def smooth_partition(cls, inside, k, sigma):
    """Colors smoothed as one partition: each indicator blurred, every pixel takes the strongest."""
    soft = np.stack([cv2.GaussianBlur((cls == i).astype(np.float32), (0, 0), sigma) for i in range(k)])
    out = soft.argmax(0)
    out[inside == 0] = -1
    return out


def drop_specks(lab, k, speck_px):
    """Bits of a color smaller than speck_px join the nearest other color."""
    bad = np.zeros(lab.shape, bool)
    for i in range(k):
        n, cc, st, _ = cv2.connectedComponentsWithStats((lab == i).astype(np.uint8), connectivity=8)
        small = [j for j in range(1, n) if st[j][4] < speck_px]
        if small:
            bad |= np.isin(cc, small)
    if not bad.any():
        return lab, 0
    keep = (lab >= 0) & ~bad
    _, idx = ndimage.distance_transform_edt(~keep, return_indices=True)
    out = lab.copy()
    out[bad] = lab[idx[0][bad], idx[1][bad]]
    return out, int(bad.sum())


def narrow(mask, width_px):
    """Pixels of mask in places narrower than width_px (what an opening of that width removes)."""
    opened = cv2.morphologyEx(mask, cv2.MORPH_OPEN, disk(width_px))
    return mask & (1 - opened)


def run(cfg):
    """Trace one picture. cfg: DEFAULTS overridden by the picture's settings, plus
    name, title, image (path), data (path of the .scad written), prefix."""
    c = {**DEFAULTS, **cfg}
    ap = argparse.ArgumentParser(description=f"Trace {c['title']} from its picture.")
    ap.add_argument("--check", action="store_true", help=f"also write build/<name>/check.png")
    ap.add_argument("names", nargs="*", help="trace only these pictures (their names, e.g. "
                    f"{c['name']}; default: all)")
    args = ap.parse_args()
    if args.names and c["name"] not in args.names:
        print("  skipped")
        return

    image = ROOT / c["image"]
    data = ROOT / c["data"]
    work = ROOT / "build" / c["name"]
    img = cv2.imread(str(image))
    if img is None:
        sys.exit(f"{image}: can't read it")
    names = list(c["palette"])
    k = len(names)
    for new, (src, _) in c["split"].items():
        if src not in names or new in names:
            sys.exit(f"split {new}: {src} must be in the palette and {new} must not")
    for col in [c["background"], c["base"], *c["order"]]:
        if col not in names and col not in c["split"]:
            sys.exit(f"{col}: not in the palette ({', '.join(names)}) nor split")

    cls = classify(img, c["palette"], c["median_px"], c["solid_rgb"])
    sil = silhouette(cls, names.index(c["background"]), c)
    lab = smooth_partition(cls, sil, k, c["sigma_px"])
    lab, moved = drop_specks(lab, k, c["speck_px"])

    # split: the pieces of a color under the seeds get a color of their own
    rgb_of = dict(c["palette"])
    for new, (src, seeds) in c["split"].items():
        si = names.index(src)
        names.append(new)
        rgb_of[new] = c["palette"][src]
        _, cc = cv2.connectedComponents((lab == si).astype(np.uint8), connectivity=8)
        for (x, y) in seeds:
            if lab[y, x] != si:
                print(f"  warning: split seed {(x, y)} for {new} is not on {src}")
                continue
            lab[cc == cc[y, x]] = len(names) - 1

    cs, _ = cv2.findContours(sil, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    x0, y0, sw, shh = cv2.boundingRect(max(cs, key=cv2.contourArea))
    mm_per_px = c["min_width_mm"] / sw
    feat_px = c["min_feature_mm"] / mm_per_px
    print(f"silhouette: x {x0}..{x0 + sw}, y {y0}..{y0 + shh} px ({sw} x {shh}); at {c['min_width_mm']} mm "
          f"wide: {mm_per_px:.4f} mm/px, features >= {c['min_feature_mm']} mm = {feat_px:.1f} px; "
          f"{moved} px of specks merged")

    masks = {nm: (lab == i).astype(np.uint8) for i, nm in enumerate(names)}
    thin = np.zeros_like(sil)
    for nm in [c["base"], *c["order"]]:
        t = narrow(masks[nm], feat_px)
        n, cc, st, ce = cv2.connectedComponentsWithStats(t, connectivity=8)
        spots = [(int(ce[j][0]), int(ce[j][1])) for j in range(1, n) if st[j][4] >= 6]
        print(f"narrow places in {nm} (< {c['min_feature_mm']} mm at {c['min_width_mm']} mm): {len(spots)} {spots[:10]}")
        thin |= t
    unused = [nm for nm in names if nm not in (c["background"], c["base"], *c["order"]) and masks[nm].any()]
    if unused:
        print(f"  warning: {', '.join(unused)} in the picture but not traced: it becomes {c['base']}")

    # --- polygons: each color grown under the colors above it and out past the silhouette ---
    out = {}
    npts = 0
    U = int(c["underlap_px"])
    for i, nm in enumerate(c["order"]):
        above = (1 - sil).astype(np.uint8)
        for hi in c["order"][i + 1:]:
            above |= masks[hi]
        m = masks[nm] | (cv2.dilate(masks[nm], disk(2 * U + 1)) & above)
        pad = 4
        f = cv2.GaussianBlur(np.pad(m, pad).astype(np.float32), (0, 0), 0.7)
        out[nm] = contours(f, 0.8, 0.2, (-pad, -pad))
        npts += sum(len(r) for rings in out[nm] for r in rings)
    outline = contours(cv2.GaussianBlur(sil.astype(np.float32), (0, 0), 1.0), 4.0, 0.3)
    outline = max(outline, key=lambda rs: cv2.contourArea(rs[0].astype(np.float32)))[0]
    outline = level_edges(outline)
    npts += len(outline)
    print("pieces: " + ", ".join(f"{len(v)} {nm}" for nm, v in out.items()) + f"; {npts} points")

    if args.check:
        work.mkdir(parents=True, exist_ok=True)
        rgb = {nm: tuple(int(v) for v in rgb_of[nm][::-1]) for nm in names}
        g = np.full_like(img, 255)
        for nm in names:
            g[masks[nm] > 0] = rgb[nm]
        g[sil == 0] = (235, 235, 235)
        g[thin > 0] = (255, 0, 255)
        cv2.imwrite(str(work / "check.png"), np.concatenate([img, g], 1))
        print(f"wrote {(work / 'check.png').relative_to(ROOT)}")

    # hanging loop: on the top edge, straight above the center of area
    mo = cv2.moments(sil, binaryImage=True)
    lx = mo["m10"] / mo["m00"]
    ly = float(np.nonzero(sil[:, int(round(lx))])[0].min()) - 0.5

    # --- data file ---
    P = c["prefix"]
    rel = image.relative_to(ROOT).as_posix()
    lines = [
        f"// {c['title']}: outline and colors traced from {rel}.",
        f"// Written by tools/trace_{c['tracer']}.py: don't edit by hand, change the script and rerun it.",
        "// Picture pixels (x right, y down). Each piece is a list of rings: outline, then holes.",
        f"// Colors, lowest priority first: {', '.join(c['order'])}. Each runs {U} px under the ones after",
        f"// it and past the outline: cut each clear of the later ones and clip to the outline.",
        f"// {c['base']} is the rest of the outline (not traced).",
        f"{P}_WIDTH_PX = {sw};",
        f"{P}_HEIGHT_PX = {shh};",
        f"{P}_ORIGIN_PX = [{x0 + sw / 2:.1f}, {y0 + shh / 2:.1f}];",
        f"{P}_LOOP_PX = [{lx:.1f}, {ly:.1f}];   // top edge above the center of area: a hanging loop",
        f"{P}_MIN_WIDTH = {c['min_width_mm']};",
        f"{P}_OUTLINE = {fmt_ring(outline)};",
    ]
    for nm, plist in out.items():
        lines.append(f"{P}_{nm.upper()} = [")
        for rings in plist:
            lines.append("  [" + ", ".join(fmt_ring(r) for r in rings) + "],")
        lines.append("];")
    text = "\n".join(lines) + "\n"
    data.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {data.relative_to(ROOT)} ({len(text) // 1024} KB)")
