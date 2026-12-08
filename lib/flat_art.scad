// Flat-art library: a flat multi-color plaque traced from a picture (logo, mascot, clip art),
// printed picture face down on the plate so the picture is as smooth as the plate.
//
//     include <../../lib/flat_art.scad>      // from a model in src/<model>/
//
// Needs OpenSCAD Nightly with the roof feature (Preferences -> Features, or --enable=roof) for
// the smooth edges; without it they fall back to steps. rounded_prism() and photo_mm() come
// from the 3d-print-gingerbread-stuff repo (lib/gingerbread.scad).
//
// How a model is built (see src/cat_mascot/cat_mascot.scad):
//   - tools/trace_<model>.py traces the picture into polygons in picture pixels (outline, and a
//     list of pieces per color); the model maps them to mm with photo_mm().
//   - The picture face sits on z = 0, mirrored left to right, so it reads the right way round
//     when the print is turned over. Colors fill the first `color_depth` mm; the base color
//     (the rest of the picture) runs on up to the back.
//   - Colors never overlap: each color is cut clear of the ones above it, and the base color is
//     the body minus all of them, so they meet exactly. One STL per color (part selector).

// ======================================================================= tracing

// Picture pixel (x right, y down) -> model mm. o: the pixel at the model origin; s: mm per pixel;
// ys: stretch y (a photo taken at a slight angle).
function photo_mm(p, o, s, ys = 1) = [(p[0] - o[0]) * s, (o[1] - p[1]) * s * ys];
function photo_path(ps, o, s, ys = 1) = [for (p = ps) photo_mm(p, o, s, ys)];

// A traced piece (rings in picture pixels: outline, then holes), mapped by o and s;
// mirror = true flips it left to right (for a picture printed face down).
module trace_piece2d(rings, o, s, mirror = false) {
    k = mirror ? -1 : 1;
    difference() {
        polygon([for (p = rings[0]) let(q = photo_mm(p, o, s)) [k * q[0], q[1]]]);
        for (r = [1 : 1 : len(rings) - 1])
            polygon([for (p = rings[r]) let(q = photo_mm(p, o, s)) [k * q[0], q[1]]]);
    }
}
module trace_pieces2d(list, o, s, mirror = false) { for (p = list) trace_piece2d(p, o, s, mirror); }

// ======================================================================= 3D

// Extrude children() from z0 to z1 with a quarter-round top edge of radius r.
// The round is a real sloped surface, so it slices evenly at any layer height: roof() gives a
// surface whose height is the distance in from the outline, and the solid is kept under every
// chord of the quarter circle. Without --enable=roof the roof() calls drop out and the stacked
// slabs below (just inside the smooth surface) are all that's left. Never round edges with
// stacked slabs alone: they print as a staircase.
module rounded_prism(z0, z1, r = 0, steps = 6) {
    rr = min(r, z1 - z0);
    n = max(steps, min(16, ceil(rr / 0.1)));            // about one facet per 0.1 mm of radius
    P = [for (k = [0 : n]) [rr * (1 - cos(90 * k / n)), z1 - rr + rr * sin(90 * k / n)]];  // [inset, z]
    if (rr <= 0) translate([0, 0, z0]) linear_extrude(z1 - z0) children();
    else union() {
        intersection() {
            translate([0, 0, z0]) linear_extrude(z1 - z0) children();
            intersection_for (k = [0 : n - 1])
                let(b = (P[k + 1][1] - P[k][1]) / (P[k + 1][0] - P[k][0]), a = P[k][1] - b * P[k][0])
                union() {
                    translate([0, 0, a]) scale([1, 1, b]) roof(method = "voronoi") children();
                    if (a > z0) translate([0, 0, z0]) linear_extrude(a - z0) children();
                }
        }
        // stepped stand-in, 0.01 mm inside the smooth surface so it never shows when roof() works
        if (P[0][1] > z0) translate([0, 0, z0]) linear_extrude(P[0][1] - z0) offset(delta = -0.01) children();
        for (k = [0 : n - 1]) translate([0, 0, P[k][1]]) linear_extrude(P[k + 1][1] - P[k][1])
            offset(r = -P[k + 1][0] - 0.01) children();
    }
}

// children()'s outline from z = 0 to h with a 45 degree chamfer c on the bottom edge (the
// face on the plate): no elephant's foot lip round the picture. 45 degrees prints without
// support. Without roof() it falls back to one step.
module chamfered_prism(h, c) {
    if (c <= 0) linear_extrude(h) children();
    else union() {
        intersection() {
            // height c - (distance in from the outline): the 45 degree bevel
            translate([0, 0, c]) mirror([0, 0, 1]) roof(method = "voronoi") children();
            linear_extrude(c + 0.01) children();
        }
        linear_extrude(c + 0.01) offset(delta = -c) children();     // stand-in without roof()
        translate([0, 0, c]) linear_extrude(h - c) children();
    }
}

// The plaque: outline children(), picture face on z = 0 with a chamfer face_c, back at z = t
// with a rounded edge back_r.
module plaque3d(t, face_c, back_r) {
    intersection() {
        rounded_prism(0, t, back_r) children();
        chamfered_prism(t, face_c) children();
    }
}

// One color's layer of the picture: footprint children() (cut clear of the colors above it),
// color_depth deep from the face, inside the plaque.
module picture_layer3d(t, face_c, back_r, color_depth) {
    intersection() {
        plaque3d(t, face_c, back_r) children(0);
        translate([0, 0, -1]) linear_extrude(color_depth + 1) children(1);
    }
}

// The base color: the plaque minus every other color's layer (all footprints: children(1)).
module picture_base3d(t, face_c, back_r, color_depth) {
    difference() {
        plaque3d(t, face_c, back_r) children(0);
        translate([0, 0, -1]) linear_extrude(color_depth + 1) children(1);
    }
}
