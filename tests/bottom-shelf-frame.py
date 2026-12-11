#!/usr/bin/env python3
"""最下層専用の足+PC棚枠コーナー (bottom_shelf_frame): production STLの実測と組付け非干渉を確かめる。

座標 (使用姿勢): 手前左の柱の内側2面の交点が X=0, Y=0。Z=0 が30cm材の下面 (+30 が上面)。
30cm材下面の切り欠きを廃し、部品底面を Z=2.3 (30cm材下面板厚2+逃げ0.3) で全面ツライチにすることで
正立印刷 (Z=2.3 がビルドプレート) と下側M6 (Z=15) へのPC棚配置を両立する。
柱の下端は標準配置 (下から11.5..41.5mmの長穴) で Z=+0.5、反転柱 (8.5..38.5mm) で Z=+3.5。
"""

import math
from pathlib import Path
import tempfile

from stl_geometry import bounds, closed_mesh, empty_rect, inside, loop_at, near, overhangs, read_vertices, render, render_many, section

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "assets/steel-rack/500x400/bottom_shelf_frame"
SHELF_DIR = ROOT / "assets/steel-rack/500x400/shelf_frame"
PANEL_DIR = ROOT / "assets/steel-rack/500x400/side_panel"

OUTER_SLOT_Z = 30 - 9.1 - 3.5  # 17.4
FRONT_SLOTS = [125 + 50 * i for i in range(6)]
SIDE_SLOTS = [75 + 50 * i for i in range(6)]
COLUMN_SLOT = 29.2 - 2 - 8 - 3.5  # 15.7
BASE_Z = 2.3  # 部品底面 (印刷時のビルドプレート Z_print=0)
LOWER_M6_Z = 15.0  # 30cm材中央、柱最下段長穴の下端側
UPPER_M6_Z = 39.0  # 柱最下段長穴の上端側 (間隔 24mm)
TOP_Z = 48.0  # 上段L字タワーの上端
M8_SEAT_Z = BASE_Z + 9.2  # 11.5
M8_CENTER = (21.0, 21.0)
BOSS_R = 12.0
BOSS_SIZE = 33.0
FILLET_R = 8.0
FILLET_CX = 21.0 + math.sqrt((BOSS_R + FILLET_R) ** 2 - (20.0 + FILLET_R - 21.0) ** 2)
FILLET_CY = 28.0
UPPER_ARM = 27.2
UPPER_WALL = 13.4
UPPER_DIAG_SUM = 32.1  # X + Y <= 32.1 (M8 AF13.3 対辺 32.595 ギリギリまで増厚)
UPPER_FILLET_R = 4.0
COL_EXT_START = 28.0  # 90cm柱の脚先 27.2 + 逃げ 0.8
COL_T = 2.0
M6_COL_SEAT = 3.2
CASE = (35, 465, 80, 320)


def hex_r(flat):
    return flat / math.sqrt(3)


def use_corner(stl):
    """正立印刷 (Z_print = Z - BASE_Z) から使用姿勢へ戻す。"""
    return f'translate([0,0,{BASE_Z}]) import("{stl}");'


def use_flat(stl):
    return f'translate([0,0,2]) import("{stl}");'


def stadium(length, width):
    return f"hull() for (s=[-1,1]) translate([s*{(length - width) / 2},0]) circle(d={width},$fn=48);"


def angle_x(x0, slots):
    profile = ("union() { translate([-0.005,0]) square([2,30]); square([30,1.995]);"
               " translate([1.995,1.995]) difference() { square(1); translate([1,1]) circle(r=1,$fn=48); } }")
    outer = "".join(f"translate([{x},-1,{OUTER_SLOT_Z}]) rotate([-90,0,0]) linear_extrude(4) {stadium(30, 7)}" for x in slots)
    bottom = "".join(f"translate([{x},{30 - 7.7 - 3.5},-1]) linear_extrude(4) {stadium(30, 7)}" for x in slots)
    return (f"difference() {{ translate([{x0},0,0]) rotate([90,0,90]) linear_extrude(295) {profile}"
            f" {outer} {bottom} }}")


def environment(column_bottom_z=0.5):
    """手前左の柱 (標準 Z=+0.5 / 反転 Z=+3.5、最下段長穴 Z=12..42) と手前・左の30cm材。"""
    slot_mid_z = (LOWER_M6_Z + UPPER_M6_Z) / 2  # 27.0 (slot spans 12.0..42.0)
    column = (f"difference() {{ union() {{ translate([-2,-2,{column_bottom_z}]) cube([29.2,1.995,90]);"
              f" translate([-2,-2,{column_bottom_z}]) cube([1.995,29.2,90]); }}"
              f" translate([{COLUMN_SLOT},-3,{slot_mid_z}]) rotate([-90,0,0]) linear_extrude(4) rotate(90) {stadium(30, 7)}"
              f" translate([-3,{COLUMN_SLOT},{slot_mid_z}]) rotate([0,90,0]) linear_extrude(4) {stadium(30, 7)} }}")
    front = angle_x(FRONT_SLOTS[0] - 15 - 7.7, FRONT_SLOTS)
    side = f"mirror([1,-1,0]) {angle_x(SIDE_SLOTS[0] - 15 - 7.7, SIDE_SLOTS)}"
    return f"union() {{ {column} {front} {side} }}"


def shank(start, axis, length=13):
    rot = {"x": "[0,90,0]", "y": "[-90,0,0]", "z": "[0,0,0]"}[axis]
    return f"translate({list(start)}) rotate({rot}) cylinder(d=6,h={length},$fn=48);"


def nut_vertical_path(center, axis, target_z):
    """鉛直方向 (上 Z=60 または下 Z=-10) から差し込む M6 ナット経路 (AF10×厚5)。"""
    x, y, z = center
    turn = "rotate([-90,0,0])" if axis == "y" else "rotate([0,90,0]) rotate(90)"
    nut = f"{turn} linear_extrude(5) circle(d={10 / math.cos(math.pi / 6)},$fn=6);"
    return f"hull() {{ translate([{x},{y},{z}]) {nut} translate([{x},{y},{target_z}]) {nut} }}"


def fasteners():
    """柱 M6×12 (+1mm公差=13mm)、30cm材 M6×12 (+2mm公差=14mm)、M8 ゴム足軸・全ナット経路。"""
    m6_shanks, m6_nuts = [], []
    # 上段柱 M6 (Z=39): 上面 (Z=48) から落とし込み
    m6_shanks += [shank((COLUMN_SLOT, -2, UPPER_M6_Z), "y", 13), shank((-2, COLUMN_SLOT, UPPER_M6_Z), "x", 13)]
    m6_nuts += [nut_vertical_path((COLUMN_SLOT, M6_COL_SEAT + 0.005, UPPER_M6_Z), "y", 60),
                nut_vertical_path((M6_COL_SEAT + 0.005, COLUMN_SLOT, UPPER_M6_Z), "x", 60)]
    # 下段柱 M6 (Z=15): 底面 (Z=2.3) から下差し
    m6_shanks += [shank((COLUMN_SLOT, -2, LOWER_M6_Z), "y", 13), shank((-2, COLUMN_SLOT, LOWER_M6_Z), "x", 13)]
    m6_nuts += [nut_vertical_path((COLUMN_SLOT, M6_COL_SEAT + 0.005, LOWER_M6_Z), "y", -10),
                nut_vertical_path((M6_COL_SEAT + 0.005, COLUMN_SLOT, LOWER_M6_Z), "x", -10)]
    # 30cm材縦面の1番目長穴の2本ずつ (Z=17.4、上面 Z=30 から落とし込み)
    for x in [FRONT_SLOTS[0] - 12, FRONT_SLOTS[0] + 12]:
        m6_shanks.append(shank((x, 0, OUTER_SLOT_Z), "y", 14))
        m6_nuts.append(nut_vertical_path((x, 6.605, OUTER_SLOT_Z), "y", 40))
    for y in [SIDE_SLOTS[0] - 12, SIDE_SLOTS[0] + 12]:
        m6_shanks.append(shank((0, y, OUTER_SLOT_Z), "x", 14))
        m6_nuts.append(nut_vertical_path((6.605, y, OUTER_SLOT_Z), "x", 40))
    # M8 ゴム足軸 (φ8) と M8 ナット (AF13×6.5、上から落とし込み経路全体)
    mx, my = M8_CENTER
    m8_shank = f"translate([{mx},{my},-10]) cylinder(d=8,h=70,$fn=48);"
    m8_nut = f"rotate([0,0,15]) linear_extrude(6.5) circle(d={13 / math.cos(math.pi / 6)},$fn=6);"
    m8_nut_path = f"hull() {{ translate([{mx},{my},{M8_SEAT_Z + 0.005}]) {m8_nut} translate([{mx},{my},60]) {m8_nut} }}"
    return ("union() {" + "".join(m6_shanks) + "}", "union() {" + "".join(m6_nuts) + "}", m8_shank, m8_nut_path)


def case_skirt():
    x0, x1, y0, y1 = CASE
    return (f"translate([0,0,17.5]) linear_extrude(12.5) difference() {{"
            f" translate([{x0},{y0}]) square([{x1 - x0},{y1 - y0}]);"
            f" translate([{x0 + 1.2},{y0 + 1.2}]) square([{x1 - x0 - 2.4},{y1 - y0 - 2.4}]); }}")


def check(work, stls):
    def no_collision(a, b):
        source, output = work / "collision.scad", work / "collision.stl"
        source.write_text(f"translate([600,0,0]) cube(1);\nintersection() {{ {a} union() {{ {b} }} }}\n")
        render(source, output, binary=True)
        near(bounds(closed_mesh(output)), (600, 601, 0, 1, 0, 1))

    def use_stl(name, transform):
        source, output = work / f"{name}-use.scad", work / f"{name}-use.stl"
        source.write_text(transform(stls[name]) + "\n")
        render(source, output, binary=True)
        return output

    corner = use_stl("corner_l", use_corner)
    brace = use_stl("brace_l", use_flat)

    # 正立印刷向き (Z=2.3 がビルドプレート、Z=48 が頂上 → 高さ 45.7mm) と使用向き
    # 柱〜30cm材の隙間区間 (28..101.3 / 28..51.3) が 2mm 外側 (-2) へ張り出す
    for key in ["corner_l", "corner_r"]:
        verts = closed_mesh(stls[key])
        for i in range(0, len(verts), 3):
            p, q, r = verts[i:i + 3]
            u = (q[0] - p[0], q[1] - p[1], q[2] - p[2])
            w = (r[0] - p[0], r[1] - p[1], r[2] - p[2])
            area2 = (u[1] * w[2] - u[2] * w[1]) ** 2 + (u[2] * w[0] - u[0] * w[2]) ** 2 + (u[0] * w[1] - u[1] * w[0]) ** 2
            assert area2 > 1e-12, (key, "zero-area triangle breaks 3MF slicers", p, q, r)
    near(bounds(closed_mesh(stls["corner_l"])), (-COL_T, 149, -COL_T, 99, 0, TOP_Z - BASE_Z))
    near(bounds(closed_mesh(corner)), (-COL_T, 149, -COL_T, 99, BASE_Z, TOP_Z))

    # サポート不要の小さな水平ブリッジのみ (M8 座面は上向きのためブリッジ不要):
    # 下段柱M6 (Z=15): 通し天井 15.9・下差し溝天井 17.9
    # 30cm材M6 (Z=17.4): 通し天井 18.3
    # 上段柱M6 (Z=39): 通し天井 39.9
    expected_bridges = {15.9, 17.9, 18.3, 39.9}
    assert overhangs(stls["corner_l"]) == expected_bridges, (overhangs(stls["corner_l"]), expected_bridges)

    # 棚枠部 (Z=29.9) 外形: R12 ボス円弧と解析的 R8 凹フィレット、柱切欠き (0..28) と隙間張出し (-2)
    shelf_top = section(corner, work, "z", 29.9)
    outline = loop_at(shelf_top, (-COL_T, 149, -COL_T, 99))
    mx, my = M8_CENTER
    r12_arc = [(x, y) for x, y in outline if 25.5 < x < 32.0 and 25.5 < y < 32.0]
    assert len(r12_arc) > 5, "boss R12 arc is missing"
    assert all(abs(math.hypot(x - mx, y - my) - BOSS_R) < 0.03 for x, y in r12_arc)
    for cx, cy, select in [
        (FILLET_CX, FILLET_CY, lambda x, y: 32.5 < x < FILLET_CX - 0.1 and 20.05 < y < 25.0),
        (FILLET_CY, FILLET_CX, lambda x, y: 20.05 < x < 25.0 and 32.5 < y < FILLET_CX - 0.1),
    ]:
        arc = [(x, y) for x, y in outline if select(x, y)]
        assert len(arc) > 5, ("boss-to-arm R8 fillet arc is missing", cx, cy)
        assert all(abs(math.hypot(x - cx, y - cy) - FILLET_R) < 0.03 for x, y in arc)

    # 底面 (Z=2.4) は 30cm 材下面切り欠きなしの全面ツライチ (張出し部も含め全面接地)
    # 外周 + M8通し穴 + 下段柱M6下差し溝×2 の計4ループ
    bottom = section(corner, work, "z", BASE_Z + 0.1)
    assert len(bottom) == 4, len(bottom)
    loop_at(bottom, (-COL_T, 149, -COL_T, 99))
    loop_at(bottom, (mx - 4.2, mx + 4.2, my - 4.2, my + 4.2))
    r_m6_nut = hex_r(10.4)
    loop_at(bottom, (COLUMN_SLOT - r_m6_nut, COLUMN_SLOT + r_m6_nut, M6_COL_SEAT, M6_COL_SEAT + 5.4))
    loop_at(bottom, (M6_COL_SEAT, M6_COL_SEAT + 5.4, COLUMN_SLOT - r_m6_nut, COLUMN_SLOT + r_m6_nut))

    # 上段 L 字タワー (支柱、Z=30..48): 27.2×27.2・壁厚 13.4・内隅45度ガセット (X+Y=32.1)。
    # L字アングル接触面 (X=0 / Y=0) の端 (27.2, 0) / (0, 27.2) に R を入れず面接触させ、
    # M8 中心 (21,21) のナット落下経路は上へ完全開放する。
    tower_sec = section(corner, work, "z", 36.0)
    loop_at(tower_sec, (0, UPPER_ARM, 0, UPPER_ARM))
    # 柱接触面端に R がないこと (コーナー直近 0.2mm が詰まっている)
    assert inside(tower_sec, (UPPER_ARM - 0.2, 0.2)), "radius remains on X-end column face"
    assert inside(tower_sec, (0.2, UPPER_ARM - 0.2)), "radius remains on Y-end column face"
    # 増厚した壁 (13.4) と内隅45度ガセット (X+Y=32.1) が詰まっており、M8 落下経路は空いている
    assert inside(tower_sec, (25.0, UPPER_WALL - 0.2)) and inside(tower_sec, (UPPER_WALL - 0.2, 25.0))
    assert inside(tower_sec, (15.8, 15.8)), "diagonal corner reinforcement missing"
    assert not inside(tower_sec, (mx, my)), "upper tower must leave M8 pocket open"
    assert not inside(tower_sec, (16.2, 16.2)), "upper tower encroaches on M8 diagonal"

    # 支柱と横腕の接合部 (X=27.2..31.2 / Y=27.2..31.2, Z=30..34) に R4 フィレットがあること
    for axis in ["y", "x"]:
        fillet_sec = section(corner, work, axis, 6.0)
        cx, cz = UPPER_ARM + UPPER_FILLET_R, 30.0 + UPPER_FILLET_R
        arc = [(u, z) for loop in fillet_sec for u, z in loop
               if UPPER_ARM + 0.1 < u < cx - 0.1 and 30.1 < z < cz - 0.1]
        assert len(arc) > 5, ("upper tower R4 base fillet is missing", axis)
        assert all(abs(math.hypot(u - cx, z - cz) - UPPER_FILLET_R) < 0.03 for u, z in arc), (axis, arc[:5])
        # L字アングル接触面直近 (Y=0.2 / X=0.2) でも R4 フィレットが欠けずに通っている
        edge_sec = section(corner, work, axis, 0.2)
        assert inside(edge_sec, (UPPER_ARM + 1.0, 31.0)), ("R4 fillet missing at column face", axis)

    # M8 座面 (Z=2.3..11.5: 厚 9.2mm) とナット窪み (Z=11.5..30.0: AF13.3 対辺が45度正対)
    r_m8 = hex_r(13.3)
    half_ext = r_m8 * math.cos(math.radians(15))
    for z in [BASE_Z + 0.1, M8_SEAT_Z - 0.1]:
        loop_at(section(corner, work, "z", z), (mx - 4.2, mx + 4.2, my - 4.2, my + 4.2))
    for z in [M8_SEAT_Z + 0.1, LOWER_M6_Z, 29.9]:
        pocket = loop_at(section(corner, work, "z", z), (mx - half_ext, mx + half_ext, my - half_ext, my + half_ext))
        diag = [((x + y - (mx + my)) / math.sqrt(2), (y - x) / math.sqrt(2)) for x, y in pocket]
        near(bounds(diag), (-6.65, 6.65, -r_m8, r_m8))

    # 直交する柱 M6 溝・先端逃げが貫通せず、M8 窪み・上段L字タワー背面との隔壁も維持される
    for z in [LOWER_M6_Z, UPPER_M6_Z]:
        sec_z = section(corner, work, "z", z)
        assert inside(sec_z, (9.1, 9.1)), ("perpendicular M6 nut channels broke through", z)
        assert inside(sec_z, (11.6, 11.6)), ("perpendicular M6 tip reliefs broke through", z)
        assert inside(sec_z, (19.0, 11.3)) and inside(sec_z, (11.3, 19.0)), ("M6 tip relief back wall breached", z)
        assert inside(sec_z, (19.0, 12.4)) and inside(sec_z, (12.4, 19.0)), ("M6-to-M8 / tower back wall breached", z)

    # 30cm材の腕断面: 底面は Z=2.3 ツライチ。柱部 (X=24) は Y=0..20 (柱切り欠き)、
    # 柱〜30cm材隙間 (X=60 / Y=45) は Y=-2..20 (柱外面ツライチ)、30cm材部 (X=120 / Y=90) は Y=2..20 + 曲げR 45度逃げ
    for axis, gap, inner in [("x", 60, 120), ("y", 45, 90)]:
        # 90cm柱の脚 (27.2) の内側では -2..0 が切り欠かれて柱が入る
        col_sec = section(corner, work, axis, 24)
        assert not inside(col_sec, (-1.0, 15.0)), ("column corner recess missing", axis)
        assert inside(col_sec, (1.0, 15.0)), ("column corner wall missing", axis)
        # 隙間区間は -2..20 まで張り出して柱外面とツライチ、30cm材部は Y=2..20 + 1mm 45度面取り (Y+Z=5.3)
        loop_at(section(corner, work, axis, gap), (-COL_T, 20, BASE_Z, 30))
        arm = section(corner, work, axis, inner)
        loop_at(arm, (2, 20, BASE_Z, 30))
        assert not inside(arm, (2.4, 2.6)) and inside(arm, (2.5, 3.1)) and inside(arm, (3.1, 2.5))

    # 柱への下段 M6 (Z=15, 下差し) と上段 M6 (Z=39, 上落とし) を両面で検証
    for axis in ["y", "x"]:
        loops_pass = section(corner, work, axis, 1.0)
        for z in [LOWER_M6_Z, UPPER_M6_Z]:
            loop_at(loops_pass, (COLUMN_SLOT - hex_r(6.4), COLUMN_SLOT + hex_r(6.4), z - 3.2, z + 3.2))
        loops_nut = section(corner, work, axis, M6_COL_SEAT + 2.7)
        empty_rect(loops_nut, (COLUMN_SLOT - 5.19, COLUMN_SLOT + 5.19, BASE_Z - 0.01, LOWER_M6_Z))
        assert inside(loops_nut, (COLUMN_SLOT, LOWER_M6_Z + 5.6)), "lower M6 ceiling breached"
        empty_rect(loops_nut, (COLUMN_SLOT - 5.19, COLUMN_SLOT + 5.19, UPPER_M6_Z, TOP_Z + 0.01))
        assert inside(loops_nut, (COLUMN_SLOT, UPPER_M6_Z - 5.6)), "upper M6 seat breached"

    # 30cm材への M6 (Z=17.4): 1番目の長穴両端へ2本ずつ
    for axis, slots in [("y", FRONT_SLOTS), ("x", SIDE_SLOTS)]:
        loops = section(corner, work, axis, 4.0)
        for c in [slots[0] - 12, slots[0] + 12]:
            loop_at(loops, (c - hex_r(6.4), c + hex_r(6.4), OUTER_SLOT_Z - 3.2, OUTER_SLOT_Z + 3.2))
        loops = section(corner, work, axis, 9.3)
        for c in [slots[0] - 12, slots[0] + 12]:
            empty_rect(loops, (c - 5.19, c + 5.19, OUTER_SLOT_Z, 30.01))

    # 柱 (標準・反転の両方)・30cm材・ボルト軸・全ナット経路・ゴム足本体・既存筋交い・ケース垂れ壁との非干渉
    m6_shanks, m6_nuts, m8_shank, m8_nut_path = fasteners()
    all_shanks = f"union() {{ {m6_shanks} {m8_shank} }}"
    all_nuts = f"union() {{ {m6_nuts} {m8_nut_path} }}"
    # φ40 ゴム足本体を M8 穴の遊び最悪方向 (-0.2, -0.2) へ寄せても柱内面と非干渉
    rubber_foot_worst = f"translate([{mx - 0.2},{my - 0.2},{BASE_Z - 18.01}]) cylinder(d=40,h=18,$fn=48);"
    for col_z0 in [0.5, 3.5]:
        env = environment(col_z0)
        no_collision(f'import("{corner}");', env + all_shanks + all_nuts + rubber_foot_worst + case_skirt() + f'import("{brace}");')
        no_collision(all_shanks + rubber_foot_worst, env)
    # M8 ナットの全落下経路が M6 ボルト軸・M6 ナット経路と非干渉
    no_collision(m8_nut_path, m6_shanks + m6_nuts)
    # 直交する ISO AF10×5 M6 ナットを溝の最奥 (3.6..8.6) まで押し込んでも互いに非干渉
    for z in [LOWER_M6_Z, UPPER_M6_Z]:
        nut_y = f"translate([{COLUMN_SLOT},{M6_COL_SEAT + 0.4},{z}]) rotate([-90,0,0]) linear_extrude(5) circle(d={10 / math.cos(math.pi / 6)},$fn=6);"
        nut_x = f"translate([{M6_COL_SEAT + 0.4},{COLUMN_SLOT},{z}]) rotate([0,90,0]) rotate(90) linear_extrude(5) circle(d={10 / math.cos(math.pi / 6)},$fn=6);"
        no_collision(nut_y, nut_x)

    # 既存 side_panel/side_row_r.scad との両立検証 (最下段 row 18 に被せても非干渉)
    panel_placed = (
        f'translate([-6.01,4.2,0.5]) rotate([90,0,90]) import("{stls["side_row_r"]}");'
    )
    no_collision(f'import("{corner}");', panel_placed)
    # 30cm材の既存 M6 頭 (頭高さ3mm) と柱上下 M6×16 (+ワッシャー) がパネル・コーナー・柱と干渉しない
    angle_bolt_heads = "".join(
        f"translate([0,{y},{OUTER_SLOT_Z}]) rotate([0,-90,0]) cylinder(d=10/cos(30),h=3,$fn=6);"
        for y in [SIDE_SLOTS[0] - 12, SIDE_SLOTS[0] + 12]
    )
    panel_col_shanks = "".join(
        f"translate([-6,{COLUMN_SLOT},{z}]) rotate([0,90,0]) cylinder(d=6,h=16,$fn=48);"
        for z in [LOWER_M6_Z, UPPER_M6_Z]
    )
    panel_col_washers = "".join(
        f"translate([-7.62,{COLUMN_SLOT},{z}]) rotate([0,90,0]) cylinder(d=12,h=1.6,$fn=48);"
        for z in [LOWER_M6_Z, UPPER_M6_Z]
    )
    no_collision(panel_placed, angle_bolt_heads + panel_col_shanks + panel_col_washers)
    no_collision(f'import("{corner}");', panel_col_shanks)
    no_collision(environment(0.5), panel_col_shanks)

    # 右用は左用の鏡像
    mirrored = work / "corner-mirror.scad"
    mirrored.write_text(f'mirror([1,0,0]) import("{stls["corner_r"]}");\n')
    mirror_stl = work / "corner-mirror.stl"
    render(mirrored, mirror_stl, binary=True)
    near(bounds(closed_mesh(mirror_stl)), bounds(closed_mesh(stls["corner_l"])))
    for z in [1, 10, 20, 35, 44]:
        a = sorted(bounds(p) for p in section(mirror_stl, work, "z", z))
        b = sorted(bounds(p) for p in section(stls["corner_l"], work, "z", z))
        assert len(a) == len(b) and all(abs(u - v) < 0.03 for p, q in zip(a, b) for u, v in zip(p, q)), z

    # assembly.scad の primary / secondary が両方生成でき、体積重複しない
    near(bounds(read_vertices(stls["asm_primary"])), (-COL_T, 500 + COL_T, -COL_T, 400 + COL_T, BASE_Z, TOP_Z))
    sec_b = bounds(read_vertices(stls["asm_secondary"]))
    assert sec_b[0] < 0 and sec_b[1] > 500 and sec_b[4] < 0 and sec_b[5] > TOP_Z, sec_b
    no_collision(f'import("{stls["asm_primary"]}");', f'import("{stls["asm_secondary"]}");')


with tempfile.TemporaryDirectory(prefix="bottom-shelf-frame-") as temp:
    work = Path(temp)
    for name in ["corner_l", "corner_r", "assembly"]:
        assert (DIR / f"{name}.scad").is_file(), f"{name}.scad is missing"
    stls = {
        "corner_l": work / "corner_l.stl",
        "corner_r": work / "corner_r.stl",
        "brace_l": work / "brace_l.stl",
        "side_row_r": work / "side_row_r.stl",
        "asm_primary": work / "asm_primary.stl",
        "asm_secondary": work / "asm_secondary.stl",
    }
    render_many([
        (DIR / "corner_l.scad", stls["corner_l"], ()),
        (DIR / "corner_r.scad", stls["corner_r"], ()),
        (SHELF_DIR / "brace_l.scad", stls["brace_l"], ()),
        (PANEL_DIR / "side_row_r.scad", stls["side_row_r"], ()),
        (DIR / "assembly.scad", stls["asm_primary"], ('scad_live_material="primary"',)),
        (DIR / "assembly.scad", stls["asm_secondary"], ('scad_live_material="secondary"',)),
    ])
    check(work, stls)
print("bottom shelf frame: flat-bottom upright print, lower-M6 PC shelf, dual-M6 lock, side-panel & M8 clearance passed")
