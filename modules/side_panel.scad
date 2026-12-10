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

// PC棚（30cm材）の段: 柱の長穴下端へ載るM6（Y = 14.5）が角パーツ高さ中央
// （Z_shelf = 15）に一致する。30cm材外面は柱の内面（Z = panel_t + col_t = 6）
// とそろうため、柱の脚を避けた内側に col_t 分の段差を付けて密着させる。
shelf_slots = [ 7, 12, 17 ]; // ケース棚を留めた長穴（上から）
shelf_col_bolt_y = row_h - slot_top - slot_len + 3;              // 14.5
shelf_angle_y0 = shelf_col_bolt_y - shelf_frame_column_bolt_z(); // -0.5
shelf_hslot_y = shelf_angle_y0 + shelf_frame_angle_bolt_z();     // 16.9
function shelf_hslot_x(face) = shelf_frame_outer_slot(face == "side"
                                                          ? rack[1]
                                                          : rack[0]) -
                               (corner_inset - col_t);

// 柱の下端から、上から k 番目の長穴の下端
function slot_bottom(k) = rows * row_h - slot_top - slot_len -
                          (k - 1) * slot_pitch;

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

// PC棚段の裏段差: 柱の板厚分（col_t）だけ内側へ厚くし、30cm材外面と密着させる
module
shelf_step(x0, x1)
{
    translate([ x0, 0, panel_t - 0.01 ]) cube([ x1 - x0, row_h, col_t + 0.01 ]);
}

// 30cm材の最外側長穴（横向き30×7、長さに遊び0.4）を全厚貫通で抜く
module
shelf_angle_slot(x)
{
    translate([ x, shelf_hslot_y, -0.1 ]) linear_extrude(panel_t + col_t + 0.2)
        hull() for (s = [ -1, 1 ])
            translate([ s * (slot_len + slot_play - slot_w) / 2, 0 ])
                circle(d = slot_w, $fn = 48);
}

// 端の板。柱側の端が X = 0、継ぎ目が X = length
module
panel_end(length, top, shelf = false, hslot_x = 0)
{
    assert(!top || !shelf, "top and shelf are mutually exclusive");
    if (shelf) {
        assert(hslot_x - (slot_len + slot_play) / 2 > leg_end + leg_clear,
               "horizontal slot overlaps column leg step");
        assert(hslot_x + (slot_len + slot_play) / 2 < length,
               "horizontal slot crosses seam");
        assert(shelf_hslot_y - slot_w / 2 > 0 &&
                   shelf_hslot_y + slot_w / 2 < row_h,
               "horizontal slot exits row height");
    }
    difference()
    {
        union()
        {
            plate(length, top, true);
            if (top)
                top_fill(leg_end + leg_clear, length);
            if (shelf)
                shelf_step(leg_end + leg_clear, length);
        }
        column_slots(slot_x);
        if (shelf)
            shelf_angle_slot(hslot_x);
        else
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
side_panel_part(face, piece, top = false, shelf = false)
{
    assert(face == "rear" || (face == "side" && piece != "m"));
    assert(!shelf || piece != "m", "shelf cover requires an end piece");
    length = face == "side" ? side_piece : piece == "m" ? rear_mid : rear_end;
    if (piece == "m")
        panel_mid(length, top);
    else if (piece == "r")
        panel_end(length, top, shelf, shelf_hslot_x(face));
    else
        translate([ length, 0, 0 ]) mirror([ 1, 0, 0 ])
            panel_end(length, top, shelf, shelf_hslot_x(face));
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

// 以下は組立表示用。面全体を印刷の向きのまま並べ、継ぎ目へ継ぎ板を当てる
function face_seams(face) = face == "side" ? [side_piece]
                                           : [ rear_end, rear_end + rear_mid ];

module
side_panel_face(face, top = false, shelf = false)
{
    assert(!shelf || face == "side",
           "shelf cover is only defined for side faces");
    side_panel_part(face, "r", top, shelf);
    if (face == "side") {
        translate([ side_piece, 0, 0 ]) side_panel_part(face, "l", top, shelf);
    } else {
        translate([ rear_end, 0, 0 ]) side_panel_part(face, "m", top);
        translate([ rear_end + rear_mid, 0, 0 ])
            side_panel_part(face, "l", top, shelf);
    }
    if (!shelf)
        for (seam = face_seams(face))
            translate([ seam - splice_size[0] / 2, splice_y, panel_t ])
                side_panel_splice();
}

// ラックの座標: 原点は手前左の柱の内角、+X = 右、+Y = 奥、Z = 0 が柱の下端。
// 段 i は上から数え、i = 0 が天板用
module
place_left(i)
{
    translate(
        [ -col_t - panel_t, corner_inset - col_t, (rows - 1 - i) * row_h ])
        rotate([ 90, 0, 90 ]) children();
}

module
place_right(i)
{
    translate([
        rack[0] + col_t + panel_t,
        rack[1] + col_t - corner_inset,
        (rows - 1 - i) *
        row_h
    ]) rotate([ 90, 0, -90 ]) children();
}

module
place_rear(i)
{
    translate([
        corner_inset - col_t,
        rack[1] + col_t + panel_t,
        (rows - 1 - i) *
        row_h
    ]) rotate([ 90, 0, 0 ]) children();
}

// Bolt heads on outer panel face: top-row M6 + M4 seam bolts, or shelf-row
// 3 M6 bolts per piece (1 column + 2 outermost 30cm-angle bolts, no M4 seam).
module
face_bolt_heads(face, top, shelf = false)
{
    length = face == "side" ? side_len : rear_len;
    if (top)
        for (x = [ slot_x, length - slot_x ],
            d = [ slot_top + 3, slot_top + slot_len - 3 ])
            translate([ x, row_h - d, -4 ])
                cylinder(d = 10 / cos(30), h = 4, $fn = 6);
    if (shelf) {
        angle_bolts = shelf_frame_corner_bolts()[face == "side" ? 1 : 0];
        for (x = [ slot_x, length - slot_x ])
            translate([ x, shelf_col_bolt_y, -4 ])
                cylinder(d = 10 / cos(30), h = 4, $fn = 6);
        for (b = angle_bolts, x = [
                 b - (corner_inset - col_t),
                 length - (b - (corner_inset - col_t))
             ])
            translate([ x, shelf_hslot_y, -4 ])
                cylinder(d = 10 / cos(30), h = 4, $fn = 6);
    } else {
        for (seam = face_seams(face), s = [ -1, 1 ], y = seam_hole_y)
            translate([ seam + s * seam_hole_x, y, -2.4 ])
                cylinder(d = 9.4, h = 2.4, $fn = 48);
    }
}

// 30cm材（横アングル）1本分の表示モック。長さ方向を X、縦面外面を Y = 0、
// 下面を Z = 0 とする。
module
shelf_angle_mock()
{
    len = shelf_frame_angle_len();
    difference()
    {
        union()
        {
            cube([ len, 2, 30 ]);
            cube([ len, 30, 2 ]);
        }
        for (i = [0:5])
            translate([
                len / 2 + (i - 2.5) * slot_pitch,
                3,
                shelf_frame_angle_bolt_z()
            ]) rotate([ 90, 0, 0 ]) linear_extrude(4) hull() for (s = [ -1, 1 ])
                translate([ s * (slot_len - slot_w) / 2, 0 ])
                    circle(d = slot_w, $fn = 48);
    }
}

// 柱（2面に長穴18個）・天板・PC棚の30cm材枠・板を留めるボルトの頭
module
rack_mock()
{
    height = rows * row_h;
    angle_len = shelf_frame_angle_len();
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
    for (k = shelf_slots) {
        z0 = (rows - k) * row_h + shelf_angle_y0;
        for (my = [ 0, 1 ])
            translate([ 0, my * rack[1], z0 ]) mirror([ 0, my, 0 ])
                translate([ (rack[0] - angle_len) / 2, 0, 0 ])
                    shelf_angle_mock();
        for (mx = [ 0, 1 ])
            translate([ mx * rack[0], 0, z0 ]) mirror([ mx, 0, 0 ])
                translate([ 0, (rack[1] + angle_len) / 2, 0 ])
                    rotate([ 0, 0, -90 ]) shelf_angle_mock();
    }
    place_left(0) face_bolt_heads("side", true);
    place_right(0) face_bolt_heads("side", true);
    place_rear(0) face_bolt_heads("rear", true);
    for (k = shelf_slots) {
        place_left(k - 1) face_bolt_heads("side", false, shelf = true);
        place_right(k - 1) face_bolt_heads("side", false, shelf = true);
    }
}

// Printed-panel assembly: top row on left/right/rear and PC-shelf cover rows
// on left/right (display only).
module
side_panel_assembly(material = "all")
{
    if (material == "all" || material == "primary")
        color("white")
        {
            place_left(0) side_panel_face("side", top = true);
            place_right(0) side_panel_face("side", top = true);
            place_rear(0) side_panel_face("rear", top = true);
            for (k = shelf_slots) {
                place_left(k - 1) side_panel_face("side", shelf = true);
                place_right(k - 1) side_panel_face("side", shelf = true);
            }
        }
    if (material == "all" || material == "secondary")
        color("dimgray") rack_mock();
}
