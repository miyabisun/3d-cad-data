#!/usr/bin/env python3
"""最下層専用の足+PC棚枠コーナー (bottom_shelf_frame): production STLの実測と組付け非干渉を確かめる。

座標 (使用姿勢): 手前左の柱の内側2面の交点が X=0, Y=0。Z=0 が30cm材の下面 (+30 が上面)。
足タワーは Z=-21..0 へ下に延び、Z=-21 がゴム足の当たり面。
柱の下端は標準配置 (下から11.5..41.5mmの長穴) で Z=-20.5、反転柱 (8.5..38.5mm) で Z=-17.5。
"""

import math
from pathlib import Path
import tempfile

from stl_geometry import bounds, closed_mesh, empty_rect, inside, loop_at, near, overhangs, read_vertices, render, render_many, section

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "assets/steel-rack/500x400/bottom_shelf_frame"
SHELF_DIR = ROOT / "assets/steel-rack/500x400/shelf_frame"

OUTER_SLOT_Z = 30 - 9.1 - 3.5  # 17.4
FRONT_SLOTS = [125 + 50 * i for i in range(6)]
SIDE_SLOTS = [75 + 50 * i for i in range(6)]
COLUMN_SLOT = 29.2 - 2 - 8 - 3.5  # 15.7
UPPER_M6_Z = 18.0
LOWER_M6_Z = -6.0
FOOT_Z0 = -21.0
M8_SEAT_Z = -11.8  # FOOT_Z0 + 9.2
M8_CENTER = (21.0, 21.0)
BOSS_R = 12.0
BOSS_SIZE = 33.0
FILLET_R = 8.0
FILLET_CX = 21.0 + math.sqrt((BOSS_R + FILLET_R) ** 2 - (20.0 + FILLET_R - 21.0) ** 2)
FILLET_CY = 28.0
M6_COL_SEAT = 3.2
CASE = (35, 465, 80, 320)


def hex_r(flat):
    return flat / math.sqrt(3)


def use_corner(stl):
    return f'rotate([180,0,0]) translate([0,0,-30]) import("{stl}");'


def use_flat(stl):
    return f'translate([0,0,2]) import("{stl}");'


def stadium(length, width):
    return f"hull() for (s=[-1,1]) translate([s*{(length - width) / 2},0]) circle(d={width},$fn=48);"


def angle_x(x0, slots):
    profile = ("union() { translate([-0.005,0]) square([2,30]); square([30,1.995]);"
               " translate([1.995,1.995]) difference() { square(3); translate([3,3]) circle(r=3,$fn=48); } }")
    outer = "".join(f"translate([{x},-1,{OUTER_SLOT_Z}]) rotate([-90,0,0]) linear_extrude(4) {stadium(30, 7)}" for x in slots)
    bottom = "".join(f"translate([{x},{30 - 7.7 - 3.5},-1]) linear_extrude(4) {stadium(30, 7)}" for x in slots)
    return (f"difference() {{ translate([{x0},0,0]) rotate([90,0,90]) linear_extrude(295) {profile}"
            f" {outer} {bottom} }}")


def environment(column_bottom_z=-20.5):
    """手前左の柱 (標準 Z=-20.5 / 反転 Z=-17.5、最下段長穴 Z=-9..+21) と手前・左の30cm材。"""
    slot_mid_z = (LOWER_M6_Z + UPPER_M6_Z) / 2  # +6.0 (slot spans -9.0..+21.0)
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


def nut_drop_path(center, axis):
    """上から落とし込む M6 ナット経路 (AF10×厚5)。"""
    x, y, z = center
    turn = "rotate([-90,0,0])" if axis == "y" else "rotate([0,90,0]) rotate(90)"
    nut = f"{turn} linear_extrude(5) circle(d={10 / math.cos(math.pi / 6)},$fn=6);"
    return f"hull() {{ translate([{x},{y},{z}]) {nut} translate([{x},{y},40]) {nut} }}"


def nut_side_path(center, axis):
    """足タワー側面 (X=33 / Y=33) から横差しする下段 M6 ナット経路 (AF10×厚5)。"""
    x, y, z = center
    turn = "rotate([-90,0,0])" if axis == "y" else "rotate([0,90,0]) rotate(90)"
    nut = f"{turn} linear_extrude(5) circle(d={10 / math.cos(math.pi / 6)},$fn=6);"
    end = [40, y, z] if axis == "y" else [x, 40, z]
    return f"hull() {{ translate([{x},{y},{z}]) {nut} translate({end}) {nut} }}"


def fasteners():
    """柱 M6×12 (+1mm公差=13mm)、30cm材 M6×12 (+2mm公差=14mm)、M8 ゴム足軸・全ナット経路。"""
    m6_shanks, m6_nuts = [], []
    # 上段柱 M6 (Z=+18): 上から落とし込み (座面 3.2)
    m6_shanks += [shank((COLUMN_SLOT, -2, UPPER_M6_Z), "y", 13), shank((-2, COLUMN_SLOT, UPPER_M6_Z), "x", 13)]
    m6_nuts += [nut_drop_path((COLUMN_SLOT, M6_COL_SEAT + 0.005, UPPER_M6_Z), "y"),
                nut_drop_path((M6_COL_SEAT + 0.005, COLUMN_SLOT, UPPER_M6_Z), "x")]
    # 下段柱 M6 (Z=-6): 横差し (座面 3.2)
    m6_shanks += [shank((COLUMN_SLOT, -2, LOWER_M6_Z), "y", 13), shank((-2, COLUMN_SLOT, LOWER_M6_Z), "x", 13)]
    m6_nuts += [nut_side_path((COLUMN_SLOT, M6_COL_SEAT + 0.005, LOWER_M6_Z), "y"),
                nut_side_path((M6_COL_SEAT + 0.005, COLUMN_SLOT, LOWER_M6_Z), "x")]
    # 30cm材縦面の1番目長穴の2本ずつ
    for x in [FRONT_SLOTS[0] - 12, FRONT_SLOTS[0] + 12]:
        m6_shanks.append(shank((x, 0, OUTER_SLOT_Z), "y", 14))
        m6_nuts.append(nut_drop_path((x, 6.605, OUTER_SLOT_Z), "y"))
    for y in [SIDE_SLOTS[0] - 12, SIDE_SLOTS[0] + 12]:
        m6_shanks.append(shank((0, y, OUTER_SLOT_Z), "x", 14))
        m6_nuts.append(nut_drop_path((6.605, y, OUTER_SLOT_Z), "x"))
    # M8 ゴム足軸 (φ8) と M8 ナット (AF13×6.5, 上から落とし込み経路全体)
    mx, my = M8_CENTER
    m8_shank = f"translate([{mx},{my},{FOOT_Z0 - 5}]) cylinder(d=8,h=70,$fn=48);"
    m8_nut = f"rotate([0,0,15]) linear_extrude(6.5) circle(d={13 / math.cos(math.pi / 6)},$fn=6);"
    m8_nut_path = f"hull() {{ translate([{mx},{my},{M8_SEAT_Z + 0.005}]) {m8_nut} translate([{mx},{my},40]) {m8_nut} }}"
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

    # 印刷向き (Z=30 がビルドプレート、Z=-21 が頂上 → 高さ 51mm) と使用向き
    near(bounds(closed_mesh(stls["corner_l"])), (0, 149, -99, 0, 0, 51))
    near(bounds(closed_mesh(corner)), (0, 149, 0, 99, FOOT_Z0, 30))

    # サポート不要のブリッジ高さのみ:
    # 上段柱M6 (Z_use=18): 15.2 / 17.2, 30cm材M6 (Z_use=17.4): 15.8 / 17.8,
    # 下段柱M6 (Z_use=-6): 39.2 / 41.2, M8 2層ブリッジ (Z_use=-11.8/-12.0/-12.2): 41.8 / 42.0 / 42.2
    expected_bridges = {15.2, 15.8, 17.2, 17.8, 39.2, 41.2, 41.8, 42.0, 42.2}
    assert overhangs(stls["corner_l"]) == expected_bridges, (overhangs(stls["corner_l"]), expected_bridges)

    # 上面 (Z=29.9) 外形: R12 ボス円弧と解析的 R8 凹フィレット (両側とも滑らかで V ノッチなし)
    top = section(corner, work, "z", 29.9)
    outline = loop_at(top, (0, 149, 0, 99))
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

    # 底面 (Z=-20.9) 足タワー外形: M8 通し穴 (φ8.4) のみで他は平坦な当たり面
    bottom = section(corner, work, "z", FOOT_Z0 + 0.1)
    loop_at(bottom, (0, BOSS_SIZE, 0, BOSS_SIZE))
    assert len(bottom) == 2, len(bottom)
    loop_at(bottom, (mx - 4.2, mx + 4.2, my - 4.2, my + 4.2))

    # M8 2層シーケンシャルブリッジ (Layer 2: -12.1, Layer 1: -11.9) とナット窪み (Z=-11.8..+30)
    r_m8 = hex_r(13.3)
    half_ext = r_m8 * math.cos(math.radians(15))
    for z in [FOOT_Z0 + 0.1, M8_SEAT_Z - 0.5]:
        loop_at(section(corner, work, "z", z), (mx - 4.2, mx + 4.2, my - 4.2, my + 4.2))
    # Bridge Layer 2 (Z=-12.2..-12.0): 45度回転 8.4×8.4 正方形
    half_sq = 4.2 * math.sqrt(2)
    loop_at(section(corner, work, "z", M8_SEAT_Z - 0.3), (mx - half_sq, mx + half_sq, my - half_sq, my + half_sq))
    # Bridge Layer 1 (Z=-12.0..-11.8): 六角対辺へ架ける幅 8.42 の直線溝 (u=±4.21, v=±r_m8)
    l1_loops = section(corner, work, "z", M8_SEAT_Z - 0.1)
    l1_hole = [p for p in l1_loops if bounds(p)[0] > 10 and bounds(p)[1] < 32]
    assert len(l1_hole) == 1, len(l1_hole)
    l1_uv = [((x + y - (mx + my)) / math.sqrt(2), (y - x) / math.sqrt(2)) for x, y in l1_hole[0]]
    near(bounds(l1_uv), (-4.21, 4.21, -hex_r(13.28), hex_r(13.28)))
    # M8 ナット窪みは Z=-11.8 から上面 Z=30 まで貫通し、対辺が L字二等分線に正対
    for z in [M8_SEAT_Z + 0.1, LOWER_M6_Z, 0.0, UPPER_M6_Z, 29.9]:
        pocket = loop_at(section(corner, work, "z", z), (mx - half_ext, mx + half_ext, my - half_ext, my + half_ext))
        diag = [((x + y - (mx + my)) / math.sqrt(2), (y - x) / math.sqrt(2)) for x, y in pocket]
        near(bounds(diag), (-6.65, 6.65, -r_m8, r_m8))

    # 直交する柱 M6 溝・先端逃げが貫通せず、Z=-6・Z=+18 の断面でも1つの連結した固体を保つ
    for z in [LOWER_M6_Z, UPPER_M6_Z]:
        sec_z = section(corner, work, "z", z)
        # 対角隔壁 (9.1, 9.1) と先端逃げ間隔壁 (11.6, 11.6) が詰まっており、孤立島を生じない
        assert inside(sec_z, (9.1, 9.1)), ("perpendicular M6 nut channels broke through", z)
        assert inside(sec_z, (11.6, 11.6)), ("perpendicular M6 tip reliefs broke through", z)
        # M6 先端逃げ (11.2mm) と M8 窪み最接近頂点 (19.01, 13.58) の間の隔壁 (12.4mm) が健全
        assert inside(sec_z, (19.0, 12.4)) and inside(sec_z, (12.4, 19.0)), ("M6-to-M8 wall breached", z)
        # Z=-6 は足タワー本体が (0..33, 0..33) の単一外周ループを保ち、M8穴と
        # 柱M6通し穴の外側壁×2の計4ループのみ（中央のM8ボス分断・孤立島ゼロ）
        if z == LOWER_M6_Z:
            loop_at(sec_z, (0, BOSS_SIZE, 0, BOSS_SIZE))
            assert len(sec_z) == 4, ("unexpected disconnected islands at Z=-6", [bounds(p) for p in sec_z])

    # 30cm材の腕断面: 既存 shelf_frame_corner と同一 (幅20、縦面2・下面2.3・曲げR 45度)
    for axis, gap, inner in [("x", 60, 120), ("y", 45, 90)]:
        loop_at(section(corner, work, axis, gap), (0, 20, 0, 30))
        arm = section(corner, work, axis, inner)
        loop_at(arm, (2, 20, 2.3, 30))
        assert not inside(arm, (2.5, 3.5)) and inside(arm, (2.5, 5.5)) and inside(arm, (5.5, 2.6))

    # 柱への上段 M6 (Z=+18, 上落とし) と下段 M6 (Z=-6, 横差し) を両面で検証
    for axis in ["y", "x"]:
        loops_pass = section(corner, work, axis, 1.0)
        for z in [UPPER_M6_Z, LOWER_M6_Z]:
            loop_at(loops_pass, (COLUMN_SLOT - hex_r(6.4), COLUMN_SLOT + hex_r(6.4), z - 3.2, z + 3.2))
        loops_nut = section(corner, work, axis, M6_COL_SEAT + 2.7)
        empty_rect(loops_nut, (COLUMN_SLOT - 5.19, COLUMN_SLOT + 5.19, UPPER_M6_Z, 30.01))
        assert inside(loops_nut, (COLUMN_SLOT, UPPER_M6_Z - 5.5)), "upper M6 channel broke seat"
        empty_rect(loops_nut, (COLUMN_SLOT, BOSS_SIZE + 0.1, LOWER_M6_Z - 5.19, LOWER_M6_Z + 5.19))
        assert inside(loops_nut, (COLUMN_SLOT, LOWER_M6_Z - 5.6)), "lower M6 floor breached"
        assert inside(loops_nut, (COLUMN_SLOT, -0.4)), "lower M6 channel breaches Z=0 arm"

    # 30cm材への M6 (Z=17.4): 1番目の長穴両端へ2本ずつ
    for axis, slots in [("y", FRONT_SLOTS), ("x", SIDE_SLOTS)]:
        loops = section(corner, work, axis, 4.0)
        for c in [slots[0] - 12, slots[0] + 12]:
            loop_at(loops, (c - hex_r(6.4), c + hex_r(6.4), OUTER_SLOT_Z - 3.2, OUTER_SLOT_Z + 3.2))
        loops = section(corner, work, axis, 9.3)
        for c in [slots[0] - 12, slots[0] + 12]:
            empty_rect(loops, (c - 5.19, c + 5.19, OUTER_SLOT_Z, 30.01))

    # 柱 (標準・反転の両方)・30cm材・ボルト軸・全ナット経路・既存筋交い・ケース垂れ壁との非干渉
    m6_shanks, m6_nuts, m8_shank, m8_nut_path = fasteners()
    all_shanks = f"union() {{ {m6_shanks} {m8_shank} }}"
    all_nuts = f"union() {{ {m6_nuts} {m8_nut_path} }}"
    for col_z0 in [-20.5, -17.5]:
        env = environment(col_z0)
        no_collision(f'import("{corner}");', env + all_shanks + all_nuts + case_skirt() + f'import("{brace}");')
        no_collision(all_shanks, env)
    # 任意順の組付け: M8 ナットの全落下経路 (Z=-11.8..+40) が M6 ボルト軸・M6 ナット経路と非干渉
    no_collision(m8_nut_path, m6_shanks + m6_nuts)
    # 直交する ISO AF10×5 M6 ナットを溝の最奥 (3.6..8.6) まで押し込んでも互いに非干渉
    for z in [LOWER_M6_Z, UPPER_M6_Z]:
        nut_y = f"translate([{COLUMN_SLOT},{M6_COL_SEAT + 0.4},{z}]) rotate([-90,0,0]) linear_extrude(5) circle(d={10 / math.cos(math.pi / 6)},$fn=6);"
        nut_x = f"translate([{M6_COL_SEAT + 0.4},{COLUMN_SLOT},{z}]) rotate([0,90,0]) rotate(90) linear_extrude(5) circle(d={10 / math.cos(math.pi / 6)},$fn=6);"
        no_collision(nut_y, nut_x)

    # 右用は左用の鏡像
    mirrored = work / "corner-mirror.scad"
    mirrored.write_text(f'mirror([1,0,0]) import("{stls["corner_r"]}");\n')
    mirror_stl = work / "corner-mirror.stl"
    render(mirrored, mirror_stl, binary=True)
    near(bounds(closed_mesh(mirror_stl)), bounds(closed_mesh(stls["corner_l"])))
    for z in [1, 15, 29, 36, 46]:
        a = sorted(bounds(p) for p in section(mirror_stl, work, "z", z))
        b = sorted(bounds(p) for p in section(stls["corner_l"], work, "z", z))
        assert len(a) == len(b) and all(abs(u - v) < 0.03 for p, q in zip(a, b) for u, v in zip(p, q)), z

    # assembly.scad の primary / secondary が両方生成でき、体積重複しない
    near(bounds(read_vertices(stls["asm_primary"])), (0, 500, 0, 400, FOOT_Z0, 30))
    sec_b = bounds(read_vertices(stls["asm_secondary"]))
    assert sec_b[0] < 0 and sec_b[1] > 500 and sec_b[4] < FOOT_Z0 and sec_b[5] > 30, sec_b
    no_collision(f'import("{stls["asm_primary"]}");', f'import("{stls["asm_secondary"]}");')


with tempfile.TemporaryDirectory(prefix="bottom-shelf-frame-") as temp:
    work = Path(temp)
    for name in ["corner_l", "corner_r", "assembly"]:
        assert (DIR / f"{name}.scad").is_file(), f"{name}.scad is missing"
    stls = {
        "corner_l": work / "corner_l.stl",
        "corner_r": work / "corner_r.stl",
        "brace_l": work / "brace_l.stl",
        "asm_primary": work / "asm_primary.stl",
        "asm_secondary": work / "asm_secondary.stl",
    }
    render_many([
        (DIR / "corner_l.scad", stls["corner_l"], ()),
        (DIR / "corner_r.scad", stls["corner_r"], ()),
        (SHELF_DIR / "brace_l.scad", stls["brace_l"], ()),
        (DIR / "assembly.scad", stls["asm_primary"], ('scad_live_material="primary"',)),
        (DIR / "assembly.scad", stls["asm_secondary"], ('scad_live_material="secondary"',)),
    ])
    check(work, stls)
print("bottom shelf frame: dual-M6 slot lock, M8 foot seat/bridge, clearance, mirror and assembly passed")
