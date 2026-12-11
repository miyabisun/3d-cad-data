use <bolts.scad>
use <shelf_frame.scad>
use <slide_rail_outer_bracket.scad>

// 最下層専用の足（M8ゴム足）＋PC棚枠（30cm材）の統合コーナー部品。
// 座標（使用姿勢）: 手前左の柱（90cm材）の内側2面の交点が X = 0, Y = 0。
// Z = 0 が30cm材の下面（+30 が上面）、Z = -21 がM8ゴム足の当たり面。
// 柱の最下段長穴（7×30mm）の上下端へ2本のM6（Z = -6 / +18、中心間24mm）を当てて
// 柱の上下ズレを機械的に止め、30cm材は既存 shelf_frame と同じ Z = 0..30
// へ載せる。 既存の筋交い (brace)・辺の支え (mid_front /
// mid_side)・30cm材はそのまま共用できる。 印刷は上面 (Z = 30)
// をビルドプレートへ置く（サポート不要）。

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

// 柱最下段の長穴 (30mm) の上下端へ当てる2本の M6 (間隔 24mm)。
// 標準柱 (下端から長穴 11.5..41.5mm) で下段 Z_col = 14.5、上段 Z_col = 38.5。
// Z_col = Z + 20.5 となり、底面 Z = -21 は柱下端より
// 0.5mm（反転柱では 3.5mm）下へ出て ゴム足が柱の鉄板下端へ当たるのを防ぐ。
upper_m6_z = 18;
lower_m6_z = -6;
foot_z0 = -21;

// M8 ゴム足: 座面厚 9.2mm は既存 corner_rubber_foot.scad と同一。
// 中心 (21, 21) に置くことで柱 M6 のナット溝・先端逃げと完全分離する。
m8_center = 21;
m8_pass_d = 8.4;
m8_nut_flat = 13.3;
m8_seat = 9.2;
m8_seat_z = foot_z0 + m8_seat; // -11.8
layer_h = 0.2;
boss_r = 12;
boss_size = m8_center + boss_r; // 33
boss_fillet_r = 8;
// ボスの R12 円弧と腕の直線 (Y = arm_w) の両方に接する R8
// 凹フィレットの中心座標
fillet_cx = m8_center + sqrt(pow(boss_r + boss_fillet_r, 2) -
                             pow(arm_w + boss_fillet_r - m8_center, 2));
fillet_cy = arm_w + boss_fillet_r;

// 幾何制約の自己検証
assert(upper_m6_z - lower_m6_z == 24, "column M6 pair must span 24 mm");
assert(lower_m6_z + m6_nut_flat / 2 < 0,
       "lower M6 side-entry channel must stay below Z=0 arm");
assert(m8_seat_z < lower_m6_z - m6_nut_flat / 2,
       "M8 seat must stay below lower M6 nut channel");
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
assert(fillet_cx < gap_end[1], "foot boss fillet approaches 30cm angle gap");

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
// foot_boss_2d() の R12 円弧を再オフセットせずそのまま残すため、Z = 0
// の接合にスリバーが出ない。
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
arms_with_fillets_2d()
{
    union()
    {
        offset(r = corner_r, $fn = 64) offset(delta = -corner_r) union()
        {
            square([ arm_end[0], arm_w ]);
            square([ arm_w, arm_end[1] ]);
        }
        boss_arm_fillet_x_2d();
        mirror([ 1, -1 ]) boss_arm_fillet_x_2d();
    }
}

// 柱側の上段 M6 (Z = +18): 上面から落とし込むナット溝（座面 m6_col_seat）。
module
m6_y_col_drop_entry(x, z, top)
{
    translate([ x, m6_col_seat / 2, z ])
        hex_y_flat_up(m6_pass_flat, m6_col_seat + 0.2);
    translate([ x, m6_col_seat + m6_nut_depth + m6_col_tip / 2 - 0.1, z ])
        hex_y_flat_up(m6_pass_flat, m6_col_tip + 0.2);
    hull() for (zz = [ z, top + 1 ])
        translate([ x, m6_col_seat + m6_nut_depth / 2, zz ])
            hex_y_flat_up(m6_nut_flat, m6_nut_depth);
}

// 柱側の下段 M6 (Z = -6): 30cm材の腕より下にある足タワー側面 (X = boss_size)
// から M6 ナットを横差しする。通しもナット溝も flat-up。
module
m6_y_side_entry(x, z, exit_x)
{
    translate([ x, m6_col_seat / 2, z ])
        hex_y_flat_up(m6_pass_flat, m6_col_seat + 0.2);
    translate([ x, m6_col_seat + m6_nut_depth + m6_col_tip / 2 - 0.1, z ])
        hex_y_flat_up(m6_pass_flat, m6_col_tip + 0.2);
    hull() for (xx = [ x, exit_x + 0.5 ])
        translate([ xx, m6_col_seat + m6_nut_depth / 2, z ])
            hex_y_flat_up(m6_nut_flat, m6_nut_depth);
}

// M8 ゴム足通し穴＋2層シーケンシャルブリッジ＋上面まで抜ける M8 ナット窪み。
// 上下反転印刷時 (Z_print = 30 - Z) に 13.3mm 六角から φ8.4
// 円穴へサポートなしで 遷移するため、座面直下に 0.2mm×2
// 層の直線ブリッジ段（最大スパン 10.5mm）を設ける。
module
m8_foot_cut()
{
    translate([ m8_center, m8_center, 0 ]) union()
    {
        // 通し穴 φ8.4 (Z = -21.0..+31.0;
        // 上段の広い窪みへ内包させて境界スリバーを防ぐ)
        translate([ 0, 0, foot_z0 - 0.1 ])
            cylinder(d = m8_pass_d, h = angle - foot_z0 + 1.1, $fn = 64);
        // Bridge Layer 2 (Z = -12.2..-12.0): φ8.4 に外接する 8.4×8.4 正方形
        translate([ 0, 0, m8_seat_z - 2 * layer_h ])
            linear_extrude(angle - (m8_seat_z - 2 * layer_h) + 1) rotate(45)
                square([ m8_pass_d, m8_pass_d ], center = true);
        // Bridge Layer 1 (Z = -12.0..-11.8): 六角対辺へ架ける直線溝
        // (共面スリバーを避けるため幅 +0.02、六角外縁 -0.02
        // で各段を厳密包含にする)
        translate([ 0, 0, m8_seat_z - layer_h ])
            linear_extrude(angle - (m8_seat_z - layer_h) + 1) intersection()
        {
            rotate(15) circle(d = (m8_nut_flat - 0.02) / cos(30), $fn = 6);
            rotate(45)
                square([ m8_pass_d + 0.02, m8_nut_flat * 2 ], center = true);
        }
        // M8 ナット窪み (AF 13.3、対辺法線をL字二等分線45度へ正対、上面 Z=30
        // まで開放)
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
            linear_extrude(angle) arms_with_fillets_2d();
            translate([ 0, 0, foot_z0 ]) linear_extrude(angle - foot_z0)
                foot_boss_2d();
        }
        // 30cm材の受け逃げ（既存 shelf_frame_corner と同一）
        angle_envelope_x(gap_end[0], arm_end[0] + 1);
        mirror([ 1, -1, 0 ]) angle_envelope_x(gap_end[1], arm_end[1] + 1);

        // 柱への上段 M6 (Z = +18、上から落とし込み)
        m6_y_col_drop_entry(column_slot, upper_m6_z, angle);
        mirror([ 1, -1, 0 ])
            m6_y_col_drop_entry(column_slot, upper_m6_z, angle);

        // 柱への下段 M6 (Z = -6、足タワー側面から横差し)
        m6_y_side_entry(column_slot, lower_m6_z, boss_size);
        mirror([ 1, -1, 0 ])
            m6_y_side_entry(column_slot, lower_m6_z, boss_size);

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

// 印刷向き: 上面 (Z = 30) をビルドプレート (Z = 0) へ置く。
module
bottom_shelf_frame_corner_print(mirrored = false)
{
    mirror([ mirrored ? 1 : 0, 0, 0 ]) translate([ 0, 0, angle ])
        rotate([ 180, 0, 0 ]) bottom_shelf_frame_corner();
}

// --- 組立表示（確認用・印刷しない） ---

module
stadium_2d(length, width)
{
    hull() for (s = [ -1, 1 ]) translate([ s * (length - width) / 2, 0 ])
        circle(d = width, $fn = 36);
}

// 90cm柱の下端スタブ（長さ 110mm、下から2個分の長穴付き）。
// 内面を primary から 0.01mm 外側へ退かせて体積重複を避ける。
module
column_stub_mock()
{
    col = 29.2;
    col_t = 2;
    stub_z0 = -20.5;
    stub_h = 110;
    translate([ -0.01, -0.01, 0 ]) difference()
    {
        union()
        {
            translate([ -col_t, -col_t, stub_z0 ]) cube([ col, col_t, stub_h ]);
            translate([ -col_t, -col_t, stub_z0 ]) cube([ col_t, col, stub_h ]);
        }
        for (i = [ 0, 1 ]) {
            sz = (lower_m6_z + upper_m6_z) / 2 + i * 50; // +6, +56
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
        // ゴム足本体（座面 Z = -21 から 0.01mm 下）
        translate([ 0, 0, foot_z0 - 18.01 ]) cylinder(d = 36, h = 18, $fn = 48);
        // M8 おねじ軸（φ8、通し穴 φ8.4 の中を通る）
        translate([ 0, 0, foot_z0 - 0.01 ]) cylinder(d = 8, h = 25, $fn = 36);
        // M8 六角ナット（AF13×6.5、座面 Z = -11.8 から 0.01mm 上）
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
