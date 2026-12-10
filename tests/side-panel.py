#!/usr/bin/env python3
"""スチールラックの外側に貼るパネル: 天板用・PC棚段のツライチ側面カバー・前後通常段・継ぎ板をproduction STLで実測し、柱・30cm材・天板への組付けを確かめる。

座標は印刷の向き。X が面に沿う横、Y が使用時の上、Z=0 が外面 (ビルドプレート)、+Z がラックの内側。
外から見ると X の左右が逆になるので、柱側の端が X=0 にある板が「外から見て右」。
板の端は柱の長穴の縁から8mm (柱の外角から6.2手前) で止め、丸い角へ出さない。面の全長は左右面391.6、前後面491.6。段の高さは50 (長穴1個分)。天板用は上端が柱の上端。
左右面のPC棚段 (side_row_*) は厚さ4mmのツライチカバーで、柱は縦長穴のM6×16で留め、30cm材最外側の既存M6ボルト頭 (高さ3mm) は隙間2mm+裏面円形窪み1.4mmで隠し、中央継ぎ目は裏面を2mm厚へ落として4mm厚の shelf_splice をM4×6で留める (合計6mmで30cm材外面とツライチ)。
"""

import math
from pathlib import Path
import tempfile

from stl_geometry import bounds, closed_mesh, empty_rect, inside, loop_at, near, overhangs, read_vertices, render, render_many, section

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "assets/steel-rack/500x400/side_panel"

H = 50
ROWS = 18  # 柱の長穴18個を1個ずつ
T = 4
SLOT_X = 8 + 3.5  # 板の端から長穴の縁まで8、中心まで11.5
INSET = 6.2  # 柱の外角から板の端まで: 29.2 - 8 - 7 - 8。長穴の縁から外角までは14.2あるが、角が丸く平らな面は8ほど
SLOT_TOPS = [8.5]  # 柱の上端から長穴の上端まで
M6_FROM_TOP = [11.5, 35.5]  # 天板のコーナー部品が最上段長穴の上下端へ当てるM6
SEAM_X = 10  # 継ぎ目からM4の中心まで
SEAM_Y = [10, 26]
LEG = 29.2 - INSET + 1  # 柱の脚の先から1mm離して天板用の肉・PC棚用の段差を始める
# PC棚 (30cm材): 柱の長穴下端へ載るM6 (Y=14.5) が角パーツ中央 (Z_shelf=15) なので、
# 30cm材の下面は Y=-0.5、縦面の長穴中心は Y=-0.5+17.4=16.9。
# 30cm材外面は Z=6 (板厚4+柱板厚2)。既存M6頭 (高さ3mm) は Z=3..6 を占めるため、
# 板裏に φ18×深さ1.4 (Z=2.6..4.0) の円形窪みを設けて 0.4mm の余裕で収容する。
# 中央継ぎ目は Y=8.6..41.4・端から18.4mm の裏面を Z=2.0 まで落とし、36×32×4 の shelf_splice を収める。
SHELF_SLOTS = [7, 12, 17]
SHELF_COL_BOLT_Y = H - SLOT_TOPS[0] - 30 + 3  # 14.5
SHELF_ANGLE_Y0 = SHELF_COL_BOLT_Y - 15  # -0.5
SHELF_HSLOT_Y = SHELF_ANGLE_Y0 + 17.4  # 16.9
SHELF_ANGLE_BOLTS_X = [63 - (INSET - 2), 87 - (INSET - 2)]  # [58.8, 82.8]
SHELF_RELIEF_D = 18
SHELF_RELIEF_Z = T - 1.4  # 2.6
SHELF_SEAM_Y = [17, 33]
SHELF_POCKET_Z = 2.0
SHELF_POCKET_W = 18.4  # 36/2 + 0.4
SHELF_POCKET_Y = (8.6, 41.4)  # (9 - 0.4, 41 + 0.4)
SHELF_SPLICE_T = 4.0
SHELF_SPLICE_NUT_DEPTH = 3.2
# 面: (全長, [(部品, 始点, 長さ)])。始点の小さい側が外から見て右。
FACES = {
    "side": (391.6, [("r", 0, 195.8), ("l", 195.8, 195.8)]),
    "rear": (491.6, [("r", 0, 164), ("m", 164, 163.6), ("l", 327.6, 164)]),
}
# 断面 (Y, Z)。段どうしが接する上下の辺は面取りしない。
PLATE = [(0, 0), (H, 0), (H, 4), (0, 4)]
# 天板用: 上端から5.2までの隙間埋め (柱の板厚2より0.4薄い1.6)、その下にアクリルの受け (柱の内面から8奥のZ=14まで)。
# 受けは先端の厚さ3・根元8で、先端の上角を1mm落とす。
# 天板用の上端はラックの縁になるので、外面を1mmの45度で落とす。柱の脚に重なる所は肉を持たない。
TOP_BARE = [(0, 0), (H - 1, 0), (H, 1), (H, 4), (0, 4)]
TOP = [(0, 0), (H - 1, 0), (H, 1), (H, 5.6), (H - 5.2, 5.6), (H - 5.2, 13), (H - 6.2, 14), (H - 8.2, 14), (H - 13.2, 4), (0, 4)]


def profile(stl, work, x, expected):
    loops = section(stl, work, "x", x)
    assert len(loops) == 1, (x, [bounds(p) for p in loops])
    assert len(loops[0]) == len(expected) and all(any(math.dist(p, q) < 0.03 for q in loops[0]) for p in expected), (x, loops[0])


def check_piece(stl, work, piece, length, top, shelf=False):
    slot_x = {"r": SLOT_X, "l": length - SLOT_X, "m": None}[piece]
    seams = {"r": [length - SEAM_X], "l": [SEAM_X], "m": [SEAM_X, length - SEAM_X]}[piece]
    seam_ys = SHELF_SEAM_Y if shelf else SEAM_Y
    near(bounds(closed_mesh(stl)), (0, length, 0, H, 0, 14 if top else T))
    # 外面を下にして印刷する。下を向いて45度より寝た面は無い。
    assert overhangs(stl) == set(), overhangs(stl)
    # 外面の面取り (1mmの45度) は露出する辺だけ: 柱側の端と、天板用の上端。
    # パネルどうしが隣り合う辺 (左右の継ぎ目・段の境目) は落とさず、隙間なく突き合わせる。
    left, right = {"r": (1, 0), "l": (0, 1), "m": (0, 0)}[piece]
    for z in (0.5, 0.02):
        inset = 1 - z
        loop_at(section(stl, work, "z", z), (left * inset, length - right * inset, 0, H - inset if top else H))

    # Z=1.5 は全厚4mm未満の共通領域 (PC棚段の2mmポケット底より下・窪み底2.6より下)。
    plan = section(stl, work, "z", 1.5)
    loop_at(plan, (0, length, 0, H))
    holes = 1
    if slot_x is not None:  # 柱の長穴と同じ7×30 (長さに0.4の遊び) を同じ位置に開ける
        for slot_top in SLOT_TOPS:
            loop_at(plan, (slot_x - 3.5, slot_x + 3.5, H - slot_top - 30.2, H - slot_top + 0.2))
            holes += 1
    for x in seams:  # 継ぎ板へ留めるM4の通し
        for y in seam_ys:
            loop_at(plan, (x - 2.2, x + 2.2, y - 2.2, y + 2.2))
            holes += 1
    assert len(plan) == holes, [bounds(p) for p in plan]

    middle = length / 2 if shelf else length / 2 + 3  # 長穴・ボルト窪み・継ぎ目ポケットのいずれも通らない位置
    if shelf:
        # Z=2.3 (継ぎ目ポケット床 Z=2.0 より上・ボルト頭窪み床 Z=2.6 より下):
        # 継ぎ目側18.4mm×Y[8.6,41.4]がコの字に抜け、M4穴はその中なので消え、縦長穴だけが残る。
        mid_cut = section(stl, work, "z", 2.3)
        loop_at(mid_cut, (0, length, 0, H))
        loop_at(mid_cut, (slot_x - 3.5, slot_x + 3.5, H - SLOT_TOPS[0] - 30.2, H - SLOT_TOPS[0] + 0.2))
        assert len(mid_cut) == 2, [bounds(p) for p in mid_cut]
        # ポケット X 境界 (SHELF_POCKET_W = 18.4) の内側が抜けて外側が詰まっていること。
        p_in = length - (SHELF_POCKET_W - 0.2) if piece == "r" else (SHELF_POCKET_W - 0.2)
        p_out = length - (SHELF_POCKET_W + 0.2) if piece == "r" else (SHELF_POCKET_W + 0.2)
        assert not inside(mid_cut, (p_in, 25)) and inside(mid_cut, (p_out, 25))
        assert inside(mid_cut, (p_in, 4)) and inside(mid_cut, (p_in, 46))
        # 窪み床 Z=2.6 の直下 (2.5) には円形穴が無く、直上 (2.7) と 3.5 に φ18 の円形窪みが2箇所開くこと。
        below_relief = section(stl, work, "z", SHELF_RELIEF_Z - 0.1)
        assert len(below_relief) == 2, [bounds(p) for p in below_relief]
        bolts_x = SHELF_ANGLE_BOLTS_X if piece == "r" else [length - bx for bx in SHELF_ANGLE_BOLTS_X]
        for z in (SHELF_RELIEF_Z + 0.1, 3.5):
            top_cut = section(stl, work, "z", z)
            loop_at(top_cut, (0, length, 0, H))
            loop_at(top_cut, (slot_x - 3.5, slot_x + 3.5, H - SLOT_TOPS[0] - 30.2, H - SLOT_TOPS[0] + 0.2))
            for bx in bolts_x:
                loop_at(top_cut, (bx - SHELF_RELIEF_D / 2, bx + SHELF_RELIEF_D / 2,
                                  SHELF_HSLOT_Y - SHELF_RELIEF_D / 2, SHELF_HSLOT_Y + SHELF_RELIEF_D / 2))
            assert len(top_cut) == 4, [bounds(p) for p in top_cut]
        # 断面: 中間は4mm平板、継ぎ目ポケット内は上下縁4mm・中央Y[8.6,41.4]が2mm厚。
        profile(stl, work, middle, PLATE)
        seam_x = length - 4 if piece == "r" else 4
        y0, y1 = SHELF_POCKET_Y
        profile(stl, work, seam_x, [(0, 0), (H, 0), (H, T), (y1, T), (y1, SHELF_POCKET_Z),
                                    (y0, SHELF_POCKET_Z), (y0, T), (0, T)])
        return
    if not top:
        profile(stl, work, middle, PLATE)
        return
    # 天板用の肉は柱の脚を避け、継ぎ目まで続く。
    x0, x1 = {"r": (LEG, length), "l": (0, length - LEG), "m": (0, length)}[piece]
    loop_at(section(stl, work, "z", 10), (x0, x1, H - 10.2, H - 5.2))
    loop_at(section(stl, work, "z", 5), (x0, x1, H - 12.7, H))
    profile(stl, work, middle, TOP)
    for edge, inward in [(x0, 1), (x1, -1)]:
        if 0 < edge < length:
            profile(stl, work, edge + 0.2 * inward, TOP)
            profile(stl, work, edge - 0.2 * inward, TOP_BARE)
    # アクリル (上端から5mm、柱の内面Z=6より奥) の空間を空ける。
    empty_rect(section(stl, work, "x", middle), (H - 5, H + 1, 6, 30))


def check_splice(stl, work, thickness=6, nut_depth=2.8):
    near(bounds(closed_mesh(stl)), (0, 36, 0, 32, 0, thickness))
    assert overhangs(stl) == set(), overhangs(stl)
    centers = [(x, 8 + y - SEAM_Y[0]) for x in (8, 28) for y in SEAM_Y]
    seat = thickness - nut_depth
    for z, (rx, ry) in [(seat / 2, (2.2, 2.2)), (seat - 0.1, (2.2, 2.2)),
                        (seat + 0.15, (7.4 / math.sqrt(3), 3.7)), (thickness - 0.1, (7.4 / math.sqrt(3), 3.7))]:
        plan = section(stl, work, "z", z)
        outline = loop_at(plan, (0, 36, 0, 32))
        assert len(plan) == 5, [bounds(p) for p in plan]
        for x, y in centers:  # M4の通し4.4と、上へ開くナット窪みAF7.4
            loop_at(plan, (x - rx, x + rx, y - ry, y + ry))
        arc = [(x, y) for x, y in outline if x < 1.99 and y < 1.99]
        assert len(arc) > 5 and all(abs(math.hypot(x - 2, y - 2) - 2) < 0.03 for x, y in arc), "corner radius is missing"


def stadium(length, width):
    """2D の長穴。中心が原点、長手が Y。"""
    return f"hull() for (s=[-1,1]) translate([0,s*{(length - width) / 2}]) circle(d={width},$fn=48);"


def environment(length, top, shelf=False):
    """面の座標に置いた柱 (長穴つき)・コーナー部品・天板・30cm材。柱の外角は板の端から6.2外にある。板との接触面は5µm退かせる。"""
    slots = "".join(f"translate([{SLOT_X},{H - t - 15},0]) linear_extrude(20) {stadium(30, 7)}" for t in SLOT_TOPS)
    column = (f"difference() {{ union() {{ translate([{-INSET},-20,{T + 0.005}]) cube([29.2,{H + 20},1.995]);"
              f" translate([{-INSET},-20,{T + 0.005}]) cube([2,{H + 20},29.2]); }} {slots} }}")
    if top:  # コーナー部品は柱の内角から27角、アクリルの下へ41.2
        column += f" translate([{2 - INSET},{H - 5 - 41.2},6]) cube([27,41.2,27]);"
    ends = f"{column} translate([{length},0,0]) mirror([1,0,0]) {{ {column} }}"
    acrylic = f"translate([{2 - INSET},{H - 5},6]) cube([{length + 2 * INSET - 4},5,60]);" if top else ""
    shelf_env = ""
    if shelf:
        # 30cm材 (全長295・高さ30・板厚2) と角パーツ腕 (外面は柱内面 Z=6。継ぎ板 Z=2.005..6.005 との共面を避け 10µm 退かせる)
        angle_x0 = (length - 295) / 2
        shelf_env = (
            f"union() {{"
            f" translate([{angle_x0},{SHELF_ANGLE_Y0},{T + 2 + 0.01}]) cube([295,30,1.99]);"
            f" translate([{2 - INSET},{SHELF_ANGLE_Y0},{T + 2 + 0.01}]) cube([99,30,20]);"
            f" translate([{length - (2 - INSET) - 99},{SHELF_ANGLE_Y0},{T + 2 + 0.01}]) cube([99,30,20]);"
            f" }}"
        )
    return f"union() {{ {ends} {acrylic} {shelf_env} }}"


def fasteners(length, seams, shelf=False):
    """柱のM6の軸と、PC棚の既存30cm材M6頭(高さ3mm)・継ぎ目M4×6、または天板/前後面のM6・M4。"""
    if shelf:
        # 柱側は M6×16 (+ワッシャー1.6mm → 挿入14.4mm、+2mm公差でも16.4mm < 袋穴底20mm)。
        col_m6 = "".join(
            f"translate([{x},{SHELF_COL_BOLT_Y},-4]) cylinder(d=6,h=20.4,$fn=48);"
            for x in (SLOT_X, length - SLOT_X)
        )
        # 30cm材側の既存M6ボルト頭 (高さ3mm、外径14mm想定: Z=3.0..6.0)。裏の円形窪み (Z=2.6..4.0) へ干渉しないこと。
        angle_heads = "".join(
            f"translate([{x},{SHELF_HSLOT_Y},3.0]) cylinder(d=14,h=3.0,$fn=48);"
            for bx in SHELF_ANGLE_BOLTS_X
            for x in (bx, length - bx)
        )
        # 中央継ぎ目 M4×6 (公称 Z=0..6.0。共面を避け Z=5.99、30cm材 Z=6.01) と M4ナット (AF7×厚3.2: Z=2.81..5.99)。
        m4 = "".join(
            f"translate([{seam + s * SEAM_X},{y},-2.4]) cylinder(d=4,h=8.39,$fn=48);"
            f"translate([{seam + s * SEAM_X},{y},{SHELF_POCKET_Z + SHELF_SPLICE_T - SHELF_SPLICE_NUT_DEPTH + 0.01}])"
            f" cylinder(d={7 / math.cos(math.pi / 6)},h=3.18,$fn=6);"
            for seam in seams for s in (-1, 1) for y in SHELF_SEAM_Y
        )
        return f"union() {{ {col_m6} {angle_heads} {m4} }}"
    m6 = "".join(f"translate([{x},{H - d},-8]) cylinder(d=6,h=30,$fn=48);"
                 for x in (SLOT_X, length - SLOT_X) for d in M6_FROM_TOP)
    m4 = "".join(f"translate([{seam + s * SEAM_X},{y},-3]) cylinder(d=4,h=13,$fn=48);"
                 f"translate([{seam + s * SEAM_X},{y},{T + 6 - 2.8 + 0.01}]) cylinder(d={7 / math.cos(math.pi / 6)},h=3.2,$fn=6);"
                 for seam in seams for s in (-1, 1) for y in SEAM_Y)
    return f"union() {{ {m6} {m4} }}"


def check_face(work, stls, face, top, shelf=False):
    length, pieces = FACES[face]
    kind = "top" if top else "row"

    def no_collision(a, b):
        source, output = work / "collision.scad", work / "collision.stl"
        source.write_text(f"translate([900,0,0]) cube(1);\nintersection() {{ {a} union() {{ {b} }} }}\n")
        render(source, output, binary=True)
        near(bounds(closed_mesh(output)), (900, 901, 0, 1, 0, 1))

    assert abs(sum(size for _, _, size in pieces) - length) < 1e-6
    # 継ぎ目は5µmずつ離して置き、面積0の交差を避ける。
    placed = [f'translate([{start + 0.005 * i},0,0]) import("{stls[f"{face}_{kind}_{piece}"]}");'
              for i, (piece, start, _) in enumerate(pieces)]
    seams = [start for _, start, _ in pieces[1:]]
    if shelf:
        splices = "".join(
            f'translate([{seam - 18},{SHELF_SEAM_Y[0] - 8},{SHELF_POCKET_Z + 0.005}]) import("{stls["shelf_splice"]}");'
            for seam in seams
        )
    else:
        splices = "".join(
            f'translate([{seam - 18},{SEAM_Y[0] - 8},{T + 0.005}]) import("{stls["splice"]}");'
            for seam in seams
        )
    panels = "union() {" + "".join(placed) + "}"
    no_collision(panels, environment(length, top, shelf) + fasteners(length, seams, shelf) + splices)
    no_collision(f"union() {{ {splices} }}", environment(length, top, shelf) + fasteners(length, seams, shelf))
    if shelf:
        # 実物の shelf_frame/corner_l.scad に対し、パネル・4mm継ぎ板・柱M6×16(+2mm公差)が干渉しないこと。
        corner_stl = work / "shelf-corner-l.stl"
        render(ROOT / "assets/steel-rack/500x400/shelf_frame/corner_l.scad", corner_stl, binary=True)
        corner_placed = (
            f'translate([{2 - INSET},{SHELF_ANGLE_Y0},{T + 2 + 0.01}]) '
            f'rotate([-90,0,0]) rotate([0,0,-90]) '
            f'translate([0,0,30]) rotate([180,0,0]) import("{corner_stl}");'
        )
        corners = f'{corner_placed} translate([{length},0,0]) mirror([1,0,0]) {{ {corner_placed} }}'
        no_collision(panels, corners)
        no_collision(f"union() {{ {splices} }}", corners)
        no_collision(fasteners(length, seams, shelf), corners)
    for a, b in zip(placed, placed[1:]):
        no_collision(a, b)

    # 外から見て左は、右の鏡像。
    left, right = stls[f"{face}_{kind}_l"], stls[f"{face}_{kind}_r"]
    size = pieces[0][2]
    source, mirrored = work / "mirror.scad", work / "mirror.stl"
    source.write_text(f'translate([{size},0,0]) mirror([1,0,0]) import("{right}");\n')
    render(source, mirrored, binary=True)
    near(bounds(closed_mesh(mirrored)), bounds(closed_mesh(left)))
    for z in [0.5, 2, 5, 10] if top else ([0.5, 1.5, 2.3, 3.5] if shelf else [0.5, 2]):
        a = sorted(bounds(p) for p in section(mirrored, work, "z", z))
        b = sorted(bounds(p) for p in section(left, work, "z", z))
        assert len(a) == len(b) and all(abs(u - v) < 0.03 for p, q in zip(a, b) for u, v in zip(p, q)), (face, kind, z)


def check_assembly(work):
    """組立表示: 板 (primary) がラックの座標で柱の長穴・30cm材・天板に合う位置にある。

    原点は手前左の柱の内角で、Z=0が柱の下端、Z=900が上端。
    最上段は左右・奥の天板用、PC棚の3段 (上から7・12・17番目) は左右面にツライチカバー+4mm継ぎ板を置く。
    """
    top = ROWS * H
    source = DIR / "assembly.scad"
    primary, secondary = work / "assembly-primary.stl", work / "assembly-secondary.stl"
    render_many([(source, primary, ('scad_live_material="primary"',)), (source, secondary, ('scad_live_material="secondary"',))])
    # 板は柱の内角から4.2内側で止まり、ラックの角は開く。最下段は17番目 (Z=50..100)。
    near(bounds(read_vertices(primary)), (-6, 506, 4.2, 406, (ROWS - max(SHELF_SLOTS)) * H, top))
    slot_z = [(top - 8.5 - 50 * i - 30.2, top - 8.5 - 50 * i + 0.2) for i in range(ROWS)]
    side_rows = [0] + [k - 1 for k in SHELF_SLOTS]
    # 左右面の板厚外側寄り (X=-4.5 / 504.5、Z_panel=1.5): 天板段とPC棚3段に柱の長穴、PC棚3段にはM4継ぎ目穴が合う。
    # 板裏窪み帯 (X=-2.5 / 502.5、Z_panel=3.5): PC棚3段の既存30cm材ボルト位置 (Y=63,87,313,337) に φ18 の円形窪みが合う。
    for x, x_relief in [(-4.5, -2.5), (504.5, 502.5)]:
        cut = section(primary, work, "x", x)
        relief_cut = section(primary, work, "x", x_relief)
        for y in (15.7, 400 - 15.7):
            for i in side_rows:
                z0, z1 = slot_z[i]
                loop_at(cut, (y - 3.5, y + 3.5, z0, z1))
        for k in SHELF_SLOTS:
            row_z0 = (ROWS - k) * H
            for y in (200 - SEAM_X, 200 + SEAM_X):
                for sy in SHELF_SEAM_Y:
                    loop_at(cut, (y - 2.2, y + 2.2, row_z0 + sy - 2.2, row_z0 + sy + 2.2))
            for y in (63, 87, 400 - 87, 400 - 63):
                loop_at(relief_cut, (y - SHELF_RELIEF_D / 2, y + SHELF_RELIEF_D / 2,
                                     row_z0 + SHELF_HSLOT_Y - SHELF_RELIEF_D / 2,
                                     row_z0 + SHELF_HSLOT_Y + SHELF_RELIEF_D / 2))
    cut = section(primary, work, "y", 404)
    for x in (15.7, 500 - 15.7):
        for z0, z1 in slot_z[:1]:
            loop_at(cut, (x - 3.5, x + 3.5, z0, z1))
    # 受けは柱の内面から8mm内側まで張り出し、アクリル (上端から5mm) の下に入る。
    under = section(primary, work, "z", top - 6)
    for point, solid in [((7, 200), True), ((9, 200), False), ((493, 200), True), ((491, 200), False),
                         ((250, 393), True), ((250, 391), False), ((7, 20), False), ((-4, 20), True)]:
        assert inside(under, point) == solid, (point, solid)
    edge = section(primary, work, "z", top - 2)
    for point, solid in [((-0.5, 200), True), ((0.5, 200), False), ((500.5, 200), True), ((250, 400.5), True), ((250, 399.5), False)]:
        assert inside(edge, point) == solid, (point, solid)
    # PC棚段 (7番目: Z=550..600) の左右面: 柱付近 (Y=20) やボルト外 (Y=120) は4mm厚 (X=-6..-2 / 502..506)、
    # 中央継ぎ板 (Y=200、Z=550+25=575) だけが30cm材外面 (X=0 / 500) まで届く。
    shelf_z = (ROWS - SHELF_SLOTS[0]) * H + 25
    shelf_cut = section(primary, work, "z", shelf_z)
    for point, solid in [((-4, 20), True), ((-1, 20), False), ((-4, 120), True), ((-1, 120), False),
                         ((-4, 200), True), ((-1, 200), True), ((0.5, 200), False),
                         ((504, 200), True), ((501, 200), True), ((499.5, 200), False), ((250, 404), False)]:
        assert inside(shelf_cut, point) == solid, (point, solid)
    # secondary: 30cm材縦面 (X=1 / 499) の最外側横長穴、外面の柱M6頭・継ぎ目M4頭、
    # およびカバー裏の30cm材ボルト頭 (X=-1.5 / 501.5、Z_panel=4.5) が配置されていること。
    for x_angle, x_head, x_hidden in [(1, -7.5, -1.5), (499, 507.5, 501.5)]:
        angle_cut = section(secondary, work, "x", x_angle)
        head_cut = section(secondary, work, "x", x_head)
        hidden_cut = section(secondary, work, "x", x_hidden)
        for k in SHELF_SLOTS:
            row_z0 = (ROWS - k) * H
            for y in (75, 400 - 75):
                loop_at(angle_cut, (y - 15, y + 15, row_z0 + SHELF_HSLOT_Y - 3.5, row_z0 + SHELF_HSLOT_Y + 3.5))
            for y in (15.7, 400 - 15.7):
                assert inside(head_cut, (y, row_z0 + SHELF_COL_BOLT_Y)), (x_head, k, y)
            for y in (200 - SEAM_X, 200 + SEAM_X):
                for sy in SHELF_SEAM_Y:
                    assert inside(head_cut, (y, row_z0 + sy)), (x_head, k, y, sy)
            for y in (63, 87, 400 - 87, 400 - 63):
                assert inside(hidden_cut, (y, row_z0 + SHELF_HSLOT_Y)), (x_hidden, k, y)


names = [f"{face}_{kind}_{piece}" for face, (_, pieces) in FACES.items() for kind in ("top", "row") for piece, _, _ in pieces] + ["splice", "shelf_splice"]
with tempfile.TemporaryDirectory(prefix="side-panel-") as temp:
    work = Path(temp)
    for name in names + ["assembly"]:
        assert (DIR / f"{name}.scad").is_file(), f"{name}.scad is missing"
    stls = {name: work / f"{name}.stl" for name in names}
    render_many([(DIR / f"{name}.scad", stls[name], ()) for name in names])
    for face, (_, pieces) in FACES.items():
        for kind in ("top", "row"):
            is_shelf = face == "side" and kind == "row"
            for piece, _, size in pieces:
                check_piece(stls[f"{face}_{kind}_{piece}"], work, piece, size, kind == "top", shelf=is_shelf)
            check_face(work, stls, face, kind == "top", shelf=is_shelf)
    check_splice(stls["splice"], work)
    check_splice(stls["shelf_splice"], work, thickness=SHELF_SPLICE_T, nut_depth=SHELF_SPLICE_NUT_DEPTH)
    check_assembly(work)
print("side panel: slots, flush shelf cover bolt relief/pocket, 4mm shelf splice, top filler/ledge, mirror, clearance and assembly passed")
