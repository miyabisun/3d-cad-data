#!/usr/bin/env python3
"""スチールラックの下の段: アクリル板を柱の外面から浮かせて留める磁石の足をproduction STLで実測し、柱・ケース棚のボルト・板への組付けを確かめる。

足の座標は印刷の向き。X が面に沿う横 (X=0 が板の端)、Y が使用時の上 (Y=20 が足を掛ける長穴の下端)、
Z=0 がアクリルに当たる面、Z=6 が柱に当たる面。足は長穴の下の金属 (長穴間20) へ磁石を当て、長穴の中央でアクリルへM4を1本通す。
"""

import math
from pathlib import Path
import tempfile

from stl_geometry import bounds, closed_mesh, empty_rect, inside, loop_at, near, overhangs, read_vertices, render, render_many, section

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "assets/steel-rack/500x400/side_panel"

W, HT, T = 23, 43, 6  # 足の幅 (柱の平らな面)・高さ・厚さ (柱の外面からアクリルの内面まで)
CX = 11.5  # 板の端から柱の長穴の中心
BAND = 20  # 長穴間の金属。足の下端から長穴の下端まで
BOLT_Y = BAND + 15  # 長穴の中央。M4×10の先は長穴へ逃げる
MAGNET_Y = BAND / 2
SLOT = (2.0, 5.2)  # 磁石 (直径10・厚さ3) の溝のZ。柱側に0.8の肉を残す
NUT_Z = 2.6  # ナット窪みの底。M4ナット (厚さ3.2) が柱の面より沈む
PEG = (5.6, 8, 2.4)  # 爪の幅・高さ・出
TOP = 900  # 柱の上端
SHEET = (5, 850)  # アクリルの下端・上端。上端は天板用の段の下端
SHEET_T = 3
FOOT_SLOTS = [2, 6, 11, 16]  # 足を掛ける長穴 (上から)。一番上の足だけ爪を持つ
SHELF_SLOTS = [7, 12, 17]  # ケース棚を留めた長穴 (上から)。下から12・7・2番目


def slot_bottom(k):
    """柱の下端から、上から k 番目の長穴の下端まで。"""
    return TOP - 8.5 - 30 - 50 * (k - 1)


def no_collision(work, a, b):
    source, output = work / "collision.scad", work / "collision.stl"
    source.write_text(f"translate([900,0,0]) cube(1);\nintersection() {{ {a} union() {{ {b} }} }}\n")
    render(source, output, binary=True)
    near(bounds(closed_mesh(output)), (900, 901, 0, 1, 0, 1))


def stadium(length, width):
    """2D の長穴。中心が原点、長手が Y。"""
    return f"hull() for (s=[-1,1]) translate([0,s*{(length - width) / 2}]) circle(d={width},$fn=48);"


def environment():
    """足の座標に置いた柱 (長穴つき)・アクリル・M4×10・ナット・磁石と、磁石を横から入れる経路。接触面は5µm退かせる。"""
    slots = "".join(f"translate([{CX},{y + 15 - 0.005},0]) linear_extrude(20) {stadium(30, 7)}" for y in (BAND - 50, BAND, BAND + 50))
    column = (f"difference() {{ union() {{ translate([-6.2,-40,{T + 0.005}]) cube([29.2,140,1.995]);"
              f" translate([-6.2,-40,{T + 0.005}]) cube([2,140,29.2]); }} {slots} }}")
    acrylic = f"translate([0,-40,{-SHEET_T}]) cube([100,140,{SHEET_T - 0.005}]);"
    bolt = f"translate([{CX},{BOLT_Y},{-SHEET_T}]) cylinder(d=4,h=10,$fn=48);"
    nut = f"translate([{CX},{BOLT_Y},{NUT_Z + 0.005}]) cylinder(d={7 / math.cos(math.pi / 6)},h=3.2,$fn=6);"
    disc = f"translate([0,{MAGNET_Y},{SLOT[0] + 0.1}]) cylinder(d=10,h=3,$fn=48);"
    magnet = f"hull() {{ translate([{CX},0,0]) {disc} translate([40,0,0]) {disc} }}"
    return f"union() {{ {column} {acrylic} {bolt} {nut} {magnet} }}"


def check_foot(stl, work, hook):
    near(bounds(closed_mesh(stl)), (0, W, 0, HT, 0, T + (PEG[2] if hook else 0)))
    # アクリル側の面を下にして印刷する。下を向く面は磁石の溝の天井 (幅10.2のブリッジ) だけ。
    assert overhangs(stl) == {SLOT[1]}, overhangs(stl)

    for z in (1, 2.5):  # M4の通し4.4
        plan = section(stl, work, "z", z)
        outline = loop_at(plan, (0, W, 0, HT))
        loop_at(plan, (CX - 2.2, CX + 2.2, BOLT_Y - 2.2, BOLT_Y + 2.2))
        assert len(plan) == 2, [bounds(p) for p in plan]
    arc = [(x, y) for x, y in outline if x < 1.99 and y < 1.99]
    assert len(arc) > 5 and all(abs(math.hypot(x - 2, y - 2) - 2) < 0.03 for x, y in arc), "corner radius is missing"
    for z in (2.7, 5.9):  # ナット窪みAF7.4は柱側の面へ開く
        plan = section(stl, work, "z", z)
        loop_at(plan, (CX - 7.4 / math.sqrt(3), CX + 7.4 / math.sqrt(3), BOLT_Y - 3.7, BOLT_Y + 3.7))
        assert len(plan) == 2, [bounds(p) for p in plan]
    # 磁石の溝は幅10.2で、板の端と反対の側面へ開く。奥は長穴の中心線で丸く止まる。
    for z, hollow in [(SLOT[0] - 0.1, False), (SLOT[0] + 0.1, True), (SLOT[1] - 0.1, True), (SLOT[1] + 0.1, False)]:
        plan = section(stl, work, "z", z)
        assert inside(plan, (CX, MAGNET_Y)) != hollow, (z, hollow)
        if hollow:
            empty_rect(plan, (CX, W + 1, MAGNET_Y - 5, MAGNET_Y + 5))
            assert inside(plan, (CX - 5.3, MAGNET_Y)) and not inside(plan, (CX - 4.9, MAGNET_Y)), z
            assert inside(plan, (W - 1, MAGNET_Y - 5.3)) and inside(plan, (W - 1, MAGNET_Y + 5.3)), z
    if hook:  # 爪は長穴の下端 (Y=20) に載り、先を0.6落とす
        loop = section(stl, work, "z", T + 1)
        assert len(loop) == 1, [bounds(p) for p in loop]
        loop_at(loop, (CX - PEG[0] / 2, CX + PEG[0] / 2, BAND, BAND + PEG[1]))
        tip = section(stl, work, "z", T + PEG[2] - 0.01)
        loop_at(tip, (CX - PEG[0] / 2 + 0.59, CX + PEG[0] / 2 - 0.59, BAND + 0.59, BAND + PEG[1] - 0.59))
    no_collision(work, f'import("{stl}");', environment())


def check_assembly(work):
    """組立表示: 上の段は印刷の板、下はアクリルを足で浮かせる。左面は板を外して足を見せ、右面は板を付ける。

    原点は手前左の柱の内角で、Z=0が柱の下端。ケース棚のM6の頭は柱の外面から4 (柱)・2 (30cm材) 出る。
    """
    source = DIR / "acrylic_assembly.scad"
    primary, secondary = work / "assembly-primary.stl", work / "assembly-secondary.stl"
    render_many([(source, primary, ('scad_live_material="primary"',)), (source, secondary, ('scad_live_material="secondary"',))])
    foot_z = [slot_bottom(k) - BAND for k in FOOT_SLOTS]
    near(bounds(read_vertices(primary)), (-2 - T, 502 + T, 4.2, 406, foot_z[-1], TOP))
    # 足は柱の平らな面 (内角から4.2〜27.2) に載り、左右面とも柱1本に4個。厚さの中央で切る。
    for x in (-2 - T / 2, 502 + T / 2):
        cut = section(primary, work, "x", x)
        for y in (4.2, 400 - 4.2 - W):
            for z in foot_z:
                loop_at(cut, (y, y + W, z, z + HT))
    # 爪を持つのは一番上の足だけで、柱の板厚の中で上から2番目の長穴の下端に載る。
    for x in (-1, 501):
        pegs = [bounds(p) for p in section(primary, work, "x", x) if bounds(p)[3] < SHEET[1]]
        assert len(pegs) == 2, pegs
        for peg, y in zip(sorted(pegs), (15.7, 400 - 15.7)):
            near(peg, (y - PEG[0] / 2, y + PEG[0] / 2, slot_bottom(FOOT_SLOTS[0]), slot_bottom(FOOT_SLOTS[0]) + PEG[1]))

    # アクリルは右面だけ。柱の外面から6浮き、天板用の段の下端から柱の下端の5上まで。足のM4の通しが8個。
    # 天板用の段を留めるM6の頭 (板の上端より上) は数えない。
    cut = [p for p in section(secondary, work, "x", 508 + SHEET_T / 2) if bounds(p)[3] < SHEET[1] + 0.03]
    loop_at(cut, (4.2, 395.8, *SHEET))
    for y in (15.7, 400 - 15.7):
        for k in FOOT_SLOTS:
            z = slot_bottom(k) + 15
            loop_at(cut, (y - 2.2, y + 2.2, z - 2.2, z + 2.2))
    assert len(cut) == 1 + 2 * len(FOOT_SLOTS), [bounds(p) for p in cut]
    # 足は、柱の外面に出るケース棚のM6の頭から上下に20以上離れる。
    for x in (-2 - T / 2, 502 + T / 2):
        heads = [bounds(p) for p in section(secondary, work, "x", x) if bounds(p)[3] < SHEET[1]]
        assert len(heads) == 2 * len(SHELF_SLOTS), heads
        for _, _, z0, z1 in heads:
            assert all(z + HT < z0 - 20 or z > z1 + 20 for z in foot_z), (z0, z1, foot_z)
    # ケース棚は長穴の下端へM6を当てて留める。柱のM6の頭は外面から4、30cm材のM6の頭 (2.4上) は2出て、
    # どちらもアクリルの内面 (X=508) と足の面 (X=-8) に届かない。
    for k in SHELF_SLOTS:
        for z, reach in [(slot_bottom(k) + 3, 4), (slot_bottom(k) + 3 + 2.4 + 5, 2)]:
            loops = [bounds(p) for p in section(secondary, work, "z", z)]
            sheet = [b for b in loops if abs(b[0] - 508) < 0.03]
            assert len(sheet) == 1 and abs(sheet[0][1] - 508 - SHEET_T) < 0.03, sheet
            rest = [b for b in loops if b not in sheet]
            assert abs(max(b[1] for b in rest) - 502 - reach) < 0.03, (k, z, max(b[1] for b in rest))
            assert abs(min(b[0] for b in rest) + 2 + reach) < 0.03, (k, z, min(b[0] for b in rest))


names = ["magnet_foot", "magnet_foot_hook"]
with tempfile.TemporaryDirectory(prefix="side-panel-acrylic-") as temp:
    work = Path(temp)
    for name in names + ["acrylic_assembly"]:
        assert (DIR / f"{name}.scad").is_file(), f"{name}.scad is missing"
    stls = {name: work / f"{name}.stl" for name in names}
    render_many([(DIR / f"{name}.scad", stls[name], ()) for name in names])
    check_foot(stls["magnet_foot"], work, False)
    check_foot(stls["magnet_foot_hook"], work, True)
    check_assembly(work)
print("side panel acrylic: magnet foot slot, bolt, nut, hook, column/sheet clearance and assembly placement passed")
