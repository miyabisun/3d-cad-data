#!/usr/bin/env python3
"""Verify production STLs and assembly clearances for top_shelf_frame.

Use coordinates:
  X=0, Y=0: inner corner of front-left column (500x400 acrylic corner).
  Z=0: column top / flush top surface of 5 mm acrylic plate.
  Z=-5: acrylic bottom seat / top surface of Gamma-oriented 30cm angles.
  Outer 30cm angles and corner gap faces sit flush at -2 mm with columns.
"""

import math
from pathlib import Path
import tempfile

from stl_geometry import (
    bounds,
    closed_mesh,
    empty_rect,
    inside,
    loop_at,
    near,
    overhangs,
    read_vertices,
    render,
    render_many,
    section,
)

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "assets/steel-rack/500x400/top_shelf_frame"

COL_T = 2.0
SEAT_Z = -5.0
FLANGE_CLEAR_Z = -7.3
ANGLE_BOTTOM_Z = -35.0
OUTER_SLOT_Z = ANGLE_BOTTOM_Z + 9.1 + 3.5  # -22.4
TOP_SLOT_Y = -COL_T + (30 - 7.7 - 3.5)  # 16.8
FRONT_SLOTS = [125 + 50 * i for i in range(6)]
SIDE_SLOTS = [75 + 50 * i for i in range(6)]
COLUMN_SLOT = 29.2 - 2 - 8 - 3.5  # 15.7
UPPER_M6_Z = -11.5
LOWER_M6_Z = -35.5
CORNER_BOTTOM_Z = -45.0
M6_COL_SEAT = 3.2
M4_CENTER = (17.0, 17.0)
M4_SLOT_TOP_Z = -9.0
M4_SLOT_BOT_Z = -12.6
BOSS_R = 11.0
FILLET_R = 8.0
FILLET_CY = 28.0
FILLET_CX = 17.0 + math.sqrt((BOSS_R + FILLET_R) ** 2 - (FILLET_CY - 17.0) ** 2)

BEAM_CX = 250.0
BEAM_X0 = 235.0
BEAM_X1 = 265.0
BEAM_WEB_INNER = 237.0
BEAM_BOTTOM_Z = -35.0


def hex_r(flat):
    return flat / math.sqrt(3)


def use_corner(stl):
    return f'translate([0,0,{CORNER_BOTTOM_Z}]) import("{stl}");'


def use_beam_mount(stl):
    return f'translate([{BEAM_CX},0,{BEAM_BOTTOM_Z}]) import("{stl}");'


def stadium(length, width):
    return f"hull() for (s=[-1,1]) translate([s*{(length - width) / 2},0]) circle(d={width},$fn=48);"


def gamma_angle_x(x0, slots):
    """Gamma-oriented 30cm angle along X: web Y=-2..0, top flange Z=-5..-7 (Y=-2..28)."""
    profile = (
        f"union() {{ translate([-2.005,{ANGLE_BOTTOM_Z}]) square([2,30]);"
        f" translate([-2,{SEAT_Z - 1.995}]) square([30,1.995]);"
        f" translate([-0.005,{SEAT_Z - 2.995}]) difference() {{"
        f" square(1); translate([1,0]) circle(r=1,$fn=48); }} }}"
    )
    outer = "".join(
        f"translate([{x},-3,{OUTER_SLOT_Z}]) rotate([-90,0,0]) linear_extrude(4) {stadium(30, 7)}"
        for x in slots
    )
    top = "".join(
        f"translate([{x},{TOP_SLOT_Y},{SEAT_Z - 3}]) linear_extrude(4) {stadium(30, 7)}"
        for x in slots
    )
    return (
        f"difference() {{ translate([{x0},0,0]) rotate([90,0,90]) linear_extrude(295) {profile}"
        f" {outer} {top} }}"
    )


def use_beam_mount_rear(stl):
    return f'translate([{BEAM_CX},400,{BEAM_BOTTOM_Z}]) import("{stl}");'


def center_beam_y(front_margin=7.7):
    """Gamma-oriented 30cm cross-beam along Y with asymmetric end_margin (7.3 / 7.7 mm)."""
    y0 = SIDE_SLOTS[0] - 15 - front_margin  # 52.3 (front_margin=7.7) or 52.7 (7.3)
    bar = gamma_angle_x(0, [s - y0 for s in SIDE_SLOTS])
    return f"translate([{BEAM_WEB_INNER},{y0},0]) rotate([0,0,90]) mirror([0,1,0]) {bar}"


def environment(column_top_z=0.0, beam_front_margin=7.7):
    """Front-left column (top tier z<=0 or mid tier extending upward), outer angles, center beam, acrylic."""
    slot_mid_z = (UPPER_M6_Z + LOWER_M6_Z) / 2  # -23.5
    col_bot = -110.0
    col_h = column_top_z - col_bot
    column = (
        f"difference() {{ union() {{"
        f" translate([-2,-2,{col_bot}]) cube([29.2,1.995,{col_h}]);"
        f" translate([-2,-2,{col_bot}]) cube([1.995,29.2,{col_h}]); }}"
        f" translate([{COLUMN_SLOT},-3,{slot_mid_z}]) rotate([-90,0,0]) linear_extrude(4) rotate(90) {stadium(30, 7)}"
        f" translate([-3,{COLUMN_SLOT},{slot_mid_z}]) rotate([0,90,0]) linear_extrude(4) {stadium(30, 7)} }}"
    )
    front = gamma_angle_x(FRONT_SLOTS[0] - 15 - 7.7, FRONT_SLOTS)
    rear = f"translate([0,400,0]) mirror([0,1,0]) {front}"
    side = f"mirror([1,-1,0]) {gamma_angle_x(SIDE_SLOTS[0] - 15 - 7.7, SIDE_SLOTS)}"
    beam = center_beam_y(beam_front_margin)
    mx, my = M4_CENTER
    acrylic = (
        f"difference() {{ translate([0,0,{SEAT_Z + 0.005}]) cube([500,400,4.99]);"
        f" translate([{mx},{my},{SEAT_Z - 1}]) cylinder(d=4.4,h=7,$fn=48); }}"
    )
    return f"union() {{ {column} {front} {rear} {side} {beam} {acrylic} }}"


def shank(start, axis, length=13):
    rot = {"x": "[0,90,0]", "y": "[-90,0,0]", "z": "[0,0,0]"}[axis]
    return f"translate({list(start)}) rotate({rot}) cylinder(d=6,h={length},$fn=48);"


def nut_vertical_path(center, axis, target_z):
    x, y, z = center
    turn = "rotate([-90,0,0])" if axis == "y" else "rotate([0,90,0]) rotate(90)"
    nut = f"{turn} linear_extrude(5) circle(d={10 / math.cos(math.pi / 6)},$fn=6);"
    return f"hull() {{ translate([{x},{y},{z}]) {nut} translate([{x},{y},{target_z}]) {nut} }}"


def fasteners():
    """All M6 shanks/nut paths and M4 shank/45-deg side-entry nut path."""
    m6_shanks, m6_nuts = [], []
    # Column upper M6 (Z=-11.5, drops in from top Z=-5)
    m6_shanks += [
        shank((COLUMN_SLOT, -2, UPPER_M6_Z), "y", 13),
        shank((-2, COLUMN_SLOT, UPPER_M6_Z), "x", 13),
    ]
    m6_nuts += [
        nut_vertical_path((COLUMN_SLOT, M6_COL_SEAT + 0.005, UPPER_M6_Z), "y", 10),
        nut_vertical_path((M6_COL_SEAT + 0.005, COLUMN_SLOT, UPPER_M6_Z), "x", 10),
    ]
    # Column lower M6 (Z=-35.5, enters from bottom Z=-45)
    m6_shanks += [
        shank((COLUMN_SLOT, -2, LOWER_M6_Z), "y", 13),
        shank((-2, COLUMN_SLOT, LOWER_M6_Z), "x", 13),
    ]
    m6_nuts += [
        nut_vertical_path((COLUMN_SLOT, M6_COL_SEAT + 0.005, LOWER_M6_Z), "y", -60),
        nut_vertical_path((M6_COL_SEAT + 0.005, COLUMN_SLOT, LOWER_M6_Z), "x", -60),
    ]
    # Outer 30cm angles at corner (first slot +/-12, drops in from Z=-7.3)
    for x in [FRONT_SLOTS[0] - 12, FRONT_SLOTS[0] + 12]:
        m6_shanks.append(shank((x, -COL_T, OUTER_SLOT_Z), "y", 14))
        m6_nuts.append(nut_vertical_path((x, 4.605, OUTER_SLOT_Z), "y", 5))
    for y in [SIDE_SLOTS[0] - 12, SIDE_SLOTS[0] + 12]:
        m6_shanks.append(shank((-COL_T, y, OUTER_SLOT_Z), "x", 14))
        m6_nuts.append(nut_vertical_path((4.605, y, OUTER_SLOT_Z), "x", 5))
    # Outer 30cm angle at center beam mount (X=237, 263)
    for x in [237, 263]:
        m6_shanks.append(shank((x, -COL_T, OUTER_SLOT_Z), "y", 14))
        m6_nuts.append(nut_vertical_path((x, 4.605, OUTER_SLOT_Z), "y", 5))
    # Rear outer 30cm angle at rear center beam mount (X=237, 263 from Y=402 along -Y)
    for x in [237, 263]:
        m6_shanks.append(f"translate([{x},400 + {COL_T},{OUTER_SLOT_Z}]) rotate([90,0,0]) cylinder(d=6,h=14,$fn=48);")
        m6_nuts.append(nut_vertical_path((x, 400 - 4.605 - 5.0, OUTER_SLOT_Z), "y", 5))
    # Center cross-beam M6 (front Y=63, 87 and rear Y=313, 337 from X=235 along +X)
    for y in [63, 87, 313, 337]:
        m6_shanks.append(shank((BEAM_X0, y, OUTER_SLOT_Z), "x", 14))
        m6_nuts.append(nut_vertical_path((BEAM_WEB_INNER + 4.605, y, OUTER_SLOT_Z), "x", 5))
    # M4x16 bolt (top at Z=0 down to Z=-16) & M4 nut (AF7x3.2, 45-deg side-entry path)
    mx, my = M4_CENTER
    m4_shank = f"translate([{mx},{my},-16]) cylinder(d=4,h=17,$fn=48);"
    m4_nut = f"rotate([0,0,45]) linear_extrude(3.2) circle(d={7 / math.cos(math.pi / 6)},$fn=6);"
    m4_nut_path = (
        f"hull() {{"
        f" translate([{mx},{my},{M4_SLOT_TOP_Z - 3.2 - 0.01}]) {m4_nut}"
        f" translate([{mx + 25},{my + 25},{M4_SLOT_TOP_Z - 3.2 - 0.01}]) {m4_nut} }}"
    )
    return (
        "union() {" + "".join(m6_shanks) + "}",
        "union() {" + "".join(m6_nuts) + "}",
        m4_shank,
        m4_nut_path,
    )


def assert_no_zero_area(stl, name):
    verts = closed_mesh(stl)
    for i in range(0, len(verts), 3):
        p, q, r = verts[i : i + 3]
        u = (q[0] - p[0], q[1] - p[1], q[2] - p[2])
        w = (r[0] - p[0], r[1] - p[1], r[2] - p[2])
        area2 = (
            (u[1] * w[2] - u[2] * w[1]) ** 2
            + (u[2] * w[0] - u[0] * w[2]) ** 2
            + (u[0] * w[1] - u[1] * w[0]) ** 2
        )
        assert area2 > 1e-12, (name, "zero-area triangle breaks 3MF slicers", p, q, r)
    return verts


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

    for name in ["corner_l", "corner_r", "beam_mount_f", "beam_mount_r"]:
        assert_no_zero_area(stls[name], name)

    corner = use_stl("corner_l", use_corner)
    beam_mount = use_stl("beam_mount_f", use_beam_mount)
    beam_mount_rear = use_stl("beam_mount_r", use_beam_mount_rear)

    # Print and use bounding boxes
    near(bounds(closed_mesh(stls["corner_l"])), (-COL_T, 149, -COL_T, 99, 0, SEAT_Z - CORNER_BOTTOM_Z))
    near(bounds(closed_mesh(corner)), (-COL_T, 149, -COL_T, 99, CORNER_BOTTOM_Z, SEAT_Z))
    near(bounds(closed_mesh(stls["beam_mount_f"])), (-25, 25, 0, 99, 0, SEAT_Z - BEAM_BOTTOM_Z))
    near(bounds(closed_mesh(beam_mount)), (225, 275, 0, 99, BEAM_BOTTOM_Z, SEAT_Z))

    # Support-free check: only intentional short bridges
    # Corner (Z_print = Z + 45):
    #   lower col M6 pass=12.7, nut=14.7; outer angle M6 pass=25.8;
    #   upper col M6 pass=36.7; M4 slot top=36.0, bridge1=36.2, bridge2=36.4
    expected_corner_bridges = {12.7, 14.7, 25.8, 36.0, 36.2, 36.4, 36.7}
    assert overhangs(stls["corner_l"]) == expected_corner_bridges, (
        overhangs(stls["corner_l"]),
        expected_corner_bridges,
    )
    # Beam mount (Z_print = Z + 35): only outer/center M6 pass ceilings at Z_print = 15.8
    expected_beam_bridges = {15.8}
    assert overhangs(stls["beam_mount_f"]) == expected_beam_bridges, (
        overhangs(stls["beam_mount_f"]),
        expected_beam_bridges,
    )

    # Acrylic seat plane (Z=-5.1): corner boss + gap arms flush at Z=-5, 30cm angle arms recessed to -7.3
    seat_sec = section(corner, work, "z", SEAT_Z - 0.1)
    outline = loop_at(seat_sec, (-COL_T, 101.3, -COL_T, 51.3))
    mx, my = M4_CENTER
    r11_arc = [(x, y) for x, y in outline if 23.5 < x < 25.8 and 23.5 < y < 25.8]
    assert len(r11_arc) > 5, "boss R11 arc is missing"
    assert all(abs(math.hypot(x - mx, y - my) - BOSS_R) < 0.03 for x, y in r11_arc)
    for cx, cy, select in [
        (FILLET_CX, FILLET_CY, lambda x, y: 26.2 < x < FILLET_CX - 0.1 and 20.05 < y < 23.2),
        (FILLET_CY, FILLET_CX, lambda x, y: 20.05 < x < 23.2 and 26.2 < y < FILLET_CX - 0.1),
    ]:
        arc = [(x, y) for x, y in outline if select(x, y)]
        assert len(arc) > 5, ("boss-to-arm R8 fillet arc is missing", cx, cy)
        assert all(abs(math.hypot(x - cx, y - cy) - FILLET_R) < 0.03 for x, y in arc)
    # M4 pass-through hole at (17, 17) on seat
    loop_at(seat_sec, (mx - 2.2, mx + 2.2, my - 2.2, my + 2.2))

    # Bottom face (Z=-44.9): flat footprint + 2 lower column M6 nut channels only (M4 blind)
    bottom_sec = section(corner, work, "z", CORNER_BOTTOM_Z + 0.1)
    assert len(bottom_sec) == 3, len(bottom_sec)
    loop_at(bottom_sec, (-COL_T, 149, -COL_T, 99))
    r_m6_nut = hex_r(10.4)
    loop_at(bottom_sec, (COLUMN_SLOT - r_m6_nut, COLUMN_SLOT + r_m6_nut, M6_COL_SEAT, M6_COL_SEAT + 5.4))
    loop_at(bottom_sec, (M6_COL_SEAT, M6_COL_SEAT + 5.4, COLUMN_SLOT - r_m6_nut, COLUMN_SLOT + r_m6_nut))

    # M4 side-entry nut slot (Z=-10.8) & two-layer counterbore bridge orientation (Z=-8.9, -8.7)
    m4_slot_sec = section(corner, work, "z", -10.8)
    assert not inside(m4_slot_sec, (mx, my))
    assert not inside(m4_slot_sec, (mx + 7.5, my + 7.5)), "M4 side-entry slot not open inward"
    assert inside(m4_slot_sec, (mx - 4.5, my - 4.5)), "M4 slot breached corner inner wall"
    # Bridge layer 1 (Z=-8.9): slit runs across slot walls (v=+/-3.7, (-1,+1)/sqrt(2)), solid at u=+/-3.0 ((+1,+1)/sqrt(2))
    b1_sec = section(corner, work, "z", -8.9)
    d_slot = 3.0 / math.sqrt(2)
    assert inside(b1_sec, (mx + d_slot, my + d_slot)), "M4 bridge layer 1 missing solid bridge over open slot side"
    assert inside(b1_sec, (mx - d_slot, my - d_slot)), "M4 bridge layer 1 missing solid bridge on inner hex side"
    assert not inside(b1_sec, (mx - d_slot, my + d_slot)) and not inside(b1_sec, (mx + d_slot, my - d_slot)), "M4 bridge layer 1 slit misoriented"
    # Bridge layer 2 (Z=-8.7): 4.4x4.4 square centered at (17, 17), solid at all 4 (+/-3.0) axial points
    b2_sec = section(corner, work, "z", -8.7)
    assert not inside(b2_sec, (mx, my))
    for sx, sy in [(1, 1), (-1, -1), (-1, 1), (1, -1)]:
        assert inside(b2_sec, (mx + sx * d_slot, my + sy * d_slot)), ("M4 bridge layer 2 open outside 4.4 mm square", sx, sy)
    loop_at(section(corner, work, "z", -15.0), (mx - 2.2, mx + 2.2, my - 2.2, my + 2.2))
    assert inside(section(corner, work, "z", -20.0), (mx, my)), "M4 tip relief should be blind"

    # Perpendicular column M6 dividers and M4 separation
    for z in [UPPER_M6_Z, LOWER_M6_Z]:
        sec_z = section(corner, work, "z", z)
        assert inside(sec_z, (9.1, 9.1)), ("perpendicular M6 nut channels broke through", z)
        assert inside(sec_z, (11.6, 11.6)), ("perpendicular M6 tip reliefs broke through", z)
        assert inside(sec_z, (15.7, 12.0)) and inside(sec_z, (12.0, 15.7)), ("M6 tip back wall breached", z)

    # Arm cross-sections: column notch (24), flush gap (60/45), Gamma 30cm angle zone (120/90)
    for axis, gap, inner in [("x", 60, 120), ("y", 45, 90)]:
        col_sec = section(corner, work, axis, 24)
        assert not inside(col_sec, (-1.0, -25.0)) and inside(col_sec, (1.0, -25.0))
        loop_at(section(corner, work, axis, gap), (-COL_T, 20, CORNER_BOTTOM_Z, SEAT_Z))
        arm = section(corner, work, axis, inner)
        loop_at(arm, (0, 20, CORNER_BOTTOM_Z, FLANGE_CLEAR_Z))
        # 1 mm 45-deg inner bend relief at (0, -7.3)
        assert not inside(arm, (0.3, -7.6)) and inside(arm, (0.5, -8.1)) and inside(arm, (1.1, -7.5))

    # Column dual M6 holes and nut channels (upper opens up, lower opens down, solid divider between)
    for axis in ["y", "x"]:
        loops_pass = section(corner, work, axis, 1.0)
        for z in [UPPER_M6_Z, LOWER_M6_Z]:
            loop_at(loops_pass, (COLUMN_SLOT - hex_r(6.4), COLUMN_SLOT + hex_r(6.4), z - 3.2, z + 3.2))
        loops_nut = section(corner, work, axis, M6_COL_SEAT + 2.7)
        empty_rect(loops_nut, (COLUMN_SLOT - 5.19, COLUMN_SLOT + 5.19, UPPER_M6_Z, SEAT_Z + 0.01))
        assert inside(loops_nut, (COLUMN_SLOT, -23.5)), "divider between upper and lower column M6 breached"
        empty_rect(loops_nut, (COLUMN_SLOT - 5.19, COLUMN_SLOT + 5.19, CORNER_BOTTOM_Z - 0.01, LOWER_M6_Z))

    # Outer 30cm angle M6 holes and top-entry nut channels on corner
    for axis, slots in [("y", FRONT_SLOTS), ("x", SIDE_SLOTS)]:
        loops = section(corner, work, axis, 2.0)
        for c in [slots[0] - 12, slots[0] + 12]:
            loop_at(loops, (c - hex_r(6.4), c + hex_r(6.4), OUTER_SLOT_Z - 3.2, OUTER_SLOT_Z + 3.2))
        loops = section(corner, work, axis, 7.3)
        for c in [slots[0] - 12, slots[0] + 12]:
            empty_rect(loops, (c - 5.19, c + 5.19, OUTER_SLOT_Z, FLANGE_CLEAR_Z + 0.01))

    # Center beam mount sections: base (Z=-35..-7.3), acrylic bridge neck (Z=-35..-5), beam arm (Z=-35..-7.3)
    bm_top = section(beam_mount, work, "z", SEAT_Z - 0.1)
    assert inside(bm_top, (250.0, 40.0)), "beam mount gap bridge missing at acrylic seat Z=-5"
    assert not inside(bm_top, (250.0, 15.0)), "beam mount base collides with front angle top flange"
    assert not inside(bm_top, (245.0, 75.0)), "beam mount arm collides with center beam top flange"
    bm_base_sec = section(beam_mount, work, "x", 250.0)
    assert not inside(bm_base_sec, (0.3, -7.6)) and inside(bm_base_sec, (1.1, -7.5))
    bm_arm_sec = section(beam_mount, work, "y", 75.0)
    loop_at(bm_arm_sec, (BEAM_WEB_INNER, BEAM_X1, BEAM_BOTTOM_Z, FLANGE_CLEAR_Z))
    assert not inside(bm_arm_sec, (BEAM_WEB_INNER + 0.3, -7.6)) and inside(bm_arm_sec, (BEAM_WEB_INNER + 1.1, -7.5))
    # Beam mount M6 holes and drop-in nut channels
    bm_front_pass = section(beam_mount, work, "y", 2.0)
    for x in [237, 263]:
        loop_at(bm_front_pass, (x - hex_r(6.4), x + hex_r(6.4), OUTER_SLOT_Z - 3.2, OUTER_SLOT_Z + 3.2))
    bm_front_nut = section(beam_mount, work, "y", 7.3)
    for x in [237, 263]:
        empty_rect(bm_front_nut, (x - 5.19, x + 5.19, OUTER_SLOT_Z, FLANGE_CLEAR_Z + 0.01))
    bm_side_pass = section(beam_mount, work, "x", BEAM_WEB_INNER + 2.0)
    for y in [63, 87]:
        loop_at(bm_side_pass, (y - hex_r(6.4), y + hex_r(6.4), OUTER_SLOT_Z - 3.2, OUTER_SLOT_Z + 3.2))
    bm_side_nut = section(beam_mount, work, "x", BEAM_WEB_INNER + 7.3)
    for y in [63, 87]:
        empty_rect(bm_side_nut, (y - 5.19, y + 5.19, OUTER_SLOT_Z, FLANGE_CLEAR_Z + 0.01))

    # Full 3D collision checks: top tier (col Z<=0) and mid tier (col continues upward to Z=+50)
    m6_shanks, m6_nuts, m4_shank, m4_nut_path = fasteners()
    all_shanks = f"union() {{ {m6_shanks} {m4_shank} }}"
    all_nuts = f"union() {{ {m6_nuts} {m4_nut_path} }}"
    for col_top_z, beam_margin in [(0.0, 7.7), (50.0, 7.3)]:
        env = environment(col_top_z, beam_margin)
        no_collision(f'import("{corner}");', env + all_shanks + all_nuts)
        no_collision(f'import("{beam_mount}");', env + all_shanks + all_nuts)
        no_collision(f'import("{beam_mount_rear}");', env + all_shanks + all_nuts)
        no_collision(all_shanks, env)
    no_collision(f'import("{corner}");', f'import("{beam_mount}");')
    no_collision(m4_nut_path, m6_shanks + m6_nuts)
    for z in [UPPER_M6_Z, LOWER_M6_Z]:
        nut_y = f"translate([{COLUMN_SLOT},{M6_COL_SEAT + 0.4},{z}]) rotate([-90,0,0]) linear_extrude(5) circle(d={10 / math.cos(math.pi / 6)},$fn=6);"
        nut_x = f"translate([{M6_COL_SEAT + 0.4},{COLUMN_SLOT},{z}]) rotate([0,90,0]) rotate(90) linear_extrude(5) circle(d={10 / math.cos(math.pi / 6)},$fn=6);"
        no_collision(nut_y, nut_x)

    # Mirror symmetry checks: corner_r == mirror_x(corner_l), beam_mount_r == mirror_y(beam_mount_f)
    for name, ref, mirror_vec, zs in [
        ("corner_r", "corner_l", "[1,0,0]", [1, 10, 22, 34, 39]),
        ("beam_mount_r", "beam_mount_f", "[0,1,0]", [1, 12, 22, 29]),
    ]:
        mirrored = work / f"{name}-mirror.scad"
        mirrored.write_text(f'mirror({mirror_vec}) import("{stls[name]}");\n')
        mirror_stl = work / f"{name}-mirror.stl"
        render(mirrored, mirror_stl, binary=True)
        near(bounds(closed_mesh(mirror_stl)), bounds(closed_mesh(stls[ref])))
        for z in zs:
            a = sorted(bounds(p) for p in section(mirror_stl, work, "z", z))
            b = sorted(bounds(p) for p in section(stls[ref], work, "z", z))
            assert len(a) == len(b) and all(
                abs(u - v) < 0.03 for p, q in zip(a, b) for u, v in zip(p, q)
            ), (name, z)

    # Assembly primary / secondary separation
    near(
        bounds(read_vertices(stls["asm_primary"])),
        (-COL_T, 500 + COL_T, -COL_T, 400 + COL_T, CORNER_BOTTOM_Z, SEAT_Z),
    )
    sec_b = bounds(read_vertices(stls["asm_secondary"]))
    near((sec_b[0], sec_b[1], sec_b[2], sec_b[3], sec_b[5]), (-COL_T, 500 + COL_T, -COL_T, 400 + COL_T, 0.0))
    no_collision(f'import("{stls["asm_primary"]}");', f'import("{stls["asm_secondary"]}");')


with tempfile.TemporaryDirectory(prefix="top-shelf-frame-") as temp:
    work = Path(temp)
    names = ["corner_l", "corner_r", "beam_mount_f", "beam_mount_r", "assembly"]
    for name in names:
        assert (DIR / f"{name}.scad").is_file(), f"{name}.scad is missing"
    stls = {name: work / f"{name}.stl" for name in names[:-1]}
    stls["asm_primary"] = work / "asm_primary.stl"
    stls["asm_secondary"] = work / "asm_secondary.stl"
    render_many([
        *[(DIR / f"{name}.scad", stls[name], ()) for name in names[:-1]],
        (DIR / "assembly.scad", stls["asm_primary"], ('scad_live_material="primary"',)),
        (DIR / "assembly.scad", stls["asm_secondary"], ('scad_live_material="secondary"',)),
    ])
    check(work, stls)
print("top shelf frame: flush -2mm Gamma-angle corner/center-beam kit, dual-M6 lock, M4 side-slot & assembly passed")
