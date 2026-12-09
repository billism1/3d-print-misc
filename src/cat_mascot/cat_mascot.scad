// Cat mascot - a flat multi-color plaque of a black cat mascot: in a Santa hat, plain, or as an
// art teacher in a Santa hat (with a brush and a palette of paints), optionally an ornament.
// Traced from src/cat_mascot/reference/cat_mascot_<design>_reference.png (flat-color art):
//   black:  the cat, and the whole back of the plaque
//   gold:   the outline round the cat and its markings, nose and mouth (and the hanging loop)
//   white:  eyes, glints, teeth (and the hat's fur and pompom, the palette)
//   red:    the Santa hat
//   art teacher only: brown (brush), gray (its ferrule), brush_red (the paint on the brush),
//   palette_red, yellow, blue, green (paints on the palette); brush_red, palette_red and
//   yellow are the hat's red and the outline's gold, parts of their own so each can be changed
// Every color is a part of its own, so each can be given any filament in the slicer (several
// parts can share one: e.g. the brown, gray, blue and green as white on a 4-slot AMS).
//
// Printed picture face down on a smooth plate, so the picture is flat and as smooth as the
// plate; the back (top of the print) is plain black. No supports. The picture is mirrored here
// so it reads the right way round when the print is turned over.
//   Colors (AMS): part = black / gold / ... as separate STLs loaded as one object with parts
//   (tools/export_model.py). The colors fill the first color_depth mm only, so the AMS swaps
//   on a few layers and then prints black to the top.
//   part = "preview" shows it colored, face up, as it'll be seen.
//   Hanging loop: a ring on the top edge, straight above the center of area so the ornament
//   hangs straight; its face is gold like the outline it grows out of.
//
// Coordinates: the outline and colors are traced in pixels on the reference picture (x right,
// y down) by tools/trace_cat_mascot.py into cat_mascot_<design>_trace.scad, and mapped to mm
// here (photo_mm(), origin at the center of the bounding box). To change a piece, look it up in
// the picture and change the trace script, not the data files.

include <../../lib/flat_art.scad>

/* [Design] */
// Which picture: the cat in a Santa hat, plain, or the art teacher in a Santa hat
design = "santa";          // [santa, plain, art_teacher_santa]

/* [Size] */
// Width (mm), side to side; the height follows (Santa about 0.79 x the width, plain 0.71, art teacher 1.03, plus the loop)
width = 120;               // [90:1:150]
// Thickness (mm)
thickness = 5;             // [3:0.2:8]
// Depth of the colored picture layer (mm); light colors need ~1 mm to hide the black behind them
color_depth = 1.0;         // [0.6:0.2:2]
// 45 degree chamfer round the picture face (mm): no elephant's foot lip on the plate side
face_chamfer = 0.4;        // [0:0.1:1]
// Radius of the rounded back edge (mm)
back_round = 1.0;          // [0:0.1:2]

/* [Hanging loop] */
// Ring on top for an ornament hook or ribbon; auto = only on the art teacher ornament
hanging_loop = "auto";     // [auto, on, off]
// Hole diameter (mm)
loop_hole = 4.5;           // [3:0.5:7]
// Width of the ring round the hole (mm)
loop_wall = 3.5;           // [2.5:0.5:6]

/* [Output] */
// preview = colored, face up; all = one-color body; a color = that filament's STL
part = "preview";          // [preview, all, black, gold, white, red, brown, gray, brush_red, yellow, palette_red, blue, green]
// Turn the parts face up, as seen (for renders only: print them face down, display = false)
display = false;

/* [Hidden] */
include <cat_mascot_santa_trace.scad>
include <cat_mascot_plain_trace.scad>
include <cat_mascot_art_teacher_santa_trace.scad>
$fa = 1; $fs = 0.2;
T = thickness;
DESIGNS = ["santa", "plain", "art_teacher_santa"];
D = [for (i = [0 : len(DESIGNS) - 1]) if (DESIGNS[i] == design) i][0];
WIDTH_PX = [SANTA_WIDTH_PX, PLAIN_WIDTH_PX, ART_SANTA_WIDTH_PX][D];
ORIGIN = [SANTA_ORIGIN_PX, PLAIN_ORIGIN_PX, ART_SANTA_ORIGIN_PX][D];
LOOP_PX = [SANTA_LOOP_PX, PLAIN_LOOP_PX, ART_SANTA_LOOP_PX][D];
MIN_WIDTH = [SANTA_MIN_WIDTH, PLAIN_MIN_WIDTH, ART_SANTA_MIN_WIDTH][D];
OUTLINE = [SANTA_OUTLINE, PLAIN_OUTLINE, ART_SANTA_OUTLINE][D];
// the traced colors, [name, pieces], lowest priority first: where two meet, the later one keeps
// the boundary (the order the trace script used). black is the rest: not traced.
LAYERS = [
    [["gold", SANTA_GOLD], ["white", SANTA_WHITE], ["red", SANTA_RED]],
    [["gold", PLAIN_GOLD], ["white", PLAIN_WHITE]],
    [["gold", ART_SANTA_GOLD], ["white", ART_SANTA_WHITE], ["brown", ART_SANTA_BROWN],
     ["gray", ART_SANTA_GRAY], ["red", ART_SANTA_RED], ["brush_red", ART_SANTA_BRUSH_RED],
     ["yellow", ART_SANTA_YELLOW], ["palette_red", ART_SANTA_PALETTE_RED],
     ["blue", ART_SANTA_BLUE], ["green", ART_SANTA_GREEN]],
][D];
N = len(LAYERS);
LOOP_COLOR = "gold";                                       // the outer outline's color, round the ring
// preview colors, as in the pictures
SHADES = [["black", [0.08, 0.08, 0.08]], ["gold", [0.98, 0.71, 0.06]], ["white", [0.97, 0.96, 0.93]],
          ["red", [0.80, 0.05, 0.02]], ["brush_red", [0.80, 0.05, 0.02]], ["palette_red", [0.80, 0.05, 0.02]],
          ["brown", [0.47, 0.19, 0.01]], ["gray", [0.72, 0.72, 0.73]],
          ["yellow", [1.00, 0.80, 0.10]], ["blue", [0.00, 0.47, 0.99]], ["green", [0.05, 0.58, 0.06]]];
function shade(name) = [for (s = SHADES) if (s[0] == name) s[1]][0];

S = width / WIDTH_PX;                                      // mm per picture pixel
MIRROR = true;                                             // face down: mirrored left to right
function mm(p) = let(q = photo_mm(p, ORIGIN, S)) [MIRROR ? -q[0] : q[0], q[1]];

// hanging loop: a ring whose hole's lowest point is LOOP_LIFT above the top edge, filleted onto it
LOOP = hanging_loop == "on" || (hanging_loop == "auto" && design == "art_teacher_santa");
TOP = mm(LOOP_PX);                                         // top edge above the center of area (mm)
LOOP_LIFT = 0.8;
LOOP_R = loop_hole / 2 + loop_wall;
LOOP_C = [TOP[0], TOP[1] + LOOP_LIFT + loop_hole / 2];
LOOP_FILLET = 2;

assert(D != undef, str("design: one of ", DESIGNS));
assert(hanging_loop == "auto" || hanging_loop == "on" || hanging_loop == "off", "hanging_loop: auto, on or off");
assert(width >= MIN_WIDTH, str("The detail is only checked from ", MIN_WIDTH, " mm wide up"));
assert(face_chamfer < color_depth, "face_chamfer must be under color_depth");
assert(back_round <= T - color_depth - 0.4, "back_round runs into the picture layer: reduce it");
assert(!LOOP || loop_wall >= 2 * max(back_round, face_chamfer) + 0.4,
       "Loop ring too thin for the edge rounding: widen loop_wall or reduce back_round");

// ======================================================================= 2D

// the picture's silhouette
module body2d() { polygon([for (p = OUTLINE) mm(p)]); }

// the plaque's outline: the silhouette, with the hanging loop if wanted
module outline2d() {
    if (!LOOP) body2d();
    else difference() {
        union() {
            body2d();
            translate(LOOP_C) circle(r = LOOP_R);
            // fillet where the ring meets the picture
            intersection() {
                offset(r = -LOOP_FILLET) offset(r = LOOP_FILLET) union() { body2d(); translate(LOOP_C) circle(r = LOOP_R); }
                translate([LOOP_C[0] - LOOP_R - 2 * LOOP_FILLET, LOOP_C[1] - LOOP_R - 3 * LOOP_FILLET])
                    square([2 * (LOOP_R + 2 * LOOP_FILLET), LOOP_R + 3 * LOOP_FILLET]);
            }
        }
        translate(LOOP_C) circle(d = loop_hole);
    }
}

// the loop's face, outside the picture: the outer outline's color carried round the ring
module loop_face2d() { if (LOOP) difference() { outline2d(); body2d(); } }

// layer i's traced pieces, clipped to the silhouette (they run a little past it)
module traced2d(i) { intersection() { body2d(); trace_pieces2d(LAYERS[i][1], ORIGIN, S, MIRROR); } }

// layer i as printed: cut clear of the layers above it, so colors meet exactly
module layer2d(i) {
    difference() {
        union() {
            traced2d(i);
            if (LAYERS[i][0] == LOOP_COLOR) loop_face2d();
        }
        for (j = [i + 1 : 1 : N - 1]) traced2d(j);
    }
}
module colors2d() { for (i = [0 : N - 1]) traced2d(i); loop_face2d(); }

// ======================================================================= 3D

module black_part()     { picture_base3d(T, face_chamfer, back_round, color_depth) { outline2d(); colors2d(); } }
module layer_part(i)    { picture_layer3d(T, face_chamfer, back_round, color_depth) { outline2d(); layer2d(i); } }
module one_color_part() { plaque3d(T, face_chamfer, back_round) outline2d(); }

// face up, the right way round: turned over about the y axis
module place(up) { if (up) translate([0, 0, T]) rotate([0, 180, 0]) children(); else children(); }

// ======================================================================= output

if (part == "preview") place(true) {
    color(shade("black")) black_part();
    for (i = [0 : N - 1]) color(shade(LAYERS[i][0])) layer_part(i);
}
place(display) {
    if (part == "all")   one_color_part();
    if (part == "black") black_part();
    for (i = [0 : N - 1]) if (LAYERS[i][0] == part) layer_part(i);
}
