#!/usr/bin/env python3
"""スチールラックの外側に貼るパネル: 天板用・通常の段・継ぎ板をproduction STLで実測し、柱と天板への組付けを確かめる。

座標は印刷の向き。X が面に沿う横、Y が使用時の上、Z=0 が外面 (ビルドプレート)、+Z がラックの内側。
外から見ると X の左右が逆になるので、柱側の端が X=0 にある板が「外から見て右」。
面の全長は左右面404 (柱の外面どうし)、前後面512 (左右面の板厚4を両端で覆う)。段の高さは150 (長穴3個分) で、18個の長穴を6段で覆う。天板用は上端が柱の上端。
"""

import math
from pathlib import Path
import tempfile

from stl_geometry import bounds, closed_mesh, empty_rect, inside, loop_at, near, overhangs, render, render_many, section

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "assets/steel-rack/500x400/side_panel"

H = 150
ROWS = 6  # 柱の長穴18個を3個ずつ
T = 4
SLOT_X = 29.2 - 8 - 3.5  # 90cm材: 外角から長穴の中心まで17.7
SLOT_TOPS = [8.5 + 50 * i for i in range(3)]  # 柱の上端から長穴の上端まで
M6_FROM_TOP = [35.5, 61.5]  # 天板のコーナー部品が長穴間20の金属を挟むM6
SEAM_X = 10  # 継ぎ目からM4の中心まで
SEAM_Y = [25, 125]
LEG = 29.2 + 1  # 柱の脚の先から1mm離して天板用の肉を始める
# 面: (全長, 左右面の板を覆う長さ, [(部品, 始点, 長さ)])。始点の小さい側が外から見て右。
FACES = {
    "side": (404, 0, [("r", 0, 202), ("l", 202, 202)]),
    "rear": (512, 4, [("r", 0, 171), ("m", 171, 170), ("l", 341, 171)]),
}
# 断面 (Y, Z)。段どうしが接する上下の辺は面取りせず、隙間なく重ねる。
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


def check_piece(stl, work, piece, length, overlap, top):
    slot_x = {"r": overlap + SLOT_X, "l": length - overlap - SLOT_X, "m": None}[piece]
    seams = {"r": [length - SEAM_X], "l": [SEAM_X], "m": [SEAM_X, length - SEAM_X]}[piece]
    near(bounds(closed_mesh(stl)), (0, length, 0, H, 0, 14 if top else T))
    # 外面を下にして印刷する。下を向いて45度より寝た面は無い。
    assert overhangs(stl) == set(), overhangs(stl)
    # 外面の縦の辺 (左右の端) だけ1mmの45度で落とす。手を縦に滑らせても角が当たらない。
    # 天板用は上端も同じく落とす。段どうしが接する辺は落とさない。
    loop_at(section(stl, work, "z", 0.5), (0.5, length - 0.5, 0, H - 0.5 if top else H))
    loop_at(section(stl, work, "z", 0.02), (0.98, length - 0.98, 0, H - 0.98 if top else H))

    plan = section(stl, work, "z", 2)
    loop_at(plan, (0, length, 0, H))
    holes = 1
    if slot_x is not None:  # 柱の長穴と同じ7×30 (長さに0.4の遊び) を同じ位置に開ける
        for slot_top in SLOT_TOPS:
            loop_at(plan, (slot_x - 3.5, slot_x + 3.5, H - slot_top - 30.2, H - slot_top + 0.2))
            holes += 1
    for x in seams:  # 継ぎ板へ留めるM4の通し
        for y in SEAM_Y:
            loop_at(plan, (x - 2.2, x + 2.2, y - 2.2, y + 2.2))
            holes += 1
    assert len(plan) == holes, [bounds(p) for p in plan]

    middle = length / 2 + 3  # 長穴も通し穴も通らない位置
    if not top:
        profile(stl, work, middle, PLATE)
        return
    # 天板用の肉は柱の脚を避け、継ぎ目まで続く。
    x0, x1 = {"r": (overlap + LEG, length), "l": (0, length - overlap - LEG), "m": (0, length)}[piece]
    loop_at(section(stl, work, "z", 10), (x0, x1, H - 10.2, H - 5.2))
    loop_at(section(stl, work, "z", 5), (x0, x1, H - 12.7, H))
    profile(stl, work, middle, TOP)
    for edge, inward in [(x0, 1), (x1, -1)]:
        if 0 < edge < length:
            profile(stl, work, edge + 0.2 * inward, TOP)
            profile(stl, work, edge - 0.2 * inward, TOP_BARE)
    # アクリル (上端から5mm、柱の内面Z=6より奥) の空間を空ける。
    empty_rect(section(stl, work, "x", middle), (H - 5, H + 1, 6, 30))


def check_splice(stl, work):
    near(bounds(closed_mesh(stl)), (0, 36, 0, 116, 0, 6))
    assert overhangs(stl) == set(), overhangs(stl)
    centers = [(x, 8 + y - SEAM_Y[0]) for x in (8, 28) for y in SEAM_Y]
    for z, (rx, ry) in [(1, (2.2, 2.2)), (3.1, (2.2, 2.2)), (3.3, (7.4 / math.sqrt(3), 3.7)), (5.9, (7.4 / math.sqrt(3), 3.7))]:
        plan = section(stl, work, "z", z)
        outline = loop_at(plan, (0, 36, 0, 116))
        assert len(plan) == 5, [bounds(p) for p in plan]
        for x, y in centers:  # M4の通し4.4と、上へ開くナット窪みAF7.4×深さ2.8
            loop_at(plan, (x - rx, x + rx, y - ry, y + ry))
        arc = [(x, y) for x, y in outline if x < 1.99 and y < 1.99]
        assert len(arc) > 5 and all(abs(math.hypot(x - 2, y - 2) - 2) < 0.03 for x, y in arc), "corner radius is missing"


def stadium(length, width):
    """2D の長穴。中心が原点、長手が Y。"""
    return f"hull() for (s=[-1,1]) translate([0,s*{(length - width) / 2}]) circle(d={width},$fn=48);"


def environment(length, overlap, top):
    """面の座標に置いた柱 (長穴つき)・コーナー部品・天板・左右面の板の端。板との接触面は5µm退かせる。"""
    slots = "".join(f"translate([{SLOT_X},{H - t - 15},0]) linear_extrude(20) {stadium(30, 7)}" for t in SLOT_TOPS)
    column = (f"difference() {{ union() {{ translate([0,-20,{T + 0.005}]) cube([29.2,{H + 20},1.995]);"
              f" translate([0,-20,{T + 0.005}]) cube([2,{H + 20},29.2]); }} {slots} }}")
    if top:  # コーナー部品は柱の内角から27角、アクリルの下へ67.2
        column += f" translate([2,{H - 5 - 67.2},6]) cube([27,67.2,27]);"
    if overlap:
        column += f" translate([-{overlap},-20,{T + 0.005}]) cube([{overlap},{H + 20},60]);"
    ends = (f"translate([{overlap},0,0]) {{ {column} }}"
            f" translate([{length - overlap},0,0]) mirror([1,0,0]) {{ {column} }}")
    acrylic = f"translate([{overlap + 2},{H - 5},6]) cube([{length - 2 * overlap - 4},5,60]);" if top else ""
    return f"union() {{ {ends} {acrylic} }}"


def fasteners(length, overlap, seams):
    """柱のM6の軸 (長穴間の金属を上下から挟む2本) と、継ぎ目のM4の軸・窪みの底から5µm浮かせたナット (AF7×厚3.2)。"""
    m6 = "".join(f"translate([{x},{H - d},-8]) cylinder(d=6,h=30,$fn=48);"
                 for x in (overlap + SLOT_X, length - overlap - SLOT_X) for d in M6_FROM_TOP)
    m4 = "".join(f"translate([{seam + s * SEAM_X},{y},-3]) cylinder(d=4,h=13,$fn=48);"
                 f"translate([{seam + s * SEAM_X},{y},{T + 6 - 2.8 + 0.01}]) cylinder(d={7 / math.cos(math.pi / 6)},h=3.2,$fn=6);"
                 for seam in seams for s in (-1, 1) for y in SEAM_Y)
    return f"union() {{ {m6} {m4} }}"


def check_face(work, stls, face, top):
    length, overlap, pieces = FACES[face]
    kind = "top" if top else "row"

    def no_collision(a, b):
        source, output = work / "collision.scad", work / "collision.stl"
        source.write_text(f"translate([900,0,0]) cube(1);\nintersection() {{ {a} union() {{ {b} }} }}\n")
        render(source, output, binary=True)
        near(bounds(closed_mesh(output)), (900, 901, 0, 1, 0, 1))

    assert sum(size for _, _, size in pieces) == length
    # 継ぎ目は5µmずつ離して置き、面積0の交差を避ける。
    placed = [f'translate([{start + 0.005 * i},0,0]) import("{stls[f"{face}_{kind}_{piece}"]}");'
              for i, (piece, start, _) in enumerate(pieces)]
    seams = [start for _, start, _ in pieces[1:]]
    splices = "".join(f'translate([{seam - 18},{SEAM_Y[0] - 8},{T + 0.005}]) import("{stls["splice"]}");' for seam in seams)
    panels = "union() {" + "".join(placed) + "}"
    no_collision(panels, environment(length, overlap, top) + fasteners(length, overlap, seams) + splices)
    no_collision(f"union() {{ {splices} }}", environment(length, overlap, top) + fasteners(length, overlap, seams))
    for a, b in zip(placed, placed[1:]):
        no_collision(a, b)

    # 外から見て左は、右の鏡像。
    left, right = stls[f"{face}_{kind}_l"], stls[f"{face}_{kind}_r"]
    size = pieces[0][2]
    source, mirrored = work / "mirror.scad", work / "mirror.stl"
    source.write_text(f'translate([{size},0,0]) mirror([1,0,0]) import("{right}");\n')
    render(source, mirrored, binary=True)
    near(bounds(closed_mesh(mirrored)), bounds(closed_mesh(left)))
    for z in [0.5, 2, 5, 10] if top else [0.5, 2]:
        a = sorted(bounds(p) for p in section(mirrored, work, "z", z))
        b = sorted(bounds(p) for p in section(left, work, "z", z))
        assert len(a) == len(b) and all(abs(u - v) < 0.03 for p, q in zip(a, b) for u, v in zip(p, q)), (face, kind, z)


def check_assembly(work):
    """組立表示: 板 (primary) がラックの座標で柱の長穴と天板に合う位置にある。

    原点は手前左の柱の内角で、Z=0が柱の下端、Z=900が上端。左右面は6段、奥の面は天板用の段だけを置く。
    """
    top = ROWS * H
    source = DIR / "assembly.scad"
    primary, secondary = work / "assembly-primary.stl", work / "assembly-secondary.stl"
    render_many([(source, primary, ('scad_live_material="primary"',)), (source, secondary, ('scad_live_material="secondary"',))])
    near(bounds(closed_mesh(primary)), (-6, 506, -2, 406, 0, top))
    slot_z = [(top - 8.5 - 50 * i - 30.2, top - 8.5 - 50 * i + 0.2) for i in range(3 * ROWS)]
    # 左右面の板厚の中央: 18個の長穴が6段を通してピッチ50で並び、手前・奥の柱の内角から15.7。
    for x in (-4, 504):
        cut = section(primary, work, "x", x)
        for y in (15.7, 400 - 15.7):
            for z0, z1 in slot_z:
                loop_at(cut, (y - 3.5, y + 3.5, z0, z1))
    cut = section(primary, work, "y", 404)
    for x in (15.7, 500 - 15.7):
        for z0, z1 in slot_z[:3]:
            loop_at(cut, (x - 3.5, x + 3.5, z0, z1))
    # 受けは柱の内面から8mm内側まで張り出し、アクリル (上端から5mm) の下に入る。
    under = section(primary, work, "z", top - 6)
    for point, solid in [((7, 200), True), ((9, 200), False), ((493, 200), True), ((491, 200), False),
                         ((250, 393), True), ((250, 391), False), ((7, 20), False), ((-4, 20), True)]:
        assert inside(under, point) == solid, (point, solid)
    edge = section(primary, work, "z", top - 2)
    for point, solid in [((-0.5, 200), True), ((0.5, 200), False), ((500.5, 200), True), ((250, 400.5), True), ((250, 399.5), False)]:
        assert inside(edge, point) == solid, (point, solid)
    # 2段目以降の左右面は平らな板だけで、天板用の肉を持たない。奥の面は天板用の段だけ。
    lower = section(primary, work, "z", top - H - 6)
    for point, solid in [((-4, 100), True), ((-1, 100), False), ((504, 100), True), ((250, 404), False)]:
        assert inside(lower, point) == solid, (point, solid)


names = [f"{face}_{kind}_{piece}" for face, (_, _, pieces) in FACES.items() for kind in ("top", "row") for piece, _, _ in pieces] + ["splice"]
with tempfile.TemporaryDirectory(prefix="side-panel-") as temp:
    work = Path(temp)
    for name in names + ["assembly"]:
        assert (DIR / f"{name}.scad").is_file(), f"{name}.scad is missing"
    stls = {name: work / f"{name}.stl" for name in names}
    render_many([(DIR / f"{name}.scad", stls[name], ()) for name in names])
    for face, (_, overlap, pieces) in FACES.items():
        for kind in ("top", "row"):
            for piece, _, size in pieces:
                check_piece(stls[f"{face}_{kind}_{piece}"], work, piece, size, overlap, kind == "top")
            check_face(work, stls, face, kind == "top")
    check_splice(stls["splice"], work)
    check_assembly(work)
print("side panel: slots, seam holes, top filler/ledge profile, splice, mirror, column/acrylic clearance and assembly placement passed")
