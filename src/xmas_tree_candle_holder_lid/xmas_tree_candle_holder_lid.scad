// Christmas Tree Candle Holder – Replacement Lid
//
// Printed copy of the stamped-metal lid for the glass Christmas-tree candle
// holder. The flange rests on the glass rim; the tapered plug drops into the
// opening and keeps the lid centred. Intended for LED candles only.
//
// Half cross-section, installed orientation (stamped style):
//
//  z = lid_h    :                   ______________________
//               :                  /                      |
//  z = thickness:_________________/    ___________________|  z = plug_h
//               :  centre panel       /
//  z = 0        :____________________/
//              axis              plug wall           flange
//
// Coordinate system: installed orientation, z = 0 at the underside of the
// centre panel, z = lid_h at the top face of the flange.
//
// Print orientation is applied automatically at the bottom of the file:
//   style = "stamped"   → printed as installed, centre panel on the plate.
//                          The flange overhangs the plug by ~6 mm, so enable
//                          support (Bambu Studio: Tree(auto), On build plate only).
//   style = "flat"      → flat-topped lid with a locating ring underneath,
//                          printed upside down. No support. No top recess.
//   part  = "fit_test"  → flange ring + plug wall only, printed upside down.
//                          A few grams / ~15 min – print first to check the fit.

// ── Parameters ────────────────────────────────────────────────────────────────
part    = "lid";      // "lid" | "fit_test"
style   = "stamped";  // "stamped" (copy of original, recessed top) | "flat"
cutaway = false;      // true = remove the -Y half to inspect the profile

// Measured from the original metal lid
lid_od     = 100.0;  // mm – flange outer diameter
lid_h      = 5.0;    // mm – overall height, lid lying flat
plug_top_d = 88.0;   // mm – plug OD where it meets the flange (lid_od − 2 × 6 mm rim)
plug_bot_d = 86.0;   // mm – plug OD at the bottom (≈1 mm taper per side)

// Fit
plug_clearance = 0.5;  // mm – subtracted from both plug diameters (FDM prints slightly oversize)

// Print thickness and edge treatment
thickness = 2.0;   // mm – flange, centre panel and plug wall thickness
fillet_r  = 1.0;   // mm – radius on inside (concave) corners
round_r   = 0.6;   // mm – radius on outside (convex) edges

$fn       = 256;   // large visible circle
corner_fn = 48;    // segments per full circle for the small profile roundings

// ── Derived ───────────────────────────────────────────────────────────────────
lid_r  = lid_od / 2;
plug_h = lid_h - thickness;                   // plug drop below the flange underside
r_top  = (plug_top_d - plug_clearance) / 2;   // plug outer radius at flange
r_bot  = (plug_bot_d - plug_clearance) / 2;   // plug outer radius at bottom
taper  = (r_top - r_bot) / plug_h;            // radial run per mm of height

// Inner surface of the plug wall runs parallel to the outer surface
ri_bot   = r_bot - thickness;                 // at z = 0
ri_floor = ri_bot + taper * thickness;        // recess floor edge (stamped)
ri_plug  = ri_bot + taper * plug_h;           // at flange underside
ri_top   = ri_bot + taper * lid_h;            // recess rim at top face (stamped)

print_upside_down = part == "fit_test" || style == "flat";

// ── Console Output ────────────────────────────────────────────────────────────
echo("Input parameters:");
echo("  part", part);
echo("  style", style);
echo("  lid_od", lid_od);
echo("  lid_h", lid_h);
echo("  plug_top_d", plug_top_d);
echo("  plug_bot_d", plug_bot_d);
echo("  plug_clearance", plug_clearance);
echo("  thickness", thickness);
echo("  fillet_r", fillet_r);
echo("  round_r", round_r);

echo("Derived parameters:");
echo("  printed plug OD at flange", 2 * r_top);
echo("  printed plug OD at bottom", 2 * r_bot);
echo("  plug drop below flange", plug_h);
echo("  top rim width (stamped)", lid_r - ri_top);
echo("  recess floor diameter (stamped)", 2 * ri_floor);
echo("  print upside down", print_upside_down);

assert(part == "lid" || part == "fit_test",      "part must be \"lid\" or \"fit_test\"");
assert(style == "stamped" || style == "flat",    "style must be \"stamped\" or \"flat\"");
assert(plug_top_d < lid_od,                      "plug_top_d must be smaller than lid_od");
assert(plug_bot_d <= plug_top_d,                 "plug must taper inward toward the bottom");
assert(thickness >= 1.2,                         "thickness below 1.2 mm is too weak for FDM");
assert(plug_h >= 1.0,                            "lid_h too small for this thickness");
assert(taper < 1,                                "plug taper must be steeper than 45°");
assert(fillet_r >= 0 && round_r >= 0,            "fillet_r and round_r must be non-negative");
assert(round_r < thickness / 2,                  "round_r must be less than half the thickness");

// ── Profiles (2D, x = radius, y = z) ──────────────────────────────────────────

// Stamped copy: recessed centre panel, tapered plug wall, flat flange.
module stamped_half_profile() {
    polygon([
        [0,        0],
        [r_bot,    0],
        [r_top,    plug_h],
        [lid_r,    plug_h],
        [lid_r,    lid_h],
        [ri_top,   lid_h],
        [ri_floor, thickness],
        [0,        thickness]
    ]);
}

// Flat top disc with a locating ring underneath.
// open_center = true leaves only the flange ring + plug wall (fit test).
module flat_half_profile(open_center = false) {
    polygon(open_center
        ? [
            [ri_plug, lid_h],
            [lid_r,   lid_h],
            [lid_r,   plug_h],
            [r_top,   plug_h],
            [r_bot,   0],
            [ri_bot,  0],
            [ri_plug, plug_h]
          ]
        : [
            [0,       lid_h],
            [lid_r,   lid_h],
            [lid_r,   plug_h],
            [r_top,   plug_h],
            [r_bot,   0],
            [ri_bot,  0],
            [ri_plug, plug_h],
            [0,       plug_h]
          ]);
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

// ── Components ────────────────────────────────────────────────────────────────
module lid_body() {
    rotate_extrude(convexity = 4)
        rounded_profile() {
            if (part == "fit_test")  flat_half_profile(open_center = true);
            else if (style == "flat") flat_half_profile(open_center = false);
            else                      stamped_half_profile();
        }
}

module cutaway_cut() {
    translate([-lid_r - 1, -lid_r - 1, -1])
        cube([2 * lid_r + 2, lid_r + 1, lid_h + 2]);
}

// Places the part on the build plate in its print orientation.
module print_orient() {
    if (print_upside_down)
        translate([0, 0, lid_h])
            rotate([180, 0, 0])
                children();
    else
        children();
}

// ── Assembly ──────────────────────────────────────────────────────────────────
difference() {
    print_orient() lid_body();
    if (cutaway) cutaway_cut();
}
