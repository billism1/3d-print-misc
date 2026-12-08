// Cat mascot - a flat multi-color plaque of a black cat mascot, with or without a Santa hat.
// A flat picture to wear in a hat.
// Traced from src/cat_mascot/reference/cat_mascot_<design>_reference.png (flat-color art):
//   black: the cat, and the whole back of the plaque
//   gold:  the outline round the cat and its markings, nose and mouth
//   white: eyes, glints, teeth (and the hat's fur and pompom)
//   red:   the Santa hat
//
// Printed picture face down on a smooth plate, so the picture is flat and as smooth as the
// plate; the back (top of the print) is plain black. No supports. The picture is mirrored here
// so it reads the right way round when the print is turned over.
//   Colors (AMS): part = black / gold / white / red as separate STLs loaded as one object with
//   parts (tools/export_model.py). The colors fill the first color_depth mm only, so the AMS
//   swaps on a few layers and then prints black to the top.
//   part = "preview" shows it colored, face up, as it'll be seen.
//
// Coordinates: the outline and colors are traced in pixels on the reference picture (x right,
// y down) by tools/trace_cat_mascot.py into cat_mascot_<design>_trace.scad, and mapped to mm
// here (photo_mm(), origin at the center of the bounding box). To change a piece, look it up in
// the picture and change the trace script, not the data files.

include <../../lib/flat_art.scad>

/* [Design] */
// Which picture: the cat in a Santa hat, or plain
design = "santa";          // [santa, plain]

/* [Size] */
// Width (mm), tail to nose; the height follows (Santa about 0.79 x the width, plain 0.71)
width = 120;               // [90:1:150]
// Thickness (mm)
thickness = 5;             // [3:0.2:8]
// Depth of the colored picture layer (mm); light colors need ~1 mm to hide the black behind them
color_depth = 1.0;         // [0.6:0.2:2]
// 45 degree chamfer round the picture face (mm): no elephant's foot lip on the plate side
face_chamfer = 0.4;        // [0:0.1:1]
// Radius of the rounded back edge (mm)
back_round = 1.0;          // [0:0.1:2]

/* [Output] */
// preview = colored, face up; all = one-color body; black/gold/white/red = one STL per filament
part = "preview";          // [preview, all, black, gold, white, red]
// Turn the parts face up, as seen (for renders only: print them face down, display = false)
display = false;

/* [Hidden] */
include <cat_mascot_santa_trace.scad>
include <cat_mascot_plain_trace.scad>
$fa = 1; $fs = 0.2;
T = thickness;
SANTA = design == "santa";
WIDTH_PX = SANTA ? SANTA_WIDTH_PX : PLAIN_WIDTH_PX;
ORIGIN = SANTA ? SANTA_ORIGIN_PX : PLAIN_ORIGIN_PX;
MIN_WIDTH = SANTA ? SANTA_MIN_WIDTH : PLAIN_MIN_WIDTH;
OUTLINE = SANTA ? SANTA_OUTLINE : PLAIN_OUTLINE;
GOLD = SANTA ? SANTA_GOLD : PLAIN_GOLD;
WHITE = SANTA ? SANTA_WHITE : PLAIN_WHITE;
RED = SANTA ? SANTA_RED : [];
S = width / WIDTH_PX;                                      // mm per picture pixel
MIRROR = true;                                             // face down: mirrored left to right

assert(design == "santa" || design == "plain", "design: santa or plain");
assert(width >= MIN_WIDTH, str("The detail is only checked from ", MIN_WIDTH, " mm wide up"));
assert(face_chamfer < color_depth, "face_chamfer must be under color_depth");
assert(back_round <= T - color_depth - 0.4, "back_round runs into the picture layer: reduce it");

// ======================================================================= 2D

module outline2d() {
    polygon([for (p = OUTLINE) let(q = photo_mm(p, ORIGIN, S)) [MIRROR ? -q[0] : q[0], q[1]]]);
}
module pieces2d(list) { trace_pieces2d(list, ORIGIN, S, MIRROR); }
// each color cut clear of the ones above it (red over white over gold): they meet exactly
module red2d()   { pieces2d(RED); }
module white2d() { difference() { pieces2d(WHITE); red2d(); } }
module gold2d()  { difference() { pieces2d(GOLD); pieces2d(WHITE); red2d(); } }
module colors2d() { pieces2d(GOLD); pieces2d(WHITE); red2d(); }

// ======================================================================= 3D

module black_part() { picture_base3d(T, face_chamfer, back_round, color_depth) { outline2d(); colors2d(); } }
module gold_part()  { picture_layer3d(T, face_chamfer, back_round, color_depth) { outline2d(); gold2d(); } }
module white_part() { picture_layer3d(T, face_chamfer, back_round, color_depth) { outline2d(); white2d(); } }
module red_part()   { if (len(RED)) picture_layer3d(T, face_chamfer, back_round, color_depth) { outline2d(); red2d(); } }
module one_color_part() { plaque3d(T, face_chamfer, back_round) outline2d(); }

// face up, the right way round: turned over about the y axis
module place(up) { if (up) translate([0, 0, T]) rotate([0, 180, 0]) children(); else children(); }

// ======================================================================= output

if (part == "preview") place(true) {
    color([0.08, 0.08, 0.08]) black_part();
    color([0.98, 0.71, 0.06]) gold_part();
    color([0.97, 0.96, 0.93]) white_part();
    color([0.80, 0.05, 0.02]) red_part();
}
place(display) {
    if (part == "all")   one_color_part();
    if (part == "black") black_part();
    if (part == "gold")  gold_part();
    if (part == "white") white_part();
    if (part == "red")   red_part();
}
