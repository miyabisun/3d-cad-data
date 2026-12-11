use <bolts.scad>
use <shelf_frame.scad>
use <slide_rail_outer_bracket.scad>

// 最下層専用の足（M8ゴム足）＋PC棚枠（30cm材）の統合コーナー部品。
// 座標（使用姿勢）: 手前左の柱（90cm材）の内側2面の交点が X = 0, Y = 0。
// Z = 0 が30cm材の下面（+30 が上面）。30cm材下面の切り欠きを廃し、部品底面を
// Z = 2.3（30cm材下面板厚 2 + 逃げ 0.3）で全面ツライチにすることで、正立印刷
// （Z = 2.3 がビルドプレート）と下側M6（Z = 15）へのPC棚配置を両立する。
// 柱の最下段長穴（7×30mm）の上下端へ2本のM6（Z = 15 / 39、間隔24mm）を当てて
// 柱の上下ズレを機械的に止める。既存の30cm材・筋交い (brace)・辺の支え
// (mid_*)・ PC棚段サイドパネル (side_row_*) をそのまま共用できる。

rack = shelf_frame_rack();
angle = shelf_frame_angle();
angle_t = shelf_frame_angle_t();
outer_slot_z = shelf_frame_angle_bolt_z();
column_slot = shelf_frame_column_slot();
arm_w = shelf_frame_arm_w();
arm_end = shelf_frame_arm_end();
gap_end = shelf_frame_gap_end();
corner_bolts = shelf_frame_corner_bolts();
corner_r = shelf_frame_corner_r();

m6 = shelf_frame_m6_params();
m6_pass_flat = m6[0];
m6_nut_flat = m6[1];
m6_nut_depth = m6[2];
// 柱側のM6は直交する2面のナット溝が交差しないよう座面を3.2mmへ詰める
// （溝奥 8.6mm < 直交溝端 9.696mm → 直交隔壁 1.10mm・斜め隔壁 1.55mm）。
// 先端逃げは奥端 11.2mm 止め（M6×12 に +1.2mm 余裕、直交先端逃げ端 12.005mm
// と非交差）。
m6_col_seat = 3.2;
m6_col_tip = 2.6;

// 30cm材下面板厚(2) + 逃げ(0.3) = 2.3 を部品底面のツライチ基準とする。
z_clear = 0.3;
base_z = angle_t + z_clear; // 2.3
bend_chamfer = 1;           // 30cm材内角の1mm 45度面取り逃げ

// 90cm柱（29.2×29.2×2）の脚先 (27.2) から 0.8mm 離した X/Y = 28.0 から
// 30cm材手前 (gap_end) までを柱外面 (X/Y = -2) とツライチに 2mm 張り出す。
col_t = 2;
col_leg = 29.2 - col_t; // 27.2
col_clear = 0.8;
col_ext_start = col_leg + col_clear; // 28.0

// 柱最下段の長穴 (30mm) の上下端へ当てる2本の M6 (間隔 24mm)。
// 下段 Z = 15 が既存 shelf_frame_column_bolt_z() と一致し、標準柱
// （下端から長穴 11.5..41.5mm）では Z_col = Z - 0.5 → 30cm材は Z_col =
// -0.5..29.5。
lower_m6_z = 15;
upper_m6_z = 39;
top_z = 48; // 上段M6通し天井(42.2)の上に 5.8mm の余肉

// 上段柱M6用のL字タワー（支柱、Z = 30..48）:
// 90cm柱脚幅 27.2mm いっぱいに広げ、M8ナット窪み (AF13.3 最小 X/Y = 13.583、
// 対角 X+Y = 32.595) ギリギリまで壁厚 13.4mm・内隅45度ガセット X+Y = 32.1
// で増厚する。横腕との接合は Z = 30..34 に R4 フィレットを入れる。
upper_arm = col_leg; // 27.2
upper_wall = 13.4;
upper_diag_sum = 32.1;
upper_fillet_r = 4;

// M8 ゴム足: 座面厚 9.2mm は既存 corner_rubber_foot.scad と同一。
// 正立印刷のため M8 ナット窪みは上へ広がり、座面ブリッジは不要。
m8_center = 21;
m8_pass_d = 8.4;
m8_nut_flat = 13.3;
m8_seat = 9.2;
m8_seat_z = base_z + m8_seat; // 11.5
boss_r = 12;
boss_size = m8_center + boss_r; // 33
boss_fillet_r = 8;
fillet_cx = m8_center + sqrt(pow(boss_r + boss_fillet_r, 2) -
                             pow(arm_w + boss_fillet_r - m8_center, 2));
fillet_cy = arm_w + boss_fillet_r;

// 幾何制約の自己検証
assert(upper_m6_z - lower_m6_z == 24, "column M6 pair must span 24 mm");
assert(upper_m6_z - m6_nut_flat / 2 > angle,
       "upper M6 nut seat must sit above Z=30 arm");
assert(lower_m6_z + m6_nut_flat / 2 < angle,
       "lower M6 nut channel ceiling must sit below Z=30 arm");
assert(column_slot - m6_nut_flat / sqrt(3) - (m6_col_seat + m6_nut_depth) >=
           1.0,
       "perpendicular column M6 nut channels are too close");
assert(column_slot - m6_pass_flat / sqrt(3) -
               (m6_col_seat + m6_nut_depth + m6_col_tip) >=
           0.8,
       "perpendicular column M6 tip reliefs are too close");
assert(m8_center - (m8_nut_flat / sqrt(3)) * cos(15) -
               (m6_col_seat + m6_nut_depth + m6_col_tip) >=
           2.0,
       "wall between column M6 tip relief and M8 nut pocket is too thin");
assert(m6_col_seat + m6_nut_depth + m6_col_tip <= upper_wall - 1.2,
       "upper tower back wall behind M6 tip relief is too thin");
assert(upper_wall < m8_center - (m8_nut_flat / sqrt(3)) * cos(15) - 0.15,
       "upper tower encroaches on M8 nut drop path");
assert(upper_diag_sum < 2 * m8_center - (m8_nut_flat / 2) * sqrt(2) - 0.4,
       "upper tower diagonal gusset encroaches on M8 nut flat");
assert(upper_arm + upper_fillet_r < 35,
       "upper tower R4 fillet approaches PC case X-clearance");
assert(fillet_cx < gap_end[1], "foot boss fillet approaches 30cm angle gap");
assert(col_ext_start < gap_end[1],
       "column outer extension has no room before 30cm angle");

module
foot_boss_raw_2d()
{
    hull()
    {
        square([ boss_size, m8_center ]);
        square([ m8_center, boss_size ]);
        translate([ m8_center, m8_center ]) circle(r = boss_r, $fn = 64);
    }
}

module
foot_boss_2d()
{
    offset(r = corner_r, $fn = 64) offset(delta = -corner_r) foot_boss_raw_2d();
}

// ボスの R12 円弧と X 腕 (Y = arm_w) を C1 連続で結ぶ解析的 R8 フィレット片。
module
boss_arm_fillet_x_2d()
{
    difference()
    {
        polygon([[m8_center, m8_center],
                 [fillet_cx, fillet_cy],
                 [fillet_cx, arm_w - 1],
                 [m8_center, arm_w - 1]]);
        translate([ fillet_cx, fillet_cy ]) circle(r = boss_fillet_r, $fn = 64);
    }
}

module
lower_body_2d()
{
    union()
    {
        offset(r = corner_r, $fn = 64) offset(delta = -corner_r) union()
        {
            square([ arm_end[0], arm_w ]);
            square([ arm_w, arm_end[1] ]);
        }
        // 柱〜30cm材の隙間区間のみ 2mm 外側 (-col_t)
        // へ張り出し、90cm柱外面とツライチにする （30cm材区間は
        // angle_side_cut_x が gap_end で一括カットする）
        translate([ col_ext_start, -col_t ])
            square([ arm_end[0] - col_ext_start - corner_r, col_t + 1 ]);
        translate([ -col_t, col_ext_start ])
            square([ col_t + 1, arm_end[1] - col_ext_start - corner_r ]);
        foot_boss_2d();
        boss_arm_fillet_x_2d();
        mirror([ 1, -1 ]) boss_arm_fillet_x_2d();
    }
}

module
upper_tower_2d()
{
    diag_leg = upper_diag_sum - upper_wall; // 18.7
    ext = upper_arm + upper_fillet_r; // 31.2 (R4付け根込みの単一押し出し)
    difference()
    {
        polygon([
            [ 0, 0 ],
            [ ext, 0 ],
            [ ext, upper_wall ],
            [ diag_leg, upper_wall ],
            [ upper_wall, diag_leg ],
            [ upper_wall, ext ],
            [ 0, ext ]
        ]);
        // 柱の内曲げR逃げ (0, 0) のみ lower_body_2d と揃えて R2 とし、
        // L字アングル接触面端 (27.2, 0) / (0, 27.2) には R を入れない。
        translate([ -0.1, -0.1 ]) difference()
        {
            square(corner_r + 0.1);
            translate([ corner_r + 0.1, corner_r + 0.1 ])
                circle(r = corner_r, $fn = 64);
        }
    }
}

// 支柱端 (X = upper_arm..31.2) の R4 凹フィレットより上を切り落とす。
// union の共面スリバーを出さず面積0三角形を完全に防ぐ。
module
upper_base_fillet_cut_x()
{
    steps = 16;
    pts = concat(
        [ [ 0, top_z - angle + 1 ], [ 0, upper_fillet_r ] ],
        [for (i = [1:steps - 1]) let(
            a = 180 +
                i * 90 / steps)[upper_fillet_r + upper_fillet_r * cos(a),
                                upper_fillet_r + upper_fillet_r * sin(a)]],
        [[upper_fillet_r, 0],
         [upper_fillet_r + 1, 0],
         [upper_fillet_r + 1, top_z - angle + 1]]);
    multmatrix([
        [ 1, 0, 0, upper_arm ],
        [ 0, 0, -1, upper_wall + 1 ],
        [ 0, 1, 0, angle ],
        [ 0, 0, 0, 1 ]
    ]) linear_extrude(upper_wall + 2) polygon(pts);
}

// 30cm材の縦面(Y=-col_t..2)と内角の1mm 45度面取り逃げだけを切る（下面 Z=0..2.3
// の切り欠きなし）。
module
angle_side_cut_x(x0, x1)
{
    translate([ x0, 0, 0 ]) rotate([ 90, 0, 90 ])
        linear_extrude(x1 - x0) union()
    {
        translate([ -col_t - 1, base_z - 1 ])
            square([ angle_t + col_t + 1, angle - base_z + 2 ]);
        polygon([[angle_t - 0.01, base_z - 1],
                 [angle_t + bend_chamfer, base_z - 1],
                 [angle_t + bend_chamfer, base_z],
                 [angle_t - 0.01, base_z + bend_chamfer]]);
    }
}

// 柱側の上段 M6 (Z = 39): 上面 (Z = 48) から落とし込むナット溝。
module
m6_y_col_top_entry(x, z, top)
{
    translate([ x, m6_col_seat / 2, z ])
        hex_y_flat_up(m6_pass_flat, m6_col_seat + 0.2);
    translate([ x, m6_col_seat + m6_nut_depth + m6_col_tip / 2 - 0.1, z ])
        hex_y_flat_up(m6_pass_flat, m6_col_tip + 0.2);
    hull() for (zz = [ z, top + 1 ])
        translate([ x, m6_col_seat + m6_nut_depth / 2, zz ])
            hex_y_flat_up(m6_nut_flat, m6_nut_depth);
}

// 柱側の下段 M6 (Z = 15): 底面 (Z = 2.3) から下差しするナット溝。
module
m6_y_col_bottom_entry(x, z, bottom)
{
    translate([ x, m6_col_seat / 2, z ])
        hex_y_flat_up(m6_pass_flat, m6_col_seat + 0.2);
    translate([ x, m6_col_seat + m6_nut_depth + m6_col_tip / 2 - 0.1, z ])
        hex_y_flat_up(m6_pass_flat, m6_col_tip + 0.2);
    hull() for (zz = [ bottom - 1, z ])
        translate([ x, m6_col_seat + m6_nut_depth / 2, zz ])
            hex_y_flat_up(m6_nut_flat, m6_nut_depth);
}

// M8 ゴム足通し穴 (φ8.4、Z=2.3..11.5) とナット窪み (AF13.3、Z=11.5..30 開放)。
module
m8_foot_cut()
{
    translate([ m8_center, m8_center, 0 ]) union()
    {
        translate([ 0, 0, base_z - 0.1 ])
            cylinder(d = m8_pass_d, h = angle - base_z + 1.1, $fn = 64);
        translate([ 0, 0, m8_seat_z ]) rotate([ 0, 0, 15 ])
            nut_trap(m8_nut_flat, angle - m8_seat_z + 1, center = false);
    }
}

// 最下層コーナー本体（使用姿勢）。手前左・奥右用。
module
bottom_shelf_frame_corner()
{
    difference()
    {
        union()
        {
            translate([ 0, 0, base_z ]) linear_extrude(angle - base_z)
                lower_body_2d();
            difference()
            {
                translate([ 0, 0, base_z ]) linear_extrude(top_z - base_z)
                    upper_tower_2d();
                // 支柱端の R4 凹フィレットより上を支柱単体から切り落とす
                // （lower_body_2d の Z=30 面と共面干渉させない）
                upper_base_fillet_cut_x();
                mirror([ 1, -1, 0 ]) upper_base_fillet_cut_x();
            }
        }
        // 30cm材の縦面逃げ＋内曲げR 45度逃げ（下面切り欠きなし）
        angle_side_cut_x(gap_end[0], arm_end[0] + 1);
        mirror([ 1, -1, 0 ]) angle_side_cut_x(gap_end[1], arm_end[1] + 1);

        // 柱への下段 M6 (Z = 15、底面から下差し)
        m6_y_col_bottom_entry(column_slot, lower_m6_z, base_z);
        mirror([ 1, -1, 0 ])
            m6_y_col_bottom_entry(column_slot, lower_m6_z, base_z);

        // 柱への上段 M6 (Z = 39、上面から落とし込み)
        m6_y_col_top_entry(column_slot, upper_m6_z, top_z);
        mirror([ 1, -1, 0 ]) m6_y_col_top_entry(column_slot, upper_m6_z, top_z);

        // 30cm材縦面の1番目長穴への M6×2本ずつ（既存 shelf_frame_corner
        // と同一）
        for (x = corner_bolts[0])
            m6_y_with_channel(x, angle_t, outer_slot_z, angle);
        for (y = corner_bolts[1])
            mirror([ 1, -1, 0 ])
                m6_y_with_channel(y, angle_t, outer_slot_z, angle);

        // M8 ゴム足穴・ナット窪み
        m8_foot_cut();
    }
}

// 印刷向き: 底面 (Z = 2.3) をビルドプレート (Z = 0) へ置く正立印刷。
module
bottom_shelf_frame_corner_print(mirrored = false)
{
    mirror([ mirrored ? 1 : 0, 0, 0 ]) translate([ 0, 0, -base_z ])
        bottom_shelf_frame_corner();
}

// --- 組立表示（確認用・印刷しない） ---

module
stadium_2d(length, width)
{
    hull() for (s = [ -1, 1 ]) translate([ s * (length - width) / 2, 0 ])
        circle(d = width, $fn = 36);
}

// 90cm柱の下端スタブ（長さ 110mm、下から2個分の長穴付き）。
// 標準柱の下端は Z = +0.5（最下段長穴 Z = 12..42）。
module
column_stub_mock()
{
    col = 29.2;
    col_t = 2;
    stub_z0 = 0.5;
    stub_h = 110;
    translate([ -0.01, -0.01, 0 ]) difference()
    {
        union()
        {
            translate([ -col_t, -col_t, stub_z0 ]) cube([ col, col_t, stub_h ]);
            translate([ -col_t, -col_t, stub_z0 ]) cube([ col_t, col, stub_h ]);
        }
        for (i = [ 0, 1 ]) {
            sz = (lower_m6_z + upper_m6_z) / 2 + i * 50; // 27, 77
            translate([ column_slot + 0.01, -col_t - 1, sz ])
                rotate([ -90, 0, 0 ]) linear_extrude(col_t + 2) rotate(90)
                    stadium_2d(30, 7);
            translate([ -col_t - 1, column_slot + 0.01, sz ])
                rotate([ 0, 90, 0 ]) linear_extrude(col_t + 2)
                    stadium_2d(30, 7);
        }
    }
}

// 30cm材 1本分のモック。X 方向が長さ、Y = 0.01 が外面、Z = 0 が下面。
module
angle_bar_mock()
{
    len = shelf_frame_angle_len();
    difference()
    {
        translate([ 0, 0.01, 0 ]) union()
        {
            cube([ len, angle_t - 0.02, angle ]);
            cube([ len, angle - 0.02, angle_t ]);
        }
        for (i = [0:5]) {
            sx = len / 2 + (i - 2.5) * 50;
            translate([ sx, -1, outer_slot_z ]) rotate([ -90, 0, 0 ])
                linear_extrude(4) stadium_2d(30, 7);
            translate([ sx, angle - 7.7 - 3.5, -1 ]) linear_extrude(4)
                stadium_2d(30, 7);
        }
    }
}

// M8 ゴム足（φ36×高18想定）＋おねじ軸＋M8ナット（AF13×6.5）のモック。
module
rubber_foot_mock()
{
    translate([ m8_center, m8_center, 0 ])
    {
        // ゴム足本体（座面 Z = 2.3 から 0.01mm 下）
        translate([ 0, 0, base_z - 18.01 ]) cylinder(d = 36, h = 18, $fn = 48);
        // M8 おねじ軸（φ8、通し穴 φ8.4 の中を通る）
        translate([ 0, 0, base_z - 0.01 ]) cylinder(d = 8, h = 25, $fn = 36);
        // M8 六角ナット（AF13×6.5、座面 Z = 11.5 から 0.01mm 上）
        translate([ 0, 0, m8_seat_z + 0.01 ]) rotate([ 0, 0, 15 ])
            nut_trap(13, 6.5, center = false);
    }
}

// 4隅のボルト頭モック（柱上下 M6×2・30cm材 M6×2）。
module
corner_bolts_mock()
{
    for (z = [ lower_m6_z, upper_m6_z ]) {
        translate([ column_slot, -2.02, z ]) rotate([ 90, 0, 0 ])
            cylinder(d = 10 / cos(30), h = 4, $fn = 6);
        translate([ -2.02, column_slot, z ]) rotate([ 0, -90, 0 ])
            cylinder(d = 10 / cos(30), h = 4, $fn = 6);
    }
    for (x = corner_bolts[0])
        translate([ x, -0.01, outer_slot_z ]) rotate([ 90, 0, 0 ])
            cylinder(d = 10 / cos(30), h = 3, $fn = 6);
    for (y = corner_bolts[1])
        translate([ -0.01, y, outer_slot_z ]) rotate([ 0, -90, 0 ])
            cylinder(d = 10 / cos(30), h = 3, $fn = 6);
}

module
place_4_corners()
{
    children();
    translate([ rack[0], 0, 0 ]) mirror([ 1, 0, 0 ]) children();
    translate([ rack[0], rack[1], 0 ]) rotate([ 0, 0, 180 ]) children();
    translate([ 0, rack[1], 0 ]) mirror([ 0, 1, 0 ]) children();
}

// 最下層の組立表示（確認用・印刷しない）。
// primary = 新設の最下層コーナー×4（L×2・R×2）、
// secondary = 柱下端・30cm材×4・既存筋交い/辺の支え・M8ゴム足・ボルト頭。
module
bottom_shelf_frame_assembly(material = "all")
{
    angle_len = shelf_frame_angle_len();
    if (material == "all" || material == "primary")
        color("white") place_4_corners() bottom_shelf_frame_corner();

    if (material == "all" || material == "secondary")
        color("dimgray")
        {
            place_4_corners()
            {
                column_stub_mock();
                rubber_foot_mock();
                corner_bolts_mock();
                shelf_frame_brace();
            }
            for (my = [ 0, 1 ]) {
                translate([ 0, my * rack[1], 0 ]) mirror([ 0, my, 0 ])
                {
                    translate([ (rack[0] - angle_len) / 2, 0, 0 ])
                        angle_bar_mock();
                    shelf_frame_mid_front();
                }
            }
            for (mx = [ 0, 1 ]) {
                translate([ mx * rack[0], 0, 0 ]) mirror([ mx, 0, 0 ])
                {
                    translate([ 0, (rack[1] + angle_len) / 2, 0 ])
                        rotate([ 0, 0, -90 ]) angle_bar_mock();
                    shelf_frame_mid_side();
                }
            }
        }
}
