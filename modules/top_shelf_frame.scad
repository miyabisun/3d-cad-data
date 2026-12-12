use <shelf_frame.scad>
use <slide_rail_outer_bracket.scad>

// Top/mid-tier acrylic shelf support system using inverted (Gamma-oriented)
// 30cm steel angles flush with column exteriors (-2 mm).
// Use coordinates:
//   X = 0, Y = 0: inner corner of front-left column (500 x 400 acrylic corner).
//   Z = 0: column top / top surface of 5 mm acrylic plate (flush).
//   Z = -5: acrylic bottom seat / top surface of Gamma-oriented 30cm angles.
// All 30cm angle fasteners enter through the vertical outer web so the top
// flange stays completely flat with zero protruding bolt heads.

rack = shelf_frame_rack();                 // [500, 400]
angle = shelf_frame_angle();               // 30
angle_t = shelf_frame_angle_t();           // 2
column_slot = shelf_frame_column_slot();   // 15.7
arm_w = shelf_frame_arm_w();               // 20
arm_end = shelf_frame_arm_end();           // [149, 99]
gap_end = shelf_frame_gap_end();           // [101.3, 51.3]
corner_bolts = shelf_frame_corner_bolts(); // [[113, 137], [63, 87]]
corner_r = shelf_frame_corner_r();         // 2
gap_bolt = shelf_frame_gap_bolt();         // 13
margin = shelf_frame_margin();             // 6

m6 = shelf_frame_m6_params();
m6_pass_flat = m6[0]; // 6.4
m6_nut_flat = m6[1];  // 10.4
m6_nut_depth = m6[2]; // 5.4
m6_seat = m6[3];      // 4.6
m6_tip = 4;           // Tip relief beyond 30cm angle M6 nut channel
m6_nut_diag = m6_nut_flat / cos(30);

// Column M6 uses tighter seat/tip to keep perpendicular channels separated.
m6_col_seat = 3.2;
m6_col_tip = 2.6;

// Column outer flush parameters (29.2 x 29.2 x 2 mm column).
col_t = 2;
col_leg = 29.2 - col_t; // 27.2
col_clear = 0.8;
col_ext_start = col_leg + col_clear; // 28.0
angle_inner_face = 0;                // -col_t + angle_t = 0
angle_inner_edge = angle - col_t;    // 28.0

// Vertical datum (Z = 0 at acrylic top / column top).
acrylic_t = 5;
seat_z = -acrylic_t; // -5.0 (acrylic bottom & 30cm angle top)
z_clear = 0.3;
flange_clear_z = seat_z - angle_t - z_clear; // -7.3 (below 30cm top flange)
angle_bottom_z = seat_z - angle;             // -35.0 (30cm angle bottom)
bend_chamfer = 1; // 1 mm 45-deg relief for angle inner bend R

// 30cm angle A-face (9.1 mm from free edge) is the vertical outer web:
// slot center is 9.1 + 7/2 = 12.6 mm above the lower free edge (-35.0).
outer_slot_z = angle_bottom_z + 9.1 + 3.5; // -22.4
// B-face (7.7 mm from free edge) is the top flange:
// slot center is 7.7 + 7/2 = 11.2 mm from inner free edge (28.0).
top_slot_y_ext = angle_inner_edge - (7.7 + 3.5); // 16.8

// Column top slot (Z = -8.5..-38.5): dual M6 bolts bear against both ends.
upper_m6_z = -11.5;
lower_m6_z = -35.5;
corner_bottom_z = -45.0; // Total corner height = 40.0 mm (-45.0..-5.0)

// Acrylic corner M4 hole at (17, 17) with 45-deg side-entry nut slot and
// two-layer (0.2 + 0.2 mm) counterbore bridge for support-free upright print.
m4_center = 17;
m4_pass_d = 4.4;
m4_nut_flat = 7.4;
m4_nut_h = 3.6;  // M4 nut thickness 3.2 + 0.4 clearance
m4_seat_t = 4.0; // Acrylic 5 + seat 4 + nut 3.2 = 12.2 mm (use M4x16)
m4_slot_top_z = seat_z - m4_seat_t;       // -9.0
m4_slot_bot_z = m4_slot_top_z - m4_nut_h; // -12.6
m4_tip_bot_z = -17.0;                     // Allows M4x16 with margin
bridge_layer = 0.2;

// Corner boss around M4 (17, 17) with analytical R8 fillet to 20 mm arms.
boss_r = 11;
boss_size = m4_center + boss_r; // 28.0 (matches col_ext_start)
boss_fillet_r = 8;
fillet_cy = arm_w + boss_fillet_r; // 28.0
fillet_cx = m4_center + sqrt(pow(boss_r + boss_fillet_r, 2) -
                             pow(fillet_cy - m4_center, 2));

// Center cross-beam (30cm angle along Y at rack X center, Gamma-oriented).
beam_cx = rack[0] / 2;         // 250.0
beam_x0 = beam_cx - angle / 2; // 235.0 (outer vertical web at X = 235..237)
beam_x1 = beam_cx + angle / 2; // 265.0 (top flange X = 235..265)
beam_web_inner = beam_x0 + angle_t; // 237.0
beam_arm_x1 = beam_x1; // 265.0 (full width under center beam top flange)
beam_base_half = 25;
beam_base_x0 = beam_cx - beam_base_half; // 225.0
beam_base_x1 = beam_cx + beam_base_half; // 275.0
beam_flange_clear_y =
    angle_inner_edge + col_clear; // 28.8 (+0.8 mm width clearance)
beam_gap_end_y = gap_end[1];      // 51.3
beam_arm_end_y = arm_end[1];      // 99.0
beam_bolts_y = corner_bolts[1];   // [63, 87]
beam_bottom_z = angle_bottom_z;   // -35.0 (flush with 30cm angle bottom)
beam_neck_fillet_r = 5;

// Geometric self-checks
assert(upper_m6_z - lower_m6_z == 24, "column M6 pair must span 24 mm");
assert(upper_m6_z + m6_nut_flat / 2 < seat_z - 1.0,
       "upper column M6 nut must clear acrylic seat");
assert(lower_m6_z - m6_pass_flat / 2 > corner_bottom_z + 5.0,
       "lower column M6 needs solid wall to bottom");
assert(upper_m6_z - m6_nut_flat / 2 - (lower_m6_z + m6_nut_flat / 2) >= 10.0,
       "upper and lower column M6 channels need solid divider");
assert(column_slot - m6_nut_flat / sqrt(3) - (m6_col_seat + m6_nut_depth) >=
           1.0,
       "perpendicular column M6 nut channels are too close");
assert(column_slot - m6_pass_flat / sqrt(3) -
               (m6_col_seat + m6_nut_depth + m6_col_tip) >=
           0.8,
       "perpendicular column M6 tip reliefs are too close");
assert(m4_center - (m4_nut_flat / (2 * sqrt(3)) + m4_nut_flat / 2) / sqrt(2) -
               (m6_col_seat + m6_nut_depth + m6_col_tip) >=
           1.5,
       "M4 nut slot approaches column M6 tip relief");
assert(outer_slot_z + m6_nut_flat / 2 < flange_clear_z - 5.0,
       "30cm angle M6 nut must sit well below top flange clearance");
assert(fillet_cx < gap_end[1], "corner boss fillet overlaps 30cm angle");
assert(beam_base_x0 > arm_end[0] + 50,
       "center beam mount approaches corner arm");
assert(beam_web_inner + m6_seat + m6_nut_depth + m6_tip <= beam_arm_x1 - 5.0,
       "center beam arm back wall behind M6 tip relief is too thin");

// --- Corner part (front-left / rear-right in use coordinates) ---

module
top_corner_boss_raw_2d()
{
    hull()
    {
        square([ boss_size, m4_center ]);
        square([ m4_center, boss_size ]);
        translate([ m4_center, m4_center ]) circle(r = boss_r, $fn = 64);
    }
}

module
top_corner_boss_2d()
{
    offset(r = corner_r, $fn = 64) offset(delta = -corner_r)
        top_corner_boss_raw_2d();
}

module
top_corner_fillet_x_2d()
{
    difference()
    {
        polygon([[m4_center, m4_center],
                 [fillet_cx, fillet_cy],
                 [fillet_cx, arm_w - 1],
                 [m4_center, arm_w - 1]]);
        translate([ fillet_cx, fillet_cy ]) circle(r = boss_fillet_r, $fn = 64);
    }
}

module
top_corner_body_2d()
{
    union()
    {
        offset(r = corner_r, $fn = 64) offset(delta = -corner_r) union()
        {
            square([ arm_end[0], arm_w ]);
            square([ arm_w, arm_end[1] ]);
        }
        // Extend gap region to -2 mm flush with column exterior.
        translate([ col_ext_start, -col_t ])
            square([ arm_end[0] - col_ext_start - corner_r, col_t + 1 ]);
        translate([ -col_t, col_ext_start ])
            square([ col_t + 1, arm_end[1] - col_ext_start - corner_r ]);
        top_corner_boss_2d();
        top_corner_fillet_x_2d();
        mirror([ 1, -1 ]) top_corner_fillet_x_2d();
    }
}

// Cut vertical outer web (Y = -2..0), top flange (Z = -7.3..-5.0), and
// 1 mm 45-deg inner bend relief along X from x0 to x1.
module
gamma_angle_cut_x(x0, x1)
{
    translate([ x0, 0, 0 ]) rotate([ 90, 0, 90 ])
        linear_extrude(x1 - x0) union()
    {
        // Vertical web clearance (-2..0 full height)
        translate([ -col_t - 1, corner_bottom_z - 1 ])
            square([ col_t + 1, seat_z - corner_bottom_z + 3 ]);
        // Top flange clearance (Z = -7.3..seat_z+1 across full arm width)
        translate([ -col_t - 1, flange_clear_z ])
            square([ arm_w + col_t + 3, seat_z - flange_clear_z + 2 ]);
        // 1 mm 45-deg inner bend relief at (Y=0, Z=flange_clear_z)
        polygon([[angle_inner_face - 0.01, flange_clear_z + 0.01],
                 [angle_inner_face + bend_chamfer, flange_clear_z + 0.01],
                 [angle_inner_face - 0.01, flange_clear_z - bend_chamfer]]);
    }
}

// Column upper M6 (Z = -11.5): nut channel opens upward to seat_z (-5.0).
module
col_m6_top_entry_y(x, z, top_open)
{
    translate([ x, m6_col_seat / 2, z ])
        hex_y_flat_up(m6_pass_flat, m6_col_seat + 0.2);
    translate([ x, m6_col_seat + m6_nut_depth + m6_col_tip / 2 - 0.1, z ])
        hex_y_flat_up(m6_pass_flat, m6_col_tip + 0.2);
    hull() for (zz = [ z, top_open + 1 ])
        translate([ x, m6_col_seat + m6_nut_depth / 2, zz ])
            hex_y_flat_up(m6_nut_flat, m6_nut_depth);
}

// Column lower M6 (Z = -35.5): nut channel opens downward to corner_bottom_z.
module
col_m6_bottom_entry_y(x, z, bot_open)
{
    translate([ x, m6_col_seat / 2, z ])
        hex_y_flat_up(m6_pass_flat, m6_col_seat + 0.2);
    translate([ x, m6_col_seat + m6_nut_depth + m6_col_tip / 2 - 0.1, z ])
        hex_y_flat_up(m6_pass_flat, m6_col_tip + 0.2);
    hull() for (zz = [ bot_open - 1, z ])
        translate([ x, m6_col_seat + m6_nut_depth / 2, zz ])
            hex_y_flat_up(m6_nut_flat, m6_nut_depth);
}

// 30cm angle M6 (Y-axis from outer web inner face Y = 0): nut channel opens
// upward to flange_clear_z (-7.3) so nuts drop in from above before angle
// assembly.
module
angle_m6_top_entry_y(x, z, top_open)
{
    translate([ x, m6_seat / 2, z ]) hex_y_flat_up(m6_pass_flat, m6_seat + 0.2);
    translate([ x, m6_seat + m6_nut_depth + m6_tip / 2 - 0.1, z ])
        hex_y_flat_up(m6_pass_flat, m6_tip + 0.2);
    hull() for (zz = [ z, top_open + 1 ])
        translate([ x, m6_seat + m6_nut_depth / 2, zz ])
            hex_y_flat_up(m6_nut_flat, m6_nut_depth);
}

// M4 hole at (17, 17) with 45-deg side-entry nut slot and two-layer bridge.
module
m4_side_entry_cut()
{
    translate([ m4_center, m4_center, 0 ]) union()
    {
        // Side-entry nut slot opening toward (+X, +Y) at 45 deg.
        translate([ 0, 0, m4_slot_bot_z ]) rotate([ 0, 0, 45 ])
            linear_extrude(m4_nut_h) hull()
        {
            circle(d = m4_nut_flat / cos(30), $fn = 6);
            translate([ boss_r + 3, 0 ])
                square([ 2, m4_nut_flat ], center = true);
        }
        // Layer 1 bridge (Z = -9.0..-8.8): straight slit along slot axis (45
        // deg) spans across the 7.4 mm slot width with straight lines.
        translate([ 0, 0, m4_slot_top_z - 0.01 ]) rotate([ 0, 0, 45 ])
            linear_extrude(bridge_layer + 0.01)
                square([ m4_pass_d, m4_nut_flat + 0.02 ], center = true);
        // Layer 2 bridge (Z = -8.8..-8.6): square closes perpendicular span.
        translate([ 0, 0, m4_slot_top_z + bridge_layer - 0.01 ])
            rotate([ 0, 0, 45 ]) linear_extrude(bridge_layer + 0.01)
                square([ m4_pass_d, m4_pass_d ], center = true);
        // Upper M4 clearance hole through seat up to Z = -5.0.
        translate([ 0, 0, m4_slot_top_z + 2 * bridge_layer - 0.01 ])
            cylinder(d = m4_pass_d,
                     h = seat_z - (m4_slot_top_z + 2 * bridge_layer) + 0.5,
                     $fn = 48);
        // Lower tip relief for M4x16 bolts (blind at m4_tip_bot_z = -17.0).
        translate([ 0, 0, m4_tip_bot_z ]) cylinder(
            d = m4_pass_d, h = m4_slot_bot_z - m4_tip_bot_z + 0.1, $fn = 48);
    }
}

module
top_shelf_frame_corner()
{
    difference()
    {
        translate([ 0, 0, corner_bottom_z ])
            linear_extrude(seat_z - corner_bottom_z) top_corner_body_2d();

        // 30cm angle web + top flange + 1 mm bend relief cuts
        gamma_angle_cut_x(gap_end[0], arm_end[0] + 1);
        mirror([ 1, -1, 0 ]) gamma_angle_cut_x(gap_end[1], arm_end[1] + 1);

        // Column dual M6 bolts (upper drops in from top, lower enters from
        // bottom)
        col_m6_top_entry_y(column_slot, upper_m6_z, seat_z);
        mirror([ 1, -1, 0 ])
            col_m6_top_entry_y(column_slot, upper_m6_z, seat_z);
        col_m6_bottom_entry_y(column_slot, lower_m6_z, corner_bottom_z);
        mirror([ 1, -1, 0 ])
            col_m6_bottom_entry_y(column_slot, lower_m6_z, corner_bottom_z);

        // 30cm angle outer web M6 bolts (2 per side, drop-in nut channels)
        for (x = corner_bolts[0])
            angle_m6_top_entry_y(x, outer_slot_z, flange_clear_z);
        for (y = corner_bolts[1])
            mirror([ 1, -1, 0 ])
                angle_m6_top_entry_y(y, outer_slot_z, flange_clear_z);

        // Acrylic M4 corner fastening
        m4_side_entry_cut();
    }
}

// Print orientation: upright with bottom face (Z = -45.0) on build plate (Z =
// 0).
module
top_shelf_frame_corner_print(mirrored = false)
{
    mirror([ mirrored ? 1 : 0, 0, 0 ]) translate([ 0, 0, -corner_bottom_z ])
        top_shelf_frame_corner();
}

// --- Center cross-beam mount (front mount in use coordinates) ---
// Rear mount is mirror([0, 1, 0]) around Y = rack[1]/2.

module
beam_mount_base_2d()
{
    // T-shaped footprint: 50 mm wide base at outer 30cm angle (Y=0..28.3) and
    // continuous 30 mm wide stem (X=235..265, Y=28.3..99.0). The vertical web
    // clearance (X=235..237) and top flange recess (Z=-7.3..-5) along Y>=51.3
    // are cut in a single 3D subtraction to avoid any coplanar seam at Y=51.3.
    union()
    {
        // Outer base (flush against Y = 0 outer angle inner face, square at
        // Y=0)
        difference()
        {
            offset(r = corner_r, $fn = 64) offset(delta = -corner_r)
                translate([ beam_base_x0, -corner_r ]) square([
                    beam_base_x1 - beam_base_x0,
                    beam_flange_clear_y +
                    corner_r
                ]);
            translate([ beam_base_x0 - 1, -corner_r - 1 ])
                square([ beam_base_x1 - beam_base_x0 + 2, corner_r + 1 ]);
        }
        // Continuous 30 mm wide neck + beam arm (rounded at Y = 99)
        difference()
        {
            offset(r = corner_r, $fn = 64) offset(delta = -corner_r)
                translate([ beam_x0, beam_flange_clear_y - 1 - corner_r ])
                    square([
                        angle,
                        beam_arm_end_y - beam_flange_clear_y + 1 +
                        corner_r
                    ]);
            translate([ beam_x0 - 1, beam_flange_clear_y - 1 - corner_r - 1 ])
                square([ angle + 2, corner_r + 1 ]);
        }
        // 45-deg neck gussets where 50 mm base meets 30 mm stem (no knife edge
        // at Y = 28.3).
        for (side = [ -1, 1 ]) {
            x_in = (side < 0) ? beam_x0 + 1 : beam_x1 - 1;
            x_stem = (side < 0) ? beam_x0 : beam_x1;
            x_out = (side < 0) ? beam_x0 - beam_neck_fillet_r
                               : beam_x1 + beam_neck_fillet_r;
            polygon([[x_in, beam_flange_clear_y - 1],
                     [x_out, beam_flange_clear_y - 1],
                     [x_out, beam_flange_clear_y],
                     [x_stem, beam_flange_clear_y + beam_neck_fillet_r],
                     [x_in, beam_flange_clear_y + beam_neck_fillet_r]]);
        }
    }
}

module
top_shelf_frame_beam_mount_front()
{
    difference()
    {
        translate([ 0, 0, beam_bottom_z ])
            linear_extrude(seat_z - beam_bottom_z) beam_mount_base_2d();

        // Cut front outer 30cm angle top flange (Y = 0..28.3, Z = -7.3..-5) +
        // 1 mm 45-deg inner bend relief at (Y=0, Z=-7.3).
        translate([ beam_base_x0 - 1, 0, 0 ]) rotate([ 90, 0, 90 ])
            linear_extrude(beam_base_x1 - beam_base_x0 + 2) union()
        {
            translate([ -1, flange_clear_z ]) square(
                [ beam_flange_clear_y + 1, seat_z - flange_clear_z + 2 ]);
            polygon([[angle_inner_face - 0.01, flange_clear_z + 0.01],
                     [angle_inner_face + bend_chamfer, flange_clear_z + 0.01],
                     [angle_inner_face - 0.01, flange_clear_z - bend_chamfer]]);
        }

        // Cut center beam vertical web (X = 235..237 full height), top flange
        // (Z = -7.3..-5), and 1 mm 45-deg inner bend relief along Y
        // = 51.3..100.
        translate([ 0, beam_gap_end_y, 0 ]) rotate([ -90, 0, 0 ])
            linear_extrude(beam_arm_end_y - beam_gap_end_y + 1) union()
        {
            translate([ beam_x0 - 1, -seat_z - 1 ])
                square([ angle_t + 1, seat_z - beam_bottom_z + 3 ]);
            translate([ beam_x0 - 1, -seat_z - 1 ])
                square([ angle + 2, seat_z - flange_clear_z + 1 ]);
            polygon([[beam_web_inner - 0.01, -flange_clear_z - 0.01],
                     [beam_web_inner + bend_chamfer, -flange_clear_z - 0.01],
                     [beam_web_inner - 0.01, -flange_clear_z + bend_chamfer]]);
        }

        // Outer 30cm angle center M6 bolts (X = 237, 263, Z = -22.4, along +Y)
        for (s = [ -1, 1 ])
            angle_m6_top_entry_y(
                beam_cx + s * gap_bolt, outer_slot_z, flange_clear_z);

        // Center beam M6 bolts (Y = 63, 87, Z = -22.4, along +X from web inner)
        for (y = beam_bolts_y)
            translate([ beam_web_inner, y, 0 ]) rotate([ 0, 0, -90 ])
                angle_m6_top_entry_y(0, outer_slot_z, flange_clear_z);
    }
}

// Print orientation: upright with bottom face (Z = -35.0) on build plate (Z =
// 0). Centered near X = 0 for convenient plate arrangement; mirrored = true
// gives rear mount.
module
top_shelf_frame_beam_mount_print(rear = false)
{
    mirror([ 0, rear ? 1 : 0, 0 ]) translate([ -beam_cx, 0, -beam_bottom_z ])
        top_shelf_frame_beam_mount_front();
}

// --- Assembly preview (do not print) ---

module
top_stadium_2d(length, width)
{
    hull() for (s = [ -1, 1 ]) translate([ s * (length - width) / 2, 0 ])
        circle(d = width, $fn = 36);
}

// Column top stub (Z = -110..0) with top two slots (Z = -23.5, -73.5).
module
top_column_stub_mock()
{
    col = 29.2;
    stub_h = 110;
    translate([ -0.01, -0.01, 0 ]) difference()
    {
        union()
        {
            translate([ -col_t, -col_t, -stub_h ]) cube([ col, col_t, stub_h ]);
            translate([ -col_t, -col_t, -stub_h ]) cube([ col_t, col, stub_h ]);
        }
        for (i = [ 0, 1 ]) {
            sz = (upper_m6_z + lower_m6_z) / 2 - i * 50; // -23.5, -73.5
            translate([ column_slot + 0.01, -col_t - 1, sz ])
                rotate([ -90, 0, 0 ]) linear_extrude(col_t + 2) rotate(90)
                    top_stadium_2d(30, 7);
            translate([ -col_t - 1, column_slot + 0.01, sz ])
                rotate([ 0, 90, 0 ]) linear_extrude(col_t + 2)
                    top_stadium_2d(30, 7);
        }
    }
}

// Gamma-oriented 30cm angle mock along X: outer vertical web Y = -2..0,
// top flange Z = -5..-7 (Y = -2..28), bottom Z = -35.
module
gamma_angle_bar_mock()
{
    len = shelf_frame_angle_len();
    difference()
    {
        translate([ 0, -col_t + 0.01, angle_bottom_z ]) union()
        {
            cube([ len, angle_t - 0.02, angle ]);
            translate([ 0, 0, angle - angle_t + 0.01 ])
                cube([ len, angle - 0.02, angle_t - 0.01 ]);
        }
        for (i = [0:5]) {
            sx = len / 2 + (i - 2.5) * 50;
            translate([ sx, -col_t - 1, outer_slot_z ]) rotate([ -90, 0, 0 ])
                linear_extrude(4) top_stadium_2d(30, 7);
            translate([ sx, top_slot_y_ext, seat_z - 3 ]) linear_extrude(4)
                top_stadium_2d(30, 7);
        }
    }
}

module
top_place_4_corners()
{
    children();
    translate([ rack[0], 0, 0 ]) mirror([ 1, 0, 0 ]) children();
    translate([ rack[0], rack[1], 0 ]) rotate([ 0, 0, 180 ]) children();
    translate([ 0, rack[1], 0 ]) mirror([ 0, 1, 0 ]) children();
}

// Acrylic plate mock (500 x 400 x 5 mm, Z = -5..0) with corner M4 holes.
// Cut away rear-right half in preview so internal Gamma angles and beam show
// clearly.
module
acrylic_half_mock()
{
    difference()
    {
        translate([ 0, 0, seat_z + 0.01 ])
            cube([ rack[0] / 2 - 2, rack[1], acrylic_t - 0.02 ]);
        for (y = [ m4_center, rack[1] - m4_center ])
            translate([ m4_center, y, seat_z - 1 ])
                cylinder(d = 4.4, h = acrylic_t + 2, $fn = 36);
    }
}

// Assembly preview: primary = printed parts (4 corners + 2 center beam mounts),
// secondary = column stubs, 4 outer Gamma 30cm angles, 1 center Gamma 30cm
// beam, and half acrylic plate (left half) so interior structure remains
// visible.
module
top_shelf_frame_assembly(material = "all")
{
    angle_len = shelf_frame_angle_len();
    if (material == "all" || material == "primary")
        color("white")
        {
            top_place_4_corners() top_shelf_frame_corner();
            top_shelf_frame_beam_mount_front();
            translate([ 0, rack[1], 0 ]) mirror([ 0, 1, 0 ])
                top_shelf_frame_beam_mount_front();
        }

    if (material == "all" || material == "secondary")
        color("dimgray")
        {
            top_place_4_corners() top_column_stub_mock();
            for (my = [ 0, 1 ])
                translate([ 0, my * rack[1], 0 ]) mirror([ 0, my, 0 ])
                    translate([ (rack[0] - angle_len) / 2, 0, 0 ])
                        gamma_angle_bar_mock();
            for (mx = [ 0, 1 ])
                translate([ mx * rack[0], 0, 0 ]) mirror([ mx, 0, 0 ])
                    translate([ 0, (rack[1] + angle_len) / 2, 0 ])
                        rotate([ 0, 0, -90 ]) gamma_angle_bar_mock();
            // Center cross-beam along Y (X = 235..265, Y = 52.5..347.5)
            translate([ beam_web_inner, (rack[1] - angle_len) / 2, 0 ])
                rotate([ 0, 0, 90 ]) mirror([ 0, 1, 0 ]) gamma_angle_bar_mock();
            // Half acrylic plate showing flush Z = 0 top while leaving right
            // half open
            acrylic_half_mock();
        }
}
