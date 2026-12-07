use <bolts.scad>
use <shelf_frame.scad>

// スチールラック500×400の外側に貼る厚さ4mmのパネル。
// 座標は印刷の向き: X = 面に沿う横、Y = 使用時の上、Z = 0
// が外面（ビルドプレート）、 +Z がラックの内側。外から見ると X
// の左右が逆になるので、柱側の端を X = 0 に置いた
// 端の板が「外から見て右」。左はその鏡像。
// 柱は90cm材（断面29.2角・板厚2）、柱の内角どうしは500×400。天板用は上端が柱の上端。

rack = [ 500, 400 ];
col = 29.2;
col_t = 2;

panel_t = 4;
// 外面の露出する辺（柱側の端と天板用の上端）の面取り。印刷時の底なので45度
edge_chamfer = 1;
row_h = 50; // Height of one vertical-slot row.
rows = 18;  // 18 slots across the 900 mm column.

// 柱の長穴7×30。自由端から縁まで8、柱の上端から最初の長穴まで8.5、穴間20
slot_w = 7;
slot_len = 30;
slot_pitch = 50;
slot_top = 8.5;
slot_play = 0.4; // 長さの遊び
// 板の端は長穴の縁から edge_margin で止める。柱の角は丸く、平らな面はそこまで
edge_margin = 8;
corner_inset = col - 8 - slot_w - edge_margin; // 柱の外角から板の端: 6.2
slot_x = edge_margin + slot_w / 2; // 板の端から長穴の中心: 11.5
leg_end = col - corner_inset;      // 板の端から柱の脚の先: 23
slot_count = floor((row_h - slot_top - slot_len) / slot_pitch) + 1; // 1

side_len = rack[1] + 2 * (col_t - corner_inset); // 左右面: 391.6
rear_len = rack[0] + 2 * (col_t - corner_inset); // 前後面: 491.6
side_piece = side_len / 2;                       // 2枚: 195.8 + 195.8
rear_end = 164;                                  // 3枚: 164 + 163.6 + 164
rear_mid = rear_len - 2 * rear_end;

// 天板用: アクリル5mmは上面が柱の上端、縁が柱の内面
acrylic_t = 5;
seat_drop = 0.2;  // 受け面をアクリルの下面から下げる量
fill_clear = 0.4; // 隙間埋めとアクリルの縁の隙間
leg_clear = 1;    // 柱の脚の先からの離れ
ledge_reach = 8;  // 柱の内面からアクリルの下へ入る長さ
ledge_tip = 3;
ledge_root = 8;
ledge_lead = 1; // 先端の上角。たわんだ板の下へ差し込む

// 継ぎ目: 内側の継ぎ板へ外からM4×10。板4 + 通し3.2 + ナット窪み2.8
m4_d = 4.4;
m4_nut_flat = 7.4;
m4_nut_depth = 2.8;
seam_hole_x = 10; // Center offset from seam.
seam_hole_y = [ 10, 26 ];
splice_t = 6;
splice_margin = 8;
splice_r = 2;
splice_size = [
    2 * (seam_hole_x + splice_margin),
    seam_hole_y[len(seam_hole_y) - 1] - seam_hole_y[0] + 2 *
    splice_margin
];                                         // [36, 32]
splice_y = seam_hole_y[0] - splice_margin; // Splice bottom Y from row bottom.

// 下の段: アクリル板を柱の外面から浮かせ、磁石を入れた足で柱へ留める。
// ケース棚を留めるM6の頭は、柱の外面から4（柱）・2（30cm材）出る
standoff = 6; // 柱の外面からアクリルの内面
sheet_t = 3;
sheet_gap = 5; // Gap from column bottom to acrylic bottom.
sheet_h =
    (rows - 1) * row_h - sheet_gap; // 845; top aligns with bottom of top panel.
band = slot_pitch - slot_len;       // 長穴間の金属: 20
foot_w = leg_end;                   // 柱の平らな面: 23
foot_bolt_y = band + slot_len / 2; // 足の下端からM4: 35。先は長穴へ逃げる
foot_h = foot_bolt_y + 8;          // 43
foot_r = 2;
foot_nut_depth = 3.4; // M4ナット（厚さ3.2）を柱の面より沈める
magnet = [ 10, 3 ];   // 直径・厚さ
magnet_play = 0.2;
magnet_skin = 0.8; // 磁石と柱の間に残す肉
peg = [ 5.6, 8 ]; // 爪の幅・高さ。幅7の長穴の中で左右に0.7遊ぶ
peg_depth = col_t + 0.4;
peg_lead = 0.6;
foot_slots = [
    2,
    6,
    11,
    16
]; // Column slots from top for magnet feet; top foot has hook.
shelf_slots = [ 7, 12, 17 ]; // ケース棚を留めた長穴（上から）
m6_head = [ 10, 4 ];         // M6の頭の二面幅・高さ
angle_len = 295;             // 30cm材

// 柱の下端から、上から k 番目の長穴の下端
function slot_bottom(k) = rows * row_h - slot_top - slot_len -
                          (k - 1) * slot_pitch;
function face_len(face) = face == "side" ? side_len : rear_len;

// 幅 w・高さ h の長穴。下端の中央が原点
module
stadium_y(w, h)
{
    hull() for (y = [ w / 2, h - w / 2 ]) translate([ 0, y ])
        circle(d = w, $fn = 48);
}

// 板。面取りは露出する辺だけ: column_end なら X = 0 の端、top なら上端。
// パネルどうしが隣り合う辺（継ぎ目・段の境目）は落とさない
module
plate(length, top, column_end)
{
    c = edge_chamfer;
    x0 = column_end ? c : 0;
    hull()
    {
        translate([ x0, 0, 0 ]) cube([ length - x0, row_h - (top ? c : 0), c ]);
        translate([ 0, 0, c ]) cube([ length, row_h, panel_t - c ]);
    }
}

module
column_slots(x)
{
    for (i = [0:slot_count - 1])
        translate([ x, row_h - slot_top - slot_len / 2 - i * slot_pitch, -0.1 ])
            linear_extrude(panel_t + 0.2) hull() for (s = [ -1, 1 ])
                translate([ 0, s * (slot_len + slot_play - slot_w) / 2 ])
                    circle(d = slot_w, $fn = 48);
}

module
seam_holes(x)
{
    for (y = seam_hole_y)
        translate([ x, y, -0.1 ])
            cylinder(d = m4_d, h = panel_t + 0.2, $fn = 48);
}

// 天板用の肉: 上端の隙間埋めと、その下でアクリルを受ける棚。断面は (Y, Z)
module
top_fill(x0, x1)
{
    seat = row_h - acrylic_t - seat_drop;
    fill_z = panel_t + col_t - fill_clear;
    ledge_z = panel_t + col_t + ledge_reach;
    translate([ x0, 0, 0 ]) rotate([ 90, 0, 90 ]) linear_extrude(x1 - x0)
        polygon([[row_h, panel_t - 0.01],
                 [row_h, fill_z],
                 [seat, fill_z],
                 [seat, ledge_z - ledge_lead],
                 [seat - ledge_lead, ledge_z],
                 [seat - ledge_tip, ledge_z],
                 [seat - ledge_root, panel_t - 0.01]]);
}

// 端の板。柱側の端が X = 0、継ぎ目が X = length
module
panel_end(length, top)
{
    difference()
    {
        union()
        {
            plate(length, top, true);
            if (top)
                top_fill(leg_end + leg_clear, length);
        }
        column_slots(slot_x);
        seam_holes(length - seam_hole_x);
    }
}

// 中の板。両端が継ぎ目
module
panel_mid(length, top)
{
    difference()
    {
        union()
        {
            plate(length, top, false);
            if (top)
                top_fill(0, length);
        }
        seam_holes(seam_hole_x);
        seam_holes(length - seam_hole_x);
    }
}

// face: "side" = 左右面（奥行400・2枚）、"rear" = 前後面（横幅500・3枚）。
// piece: 外から見て "l" / "m" / "r"
module
side_panel_part(face, piece, top = false)
{
    assert(face == "rear" || (face == "side" && piece != "m"));
    length = face == "side" ? side_piece : piece == "m" ? rear_mid : rear_end;
    if (piece == "m")
        panel_mid(length, top);
    else if (piece == "r")
        panel_end(length, top);
    else
        translate([ length, 0, 0 ]) mirror([ 1, 0, 0 ]) panel_end(length, top);
}

// 継ぎ板。板の内面に当てる面をビルドプレートへ置き、ナット窪みを上へ開く
module
side_panel_splice()
{
    difference()
    {
        linear_extrude(splice_t) translate([ splice_r, splice_r ])
            offset(r = splice_r, $fn = 64)
                square(splice_size - 2 * [ splice_r, splice_r ]);
        for (x = [ splice_margin, splice_size[0] - splice_margin ],
            y = seam_hole_y)
            translate([ x, y - splice_y, 0 ])
            {
                translate([ 0, 0, -0.1 ])
                    cylinder(d = m4_d, h = splice_t + 0.2, $fn = 48);
                translate([ 0, 0, splice_t - m4_nut_depth ])
                    nut_trap(m4_nut_flat, m4_nut_depth + 0.1, center = false);
            }
    }
}

// 磁石の足。アクリルに当たる面をビルドプレートへ置き、柱に当たる面が上。
// X = 0 が板の端、Y = band が足を掛ける長穴の下端。磁石は側面の溝から入れ、
// 長穴の下の金属に当たる。hook は長穴の下端に載って板の重さを受ける爪
module
side_panel_magnet_foot(hook = false)
{
    groove_w = magnet[0] + magnet_play;
    groove_z1 = standoff - magnet_skin;
    groove_z0 = groove_z1 - magnet[1] - magnet_play;
    difference()
    {
        linear_extrude(standoff) translate([ foot_r, foot_r ])
            offset(r = foot_r, $fn = 64)
                square([ foot_w, foot_h ] - 2 * [ foot_r, foot_r ]);
        translate([ 0, band / 2, groove_z0 ])
            linear_extrude(groove_z1 - groove_z0) hull()
        {
            translate([ slot_x, 0 ]) circle(d = groove_w, $fn = 64);
            translate([ foot_w, -groove_w / 2 ]) square([ 1, groove_w ]);
        }
        translate([ slot_x, foot_bolt_y, -0.1 ])
            cylinder(d = m4_d, h = standoff + 0.2, $fn = 48);
        translate([ slot_x, foot_bolt_y, standoff - foot_nut_depth ])
            nut_trap(m4_nut_flat, foot_nut_depth + 0.1, center = false);
    }
    if (hook)
        translate([ slot_x, band, standoff - 0.01 ]) hull()
        {
            linear_extrude(peg_depth - peg_lead + 0.01)
                stadium_y(peg[0], peg[1]);
            translate([ 0, 0, peg_depth ]) linear_extrude(0.01)
                offset(delta = -peg_lead) stadium_y(peg[0], peg[1]);
        }
}

// 以下は組立表示用。面全体を印刷の向きのまま並べ、継ぎ目へ継ぎ板を当てる
function face_seams(face) = face == "side" ? [side_piece]
                                           : [ rear_end, rear_end + rear_mid ];

module
side_panel_face(face, top = false)
{
    side_panel_part(face, "r", top);
    if (face == "side") {
        translate([ side_piece, 0, 0 ]) side_panel_part(face, "l", top);
    } else {
        translate([ rear_end, 0, 0 ]) side_panel_part(face, "m", top);
        translate([ rear_end + rear_mid, 0, 0 ])
            side_panel_part(face, "l", top);
    }
    for (seam = face_seams(face))
        translate([ seam - splice_size[0] / 2, splice_y, panel_t ])
            side_panel_splice();
}

// ラックの座標: 原点は手前左の柱の内角、+X = 右、+Y = 奥、Z = 0 が柱の下端。
// on_*: 面の座標（X = 面に沿う横、Y = 柱の下端からの高さ）を、Z = 0 が
// 柱の外面から out 外になるよう置く
module
on_left(out)
{
    translate([ -col_t - out, corner_inset - col_t, 0 ]) rotate([ 90, 0, 90 ])
        children();
}

module
on_right(out)
{
    translate([ rack[0] + col_t + out, rack[1] + col_t - corner_inset, 0 ])
        rotate([ 90, 0, -90 ]) children();
}

module
on_rear(out)
{
    translate([ corner_inset - col_t, rack[1] + col_t + out, 0 ])
        rotate([ 90, 0, 0 ]) children();
}

// 段 i は上から数え、i = 0 が天板用
module
place_left(i)
{
    on_left(panel_t) translate([ 0, (rows - 1 - i) * row_h, 0 ]) children();
}

module
place_right(i)
{
    on_right(panel_t) translate([ 0, (rows - 1 - i) * row_h, 0 ]) children();
}

module
place_rear(i)
{
    on_rear(panel_t) translate([ 0, (rows - 1 - i) * row_h, 0 ]) children();
}

// Bolt heads on outer panel face: seam M4 bolts and top-slot upper/lower M6
// bolts.
module
face_bolt_heads(face, top)
{
    length = face == "side" ? side_len : rear_len;
    if (top)
        for (x = [ slot_x, length - slot_x ],
            d = [ slot_top + 3, slot_top + slot_len - 3 ])
            translate([ x, row_h - d, -4 ])
                cylinder(d = 10 / cos(30), h = 4, $fn = 6);
    for (seam = face_seams(face), s = [ -1, 1 ], y = seam_hole_y)
        translate([ seam + s * seam_hole_x, y, -2.4 ])
            cylinder(d = 9.4, h = 2.4, $fn = 48);
}

// 柱（2面に長穴18個）と天板、板を留めるボルトの頭。左右面の板は上から
// side_rows 段
module
rack_mock(side_rows = rows)
{
    height = rows * row_h;
    for (mx = [ 0, 1 ], my = [ 0, 1 ])
        translate([ mx * rack[0], my * rack[1], 0 ]) mirror([ mx, 0, 0 ])
            mirror([ 0, my, 0 ]) translate([ -col_t, -col_t, 0 ]) difference()
        {
            cube([ col, col, height ]);
            translate([ col_t, col_t, -1 ]) cube([ col, col, height + 2 ]);
            for (k = [1:rows * slot_count])
                translate([ 0, 0, slot_bottom(k) ])
                {
                    translate([ corner_inset + slot_x, col_t + 1, 0 ])
                        rotate([ 90, 0, 0 ]) linear_extrude(col_t + 2)
                            stadium_y(slot_w, slot_len);
                    translate([ -1, corner_inset + slot_x, 0 ])
                        rotate([ 90, 0, 90 ]) linear_extrude(col_t + 2)
                            stadium_y(slot_w, slot_len);
                }
        }
    translate([ 0, 0, height - acrylic_t ])
        cube([ rack[0], rack[1], acrylic_t ]);
    for (i = [0:side_rows - 1]) {
        place_left(i) face_bolt_heads("side", i == 0);
        place_right(i) face_bolt_heads("side", i == 0);
    }
    place_rear(0) face_bolt_heads("rear", true);
}

// ケース棚（30cm材の枠とケース）と、それを留めるM6の頭。M6は shelf_slots の
// 長穴の下端に載る。頭は柱の外面と30cm材の外面（柱の内面）から出る
module
shelf_mock()
{
    bolts = shelf_frame_corner_bolts();
    case = shelf_frame_case();
    for (k = shelf_slots) {
        bolt_z = slot_bottom(k) + 3;
        z0 = bolt_z - shelf_frame_column_bolt_z(); // 30cm材の下面
        for (my = [ 0, 1 ])
            translate([ 0, my * rack[1], z0 ]) mirror([ 0, my, 0 ])
                translate([ (rack[0] - angle_len) / 2, 0, 0 ])
            {
                cube([ angle_len, 2, 30 ]);
                cube([ angle_len, 30, 2 ]);
            }
        for (mx = [ 0, 1 ])
            translate([ mx * rack[0], 0, z0 ]) mirror([ mx, 0, 0 ])
                translate([ 0, (rack[1] - angle_len) / 2, 0 ])
            {
                cube([ 2, angle_len, 30 ]);
                cube([ 30, angle_len, 2 ]);
            }
        translate([ case[0][0], case[0][1], z0 + 30 ])
            cube([ case[1][0], case[1][1], 12.5 ]);
        for (mx = [ 0, 1 ], my = [ 0, 1 ])
            translate([ mx * rack[0], my * rack[1], 0 ]) mirror([ mx, 0, 0 ])
                mirror([ 0, my, 0 ])
            {
                translate([ -col_t, corner_inset + slot_x - col_t, bolt_z ])
                    rotate([ 0, -90, 0 ]) m6_head_mock();
                translate([ corner_inset + slot_x - col_t, -col_t, bolt_z ])
                    rotate([ 90, 0, 0 ]) m6_head_mock();
                for (y = bolts[1])
                    translate([ 0, y, z0 + shelf_frame_angle_bolt_z() ])
                        rotate([ 0, -90, 0 ]) m6_head_mock();
                for (x = bolts[0])
                    translate([ x, 0, z0 + shelf_frame_angle_bolt_z() ])
                        rotate([ 90, 0, 0 ]) m6_head_mock();
            }
    }
}

module
m6_head_mock()
{
    cylinder(d = m6_head[0] / cos(30), h = m6_head[1], $fn = 6);
}

// 面の座標で、足のアクリルに当たる面が Z = 0。柱1本に foot_slots の個数
module
lower_feet(face)
{
    for (x = [ 0, face_len(face) - foot_w ], i = [0:len(foot_slots) - 1])
        translate([ x, slot_bottom(foot_slots[i]) - band, 0 ])
            side_panel_magnet_foot(hook = i == 0);
}

// 面の座標で、アクリル板（Z = -sheet_t..0）と、足へ通すM4の頭
module
lower_sheet(face)
{
    holes = [for (x = [ slot_x, face_len(face) - slot_x ],
                  k = foot_slots)[x, slot_bottom(k) + slot_len / 2]];
    difference()
    {
        translate([ 0, sheet_gap, -sheet_t ])
            cube([ face_len(face), sheet_h, sheet_t ]);
        for (p = holes)
            translate([ p[0], p[1], -sheet_t - 0.1 ])
                cylinder(d = m4_d, h = sheet_t + 0.2, $fn = 48);
    }
    for (p = holes)
        translate([ p[0], p[1], -sheet_t - 2.4 ])
            cylinder(d = 9.4, h = 2.4, $fn = 48);
}

// Printed-panel assembly: 18 rows on left/right and top row on rear (display
// only).
module
side_panel_assembly(material = "all")
{
    if (material == "all" || material == "primary")
        color("white")
        {
            for (i = [0:rows - 1]) {
                place_left(i) side_panel_face("side", top = i == 0);
                place_right(i) side_panel_face("side", top = i == 0);
            }
            place_rear(0) side_panel_face("rear", top = true);
        }
    if (material == "all" || material == "secondary")
        color("dimgray") rack_mock();
}

// 上の段は印刷の板、下はアクリルを磁石の足で浮かせて留めた状態。印刷しない。
// 足とケース棚のボルトが見えるよう、左面はアクリルを外してある
module
side_panel_acrylic_assembly(material = "all")
{
    if (material == "all" || material == "primary")
        color("white")
        {
            place_left(0) side_panel_face("side", top = true);
            place_right(0) side_panel_face("side", top = true);
            place_rear(0) side_panel_face("rear", top = true);
            on_left(standoff) lower_feet("side");
            on_right(standoff) lower_feet("side");
        }
    if (material == "all" || material == "secondary")
        color("dimgray")
        {
            rack_mock(side_rows = 1);
            shelf_mock();
            on_right(standoff) lower_sheet("side");
        }
}
