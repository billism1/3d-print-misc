// ========================================================================
// GENERATED FILE - single-file MakerWorld build of src/trophy_cup.scad.
// Produced by build_makerworld.py: local include files are inlined because
// MakerWorld's Parametric Model Maker cannot load custom includes.
// Do not edit this copy; edit the sources and regenerate with
//     python build_makerworld.py
// Inlined: trophy_base_ogee_minimal.scad
// ========================================================================

// trophy_cup.scad
// Basic cup trophy: a hollow revolved cup (stem -> flared bowl -> open rim)
// sitting on an interchangeable trophy base.
//
// Base selection: exactly ONE base file is `include`d below. `include`
// renders the base geometry AND exposes its top-level variables to this
// file. To switch bases, comment the active line and uncomment another.
//
// Dimensions exposed by every base file (use these to scale the cup):
//   base_width    mm  — bottom footprint (square side, or diameter for
//                       scotia). The cup's proportions all derive from
//                       this via `ref` below. PRIMARY design input.
//   total_height  mm  — overall base height. The cup is lifted by this so
//                       it lands on the base's top platform. REQUIRED for
//                       placement; never hard-code it.
//
// Extra dimension exposed only by trophy_base_scotia.scad:
//   top_width     mm  — diameter of the platform the cup actually sits on.
//
// Caution: `base_width` is the BOTTOM footprint, wider than the top
// platform the stem rests on. The cup keeps `bowl_d` under `base_width`
// for visual balance, but the stem must fit the (smaller) platform:
//   - ogee bases  -> platform side  = 2 * hw4
//   - scotia base -> platform diam. = top_width
// Keep `stem_d` below that platform size when retuning proportions.

// 0. Customizer parameters
//    The only values shown in OpenSCAD's Customizer (and MakerWorld's
//    Parametric Model Maker); everything in the Hidden group is internal.
//    Customizer rules: a parameter's description is the single comment
//    line directly above it, and the trailing [min:step:max] sets its
//    slider range. The ranges were checked against the asserts below, so
//    every slider value builds. Keep them in step when retuning.
//    Use only // comments before the first module: the Customizer reads
//    every block comment there as a group marker.

/* [Display] */
// Show the base under the cup. Off = cup alone (e.g. to export it as a separate STL).
show_base = true;

/* [Cup] */
// Bowl wall thickness in mm (print constraint).
wall = 5;                   // [2:0.5:8]
// How far the stem sinks into the base so the two fuse, in mm.
seat_depth = 1;             // [0.5:0.5:3]

/* [Handles] */
// Add a pair of loving-cup handles on opposite sides of the bowl.
handles_on = true;
// Lower handle attach point, as a fraction up the bowl's flared foot (0 = stem top).
handle_low_t = 0.13;        // [0.02:0.01:0.3]
// How far the handle top reaches into the rim band (0 = rim bottom, 1 = rim top).
handle_rim_overlap = 0.40;  // [0:0.05:1]

/* [Hidden] */
// Select the desired base by including its file here. `show_base` must
// already be set (above): the base file runs its own assembly during
// `include`, so the value has to exist by then.
// ==== begin inlined: trophy_base_ogee_minimal.scad ====
// trophy_base_ogee_minimal.scad
// Square trophy base with an ogee side profile. Bottom-up the side reads:
// ogee S-curve (convex then concave) -> straight riser -> convex top
// molding -> straight inward ledge -> smaller convex molding -> flat
// platform. Square footprint, symmetrical about both XY axes.
// FDM-friendly: largest flat face on the build plate, profile narrows
// monotonically with height so there are no overhangs.

$fn = 100;

// 1. Constants & parameters
base_width   = 60;    // mm, square side at the bottom
total_height = 31.5;  // mm (raised by ogee_foot_h so the foot adds height
                      // instead of eating the platform)

ogee_foot_h  = 3.5; // mm, straight vertical skirt at the very bottom (0 = none)
ogee_h       = 7;   // mm, height of the bottom S-curve (shorter = steeper arcs)
ogee_inset   = 5;   // mm each side pulls in across the ogee
ogee_inflect = 0.5; // fraction of ogee_h at the convex/concave inflection;
                    // raise for a steeper concave, lower for a steeper convex

riser_h      = 12;  // mm, straight vertical shaft above the ogee. There is where any text or logo would be engraved, so this section is taller than the original.

top1_h       = 4.5; // mm, first (larger) convex top molding height
top1_inset   = 3.5; // mm each side pulls in across that molding

ledge_inset  = 1.5; // mm straight horizontal step inward (the shelf)

top2_h       = 4.5;   // mm, second (smaller) convex molding height
top2_inset   = 3;   // mm each side pulls in across that molding
// remaining height -> flat top platform

arc_steps    = 48;  // segments generated per curved profile section

// 2. Derived dimensions
hw0    = base_width / 2;        // half-width at the base
hw1    = hw0 - ogee_inset;     // half-width of the riser
hw_mid = hw0 - ogee_inset / 2; // half-width at the ogee inflection
z_mid  = ogee_h * ogee_inflect;// z of the ogee inflection (above the foot)
conc_h = ogee_h - z_mid;       // height of the concave upper arc
hw2 = hw1 - top1_inset;        // half-width after the first molding
hw3 = hw2 - ledge_inset;       // half-width after the ledge
hw4 = hw3 - top2_inset;        // half-width of the platform

z_ogee0   = ogee_foot_h;                  // foot ends / ogee S-curve begins
z_riser   = z_ogee0 + ogee_h;             // ogee ends / riser begins
z_top1    = z_riser + riser_h;            // riser ends / molding 1 begins
z_ledge   = z_top1 + top1_h;              // molding 1 ends / ledge + molding 2
z_top2    = z_ledge + top2_h;             // molding 2 ends / platform begins
platform_h = total_height - z_top2;

assert(hw4 > 0,         "insets too large: platform half-width <= 0");
assert(platform_h >= 0, "height too small: sections exceed total_height");
assert(ogee_inflect > 0 && ogee_inflect < 1, "ogee_inflect must be between 0 and 1");
assert(ogee_foot_h >= 0, "ogee_foot_h must not be negative");

// 3. Profile (list of [half-width, z], bottom -> top)
//    Ogee bottom convex: quarter-arc, vertical tangent at the foot →
//    horizontal at inflection. Same formula as the upper moldings.
ogee_conv_pts = [ for (i = [0 : arc_steps])
    let (a = 90 * i / arc_steps)
    [ hw0 - (ogee_inset / 2) * (1 - cos(a)), z_ogee0 + z_mid * sin(a) ] ];

//    Ogee upper concave: quarter-arc, horizontal tangent at inflection →
//    vertical at riser (smooth blend into the straight shaft).
ogee_conc_pts = [ for (i = [1 : arc_steps])
    let (a = 90 * i / arc_steps)
    [ hw_mid - (ogee_inset / 2) * sin(a), z_ogee0 + z_mid + conc_h * (1 - cos(a)) ] ];

//    Convex molding 1: vertical tangent at the riser, horizontal at ledge.
top1_pts = [ for (i = [1 : arc_steps])
    let (a = 90 * i / arc_steps)
    [ hw1 - top1_inset * (1 - cos(a)), z_top1 + top1_h * sin(a) ] ];

//    Convex molding 2: horizontal tangent at the ledge, vertical at platform.
top2_pts = [ for (i = [1 : arc_steps])
    let (a = 90 * i / arc_steps)
    [ hw3 - top2_inset * (1 - cos(a)), z_ledge + top2_h * sin(a) ] ];

profile = concat(
    [ [hw0, 0] ],                   // straight vertical foot (skipped if 0)
    ogee_conv_pts,                  // convex lower arc, ends at [hw_mid, z_mid]
    ogee_conc_pts,                  // concave upper arc, ends at [hw1, z_riser]
    [ [hw1, z_top1] ],              // straight riser
    top1_pts,                       // first convex molding, ends [hw2, z_ledge]
    [ [hw3, z_ledge] ],             // straight inward ledge (horizontal step)
    top2_pts,                       // second convex molding, ends [hw4, z_top2]
    [ [hw4, total_height] ]         // flat platform
);
// ==== end inlined: trophy_base_ogee_minimal.scad (its modules + geometry are at the end of this file) ====
// [inactive in source, not inlined] include <trophy_base_ogee.scad>
// [inactive in source, not inlined] include <trophy_base_scotia.scad>

// 1. Constants & parameters
//    Cup proportions scale from the base footprint so any base fits.
//    `ref` is the single design dimension every cup feature is a fraction
//    of — sourced from the included base's `base_width`.
ref = base_width;

stem_d      = ref * 0.30;   // stem diameter at the base platform
stem_h      = ref * 0.10;   // straight stem height
stem_flare_r = stem_d / 2 * 0.40; // concave fillet radius flaring the stem
                            // foot into the base — small = subtle curve.
                            // 0 = sharp foot, no flare.
stem_flare_n = 12;          // segments in the stem-foot fillet arc

flare_h     = ref * 0.70;   // height of the bowl's flared foot
bowl_d      = ref * 0.78;   // outer rim diameter (kept under base_width)
bowl_wall_h = ref * 0.15;   // straight bowl wall above the flare

rim_t       = ref * 0.015;  // mm, rim outward extrusion past the wall (0 = no rim)
rim_h       = ref * 0.11;   // mm, rim band height (Z) — must be <= bowl_wall_h
rim_flare_h = ref * 0.01;   // mm, height of the rim's angled underside flare;
                            // keep >= rim_t for a <=45 deg, support-free overhang

// wall, seat_depth: Customizer parameters at the top of the file.
bowl_floor  = ref * 0.10;   // mm of solid between the stem top and cavity floor
inner_round = ref * 0.16;   // radius of the rounded cavity bottom

cavity_over = 5;            // mm the cavity overshoots the rim to open it

cup_fn      = 150;          // $fn for the revolved cup surfaces
cup_steps   = 60;           // segments per curved profile section

// Optional holder arms — a pair of handles on two opposite sides of the
// bowl, like a classic loving-cup trophy. Set `handles_on` true to add
// them. Each handle is a square bar following the path: a steep near-
// vertical lift-off off the bowl near the stem, a straight diagonal flare
// out and up, a rounded corner, then a horizontal top run that sinks into
// the wall just under the rim. Both end anchors bury into the wall; the
// cavity cut trims the buried inner end flush. The lift-off and flare run
// stay <=45 deg (support-free); the horizontal top prints as a short
// bridge.
// handles_on, handle_low_t, handle_rim_overlap: Customizer parameters at the
// top of the file.
handle_t          = ref * 0.09;  // bar side in X and Z (rise/flare plane)
handle_y          = handle_t * 2.2; // bar depth in Y (raise above handle_t for a
                                 // thicker handle without changing the profile)
handle_top_t      = handle_t * 1.2; // Z thickness of the horizontal top run; raise
                                 // above handle_t to beef up the grip. Grows
                                 // downward only, so the top stays under the
                                 // rim; tapers from handle_t through the corner.
handle_edge_r     = handle_t * 0.2; // round-over on the bar's lengthwise edges
handle_edge_fn    = 16;          // $fn for the rounded-edge geometry
handle_inset      = ref * 0.1;  // how far each end sinks into the bowl wall
handle_out        = ref * 0.17;  // flare: outer corner radius past the bowl wall
handle_rise_lead  = 0.30;        // steep start: fraction of the total rise spent
                                 // lifting off near-vertical before the flare
                                 // run begins (higher = more vertical lift-off).
                                 // Not in the Customizer: only ~0.25-0.45 passes
                                 // the 45 deg asserts, and that window shifts
                                 // with the other handle values.
handle_corner_r   = ref * 0.035; // fillet radius rounding the flare-to-top
                                 // corner (flare stays straight, then arcs
                                 // into the horizontal top run). Small keeps
                                 // the flare running at its angle near to the
                                 // top; large adds a near-vertical stretch.
handle_arc_steps  = 16;          // segments in the rounded corner arc
handle_bridge_max = 45;          // mm, max horizontal top span (FDM bridge limit)

// 2. Derived dimensions
stem_r  = stem_d / 2;
bowl_r  = bowl_d / 2;
inner_r = bowl_r - wall;

z_flare = stem_h + flare_h;             // flare ends / straight wall begins
cup_top = z_flare + bowl_wall_h;        // outer rim height (== z_flare if no wall)

cav_z0  = stem_h + bowl_floor;          // cavity floor — set inside the flare
z_round = cav_z0 + inner_round;         // top of the rounded cavity floor
cav_top = cup_top + cavity_over;        // cavity opens past the rim

rim_active = rim_t > 0 && rim_h > 0;    // rim suppressed when either is 0
z_rim0     = cup_top - rim_h;           // rim band starts here

//    Flare parameter t where the rounded floor blends into the flare wall,
//    and the inner-wall radius there (outer flare offset inward by `wall`).
t_join  = (z_round - stem_h) / flare_h;
r_join  = stem_r + (bowl_r - stem_r) * (1 - cos(180 * t_join)) / 2 - wall;

assert(inner_r > 0,     "wall too thick: inner radius <= 0");
assert(bowl_r > stem_r, "bowl_d must be greater than stem_d");
assert(bowl_floor > 0,  "bowl_floor must be positive: cavity floor sits in the stem");
assert(z_round < z_flare,
       "cavity curve too tall: rounded floor exceeds the flare — reduce bowl_floor/inner_round or raise flare_h");
assert(r_join > 0,      "flare too narrow at the cavity floor: r_join <= 0");
assert(rim_t >= 0,      "rim_t must not be negative");
assert(stem_flare_r >= 0, "stem_flare_r must not be negative");
assert(stem_flare_r < stem_h,
       "stem_flare_r too large: no straight stem left — reduce stem_flare_r or raise stem_h");
assert(rim_h >= 0 && rim_h <= bowl_wall_h, "rim_h must be between 0 and bowl_wall_h");
assert(rim_flare_h >= 0 && rim_flare_h <= rim_h, "rim_flare_h must be between 0 and rim_h");

// Optional handle — 3-segment path and guards.
//   Waypoints (X = radius, Z = height):
//     p0  low anchor    — buried in the flare wall near the stem
//     p1  lift-off knee — top of the steep near-vertical lift-off
//     p2  outer corner  — virtual sharp corner; the path arcs around it
//     p3  top anchor    — buried in the bowl wall just under the rim,
//                         level with p2 so the top run is horizontal
handle_low_z  = stem_h + flare_h * handle_low_t;
handle_low_r  = stem_r + (bowl_r - stem_r) * (1 - cos(180 * handle_low_t)) / 2;
handle_high_z = z_rim0 + rim_h * handle_rim_overlap - handle_t / 2; // bar top lands slightly into the rim
handle_span   = handle_high_z - handle_low_z;     // total rise of the handle

handle_p0 = [handle_low_r - handle_inset, handle_low_z];
handle_p1 = [handle_low_r + handle_t / 2, handle_low_z + handle_span * handle_rise_lead];
handle_p2 = [bowl_r + handle_out,         handle_high_z];   // virtual sharp corner
handle_p3 = [bowl_r - handle_inset,       handle_high_z];

//   Rounded outer corner: the flare runs straight up to a tangent point,
//   a circular arc of `handle_corner_r` curves it from the flare angle
//   into the horizontal, then the level top run continues to the anchor.
handle_flare_v   = handle_p2 - handle_p1;                       // flare vector
handle_flare_len = sqrt(handle_flare_v[0] * handle_flare_v[0]
                      + handle_flare_v[1] * handle_flare_v[1]);
handle_u         = handle_flare_v / handle_flare_len;           // unit flare dir
handle_setback   = handle_corner_r * handle_u[1] / (1 - handle_u[0]);

handle_arc_ctr   = [handle_p2[0] - handle_setback,
                    handle_p2[1] - handle_corner_r];            // arc centre
handle_arc_a0    = atan2(handle_corner_r * -handle_u[0],
                         handle_corner_r *  handle_u[1]);       // flare tangent pt

handle_arc = [ for (i = [0 : handle_arc_steps])
    let (a = handle_arc_a0 + (90 - handle_arc_a0) * i / handle_arc_steps)
    handle_arc_ctr + handle_corner_r * [cos(a), sin(a)] ];

handle_path = concat([handle_p0, handle_p1], handle_arc, [handle_p3]);

//   Per-node Z thickness, parallel to handle_path: lift-off (p0,p1) stays
//   handle_t, ramps to handle_top_t across the corner arc, full at the
//   horizontal top anchor (p3).
handle_tz = concat(
    [handle_t, handle_t],
    [ for (j = [0 : handle_arc_steps])
        handle_t + (handle_top_t - handle_t) * j / handle_arc_steps ],
    [handle_top_t]);

//   Per-segment slope checks: lift-off (p0->p1) and flare run (p1->p2)
//   must stay <=45 deg from vertical (support-free); the horizontal top
//   run is a bridge, length-limited instead.
handle_liftoff_slope = (handle_p1[0] - handle_p0[0]) / (handle_p1[1] - handle_p0[1]);
handle_flare_slope   = (handle_p2[0] - handle_p1[0]) / (handle_p2[1] - handle_p1[1]);
handle_bridge_len    = handle_p2[0] - handle_p3[0];

assert(!handles_on || (handle_edge_r > 0 && handle_edge_r <= handle_t / 2),
       "handle_edge_r must be between 0 and handle_t/2");
assert(!handles_on || handle_top_t >= handle_t,
       "handle_top_t must be >= handle_t (the top run only thickens)");
assert(!handles_on || (handle_low_t > 0 && handle_low_t < 1),
       "handle_low_t must be between 0 and 1");
assert(!handles_on || handle_span > handle_t,
       "handle has no usable height: lower handle_low_t or raise the bowl");
assert(!handles_on || (handle_rise_lead > 0 && handle_rise_lead < 1),
       "handle_rise_lead must be between 0 and 1");
assert(!handles_on || handle_p1[1] < handle_p2[1],
       "handle lift-off too tall: handle_rise_lead leaves no room for the flare run");
assert(!handles_on || abs(handle_liftoff_slope) <= 1,
       "handle lift-off overhangs steeper than 45 deg (not support-free): raise handle_rise_lead");
assert(!handles_on || abs(handle_flare_slope) <= 1,
       "handle flare overhangs steeper than 45 deg (not support-free): reduce handle_out or handle_rise_lead");
assert(!handles_on || handle_setback < handle_flare_len,
       "handle corner fillet too big: handle_corner_r exceeds the flare run length");
assert(!handles_on || handle_setback < handle_bridge_len,
       "handle corner fillet too big: handle_corner_r exceeds the top run length");
assert(!handles_on || handle_bridge_len > 0,
       "handle does not flare past its top anchor: increase handle_out");
assert(!handles_on || handle_bridge_len <= handle_bridge_max,
       "handle top run too long to bridge: reduce handle_out or raise handle_bridge_max");

// 3. Profiles (list of [radius, z], revolved around the Z axis)
//    Outer: stem -> cosine-S flare -> straight bowl wall -> rim -> closed top.
flare_pts = [ for (i = [1 : cup_steps])
    let (t = i / cup_steps)
    [ stem_r + (bowl_r - stem_r) * (1 - cos(180 * t)) / 2, stem_h + flare_h * t ] ];

//    Concave fillet flaring the stem foot into the base. Quarter-circle
//    arc, centre [stem_r + stem_flare_r, stem_flare_r]: widest at z = 0
//    (radius stem_r + stem_flare_r), tangent to the straight stem at
//    z = stem_flare_r. From the side this reads as a smooth concave
//    curve into the base. stem_flare_r = 0 collapses it to a sharp foot.
stem_foot = stem_flare_r > 0
    ? [ for (i = [0 : stem_flare_n])
        let (a = 270 - 90 * i / stem_flare_n)
        [ stem_r + stem_flare_r + stem_flare_r * cos(a),
          stem_flare_r + stem_flare_r * sin(a) ] ]
    : [ [stem_r, 0] ];

//    Top of the outer profile. With a rim: wall -> diagonal flare (out and
//    up, so the underside is a printable slope, not a 90 deg overhang) ->
//    straight rim face. Without: plain wall vertex (omitted when no wall).
outer_top = rim_active
    ? [ [bowl_r,         z_rim0],                   // bowl wall meets the rim
        [bowl_r + rim_t, z_rim0 + rim_flare_h],     // flare out and up
        [bowl_r + rim_t, cup_top] ]                 // straight rim face
    : (bowl_wall_h > 0 ? [ [bowl_r, cup_top] ] : []);

outer_profile = concat(
    [ [0, 0] ],                                  // axis
    stem_foot,                                   // flared stem foot
    [ [stem_r, stem_h] ],                        // straight stem
    flare_pts,                                   // flared foot
    outer_top,                                   // straight wall + optional rim
    [ [0, cup_top] ]                             // closed top
);

//    Cavity: rounded floor + a wall that follows the flare (both stay
//    inside the flare), then a straight cylinder cutout through the bowl
//    wall, opening past the rim. No concave curve in the bowl wall zone.
cavity_round = [ for (i = [0 : cup_steps])
    let (a = 90 * i / cup_steps)
    [ r_join * sin(a), cav_z0 + inner_round * (1 - cos(a)) ] ];

//    Inner wall = outer flare offset inward by `wall`, from the rounding
//    join (t_join) up to the top of the flare (t = 1, r = inner_r).
cavity_flare = [ for (i = [1 : cup_steps])
    let (t = t_join + (1 - t_join) * i / cup_steps)
    [ stem_r + (bowl_r - stem_r) * (1 - cos(180 * t)) / 2 - wall,
      stem_h + flare_h * t ] ];

cavity_profile = concat(
    cavity_round,                                // rounded floor (in the flare)
    cavity_flare,                                // wall follows the flare
    [ [inner_r, cav_top], [0, cav_top] ]         // straight cylinder -> open top
);

// 3b. Handle module — one handle swept along the 3-segment `handle_path`;
//     trophy_handles() places and mirrors the opposite pair. Each node is
//     a rounded cube (a `handle_t` x `handle_y` bar with its lengthwise edges
//     softened by `handle_edge_r`); hulling consecutive nodes sweeps the
//     bar: a steep lift-off, a straight diagonal flare, a horizontal top.
//     The top run can be thickened in Z via handle_top_t (see handle_tz).
//     `tz` is the bar's Z height at this node; it grows downward, keeping
//     the bar top fixed at p[1] + handle_t/2 so the top stays under the rim.
module handle_node(p, tz = handle_t) {
    translate([p[0], 0, p[1] + handle_t / 2 - tz / 2])
        hull()
            for (x = [-1, 1], y = [-1, 1], z = [-1, 1])
                translate([x * (handle_t / 2 - handle_edge_r),
                           y * (handle_y / 2 - handle_edge_r),
                           z * (tz / 2 - handle_edge_r)])
                    sphere(r = handle_edge_r, $fn = handle_edge_fn);
}

module trophy_handle() {
    for (i = [0 : len(handle_path) - 2])
        hull() {
            handle_node(handle_path[i],     handle_tz[i]);
            handle_node(handle_path[i + 1], handle_tz[i + 1]);
        }
}

module trophy_handles() {
    for (a = [0, 180])
        rotate([0, 0, a])
            trophy_handle();
}

// 4. Component module
module trophy_cup() {
    difference() {
        union() {
            rotate_extrude($fn = cup_fn)
                polygon(outer_profile);
            if (handles_on)
                trophy_handles();
        }
        rotate_extrude($fn = cup_fn)
            polygon(cavity_profile);
    }
}

// 5. Assembly — cup sits on the base platform (total_height from the base file)
translate([0, 0, total_height - seat_depth])
    trophy_cup();

// ==== inlined from trophy_base_ogee_minimal.scad: modules + top-level geometry ====
// Moved below the parameters so the Customizer lists them all.
// 4. Component module
//    Each profile pair extrudes a centered square frustum; stacking the
//    frustums sweeps the profile around the square footprint. Horizontal
//    pairs (the ledge) are skipped — their inward step forms the shelf.
module trophy_base_ogee_minimal() {
    for (i = [0 : len(profile) - 2])
        if (profile[i + 1].y > profile[i].y)
            translate([0, 0, profile[i].y])
                linear_extrude(height = profile[i + 1].y - profile[i].y,
                               scale  = profile[i + 1].x / profile[i].x)
                    square(2 * profile[i].x, center = true);
}

// 5. Assembly
//    `show_base` is set by trophy_cup.scad when this file is `include`d.
//    Undefined here means the file is opened standalone -> render.
if (is_undef(show_base) || show_base)
    trophy_base_ogee_minimal();
// ==== end inlined from trophy_base_ogee_minimal.scad ====
