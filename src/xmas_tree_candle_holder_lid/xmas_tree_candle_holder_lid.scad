// Christmas Tree Candle Holder – Replacement Lid
//
// Printed copy of the stamped-metal lid for the glass Christmas-tree candle
// holder. The tapered plug drops into the glass opening, the outer lip hangs
// down around the outside of the rim, and the glass rim sits in the channel
// between them. Intended for LED candles only.
//
// Half cross-section, installed orientation = print orientation:
//
//  z = lid_h    :                   ____________________________
//               :                  /                            \  ← rolled edge
//  z = thickness:_________________/    ______________________    |  z = plug_h
//               :  centre panel       /   channel (glass)    |   |  ← outer lip
//  z = 0        :____________________/                       |___|
//              axis              plug wall
//
// Prints exactly as installed: centre panel and outer lip sit on the plate and
// the flange bridges the 6–7 mm channel between them. No support needed.
//
// Plastic is thicker than the original metal, so the extra thickness is added
// away from the glass: the plug grows inward and the lip grows outward. The lip
// is sized from the measured glass rim, the plug from the original metal lid.

// ── Parameters ────────────────────────────────────────────────────────────────
part    = "lid";   // "lid" | "fit_test" (lid without centre panel – quick fit check)
cutaway = false;   // true = remove the -Y half to inspect the profile

// Measured from the glass candle holder
glass_od   = 100.35; // mm – outside diameter of the glass rim the lip fits over
glass_wall = 4.5;    // mm – glass rim thickness at its thickest point (uneven)

// Measured from the original metal lid
lid_h      = 5.0;    // mm – overall height, lid lying flat
plug_top_d = 88.0;   // mm – plug OD where it meets the flange (6 mm rim seen from the top)
plug_bot_d = 86.0;   // mm – plug OD at the bottom (7 mm channel seen from below)

// Fit (on diameter)
skirt_clearance = 1.0;  // mm – lip ID over glass_od; generous for hand-made, slightly oval glass
plug_clearance  = 0.5;  // mm – plug printed smaller than the original

// Print thickness and edge treatment
thickness = 2.0;     // mm – flange, centre panel and plug wall
skirt_t   = 1.2;     // mm – outer lip wall (3 lines with a 0.4 mm nozzle)
skirt_h   = lid_h;   // mm – lip depth below the top face; lid_h = flush with centre panel
edge_r    = 1.5;     // mm – rolled outer top edge radius (0 = none)
fillet_r  = 0.8;     // mm – radius on inside (concave) corners
round_r   = 0.4;     // mm – radius on all other outside edges

$fn       = 256;     // large visible circle
corner_fn = 48;      // segments per full circle for the small profile roundings

// ── Derived ───────────────────────────────────────────────────────────────────
plug_h  = lid_h - thickness;               // flange underside height = plug drop
r_top   = (plug_top_d - plug_clearance) / 2;   // plug outer radius at flange
r_bot   = (plug_bot_d - plug_clearance) / 2;   // plug outer radius at bottom
rs_in   = (glass_od + skirt_clearance) / 2;    // lip inner radius
lid_r   = rs_in + skirt_t;                 // printed outer radius
skirt_z = lid_h - skirt_h;                 // lip bottom height (0 = on the plate)
taper   = (r_top - r_bot) / plug_h;        // radial run per mm of height
glass_id_min = glass_od - 2 * glass_wall;  // smallest glass opening (at the thickest wall)

// Inner surface of the plug wall runs parallel to the outer surface
ri_bot   = r_bot - thickness;              // at z = 0
ri_floor = ri_bot + taper * thickness;     // recess floor edge
ri_top   = ri_bot + taper * lid_h;         // recess rim at top face

// ── Console Output ────────────────────────────────────────────────────────────
echo("Input parameters:");
echo("  part", part);
echo("  glass_od", glass_od);
echo("  lid_h", lid_h);
echo("  plug_top_d", plug_top_d);
echo("  plug_bot_d", plug_bot_d);
echo("  skirt_clearance", skirt_clearance);
echo("  plug_clearance", plug_clearance);
echo("  thickness", thickness);
echo("  skirt_t", skirt_t);
echo("  skirt_h", skirt_h);
echo("  edge_r", edge_r);
echo("  fillet_r", fillet_r);
echo("  round_r", round_r);

echo("Derived parameters:");
echo("  printed outer diameter", 2 * lid_r);
echo("  printed lip inside diameter", 2 * rs_in);
echo("  printed plug OD at flange", 2 * r_top);
echo("  printed plug OD at bottom", 2 * r_bot);
echo("  channel width at flange", rs_in - r_top);
echo("  channel width at bottom", rs_in - r_bot);
echo("  glass opening (min)", glass_id_min);
echo("  plug gap to glass per side", (glass_id_min - 2 * r_top) / 2);
echo("  plug drop below flange", plug_h);
echo("  recess depth", lid_h - thickness);
echo("  recess floor diameter", 2 * ri_floor);

assert(part == "lid" || part == "fit_test",      "part must be \"lid\" or \"fit_test\"");
assert(plug_bot_d <= plug_top_d,                 "plug must taper inward toward the bottom");
assert(plug_top_d < glass_od,                    "plug must be smaller than the glass rim");
assert(skirt_clearance >= 0.3,                   "skirt_clearance below 0.3 mm will not slide over the glass");
assert(2 * r_top < glass_id_min,                 "plug too large for the glass opening");
assert(rs_in - r_top > glass_wall,               "channel too narrow for the glass rim");
assert(thickness >= 1.2,                         "thickness below 1.2 mm is too weak for FDM");
assert(skirt_t >= 0.8,                           "skirt_t below 0.8 mm will not print reliably");
assert(plug_h >= 1.0,                            "lid_h too small for this thickness");
assert(skirt_h > thickness && skirt_h <= lid_h,  "skirt_h must be between thickness and lid_h");
assert(taper < 1,                                "plug taper must be steeper than 45°");
assert(edge_r >= 0 && edge_r <= thickness,       "edge_r must be between 0 and thickness");
assert(fillet_r >= 0,                            "fillet_r must be non-negative");
assert(round_r >= 0 && round_r < skirt_t / 2,    "round_r must be less than half of skirt_t");

// ── Profile (2D, x = radius, y = z) ───────────────────────────────────────────

// Sharp-cornered half profile. The fit test drops the centre panel and keeps
// only the plug wall, flange and lip.
module half_profile() {
    polygon(concat(
        part == "fit_test" ? [[ri_bot, 0]] : [[0, 0]],
        [
            [r_bot,  0],
            [r_top,  plug_h],
            [rs_in,  plug_h],
            [rs_in,  skirt_z],
            [lid_r,  skirt_z],
            [lid_r,  lid_h],
            [ri_top, lid_h]
        ],
        part == "fit_test" ? [] : [[ri_floor, thickness], [0, thickness]]
    ));
}

// Rounds every corner of a half profile. The profile is mirrored about the
// axis first so the offsets see no corners at x = 0, then the x ≥ 0 half is
// kept for rotate_extrude().
module rounded_profile() {
    intersection() {
        translate([0, -1])
            square([lid_r + 1, lid_h + 2]);
        offset(r = round_r, $fn = corner_fn) offset(delta = -round_r)
            offset(r = -fillet_r, $fn = corner_fn) offset(delta = fillet_r)
                union() {
                    children();
                    mirror([1, 0]) children();
                }
    }
}

// Removes the material outside a quarter circle at the outer top corner,
// giving the rolled-edge look of the stamped original.
module rolled_edge_cut() {
    translate([lid_r - edge_r, lid_h - edge_r])
        difference() {
            square(edge_r + 1);
            circle(r = edge_r, $fn = corner_fn);
        }
}

module lid_profile() {
    difference() {
        rounded_profile() half_profile();
        if (edge_r > 0) rolled_edge_cut();
    }
}

// ── Components ────────────────────────────────────────────────────────────────
module lid_body() {
    rotate_extrude(convexity = 4)
        lid_profile();
}

module cutaway_cut() {
    translate([-lid_r - 1, -lid_r - 1, -1])
        cube([2 * lid_r + 2, lid_r + 1, lid_h + 2]);
}

// ── Assembly ──────────────────────────────────────────────────────────────────
difference() {
    lid_body();
    if (cutaway) cutaway_cut();
}
