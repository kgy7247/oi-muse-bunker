"""Builds the four sample .glb models for 「시골 휴게소 힐링 타이쿤」.

Convention while authoring: the model faces -Z, then `mirror_z()` flips it so the
finished asset faces +Z (the direction the agreed camera rig at yaw -35° sees).

Run:  python3 tools/build_models.py
Out:  assets/models/{reststop_main,snack_stall,car_sedan,parking_tile}.glb
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from glb_builder import ModelBuilder, rgba, mix, shift, rot_matrix  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "models")
TILE = 2.0

# ------------------------------------------------------------------ palette --
WOOD_DECK = "#a5724a"
WOOD_LIGHT = "#c08b58"
WOOD_MID = "#95613a"
WOOD_DARK = "#6f4a2b"
WOOD_DEEP = "#4e3320"
PLASTER = "#efdfc0"
PLASTER_SH = "#e2cfab"
CREAM = "#f6e7c6"
STONE = "#8d8677"
ROOF_A = "#8d6146"
ROOF_B = "#9d7153"
ROOF_C = "#74503a"
ROOF_D = "#a97c5a"
RIDGE = "#4f3527"
WARM_HI = "#ffd79b"
GREEN_A = "#4f7a3a"
GREEN_B = "#3d6130"
FLOWER_R = "#d9624a"
FLOWER_Y = "#e3b23c"
LANTERN = "#ffc07a"
ASPHALT = "#4a4b52"
LINE = "#ece5d6"
STOP_Y = "#efc02c"
STOP_K = "#2b2b2d"
RED_AWN = "#c14a30"
CREAM_AWN = "#f0e0be"
GLASS_DARK = "#2b3b4f"
INK = "#3a2a1c"


# ------------------------------------------------------------------ helpers --
def _window_z(b: ModelBuilder, cx: float, cy: float, z: float, w: float, h: float,
              outward: float, frame=WOOD_DARK, sill=True, mullions=True) -> None:
    """Window on a ±Z wall. `z` is the wall surface, `outward` = -1 for -Z walls."""
    b.box((cx, cy, z + outward * 0.012), (w, h, 0.03), WARM_HI, mat="emissive_window")
    zf = z + outward * 0.055
    b.box((cx, cy + h / 2 + 0.055, zf), (w + 0.22, 0.11, 0.11), frame, mat="wood")
    b.box((cx, cy - h / 2 - 0.055, zf), (w + 0.22, 0.11, 0.11), frame, mat="wood")
    b.box((cx - w / 2 - 0.055, cy, zf), (0.11, h, 0.11), frame, mat="wood")
    b.box((cx + w / 2 + 0.055, cy, zf), (0.11, h, 0.11), frame, mat="wood")
    if mullions:
        b.box((cx, cy, z + outward * 0.035), (0.055, h, 0.05), frame, mat="wood")
        b.box((cx, cy + 0.06, z + outward * 0.035), (w, 0.055, 0.05), frame, mat="wood")
    if sill:
        b.box((cx, cy - h / 2 - 0.13, z + outward * 0.09), (w + 0.38, 0.08, 0.30), WOOD_MID, mat="wood")


def _window_x(b: ModelBuilder, x: float, cy: float, cz: float, w: float, h: float,
              outward: float, frame=WOOD_DARK) -> None:
    """Window on a ±X wall; `w` runs along Z."""
    b.box((x + outward * 0.012, cy, cz), (0.03, h, w), WARM_HI, mat="emissive_window")
    xf = x + outward * 0.055
    b.box((xf, cy + h / 2 + 0.055, cz), (0.11, 0.11, w + 0.22), frame, mat="wood")
    b.box((xf, cy - h / 2 - 0.055, cz), (0.11, 0.11, w + 0.22), frame, mat="wood")
    b.box((xf, cy, cz - w / 2 - 0.055), (0.11, h, 0.11), frame, mat="wood")
    b.box((xf, cy, cz + w / 2 + 0.055), (0.11, h, 0.11), frame, mat="wood")
    b.box((x + outward * 0.035, cy, cz), (0.05, h, 0.055), frame, mat="wood")


# ==================================================================== MAIN ===
def build_reststop_main() -> ModelBuilder:
    b = ModelBuilder("reststop_main")
    WALL_TOP = 2.66
    WALL_BASE = 0.09

    # --- footing, deck, plank seams ---------------------------------------
    b.box((0, 0.02, 0), (7.9, 0.04, 5.9), STONE, mat="surface")
    b.box((0, 0.065, 0), (7.7, 0.05, 5.7), WOOD_DECK, mat="wood")
    for i in range(13):
        x = -3.3 + i * 0.55
        b.plate((x, 0.092, 0), (0.035, 0.004, 5.55), shift(rgba(WOOD_DECK), 0.80))

    # --- warm interior floor (glows out of the doorway) -------------------
    b.box((0, 0.14, 0.2), (6.4, 0.02, 4.3), WARM_HI, mat="emissive_window")

    # --- walls: plaster infill --------------------------------------------
    wh = WALL_TOP - WALL_BASE
    wy = WALL_BASE + wh / 2
    b.box((0, wy, 2.42), (7.0, wh, 0.18), PLASTER, mat="surface")            # back
    b.box((-3.41, wy, 0), (0.18, wh, 5.0), PLASTER, mat="surface")           # left
    b.box((3.41, wy, 0), (0.18, wh, 5.0), PLASTER, mat="surface")            # right
    b.box((-2.25, wy, -2.42), (2.5, wh, 0.18), PLASTER, mat="surface")       # front L
    b.box((2.25, wy, -2.42), (2.5, wh, 0.18), PLASTER, mat="surface")        # front R
    b.box((0, 2.42, -2.42), (2.0, 0.48, 0.18), PLASTER, mat="surface")       # lintel

    # --- timber frame over the plaster ------------------------------------
    # wainscot (wood lower band)
    b.box((0, 0.33, -2.44), (7.05, 0.40, 0.24), WOOD_MID, mat="wood")
    b.box((0, 0.33, 2.44), (7.05, 0.40, 0.24), WOOD_MID, mat="wood")
    b.box((-3.43, 0.33, 0), (0.24, 0.40, 5.06), WOOD_MID, mat="wood")
    b.box((3.43, 0.33, 0), (0.24, 0.40, 5.06), WOOD_MID, mat="wood")
    # top plate band + corner posts
    b.box((0, 2.50, 0), (7.10, 0.22, 5.10), WOOD_MID, mat="wood")
    for (px, pz) in ((-3.50, -2.51), (3.50, -2.51), (-3.50, 2.51), (3.50, 2.51)):
        b.box((px, 1.38, pz), (0.30, 2.58, 0.30), WOOD_DARK, mat="wood")
    # vertical studs on the front + side walls
    for x in (-1.62, 1.62):
        b.box((x, 1.42, -2.45), (0.13, 2.20, 0.22), WOOD_DARK, mat="wood")
    for z in (-2.05, 0.0, 2.05):
        for sx in (-3.44, 3.44):
            b.box((sx, 1.42, z), (0.22, 2.20, 0.13), WOOD_DARK, mat="wood")
    # dark eave-shadow board under the roof line
    b.box((0, 2.63, 0), (7.14, 0.10, 5.14), WOOD_DEEP, mat="wood")

    # --- windows ----------------------------------------------------------
    for wx in (-2.42, 2.42):
        _window_z(b, wx, 1.58, -2.51, 1.30, 0.92, -1)
    _window_z(b, 0.0, 1.62, 2.51, 1.05, 0.78, 1, sill=False)
    for wz in (-1.30, 1.30):
        _window_x(b, -3.50, 1.58, wz, 1.10, 0.90, -1)
        _window_x(b, 3.50, 1.58, wz, 1.10, 0.90, 1)

    # --- doorway ----------------------------------------------------------
    b.box((0, 1.10, -2.38), (1.44, 1.84, 0.03), "#33251a", mat="wood")         # door reveal (inside)
    b.box((0, 1.06, -2.478), (1.26, 1.74, 0.02), WARM_HI, mat="emissive_window")  # lit interior
    b.box((0, 0.20, -2.474), (1.30, 0.18, 0.10), WOOD_DEEP, mat="wood")         # threshold
    for sx in (-0.80, 0.80):
        b.box((sx, 1.12, -2.47), (0.14, 1.90, 0.18), WOOD_DARK, mat="wood")
    b.box((0, 2.12, -2.47), (1.74, 0.14, 0.18), WOOD_DARK, mat="wood")
    # noren strips over the entrance
    for i in range(4):
        b.box((-0.54 + i * 0.36, 1.86, -2.53), (0.31, 0.32, 0.04), CREAM, mat="surface")

    # --- entrance steps ---------------------------------------------------
    b.box((0, 0.03, -2.93), (2.55, 0.06, 0.18), STONE, mat="surface")
    b.box((0, 0.08, -2.80), (2.35, 0.16, 0.28), WOOD_MID, mat="wood")
    b.box((0, 0.15, -2.67), (2.10, 0.30, 0.16), WOOD_LIGHT, mat="wood")

    # --- roof: 7 stepped tile courses (voxel hip roof) ---------------------
    base_y, step_y = 2.68, 0.22
    x0, z0 = 8.0, 6.0
    courses = 7
    for i in range(courses):
        y = base_y + i * step_y
        sx = x0 - i * 0.32
        sz = z0 - i * 0.78
        n = max(3, int(round(sx / 0.56)))
        w = sx / n
        for j in range(n):
            x = -sx / 2 + w / 2 + j * w
            tone_f = 0.93 + 0.07 * ((j * 5 + i * 3) % 3)
            col = shift(rgba(ROOF_A if i % 2 == 0 else ROOF_B), tone_f)
            b.plate((x, y + 0.075, 0), (w * 0.965, 0.15, sz), col)
        # crisp tile-course lip (front and back) so the rows read as tiled steps
        for lz in (-sz / 2 + 0.06, sz / 2 - 0.06):
            b.plate((0, y + 0.055, lz), (sx * 0.985, 0.05, 0.10), shift(rgba(ROOF_D), 1.02))
        if i == 0:
            # eave board + rafter ends
            b.box((0, y + 0.02, -sz / 2 - 0.01), (sx + 0.04, 0.24, 0.06), WOOD_DARK, mat="wood")
            b.box((0, y + 0.02, sz / 2 + 0.01), (sx + 0.04, 0.24, 0.06), WOOD_DARK, mat="wood")
            b.box((-sx / 2 - 0.01, y + 0.02, 0), (0.06, 0.24, sz + 0.04), WOOD_DARK, mat="wood")
            b.box((sx / 2 + 0.01, y + 0.02, 0), (0.06, 0.24, sz + 0.04), WOOD_DARK, mat="wood")
            for k in range(11):
                rx = -3.5 + k * 0.7
                for rz in (-sz / 2 - 0.03, sz / 2 + 0.03):
                    b.box((rx, y - 0.04, rz), (0.10, 0.12, 0.30), WOOD_MID, mat="wood")
    # ridge
    b.plate((0, base_y + courses * step_y + 0.02, 0), (5.7, 0.20, 1.70), ROOF_D)
    b.box((0, base_y + courses * step_y + 0.20, 0), (5.3, 0.24, 0.38), shift(rgba(ROOF_C), 1.05), mat="surface")
    b.plate((0, base_y + courses * step_y + 0.325, 0), (5.36, 0.05, 0.44), shift(rgba(ROOF_D), 1.10))
    for sx in (-2.55, 2.55):
        b.box((sx, base_y + courses * step_y + 0.16, 0), (0.26, 0.26, 0.62), ROOF_C, mat="surface")
    # chimney on the back slope
    b.box((1.95, 3.34, 1.72), (0.36, 0.66, 0.36), STONE, mat="surface")
    b.box((1.95, 3.70, 1.72), (0.46, 0.09, 0.46), ROOF_C, mat="surface")

    # --- signboard above the entrance -------------------------------------
    for sx in (-1.30, 1.30):
        b.box((sx, 3.03, -2.74), (0.17, 0.80, 0.17), WOOD_DARK, mat="wood")
    b.box((0, 3.40, -2.80), (3.30, 0.80, 0.18), WOOD_DARK, mat="wood")   # frame
    b.box((0, 3.40, -2.905), (2.98, 0.52, 0.05), CREAM, mat="surface")   # sign face
    for sx in (-1.10, 0.0, 1.10):
        b.box((sx, 2.995, -2.86), (0.34, 0.05, 0.05), LANTERN, mat="emissive_warm")
    # brush-stroke "글자"
    for i, bx in enumerate((-0.98, -0.42, 0.14, 0.70)):
        b.box((bx, 3.44, -2.935), (0.34, 0.09, 0.02), INK, mat="surface")
        b.box((bx - 0.02, 3.36, -2.935), (0.26, 0.07, 0.02), INK, mat="surface")
        b.box((bx + 0.03, 3.30, -2.935), (0.16, 0.06, 0.02), INK, mat="surface")
    for sx in (-1.42, 1.42):
        b.sphere((sx, 3.84, -2.86), 0.075, WARM_HI, mat="emissive_warm", seg=6, rings=3)

    # --- eave bulb strings -------------------------------------------------
    for i in range(18):
        b.sphere((-3.55 + i * 0.418, 2.52, -2.90), 0.072, WARM_HI, mat="emissive_warm", seg=6, rings=3)
    for sx in (-3.92, 3.92):
        for i in range(11):
            b.sphere((sx, 2.52, -2.1 + i * 0.42), 0.072, WARM_HI, mat="emissive_warm", seg=6, rings=3)

    # --- flower boxes, bench, crates, lanterns -----------------------------
    for wx in (-2.42, 2.42):
        b.box((wx, 0.99, -2.62), (1.46, 0.22, 0.26), WOOD_MID, mat="wood")
        for i in range(5):
            fx = wx - 0.58 + i * 0.29
            b.box((fx, 1.15, -2.62), (0.20, 0.15, 0.19), GREEN_A if i % 2 else GREEN_B, mat="surface")
            b.box((fx, 1.25, -2.62), (0.10, 0.08, 0.10), FLOWER_R if i % 3 else FLOWER_Y, mat="surface")
    b.box((2.95, 0.52, -2.80), (1.05, 0.10, 0.36), WOOD_LIGHT, mat="wood")
    for sx in (2.55, 3.35):
        b.box((sx, 0.31, -2.80), (0.10, 0.42, 0.32), WOOD_DARK, mat="wood")
    b.box((2.95, 0.76, -2.94), (1.05, 0.30, 0.06), WOOD_DARK, mat="wood")
    for i, (cx, cz, s, rot) in enumerate([(-3.96, 2.10, 0.50, 8), (-3.52, 1.58, 0.38, -12)]):
        b.box((cx, 0.09 + s / 2, cz), (s, s, s), WOOD_MID, mat="wood", rot=rot_matrix(0, rot, 0))
    for sx in (-1.02, 1.02):
        b.box((sx, 1.98, -2.58), (0.13, 0.22, 0.15), WOOD_DARK, mat="wood")
        b.box((sx, 1.83, -2.63), (0.17, 0.17, 0.17), LANTERN, mat="emissive_warm")

    b.mirror_z()
    b.normalize((8.0, None, 6.0))
    return b


# ============================================================= SNACK STALL ===
def build_snack_stall() -> ModelBuilder:
    """Authored facing +Z: counter in front, goods shelf right behind it, and a
    striped canopy over the rear only, so nothing hangs between the 40-degree
    camera and the counter."""
    b = ModelBuilder("snack_stall", front="+Z")

    # deck
    b.box((0, 0.03, 0), (3.9, 0.06, 3.9), WOOD_DECK, mat="wood")
    for i in range(8):
        b.plate((-1.75 + i * 0.5, 0.062, 0), (0.035, 0.004, 3.8), shift(rgba(WOOD_DECK), 0.80))

    # counter (customers stand on the +Z side)
    b.box((0, 0.50, 0.40), (3.00, 0.88, 0.90), WOOD_MID, mat="wood")
    for i in range(8):
        b.plate((-1.31 + i * 0.374, 0.50, 0.87), (0.32, 0.84, 0.05),
                shift(rgba(WOOD_MID), 0.90 + 0.07 * (i % 3)))
    b.box((0, 0.98, 0.40), (3.18, 0.10, 1.02), WOOD_LIGHT, mat="wood")
    b.box((0, 0.12, 0.40), (3.04, 0.12, 0.94), WOOD_DARK, mat="wood")

    # back wall + goods shelf in front of it (both stay visible)
    b.box((0, 1.00, -1.72), (3.40, 2.00, 0.18), WOOD_MID, mat="wood")
    b.box((0, 0.62, -0.80), (3.06, 1.12, 0.36), WOOD_MID, mat="wood")     # shelf block
    for sy in (1.05, 1.44):
        b.box((0, sy, -0.80), (3.10, 0.06, 0.42), WOOD_LIGHT, mat="wood")
    goods = ["#d0512f", "#3f6fa8", "#e0b23a", "#4f8a45", "#b34d7a", "#e8e2d2"]
    for row, sy in enumerate((1.08, 1.47)):
        for i in range(8):
            gx = -1.30 + i * 0.372
            gw = 0.19 + 0.06 * ((i + row) % 2)
            gh = 0.16 + 0.05 * ((i * 3 + row) % 2)
            b.box((gx, sy + gh / 2, -0.82), (gw, gh, 0.30), goods[(i + row * 2) % len(goods)], mat="surface")

    # noodle pots on the counter
    for px, pr, ph in ((-1.05, 0.30, 0.26), (-0.40, 0.23, 0.19)):
        b.cylinder((px, 1.03 + ph / 2, 0.36), pr, ph, "#8f9296", mat="metal", axis="y", seg=12)
        b.cylinder((px, 1.03 + ph + 0.02, 0.36), pr * 1.03, 0.05, "#b6b8ba", mat="metal", axis="y", seg=12)
        b.sphere((px, 1.03 + ph + 0.10, 0.36), 0.05, "#cfd2d4", mat="metal", seg=6, rings=3)
    for (sx, sy, ss) in ((-1.05, 1.52, 0.13), (-0.95, 1.68, 0.09), (-0.40, 1.44, 0.11)):
        b.box((sx, sy, 0.36), (ss, ss, ss), "#ece7dd", mat="surface")

    # glass display case + chalkboard on the counter
    b.box((0.95, 1.28, 0.36), (0.88, 0.46, 0.58), GLASS_DARK, mat="glass")
    b.box((0.95, 1.04, 0.36), (0.94, 0.08, 0.64), WOOD_LIGHT, mat="wood")
    for i, gx in enumerate((0.75, 0.95, 1.15)):
        b.box((gx, 1.12, 0.36), (0.15, 0.10, 0.19), ["#e8b64a", "#d06a3a", "#efe6cf"][i], mat="surface")
    b.box((1.62, 1.17, 0.70), (0.30, 0.30, 0.05), INK, mat="wood", rot=rot_matrix(-16, 0, 0))
    b.box((1.62, 1.18, 0.74), (0.21, 0.20, 0.02), "#e6dfcf", mat="surface", rot=rot_matrix(-16, 0, 0))

    # canopy posts, all behind the counter
    for sx in (-1.92, 1.92):
        b.box((sx, 1.02, -0.92), (0.13, 2.04, 0.13), WOOD_DARK, mat="wood")
        b.box((sx, 1.14, -1.66), (0.13, 2.28, 0.13), WOOD_DARK, mat="wood")
    b.box((0, 2.05, -0.92), (3.94, 0.10, 0.12), WOOD_DARK, mat="wood")

    # striped canopy over the rear, rising towards the back wall
    n_stripes = 12
    sw = 4.0 / n_stripes
    y_near, y_far = 2.04, 2.26
    z_near, z_far = -0.92, -1.86
    tilt = math.degrees(math.atan2(y_far - y_near, y_near - y_far)) * 0 + \
        math.degrees(math.atan2(y_far - y_near, -1)) * 0  # placeholder, set below
    tilt = math.degrees(math.atan2(y_far - y_near, z_far - z_near)) * -1
    length = math.hypot(y_far - y_near, z_far - z_near)
    for i in range(n_stripes):
        x = -2.0 + sw / 2 + i * sw
        col = RED_AWN if i % 2 == 0 else CREAM_AWN
        b.box((x, (y_near + y_far) / 2 - 0.02, (z_near + z_far) / 2),
              (sw * 1.02, 0.06, length), col, mat="surface", rot=rot_matrix(tilt, 0, 0))
    # valance on the canopy's front edge (above the goods shelf)
    for i in range(n_stripes):
        x = -2.0 + sw / 2 + i * sw
        col = RED_AWN if i % 2 == 0 else CREAM_AWN
        b.box((x, 1.93, -0.90), (sw * 1.02, 0.20, 0.05), col, mat="surface")
        b.box((x, 1.81, -0.90), (sw * 0.60, 0.09, 0.05), col, mat="surface")

    # shop sign above the canopy on the back wall
    b.box((0, 2.62, -1.62), (2.70, 0.54, 0.10), WOOD_DARK, mat="wood")
    b.box((0, 2.62, -1.555), (2.44, 0.36, 0.04), CREAM, mat="surface")
    for bx in (-0.66, -0.22, 0.22, 0.66):
        b.box((bx, 2.64, -1.53), (0.28, 0.06, 0.02), INK, mat="surface")
        b.box((bx, 2.58, -1.53), (0.19, 0.05, 0.02), INK, mat="surface")

    # bulbs under the canopy edge + lanterns on the canopy posts
    for i in range(10):
        b.sphere((-1.80 + i * 0.40, 1.90, -0.86), 0.065, WARM_HI, mat="emissive_warm", seg=6, rings=3)
    for sx in (-1.92, 1.92):
        b.box((sx, 1.72, -0.78), (0.10, 0.16, 0.14), WOOD_DARK, mat="wood")
        b.box((sx, 1.60, -0.74), (0.14, 0.14, 0.14), LANTERN, mat="emissive_warm")

    # customer side: A-frame menu board, crate, barrel
    b.box((1.28, 0.42, 1.44), (0.62, 0.78, 0.06), "#3a2a1d", mat="wood", rot=rot_matrix(12, 0, 0))
    b.box((1.28, 0.44, 1.39), (0.50, 0.60, 0.02), CREAM, mat="surface", rot=rot_matrix(12, 0, 0))
    b.box((-1.62, 0.29, 1.32), (0.42, 0.42, 0.42), WOOD_MID, mat="wood", rot=rot_matrix(0, 18, 0))
    b.cylinder((1.66, 0.26, -1.20), 0.24, 0.52, WOOD_DARK, mat="wood", axis="y", seg=10)

    b.normalize((4.0, None, 4.0))
    return b


# ==================================================================== CAR ====
def build_car_sedan() -> ModelBuilder:
    b = ModelBuilder("car_sedan")
    BODY = "#ece9e2"
    TRIM = "#c8c3b8"
    DARK = "#3a3b3f"
    GLASS = GLASS_DARK

    # wheels: tire + inset hub (hub stands 1 cm proud of the tyre wall)
    for sx in (-0.72, 0.72):
        for sz in (-1.05, 1.05):
            b.cylinder((sx, 0.26, sz), 0.26, 0.16, "#2a2a2d", mat="surface", axis="x", seg=14)
            b.cylinder((sx + (0.006 if sx > 0 else -0.006), 0.26, sz), 0.135, 0.17, "#adafb1",
                       mat="metal", axis="x", seg=12)
            b.cylinder((sx + (0.010 if sx > 0 else -0.010), 0.26, sz), 0.055, 0.16, "#7d7f82",
                       mat="metal", axis="x", seg=8)

    # body
    b.box((0, 0.62, 0), (1.44, 0.56, 3.16), BODY, mat="surface")
    b.box((0, 0.42, 0), (1.48, 0.16, 2.70), TRIM, mat="surface")             # rocker
    b.box((0, 0.40, -1.63), (1.44, 0.20, 0.18), DARK, mat="surface")         # front bumper
    b.box((0, 0.40, 1.63), (1.44, 0.20, 0.18), DARK, mat="surface")          # rear bumper

    # cabin + wrap-around glass band (band is 1.8 cm proud of the cabin, no coplanar faces)
    b.box((0, 1.11, 0.10), (1.28, 0.42, 1.56), BODY, mat="surface")
    b.box((0, 1.15, 0.10), (1.316, 0.26, 1.60), GLASS, mat="glass")
    for sz in (0.10,):
        b.box((0, 1.15, sz), (1.33, 0.27, 0.075), BODY, mat="surface")       # B pillar
    b.box((0, 1.35, 0.10), (1.26, 0.06, 1.50), shift(rgba(BODY), 0.97), mat="surface")

    # roof carrier
    b.box((0, 1.40, 0.10), (0.92, 0.06, 1.10), "#8d9094", mat="metal")
    for sx in (-0.40, 0.40):
        b.box((sx, 1.44, 0.10), (0.06, 0.04, 1.14), "#6f7276", mat="metal")
    b.box((0, 1.44, -0.40), (0.92, 0.04, 0.06), "#6f7276", mat="metal")
    b.box((0, 1.44, 0.60), (0.92, 0.04, 0.06), "#6f7276", mat="metal")

    # lamps, grille, plates, mirrors
    for sx in (-0.45, 0.45):
        b.box((sx, 0.76, -1.60), (0.34, 0.13, 0.07), "#fff6e2", mat="emissive_head")
        b.box((sx, 0.78, 1.60), (0.30, 0.13, 0.07), "#ff5b49", mat="emissive_tail")
        b.box((sx, 0.56, -1.615), (0.16, 0.09, 0.05), "#e8e2d4", mat="surface")   # fog lamp
    b.box((0, 0.60, -1.60), (0.62, 0.16, 0.06), "#4a4b4f", mat="surface")         # grille
    b.box((0, 0.40, -1.735), (0.38, 0.13, 0.03), "#e9e5d8", mat="surface")         # front plate
    b.box((0, 0.40, 1.735), (0.38, 0.13, 0.03), "#e9e5d8", mat="surface")          # rear plate
    for sx in (-1, 1):
        b.box((sx * 0.775, 0.96, -0.50), (0.11, 0.08, 0.13), DARK, mat="surface")
        b.box((sx * 0.715, 0.93, -0.50), (0.06, 0.05, 0.06), DARK, mat="surface")
        b.plate((sx * 0.731, 0.66, 0.46), (0.012, 0.42, 0.02), shift(rgba(BODY), 0.78))  # door seam

    b.mirror_z()
    b.normalize((1.6, 1.4, 3.4))
    return b


# =========================================================== PARKING TILE ===
def build_parking_tile() -> ModelBuilder:
    b = ModelBuilder("parking_tile")

    # asphalt: 4 x 8 blocks, top face exactly at y = 0, subtle tone variation
    nx, nz = 4, 8
    for ix in range(nx):
        for iz in range(nz):
            x = -1.0 + (ix + 0.5) * (2.0 / nx)
            z = -2.0 + (iz + 0.5) * (4.0 / nz)
            col = shift(rgba(ASPHALT), 0.95 + 0.035 * ((ix * 5 + iz * 3) % 4))
            b.box((x, -0.02, z), (2.0 / nx, 0.04, 4.0 / nz), col, mat="surface", shade=False)

    # white bay lines, 0.01 m above the asphalt surface
    for lx in (-0.945, 0.945):
        for i in range(3):
            b.plate((lx, 0.006, -1.66 + i * 1.33), (0.10, 0.006, 1.18), LINE)
    b.plate((0, 0.006, 1.94), (1.80, 0.006, 0.09), LINE)

    # wheel stopper: 7 alternating yellow / black blocks
    n, w = 7, 1.4 / 7
    for i in range(n):
        col = STOP_Y if i % 2 == 0 else STOP_K
        b.box((-0.7 + w / 2 + i * w, 0.05, -1.46), (w, 0.10, 0.15), col, mat="surface")

    # wear: oil stain, crack, fallen leaf
    for (sx, sz, ss) in ((-0.45, 0.35, 0.30), (-0.34, 0.18, 0.18), (0.42, -0.55, 0.16)):
        b.plate((sx, 0.001, sz), (ss, 0.004, ss * 0.8), shift(rgba(ASPHALT), 0.78))
    b.plate((0.55, 0.001, 1.25), (0.34, 0.004, 0.04), shift(rgba(ASPHALT), 1.20))
    b.plate((0.66, 0.001, 1.16), (0.04, 0.004, 0.22), shift(rgba(ASPHALT), 1.20))
    b.box((0.12, 0.009, 0.72), (0.14, 0.018, 0.10), "#b5792f", mat="surface")

    b.mirror_z()
    b.normalize((2.0, None, 4.0))
    return b


# =================================================================== main ====
BUILDS = [
    ("reststop_main", build_reststop_main, {
        "role": "rest stop main building", "footprint_m": [8.0, 6.0], "footprint_tiles": [4, 3],
        "description": "Plaster wall with timber frame, 7-course stepped tile hip roof with cream eave board "
                       "and rafter ends, wooden signboard with warm backlight above the entrance, "
                       "3 entrance steps (+Z side), warm emissive windows, eave bulb strings, "
                       "flower boxes, bench and crates on the wooden deck.",
    }),
    ("snack_stall", build_snack_stall, {
        "role": "snack stall", "footprint_m": [4.0, 4.0], "footprint_tiles": [2, 2],
        "description": "Planked wooden counter with noodle pots and a glass display case, striped sloping "
                       "canopy over the rear shelving, valance and bulb string at the counter edge, "
                       "two lanterns, menu board, stools and a barrel on the customer side (+Z).",
    }),
    ("car_sedan", build_car_sedan, {
        "role": "miniature sedan", "bbox_m": [1.6, 1.4, 3.4],
        "description": "Chunky 2.5-head miniature sedan: 4 wheels with hubs, wrap-around dark glass band, "
                       "roof carrier, emissive headlights (white) and taillights (red). Faces +Z.",
    }),
    ("parking_tile", build_parking_tile, {
        "role": "parking bay floor tile", "footprint_m": [2.0, 4.0], "footprint_tiles": [1, 2],
        "description": "Asphalt blocks with the top face at y=0, white bay lines 0.01 m above the surface, "
                       "yellow/black wheel stopper, small wear details. Car drives in from -Z.",
    }),
]


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    for name, fn, meta in BUILDS:
        b = fn()
        mins, maxs = b.bbox()
        extras = {"tile": TILE, "front": "+Z", "unit": "m", **meta,
                  "bbox_min": [round(float(x), 4) for x in mins],
                  "bbox_max": [round(float(x), 4) for x in maxs]}
        path = os.path.join(OUT, f"{name}.glb")
        info = b.write_glb(path, extras=extras)
        print(f"[built] {name:14s} tris={info['triangles']:5d} verts={info['vertices']:5d} "
              f"bbox={info['bbox_min']} .. {info['bbox_max']} ({info['bytes'] / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
