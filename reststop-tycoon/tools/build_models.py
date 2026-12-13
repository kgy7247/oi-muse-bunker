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
# 5차 배치 부속 건물: 청회색 슬레이트 · 강판 지붕 · 페인트 마감
SLATE_A = "#5f6c78"
SLATE_B = "#4e5a65"
SLATE_C = "#71808c"
SLATE_D = "#3f4a54"
STEEL_A = "#7d848b"
STEEL_B = "#6a727a"
STEEL_C = "#8d959c"
PAINT_M = "#3f6fa8"   # 남자 픽토그램 판
PAINT_W = "#b24f6f"   # 여자 픽토그램 판
TILE_WHITE = "#e2ddcf"
# 6차 배치 안내 표지판: 색상 코딩(화장실 파랑 · 주차 청록 · 정자/벤치 주황)
SIGN_BLUE = "#2f6fb5"
SIGN_BLUE_D = "#23558c"
SIGN_TEAL = "#1d8a83"
SIGN_TEAL_D = "#156a65"
SIGN_ORANGE = "#d9822f"
SIGN_ORANGE_D = "#ac6421"
SIGN_FRAME = "#37464e"
SIGN_INK = "#2a2f33"
SIGN_PAPER = "#f3ecdd"
GRAVEL = "#b9b2a3"
GRAVEL_D = "#9d968a"
SUN_SKY = ["#f7d79b", "#f6bd7e", "#f09a63", "#e2735b", "#c25c6b", "#8f5177"]
SUN_RIDGE = ["#6a4157", "#4d3349", "#3a2a3c"]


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


# ========================================================= MAIN — LEVEL 2 ===
def build_reststop_main_lv2() -> ModelBuilder:
    """Level-2 upgrade of the main hall (뮤즈 3차 배치).

    Same 4x3-tile footprint as level 1 (8.00 x 6.00 m, min Y = 0, pivot = footprint
    centre), but the mass grows into two storeys so the silhouette reads as an
    upgrade at a glance:
      * a projecting timber balcony across the front (+Z) with a railing, two
        guest tables with warm lanterns, and a big lit signboard hung on it
      * an open-tread external stair climbing the -X flank to the balcony
      * a second storey of plaster + timber with a lit sliding door and windows
      * a 7-course stepped tile roof with eave bulbs and two hanging lanterns
    Authored facing -Z like level 1, then mirrored to +Z and normalised.
    """
    b = ModelBuilder("reststop_main_lv2")
    F1_BASE, F1_TOP = 0.09, 2.66          # ground floor, identical to level 1
    F2_BASE, F2_TOP = 2.86, 4.86          # upper storey floor / wall top
    W2, Z2F, Z2B = 3.02, -1.98, 2.01      # upper storey outer faces
    BAL_Z_OUT, BAL_Z_IN = -2.94, -2.07

    # --- footing, deck, plank seams (level-1 spec) ------------------------
    b.box((0, 0.02, 0), (7.9, 0.04, 5.9), STONE, mat="surface")
    b.box((0, 0.065, 0), (7.7, 0.05, 5.7), WOOD_DECK, mat="wood")
    for i in range(13):
        x = -3.3 + i * 0.55
        b.plate((x, 0.092, 0), (0.035, 0.004, 5.55), shift(rgba(WOOD_DECK), 0.80))
    b.box((0, 0.14, 0.2), (6.4, 0.02, 4.3), WARM_HI, mat="emissive_window")

    # --- ground floor: plaster infill ------------------------------------
    wh = F1_TOP - F1_BASE
    wy = F1_BASE + wh / 2
    b.box((0, wy, 2.42), (7.0, wh, 0.18), PLASTER, mat="surface")
    b.box((-3.41, wy, 0), (0.18, wh, 5.0), PLASTER, mat="surface")
    b.box((3.41, wy, 0), (0.18, wh, 5.0), PLASTER, mat="surface")
    b.box((-2.25, wy, -2.42), (2.5, wh, 0.18), PLASTER, mat="surface")
    b.box((2.25, wy, -2.42), (2.5, wh, 0.18), PLASTER, mat="surface")
    b.box((0, 2.42, -2.42), (2.0, 0.48, 0.18), PLASTER, mat="surface")

    # --- ground floor: timber frame --------------------------------------
    b.box((0, 0.33, -2.44), (7.05, 0.40, 0.24), WOOD_MID, mat="wood")
    b.box((0, 0.33, 2.44), (7.05, 0.40, 0.24), WOOD_MID, mat="wood")
    b.box((-3.43, 0.33, 0), (0.24, 0.40, 5.06), WOOD_MID, mat="wood")
    b.box((3.43, 0.33, 0), (0.24, 0.40, 5.06), WOOD_MID, mat="wood")
    # top plate: a heavier beam ring than level 1 (reads as a two-storey frame)
    b.box((0, 2.50, 0), (7.16, 0.26, 5.16), WOOD_MID, mat="wood")
    for (px, pz) in ((-3.50, -2.51), (3.50, -2.51), (-3.50, 2.51), (3.50, 2.51)):
        b.box((px, 1.38, pz), (0.30, 2.58, 0.30), WOOD_DARK, mat="wood")
    for x in (-1.62, 1.62):
        b.box((x, 1.42, -2.45), (0.13, 2.20, 0.22), WOOD_DARK, mat="wood")
    for z in (-2.05, 0.0, 2.05):
        for sx in (-3.44, 3.44):
            b.box((sx, 1.42, z), (0.22, 2.20, 0.13), WOOD_DARK, mat="wood")
    # 1st-floor roof: eave board + rafter ends + a stone terrace the upper storey
    # stands on (the balcony deck is the front part of this same level)
    b.box((0, 2.72, 0), (7.36, 0.18, 5.36), WOOD_DARK, mat="wood")
    for k in range(13):
        rx = -3.6 + k * 0.6
        for rz in (-2.71, 2.71):
            b.box((rx, 2.60, rz), (0.10, 0.14, 0.30), WOOD_MID, mat="wood")
    # tiled 1st-floor skirt roof: the upper storey rises out of it, and the front
    # part of the same level is the balcony deck
    for i in range(2):
        ty = 2.80 + i * 0.07
        tx = 7.26 - i * 0.22
        tz0, tz1 = -2.05, 2.64
        n = max(3, int(round(tx / 0.56)))
        w = tx / n
        for j in range(n):
            x = -tx / 2 + w / 2 + j * w
            col = shift(rgba(ROOF_A if (i + j) % 2 == 0 else ROOF_B), 0.94 + 0.06 * ((j * 3 + i) % 3))
            b.plate((x, ty + 0.05, (tz0 + tz1) / 2), (w * 0.96, 0.10, tz1 - tz0), col)
        b.plate((0, ty + 0.02, tz1 - 0.04), (tx * 0.98, 0.05, 0.10), shift(rgba(ROOF_D), 1.02))
        b.plate((-tx / 2 + 0.05, ty + 0.02, (tz0 + tz1) / 2), (0.10, 0.05, tz1 - tz0), shift(rgba(ROOF_D), 1.02))
        b.plate((tx / 2 - 0.05, ty + 0.02, (tz0 + tz1) / 2), (0.10, 0.05, tz1 - tz0), shift(rgba(ROOF_D), 1.02))

    # --- ground floor: windows -------------------------------------------
    for wx in (-2.42, 2.42):
        _window_z(b, wx, 1.58, -2.51, 1.30, 0.92, -1)
    _window_z(b, 0.0, 1.62, 2.51, 1.05, 0.78, 1, sill=False)
    for wz in (-1.30, 1.30):
        _window_x(b, -3.50, 1.58, wz, 1.10, 0.90, -1)
        _window_x(b, 3.50, 1.58, wz, 1.10, 0.90, 1)

    # --- ground floor: doorway + noren + steps ---------------------------
    b.box((0, 1.10, -2.38), (1.44, 1.84, 0.03), "#33251a", mat="wood")
    b.box((0, 1.06, -2.478), (1.26, 1.74, 0.02), WARM_HI, mat="emissive_window")
    b.box((0, 0.20, -2.474), (1.30, 0.18, 0.10), WOOD_DEEP, mat="wood")
    for sx in (-0.80, 0.80):
        b.box((sx, 1.12, -2.47), (0.14, 1.90, 0.18), WOOD_DARK, mat="wood")
    b.box((0, 2.12, -2.47), (1.74, 0.14, 0.18), WOOD_DARK, mat="wood")
    for i in range(4):
        b.box((-0.54 + i * 0.36, 1.86, -2.53), (0.31, 0.32, 0.04), CREAM, mat="surface")
    b.box((0, 0.03, -2.93), (2.55, 0.06, 0.18), STONE, mat="surface")
    b.box((0, 0.08, -2.80), (2.35, 0.16, 0.28), WOOD_MID, mat="wood")
    b.box((0, 0.15, -2.67), (2.10, 0.30, 0.16), WOOD_LIGHT, mat="wood")

    # --- ground floor: flower boxes, bench, crates -----------------------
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
    for (cx, cz, s, rot) in ((-3.96, 2.10, 0.50, 8), (-3.52, 1.58, 0.38, -12)):
        b.box((cx, 0.09 + s / 2, cz), (s, s, s), WOOD_MID, mat="wood", rot=rot_matrix(0, rot, 0))

    # --- upper storey: body ----------------------------------------------
    wh2 = F2_TOP - F2_BASE
    wy2 = F2_BASE + wh2 / 2
    b.box((0, wy2, Z2B), (W2 * 2, wh2, 0.18), PLASTER, mat="surface")                 # back
    b.box((-(W2 - 0.09), wy2, 0.015), (0.18, wh2, Z2B - Z2F), PLASTER, mat="surface")
    b.box((W2 - 0.09, wy2, 0.015), (0.18, wh2, Z2B - Z2F), PLASTER, mat="surface")
    b.box((0, wy2, Z2F), (W2 * 2, wh2, 0.18), PLASTER, mat="surface")                 # front

    # upper timber frame: corner posts, sill beam, top plate, studs
    b.box((0, F2_BASE + 0.09, 0.015), (6.14, 0.18, 4.14), WOOD_MID, mat="wood")
    b.box((0, F2_TOP - 0.10, 0.015), (6.14, 0.20, 4.14), WOOD_MID, mat="wood")
    for (px, pz) in ((-2.90, -1.85), (2.90, -1.85), (-2.90, 1.88), (2.90, 1.88)):
        b.box((px, wy2, pz), (0.26, wh2, 0.26), WOOD_DARK, mat="wood")
    for x in (-1.06, 1.06):
        b.box((x, wy2, -2.06), (0.12, wh2, 0.20), WOOD_DARK, mat="wood")
    for z in (-0.98, 0.02, 1.02):
        for sx in (-3.01, 3.01):
            b.box((sx, wy2, z), (0.20, wh2, 0.12), WOOD_DARK, mat="wood")
    b.box((0, F2_TOP + 0.03, 0.015), (6.22, 0.12, 4.22), WOOD_DEEP, mat="wood")

    # upper windows: lit sliding door in the middle + a window each side.
    # Kept high on the wall (above the balcony railing) so the upper storey reads
    # as a lit room behind its veranda instead of a blank plaster panel.
    b.box((0, 4.18, -2.085), (1.96, 0.96, 0.03), WARM_HI, mat="emissive_window")
    for sx in (-1.06, 1.06):
        b.box((sx, 4.18, -2.11), (0.10, 1.06, 0.12), WOOD_DARK, mat="wood")
    b.box((0, 4.72, -2.11), (2.16, 0.12, 0.12), WOOD_DARK, mat="wood")
    b.box((0, 3.64, -2.11), (2.16, 0.10, 0.14), WOOD_MID, mat="wood")
    for sx in (-0.36, 0.36):
        b.box((sx, 4.18, -2.12), (0.045, 0.92, 0.05), WOOD_DARK, mat="wood")
    b.box((0, 4.18, -2.12), (1.96, 0.045, 0.05), WOOD_DARK, mat="wood")
    for wx in (-2.26, 2.26):
        _window_z(b, wx, 4.14, -2.07, 0.92, 0.80, -1, mullions=False)
    for wz in (-0.62, 0.92):
        _window_x(b, -3.02, 4.12, wz, 0.90, 0.78, -1)
        _window_x(b, 3.02, 4.12, wz, 0.90, 0.78, 1)
    _window_z(b, 0.0, 4.14, 2.10, 1.30, 0.76, 1, sill=False)

    # --- balcony deck across the front (+Z after the mirror) -------------
    # The deck's -X edge stops flush with the stair, so the stair arrives beside
    # the veranda instead of running underneath it.
    BAL_XL, BAL_XR = -3.54, 3.60
    bal_cx, bal_w = (BAL_XL + BAL_XR) / 2, BAL_XR - BAL_XL
    bal_cz = (BAL_Z_OUT + BAL_Z_IN) / 2
    b.box((bal_cx, F2_BASE - 0.09, bal_cz), (bal_w, 0.18, BAL_Z_IN - BAL_Z_OUT), WOOD_DECK, mat="wood")
    for i in range(8):
        z = BAL_Z_OUT + 0.13 + i * 0.098
        b.plate((bal_cx, F2_BASE + 0.002, z), (bal_w - 0.08, 0.004, 0.028), shift(rgba(WOOD_DECK), 0.82))
    b.box((bal_cx, F2_BASE - 0.23, BAL_Z_OUT), (bal_w + 0.04, 0.16, 0.10), WOOD_DARK, mat="wood")   # fascia
    for sx in (-3.20, -1.60, 0.0, 1.60, 3.20):
        b.box((sx, F2_BASE - 0.32, bal_cz), (0.12, 0.30, 0.12), WOOD_DARK, mat="wood")               # posts

    # --- balcony railing (front edge + both ends) ------------------------
    rz = BAL_Z_OUT + 0.05
    rail_top = F2_BASE + 0.80
    for sx in (-3.46, -2.60, -1.74, 1.74, 2.60, 3.56):
        b.box((sx, F2_BASE + 0.42, rz), (0.09, 0.84, 0.09), WOOD_DARK, mat="wood")
    for (x0, x1) in ((-3.48, -1.70), (1.70, 3.58)):
        b.box(((x0 + x1) / 2, rail_top, rz), (x1 - x0, 0.09, 0.10), WOOD_DARK, mat="wood")
        b.box(((x0 + x1) / 2, F2_BASE + 0.44, rz), (x1 - x0, 0.06, 0.06), WOOD_MID, mat="wood")
        n = 6
        w = (x1 - x0) / n
        for i in range(n):
            b.box((x0 + w / 2 + i * w, F2_BASE + 0.44, rz), (0.045, 0.70, 0.045), WOOD_LIGHT, mat="wood")
    # end rails: the -X end stops short of the stair arrival (a gate)
    for sx, z0, z1 in ((-3.46, BAL_Z_OUT + 0.02, -2.66), (3.56, BAL_Z_OUT + 0.02, BAL_Z_IN - 0.02)):
        b.box((sx, rail_top, (z0 + z1) / 2), (0.09, 0.09, z1 - z0), WOOD_DARK, mat="wood")
        b.box((sx, F2_BASE + 0.44, (z0 + z1) / 2), (0.06, 0.06, z1 - z0), WOOD_MID, mat="wood")
        for i in range(2):
            b.box((sx, F2_BASE + 0.44, z0 + 0.16 + i * 0.34), (0.045, 0.70, 0.045),
                  WOOD_LIGHT, mat="wood")

    # --- extended entrance signboard on the railing ----------------------
    sgn_y = F2_BASE + 0.50
    b.box((0, sgn_y, rz), (3.44, 0.90, 0.11), WOOD_DARK, mat="wood")
    b.box((0, sgn_y, rz - 0.075), (3.20, 0.64, 0.05), CREAM, mat="surface")
    for i, bx in enumerate((-1.28, -0.72, -0.16, 0.40, 0.96)):
        b.box((bx, sgn_y + 0.10, rz - 0.105), (0.30, 0.08, 0.02), INK, mat="surface")
        b.box((bx - 0.02, sgn_y + 0.02, rz - 0.105), (0.22, 0.06, 0.02), INK, mat="surface")
        b.box((bx + 0.03, sgn_y - 0.05, rz - 0.105), (0.14, 0.05, 0.02), INK, mat="surface")
    for sx in (-1.66, 1.66):
        b.box((sx, sgn_y + 0.58, rz), (0.10, 0.10, 0.10), LANTERN, mat="emissive_warm")
    for i in range(9):
        b.sphere((-1.72 + i * 0.43, sgn_y + 0.50, rz - 0.06), 0.068, WARM_HI,
                 mat="emissive_warm", seg=6, rings=3)

    # --- balcony guest tables with warm lanterns -------------------------
    for tx in (-2.42, 2.42):
        b.cylinder((tx, F2_BASE + 0.20, bal_cz + 0.10), 0.055, 0.40, WOOD_DARK, mat="wood", axis="y", seg=8)
        b.cylinder((tx, F2_BASE + 0.025, bal_cz + 0.10), 0.20, 0.05, WOOD_DARK, mat="wood", axis="y", seg=10)
        b.cylinder((tx, F2_BASE + 0.425, bal_cz + 0.10), 0.34, 0.07, WOOD_LIGHT, mat="wood", axis="y", seg=12)
        b.box((tx, F2_BASE + 0.47, bal_cz + 0.10), (0.20, 0.04, 0.20), CREAM, mat="surface")
        for lx in (-0.16, 0.16):
            b.box((tx + lx, F2_BASE + 0.56, bal_cz + 0.10), (0.12, 0.14, 0.12), LANTERN, mat="emissive_warm")
        for sx in (-0.52, 0.52):
            b.cylinder((tx + sx, F2_BASE + 0.17, bal_cz + 0.10), 0.13, 0.34, WOOD_MID, mat="wood", axis="y", seg=8)

    # --- external open-tread stair on the -X flank -----------------------
    # Rises from the back of the side deck to the veranda's front-left corner,
    # where a gap in the end railing is the gate.
    st_x, st_w = -3.75, 0.46
    st_bottom, st_top = 1.30, -2.50
    n_st = 14
    rise = (F2_BASE - 0.10) / n_st
    run = (st_bottom - st_top) / n_st
    ang = math.degrees(math.atan2(F2_BASE - 0.10, st_bottom - st_top))

    def stair_y(z: float) -> float:
        return 0.10 + (st_bottom - z) / (st_bottom - st_top) * (F2_BASE - 0.10)

    for i in range(n_st):
        y = 0.10 + (i + 1) * rise
        z = st_bottom - (i + 0.5) * run
        b.box((st_x, y - 0.028, z), (st_w, 0.056, run * 1.10),
              WOOD_LIGHT if i % 2 == 0 else WOOD_MID, mat="wood")
    # stringers tilted along the run (kept clear of the floor so the whole model
    # still pivots on min Y = 0)
    str_len = math.hypot(st_bottom - st_top, F2_BASE - 0.10) - 0.30
    for sx in (st_x - st_w / 2 + 0.03, st_x + st_w / 2 - 0.03):
        b.box((sx, (0.10 + F2_BASE) / 2 - 0.10, (st_bottom + st_top) / 2),
              (0.06, 0.20, str_len), WOOD_DARK, mat="wood", rot=rot_matrix(ang, 0, 0))
    # support posts under the stringers + handrail posts on the outer side
    for z in (0.90, -0.80, -2.20):
        y_tr = stair_y(z)
        b.box((st_x, (0.09 + y_tr - 0.12) / 2, z), (0.09, max(0.12, y_tr - 0.21), 0.09),
              WOOD_DARK, mat="wood")
        b.box((st_x - st_w / 2 + 0.03, y_tr + 0.42, z), (0.05, 0.84, 0.05), WOOD_DARK, mat="wood")
    b.box((st_x - st_w / 2 + 0.03, (0.10 + F2_BASE) / 2 + 0.44, (st_bottom + st_top) / 2),
          (0.06, 0.07, str_len), WOOD_MID, mat="wood", rot=rot_matrix(ang, 0, 0))


    # --- hanging paper lanterns under the upper eave ---------------------
    for sx in (-3.12, 3.12):
        b.box((sx, F2_TOP - 0.16, -2.60), (0.05, 0.34, 0.05), WOOD_DARK, mat="wood")
        b.box((sx, F2_TOP - 0.42, -2.60), (0.30, 0.40, 0.30), LANTERN, mat="emissive_warm")
        b.box((sx, F2_TOP - 0.20, -2.60), (0.34, 0.07, 0.34), WOOD_DARK, mat="wood")
        b.box((sx, F2_TOP - 0.65, -2.60), (0.34, 0.07, 0.34), WOOD_DARK, mat="wood")
    # warm bulbs under the balcony (lights the entrance below)
    for i in range(14):
        b.sphere((-3.12 + i * 0.48, F2_BASE - 0.32, BAL_Z_OUT + 0.16), 0.048, WARM_HI,
                 mat="emissive_warm", seg=6, rings=3)
    for sx in (-3.20, 3.20):
        b.box((sx, 2.30, -2.62), (0.13, 0.20, 0.15), WOOD_DARK, mat="wood")
        b.box((sx, 2.15, -2.66), (0.16, 0.16, 0.16), LANTERN, mat="emissive_warm")

    # --- main roof: 7 stepped tile courses + ridge ------------------------
    base_y, step_y = 4.88, 0.19
    x0, z0 = 8.0, 6.0
    courses = 7
    for i in range(courses):
        y = base_y + i * step_y
        sx = x0 - i * 0.30
        sz = z0 - i * 0.72
        n = max(3, int(round(sx / 0.56)))
        w = sx / n
        for j in range(n):
            x = -sx / 2 + w / 2 + j * w
            tone_f = 0.93 + 0.07 * ((j * 5 + i * 3) % 3)
            col = shift(rgba(ROOF_A if i % 2 == 0 else ROOF_B), tone_f)
            b.plate((x, y + 0.075, 0), (w * 0.965, 0.15, sz), col)
        for lz in (-sz / 2 + 0.06, sz / 2 - 0.06):
            b.plate((0, y + 0.055, lz), (sx * 0.985, 0.05, 0.10), shift(rgba(ROOF_D), 1.02))
        if i == 0:
            b.box((0, y + 0.02, -sz / 2 - 0.01), (sx + 0.04, 0.24, 0.06), WOOD_DARK, mat="wood")
            b.box((0, y + 0.02, sz / 2 + 0.01), (sx + 0.04, 0.24, 0.06), WOOD_DARK, mat="wood")
            b.box((-sx / 2 - 0.01, y + 0.02, 0), (0.06, 0.24, sz + 0.04), WOOD_DARK, mat="wood")
            b.box((sx / 2 + 0.01, y + 0.02, 0), (0.06, 0.24, sz + 0.04), WOOD_DARK, mat="wood")
            for k in range(13):
                rx = -3.6 + k * 0.6
                for rz in (-sz / 2 - 0.03, sz / 2 + 0.03):
                    b.box((rx, y - 0.05, rz), (0.10, 0.14, 0.32), WOOD_MID, mat="wood")
    # ridge
    b.plate((0, base_y + courses * step_y + 0.02, 0), (5.7, 0.20, 1.70), ROOF_D)
    b.box((0, base_y + courses * step_y + 0.20, 0), (5.3, 0.24, 0.38), shift(rgba(ROOF_C), 1.05), mat="surface")
    b.plate((0, base_y + courses * step_y + 0.325, 0), (5.36, 0.05, 0.44), shift(rgba(ROOF_D), 1.10))
    for sx in (-2.55, 2.55):
        b.box((sx, base_y + courses * step_y + 0.16, 0), (0.26, 0.26, 0.62), ROOF_C, mat="surface")
    # chimney on the back slope
    b.box((1.95, 5.52, 1.72), (0.36, 0.66, 0.36), STONE, mat="surface")
    b.box((1.95, 5.88, 1.72), (0.46, 0.09, 0.46), ROOF_C, mat="surface")
    # ridge-end finials (a little grander than level 1)
    for sx in (-2.85, 2.85):
        b.box((sx, base_y + courses * step_y + 0.30, 0), (0.16, 0.44, 0.16), WOOD_DARK, mat="wood")
        b.sphere((sx, base_y + courses * step_y + 0.58, 0), 0.11, WARM_HI, mat="emissive_warm", seg=6, rings=3)

    # --- eave bulb strings (front + both sides) ---------------------------
    for i in range(17):
        b.sphere((-3.40 + i * 0.425, 4.74, -2.94), 0.072, WARM_HI, mat="emissive_warm", seg=6, rings=3)
    for sx in (-3.94, 3.94):
        for i in range(11):
            b.sphere((sx, 4.74, -2.10 + i * 0.42), 0.072, WARM_HI, mat="emissive_warm", seg=6, rings=3)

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


# ================================================================ CAR: BUS ====
def build_car_bus() -> ModelBuilder:
    """2.5-head voxel tourist coach. Authored facing -Z, mirrored to +Z at the end.
    Cream enamel upper, teal lower livery with a warm red pinstripe, lit side
    windows, big windshield, warm destination sign, emissive head/taillights."""
    b = ModelBuilder("car_bus")
    CREAM = "#e9d9b8"
    CREAM_D = "#d7c39e"
    TEAL = "#2f6a68"
    TEAL_D = "#24514f"
    RED = "#bf4a2f"
    DARK = "#33353a"
    METAL = "#b6b8ba"
    GLASS = "#2b3b4f"
    WARM = "#ffd79b"

    # --- wheels (front axle + wider rear pair) ----------------------------
    def wheel(wx: float, wz: float, r: float, w: float, hub: float) -> None:
        b.cylinder((wx, r, wz), r, w + 0.06, "#232326", mat="surface", axis="x", seg=16)
        b.cylinder((wx + (0.006 if wx > 0 else -0.006), r, wz), hub, w + 0.012,
                   METAL, mat="metal", axis="x", seg=14)
        b.cylinder((wx + (0.010 if wx > 0 else -0.010), r, wz), hub * 0.40, w,
                   "#7b7d82", mat="metal", axis="x", seg=10)

    for wz, r, w, hub in ((-1.62, 0.34, 0.22, 0.19), (1.50, 0.34, 0.32, 0.20)):
        for sx in (-0.86, 0.86):
            wheel(sx, wz, r, w, hub)
            b.box((sx, 0.24, wz + 0.40), (0.34, 0.24, 0.05), DARK, mat="surface")   # mud flap
            b.box((sx, 0.62, wz), (0.05, 0.60, r * 2.45), "#26262a", mat="surface")  # wheel well

    # --- livery body ------------------------------------------------------
    b.box((0, 0.46, 0), (1.80, 0.16, 4.72), "#26262a", mat="surface")         # underbody
    b.box((0, 0.53, 0), (1.80, 0.14, 4.80), TEAL_D, mat="surface")            # chassis rail
    b.box((0, 0.73, 0), (1.94, 0.44, 4.94), TEAL, mat="surface")              # teal skirt
    b.box((0, 0.985, 0), (1.955, 0.05, 4.90), RED, mat="surface", shade=False)  # pinstripe
    b.box((0, 1.43, 0), (1.96, 0.84, 4.96), CREAM, mat="surface")             # enamel
    b.box((0, 1.06, 0), (1.965, 0.06, 4.94), CREAM_D, mat="surface", shade=False)  # belt line
    b.box((0, 1.90, 0), (1.90, 0.14, 4.86), shift(rgba(CREAM), 0.98), mat="surface", shade=False)   # roof rim
    b.box((0, 1.98, 0), (1.82, 0.04, 4.78), shift(rgba(CREAM), 0.93), mat="surface", shade=False)

    # --- side window band: dark recess + lit panes ------------------------
    for sx in (-0.972, 0.972):
        b.box((sx, 1.50, 0.20), (0.02, 0.62, 4.34), "#26262a", mat="surface")     # recessed band
    for wz in (-1.64, -0.90, -0.16, 0.58, 1.32, 2.06):
        for sx, outward in ((-0.99, -1), (0.99, 1)):
            if outward < 0 and wz < -0.4:      # the -X side holds the entrance door
                continue
            b.box((sx, 1.50, wz), (0.035, 0.52, 0.64), WARM, mat="emissive_window")
            b.box((sx + outward * 0.022, 1.79, wz), (0.04, 0.06, 0.72), DARK, mat="surface")  # hood rail
            b.box((sx + outward * 0.022, 1.21, wz), (0.04, 0.06, 0.72), DARK, mat="surface")  # sill rail

    # --- entrance door (-X, camera side) ----------------------------------
    DX = -0.995
    b.box((DX, 1.06, -1.27), (0.05, 1.62, 1.48), DARK, mat="surface")          # door frame
    b.box((DX - 0.012, 1.52, -1.27), (0.04, 1.02, 1.26), GLASS, mat="glass")   # door glass
    b.box((DX - 0.012, 1.52, -1.27), (0.045, 0.05, 1.30), METAL, mat="metal")  # centre post
    b.box((DX - 0.012, 0.80, -1.27), (0.05, 0.30, 1.26), TEAL_D, mat="surface")
    b.box((DX - 0.04, 0.40, -1.27), (0.12, 0.07, 0.90), "#4a4c50", mat="metal")  # step

    # luggage hatch on the far side
    b.box((0.988, 1.06, 0.55), (0.035, 0.44, 1.30), CREAM_D, mat="surface")
    b.box((0.996, 1.06, 0.55), (0.02, 0.06, 1.10), METAL, mat="metal")

    # --- front ---------------------------------------------------------
    b.box((0, 1.50, -2.50), (1.76, 0.76, 0.06), GLASS, mat="glass")            # windshield
    b.box((0, 1.90, -2.52), (1.84, 0.10, 0.10), CREAM_D, mat="surface")        # windshield header
    b.box((0, 1.11, -2.52), (1.86, 0.10, 0.10), CREAM_D, mat="surface")
    for sx in (-0.90, 0.90):
        b.box((sx, 1.50, -2.52), (0.10, 0.80, 0.10), CREAM_D, mat="surface")
    for wx in (-0.42, 0.42):                                                    # wipers
        b.box((wx, 1.16, -2.545), (0.46, 0.04, 0.03), DARK, mat="surface",
              rot=rot_matrix(0, 0, 12 if wx < 0 else -12))
    # destination sign (warm LED)
    b.box((0, 1.985, -2.505), (1.44, 0.20, 0.06), DARK, mat="surface")
    b.box((0, 1.985, -2.53), (1.28, 0.14, 0.03), "#ffb454", mat="emissive_warm")
    # head lamps, fog lamps, grille, bumper
    for sx in (-0.66, 0.66):
        b.box((sx, 0.84, -2.535), (0.44, 0.22, 0.05), "#fff6e2", mat="emissive_head")
        b.box((sx, 0.84, -2.55), (0.34, 0.14, 0.03), "#fffaf0", mat="emissive_head")
        b.box((sx * 1.42, 0.58, -2.535), (0.14, 0.12, 0.05), "#fff6e2", mat="emissive_head")
    b.box((0, 0.82, -2.525), (1.06, 0.20, 0.04), "#43454a", mat="surface")
    for sy in (0.78, 0.86):
        b.box((0, sy, -2.545), (0.98, 0.03, 0.02), METAL, mat="metal")
    b.box((0, 0.50, -2.55), (1.92, 0.26, 0.10), DARK, mat="surface")            # front bumper
    b.box((0, 0.50, -2.60), (1.60, 0.10, 0.03), METAL, mat="metal")             # bumper trim
    b.box((0, 0.36, -2.60), (0.46, 0.14, 0.03), "#e9e5d8", mat="surface")       # plate

    # --- rear ----------------------------------------------------------
    b.box((0, 1.58, 2.50), (1.60, 0.52, 0.06), GLASS, mat="glass")              # rear glass
    b.box((0, 1.90, 2.52), (1.80, 0.10, 0.10), CREAM_D, mat="surface")
    for sx in (-0.72, 0.72):
        b.box((sx, 1.22, 2.535), (0.24, 0.44, 0.05), "#ff5b49", mat="emissive_tail")
        b.box((sx, 0.98, 2.535), (0.20, 0.10, 0.05), "#ff7a6a", mat="emissive_tail")
    b.box((0, 0.90, 2.525), (1.30, 0.34, 0.05), "#43454a", mat="surface")       # engine vent
    for sy in (0.78, 0.86, 0.94, 1.02):
        b.box((0, sy, 2.545), (1.22, 0.03, 0.02), METAL, mat="metal")
    b.box((0, 2.02, 2.50), (0.30, 0.06, 0.04), "#ff7a6a", mat="emissive_tail")  # high brake light
    b.box((0, 0.52, 2.55), (1.92, 0.26, 0.10), DARK, mat="surface")
    b.box((0, 0.38, 2.60), (0.46, 0.14, 0.03), "#e9e5d8", mat="surface")
    b.box((0, 0.26, 2.45), (0.24, 0.14, 0.14), DARK, mat="metal")               # exhaust

    # --- mirrors --------------------------------------------------------
    for sx in (-1, 1):
        b.box((sx * 1.00, 1.82, -2.34), (0.10, 0.05, 0.06), DARK, mat="surface")
        b.box((sx * 1.045, 1.74, -2.34), (0.05, 0.26, 0.12), DARK, mat="surface")

    # --- roof gear -------------------------------------------------------
    b.box((0, 2.105, 1.05), (1.05, 0.16, 1.34), "#b6b8b6", mat="metal")       # AC unit
    b.box((0, 2.19, 1.05), (0.86, 0.06, 1.10), "#9b9d9d", mat="metal")
    for sz in (0.72, 1.38):
        b.box((0, 2.215, sz), (0.72, 0.05, 0.12), "#82848a", mat="metal")
    b.box((0, 2.08, -1.35), (0.62, 0.10, 0.62), CREAM_D, mat="surface")        # roof hatch
    b.box((0, 2.135, -1.35), (0.50, 0.03, 0.50), "#3a3b3f", mat="surface")
    b.box((0, 2.10, 2.02), (0.20, 0.12, 0.20), "#8f9192", mat="metal")         # antenna base
    b.box((0, 2.22, 2.02), (0.05, 0.18, 0.05), METAL, mat="metal")

    b.mirror_z()
    b.normalize((2.0, 2.3, 5.2))
    return b


# ================================================================ CAR: SUV ====
def build_car_suv() -> ModelBuilder:
    """Chunky 2.5-head voxel SUV with fender flares, roof rails and a roof box."""
    b = ModelBuilder("car_suv")
    BODY = "#9d4638"
    BODY_D = "#84382c"
    TRIM = "#3f4145"
    DARK = "#2e3034"
    GLASS = "#2b3b4f"
    CREAM = "#e7e0d0"

    # wheels
    for sx in (-0.76, 0.76):
        for sz in (-1.18, 1.18):
            b.cylinder((sx, 0.33, sz), 0.33, 0.22, "#232326", mat="surface", axis="x", seg=16)
            b.cylinder((sx + (0.006 if sx > 0 else -0.006), 0.33, sz), 0.175, 0.235,
                       "#b0b2b4", mat="metal", axis="x", seg=14)
            b.cylinder((sx + (0.010 if sx > 0 else -0.010), 0.33, sz), 0.065, 0.22,
                       "#7d7f82", mat="metal", axis="x", seg=10)
            # fender flares
            b.box((sx * 1.10, 0.62, sz), (0.09, 0.30, 0.90), TRIM, mat="surface")

    # body
    b.box((0, 0.78, 0), (1.70, 0.74, 3.46), BODY, mat="surface")
    b.box((0, 0.46, 0), (1.70, 0.20, 3.10), TRIM, mat="surface")            # rocker
    b.box((0, 0.36, -1.83), (1.68, 0.20, 0.20), DARK, mat="surface")        # front bumper
    b.box((0, 0.36, 1.83), (1.68, 0.20, 0.20), DARK, mat="surface")         # rear bumper
    b.box((0, 0.30, -1.86), (1.20, 0.10, 0.06), "#8f9192", mat="metal")    # skid plate
    b.box((0, 0.30, 1.86), (1.20, 0.10, 0.06), "#8f9192", mat="metal")

    # cabin + glass band
    b.box((0, 1.19, 0.10), (1.60, 0.46, 2.22), BODY, mat="surface")
    b.box((0, 1.24, 0.10), (1.63, 0.30, 2.26), GLASS, mat="glass")
    for sz in (-0.24, 0.52):
        b.box((0, 1.24, sz), (1.645, 0.31, 0.085), BODY, mat="surface")     # pillars
    b.box((0, 1.44, 0.10), (1.56, 0.06, 2.14), shift(rgba(BODY), 1.04), mat="surface")

    # roof rails + roof box
    for sx in (-0.70, 0.70):
        b.box((sx, 1.49, 0.10), (0.07, 0.05, 1.94), "#6f7276", mat="metal")
    b.box((0, 1.58, 0.36), (0.92, 0.19, 1.24), "#45484c", mat="surface")
    b.box((0, 1.60, 0.36), (0.96, 0.06, 1.18), "#5c6064", mat="surface")
    for sz in (-0.06, 0.78):
        b.box((0, 1.60, sz), (0.98, 0.05, 0.05), "#8f9192", mat="metal")

    # lamps, grille, plate, mirrors
    for sx in (-0.56, 0.56):
        b.box((sx, 0.86, -1.815), (0.38, 0.16, 0.06), "#fff6e2", mat="emissive_head")
        b.box((sx, 1.00, 1.815), (0.28, 0.20, 0.06), "#ff5b49", mat="emissive_tail")
        b.box((sx * 1.30, 0.60, -1.82), (0.10, 0.09, 0.05), "#e8e2d4", mat="surface")
    b.box((0, 0.70, -1.815), (0.86, 0.18, 0.05), "#43454a", mat="surface")
    for sy in (0.66, 0.74):
        b.box((0, sy, -1.835), (0.78, 0.03, 0.02), "#8f9192", mat="metal")
    b.box((0, 0.46, -1.915), (0.40, 0.14, 0.03), CREAM, mat="surface")
    b.box((0, 0.46, 1.915), (0.40, 0.14, 0.03), CREAM, mat="surface")
    for sx in (-1, 1):
        b.box((sx * 0.83, 1.14, -0.62), (0.12, 0.09, 0.15), BODY_D, mat="surface")
        b.box((sx * 0.78, 1.11, -0.62), (0.06, 0.06, 0.07), DARK, mat="surface")
        b.plate((sx * 0.845, 0.74, 0.40), (0.012, 0.46, 0.02), shift(rgba(BODY), 0.80))
    b.box((0, 0.98, 1.90), (0.34, 0.10, 0.04), "#ff7a6a", mat="emissive_tail")  # rear spoiler light
    b.box((0, 1.05, 1.72), (0.90, 0.10, 0.06), BODY_D, mat="surface")           # spoiler

    b.mirror_z()
    b.normalize((1.75, 1.55, 3.7))
    return b


# ================================================================= TREES ====
def _tone(seed: int, base: str, spread: float = 0.11) -> np.ndarray:
    """Deterministic tone variation for voxel clumps (same seed -> same colour)."""
    f = 1.0 - spread + 2.0 * spread * (((seed * 37) % 11) / 10.0)
    return shift(rgba(base), f)


def _pine_skirt(b: ModelBuilder, y: float, w: float, thick: float, seed: int,
                col: str, col_d: str, yaw_deg: float = 0.0) -> None:
    """One branch layer of a fir: a thin square plate with a slightly wider, darker
    needle brim hanging under its edge and four corner tips. Layers stay thin so the
    trunk shows in the gaps between them."""
    R = rot_matrix(0, yaw_deg, 0)
    brim = thick * 0.55
    b.box((0, y - brim / 2, 0), (w * 1.012, brim, w * 1.012), _tone(seed + 4, col_d, 0.025),
          mat="surface", rot=R)
    b.box((0, y + thick / 2, 0), (w, thick, w), _tone(seed, col, 0.025), mat="surface", rot=R)
    tip = w * 0.20
    ca, sa = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    for i, (dx, dz) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        ox, oz = dx * (w / 2 - tip * 0.25), dz * (w / 2 - tip * 0.25)
        px, pz = ca * ox + sa * oz, -sa * ox + ca * oz
        b.box((px, y + thick * 0.55, pz), (tip, thick * 0.9, tip), _tone(seed, col, 0.025),
              mat="surface", rot=R)


def build_tree_pine() -> ModelBuilder:
    """Voxel pine: a tapered trunk under five thin, clearly separated branch layers
    that step down in width, plus a small tip. Fits inside one 2x2 m tile."""
    b = ModelBuilder("tree_pine")
    TRUNK = "#6b4a2e"
    TRUNK_D = "#523823"
    PINE = "#3d6a3a"
    PINE_L = "#497a41"
    PINE_D = "#2c4f2c"
    MOSS = "#4c6f37"

    # trunk + root flare (visible between the branch layers)
    b.box((0, 1.25, 0), (0.30, 2.50, 0.30), TRUNK, mat="wood")
    b.box((0, 0.09, 0), (0.46, 0.18, 0.46), TRUNK_D, mat="wood")
    b.box((0, 0.24, 0), (0.32, 0.18, 0.32), TRUNK, mat="wood")
    for sx, sz in ((-1, -1), (1, 1)):
        b.box((sx * 0.24, 0.07, sz * 0.18), (0.28, 0.12, 0.26), TRUNK_D, mat="wood")

    tiers = ((1.04, 1.86, 0.16), (1.46, 1.48, 0.15), (1.83, 1.14, 0.14),
             (2.15, 0.84, 0.13), (2.42, 0.56, 0.12))
    for i, (y, w, t) in enumerate(tiers):
        _pine_skirt(b, y, w, t, seed=i * 7 + 3, col=PINE if i % 2 == 0 else PINE_L, col_d=PINE_D,
                    yaw_deg=0.0)
    b.box((0, 2.56, 0), (0.40, 0.14, 0.40), _tone(4, PINE_D, 0.04), mat="surface")
    b.box((0, 2.70, 0), (0.22, 0.18, 0.22), _tone(9, PINE, 0.04), mat="surface")
    b.box((0, 2.82, 0), (0.10, 0.12, 0.10), _tone(14, PINE_L, 0.04), mat="surface")
    # bare branch stubs poking out from under the lower layers
    b.box((0.88, 0.98, 0.28), (0.26, 0.08, 0.08), TRUNK_D, mat="wood")
    b.box((-0.82, 1.38, -0.30), (0.22, 0.07, 0.07), TRUNK_D, mat="wood")

    # moss clump + two small stones at the base
    b.box((0.44, 0.05, 0.40), (0.28, 0.10, 0.24), MOSS, mat="surface")
    b.box((-0.46, 0.04, 0.32), (0.20, 0.08, 0.18), "#8d8677", mat="surface")

    b.normalize((1.9, None, 1.9))
    return b


def build_tree_autumn() -> ModelBuilder:
    """Voxel maple: forked trunk under a rounded red/orange/gold canopy."""
    b = ModelBuilder("tree_autumn")
    TRUNK = "#6b4a2e"
    TRUNK_D = "#523823"
    LEAF = ("#c9552f", "#d97a33", "#e0a53c", "#a83c2a")

    b.box((0, 0.70, 0), (0.24, 1.40, 0.24), TRUNK, mat="wood")
    b.box((0, 0.08, 0), (0.44, 0.16, 0.44), TRUNK_D, mat="wood")
    b.box((0, 1.28, 0), (1.10, 0.16, 0.17), TRUNK, mat="wood", rot=rot_matrix(0, 0, 16))
    b.box((0.34, 1.42, 0.10), (0.16, 0.62, 0.15), TRUNK, mat="wood", rot=rot_matrix(0, 0, -22))
    b.box((-0.40, 1.38, -0.10), (0.15, 0.58, 0.14), TRUNK, mat="wood", rot=rot_matrix(0, 0, 26))
    b.box((0.02, 1.52, 0.34), (0.14, 0.50, 0.14), TRUNK, mat="wood", rot=rot_matrix(18, 0, 6))

    # canopy: 3 stacked voxel layers, wider in the middle, clumped tones
    layers = ((1.52, 1.30, 0.34, 5), (1.86, 1.86, 0.52, 6), (2.36, 1.44, 0.46, 5), (2.70, 0.80, 0.36, 3))
    for li, (y, w, h, n) in enumerate(layers):
        cell = w / n
        for ix in range(n):
            for iz in range(n):
                cx = -w / 2 + cell * (ix + 0.5)
                cz = -w / 2 + cell * (iz + 0.5)
                edge = ix in (0, n - 1) or iz in (0, n - 1)
                if edge and (ix * 7 + iz * 5 + li * 3) % 4 == 0:
                    continue                            # ragged outline
                col = LEAF[(ix * 3 + iz * 5 + li * 2) % len(LEAF)]
                b.box((cx, y + h * 0.5 + (cell * 0.1 if (ix + iz) % 2 else 0.0), cz),
                      (cell * 1.02, h, cell * 1.02), _tone(ix * 11 + iz * 7 + li, col, 0.10),
                      mat="surface")
    b.box((0, 3.06, 0), (0.30, 0.16, 0.30), _tone(2, LEAF[1]), mat="surface")

    # fallen leaves around the trunk
    for i, (lx, lz) in enumerate(((0.46, 0.34), (-0.52, 0.22), (0.20, -0.50), (-0.30, -0.42),
                                  (0.62, -0.12), (-0.14, 0.56))):
        b.box((lx, 0.015, lz), (0.16, 0.03, 0.12), _tone(i + 5, LEAF[i % 4], 0.08),
              mat="surface", rot=rot_matrix(0, (i * 37) % 180, 0))

    b.normalize((1.9, None, 1.9))
    return b


# ================================================================ GAZEBO ====
def build_gazebo() -> ModelBuilder:
    """Wooden lookout pavilion, 2x2 tiles (4.0 x 4.0 m): stone plinth, plank deck,
    railings on three sides, front steps (+Z), stepped tile hip roof, two lanterns."""
    b = ModelBuilder("gazebo", front="+Z")
    WOOD = "#a5724a"
    WOOD_L = "#c08b58"
    WOOD_D = "#6f4a2b"
    WOOD_DD = "#4e3320"
    STONE = "#8d8677"
    ROOF_A = "#8d6146"
    ROOF_B = "#9d7153"
    ROOF_D = "#a97c5a"
    ROOF_C = "#74503a"
    LANTERN = "#ffc07a"
    CREAM = "#f6e7c6"
    INK = "#3a2a1c"

    # plinth + deck
    b.box((0, 0.07, 0), (3.90, 0.14, 3.90), STONE, mat="surface")
    b.box((0, 0.19, 0), (3.70, 0.10, 3.70), WOOD, mat="wood")
    for i in range(9):
        b.plate((-1.60 + i * 0.40, 0.245, 0), (0.035, 0.004, 3.60), shift(rgba(WOOD), 0.80))

    # posts + head beams
    for sx in (-1.55, 1.55):
        for sz in (-1.55, 1.55):
            b.box((sx, 1.42, sz), (0.24, 2.34, 0.24), WOOD_D, mat="wood")
            b.box((sx, 0.36, sz), (0.32, 0.20, 0.32), WOOD_DD, mat="wood")
    for (cx, cz, sx, sz) in ((0, -1.55, 3.34, 0.18), (-1.55, 0, 0.18, 3.34),
                            (1.55, 0, 0.18, 3.34), (0, 1.55, 3.34, 0.18)):
        b.box((cx, 2.50, cz), (sx, 0.22, sz), WOOD_D, mat="wood")

    # railings on -X, +X, -Z (front +Z stays open for the view)
    for (x0, z0, x1, z1) in ((-1.55, -1.55, -1.55, 1.55), (1.55, -1.55, 1.55, 1.55),
                            (-1.55, -1.55, 1.55, -1.55)):
        horiz = abs(x1 - x0) > abs(z1 - z0)
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        ln = abs(x1 - x0) + abs(z1 - z0)
        size_top = (ln, 0.10, 0.13) if horiz else (0.13, 0.10, ln)
        size_low = (ln, 0.09, 0.11) if horiz else (0.11, 0.09, ln)
        b.box((cx, 1.10, cz), size_top, WOOD_L, mat="wood")
        b.box((cx, 0.62, cz), size_low, WOOD, mat="wood")
        n = 6
        for i in range(n):
            t = (i + 0.5) / n
            px = x0 + (x1 - x0) * t
            pz = z0 + (z1 - z0) * t
            b.box((px, 0.86, pz), (0.09, 0.52, 0.09), WOOD_D, mat="wood")

    # bench + low table inside
    b.box((0, 0.46, 0.75), (2.10, 0.09, 0.52), WOOD_L, mat="wood")
    for sx in (-0.85, 0.85):
        b.box((sx, 0.31, 0.75), (0.13, 0.44, 0.44), WOOD_D, mat="wood")
    b.box((0, 0.46, 0.30), (2.10, 0.09, 0.10), WOOD, mat="wood")
    b.box((0, 0.62, 0.55), (2.10, 0.30, 0.07), WOOD_D, mat="wood")
    b.box((-0.30, 0.38, -0.55), (0.90, 0.09, 0.90), WOOD_L, mat="wood")
    for sx in (-1, 1):
        for sz in (-1, 1):
            b.box((-0.30 + sx * 0.34, 0.26, -0.55 + sz * 0.34), (0.09, 0.24, 0.09),
                  WOOD_D, mat="wood")
    b.cylinder((-0.30, 0.50, -0.55), 0.11, 0.14, "#8f9296", mat="metal", axis="y", seg=10)
    b.sphere((-0.30, 0.60, -0.55), 0.09, "#cfd2d4", mat="metal", seg=6, rings=3)

    # front steps
    b.box((0, 0.20, 1.86), (1.60, 0.10, 0.26), STONE, mat="surface")
    b.box((0, 0.11, 1.92), (1.30, 0.10, 0.20), shift(rgba(STONE), 0.92), mat="surface")

    # stepped tile hip roof (7 courses, steep pavilion pitch ~50 deg)
    base_y, step_y = 2.58, 0.225
    courses = 7
    for i in range(courses):
        y = base_y + i * step_y
        sx = 3.98 - i * 0.36
        sz = 3.98 - i * 0.46
        n = max(3, int(round(sx / 0.50)))
        w = sx / n
        for j in range(n):
            x = -sx / 2 + w / 2 + j * w
            col = shift(rgba(ROOF_A if i % 2 == 0 else ROOF_B), 0.93 + 0.07 * ((j * 5 + i * 3) % 3))
            b.plate((x, y + 0.07, 0), (w * 0.965, 0.14, sz), col)
        for lz in (-sz / 2 + 0.05, sz / 2 - 0.05):
            b.plate((0, y + 0.05, lz), (sx * 0.985, 0.05, 0.09), shift(rgba(ROOF_D), 1.02))
        if i == 0:
            for lz in (-sz / 2 - 0.01, sz / 2 + 0.01):
                b.box((0, y + 0.01, lz), (sx + 0.04, 0.22, 0.06), WOOD_DD, mat="wood")
            for lx in (-sx / 2 - 0.01, sx / 2 + 0.01):
                b.box((lx, y + 0.01, 0), (0.06, 0.22, sz + 0.04), WOOD_DD, mat="wood")
            for k in range(9):
                rx = -1.9 + k * 0.475
                for rz in (-sz / 2 - 0.04, sz / 2 + 0.04):
                    b.box((rx, y - 0.05, rz), (0.09, 0.11, 0.26), WOOD, mat="wood")
    ridge_y = base_y + courses * step_y
    b.plate((0, ridge_y + 0.01, 0), (1.78, 0.14, 0.74), ROOF_D)
    b.box((0, ridge_y + 0.14, 0), (1.66, 0.18, 0.26), shift(rgba(ROOF_C), 1.05), mat="surface")
    for sx in (-0.78, 0.78):
        b.box((sx, ridge_y + 0.10, 0), (0.20, 0.20, 0.40), ROOF_C, mat="surface")
    b.sphere((0, ridge_y + 0.34, 0), 0.11, "#c9a86a", mat="metal", seg=8, rings=4)

    # hanging lanterns + wind chime on the front eave
    for sx in (-1.36, 1.36):
        b.box((sx, 2.44, 1.90), (0.03, 0.24, 0.03), WOOD_DD, mat="wood")
        b.box((sx, 2.26, 1.90), (0.20, 0.22, 0.20), LANTERN, mat="emissive_warm")
        b.box((sx, 2.39, 1.90), (0.24, 0.05, 0.24), WOOD_DD, mat="wood")
        b.box((sx, 2.13, 1.90), (0.24, 0.05, 0.24), WOOD_DD, mat="wood")
    for i in range(3):
        b.box((0.0 + i * 0.16 - 0.16, 2.26 - i * 0.16, 1.96), (0.05, 0.16, 0.03), "#c9a86a", mat="metal")

    # name plaque hung under the front eave, readable from the +Z side
    for sx in (-0.52, 0.52):
        b.box((sx, 2.40, 1.72), (0.045, 0.24, 0.045), WOOD_DD, mat="wood")
    b.box((0, 2.16, 1.72), (1.30, 0.32, 0.07), WOOD_DD, mat="wood")
    b.box((0, 2.16, 1.762), (1.10, 0.20, 0.03), CREAM, mat="surface")
    for i, bx in enumerate((-0.31, 0.0, 0.31)):
        b.box((bx, 2.18, 1.780), (0.21, 0.042, 0.02), INK, mat="surface")
        b.box((bx, 2.13, 1.780), (0.13, 0.032, 0.02), INK, mat="surface")

    b.normalize((4.0, None, 4.0))
    return b


# ============================================================ GROUND TILES ===
def build_road_tile() -> ModelBuilder:
    """2.0 x 2.0 m asphalt road tile (top face y = 0.14): symmetric tone blocks so
    neighbouring tiles meet without a seam, dashed centre line running along Z.
    Place at y = -0.14 to put the road surface exactly on y = 0."""
    b = ModelBuilder("road_tile")
    ASPHALT = "#4a4b52"
    LINE = "#ece5d6"
    n, top, paint = 8, 0.132, 0.008
    for ix in range(n):
        for iz in range(n):
            x = -1.0 + (ix + 0.5) * (2.0 / n)
            z = -1.0 + (iz + 0.5) * (2.0 / n)
            sym = (min(ix, n - 1 - ix) * 3 + min(iz, n - 1 - iz) * 5) % 4
            col = shift(rgba(ASPHALT), 0.955 + 0.03 * sym)
            b.box((x, top / 2, z), (2.0 / n, top, 2.0 / n), col, mat="surface", shade=False)
    # centre dash: 1.0 m dash from z = -1 to 0, 1.0 m gap -> seamless when repeated
    b.plate((0, top + paint / 2, -0.5), (0.11, paint, 1.0), LINE)
    # worn edge studs at the tile boundary (symmetric, so seams line up)
    for sz in (-1.0 + 0.06, 1.0 - 0.06):
        for sx in (-0.62, 0.62):
            b.box((sx, top + 0.003, sz), (0.10, 0.006, 0.10), shift(rgba(ASPHALT), 1.35), mat="surface", shade=False)
    # manhole cover, patch, cracks, fallen leaf
    b.cylinder((0.55, top - 0.004, 0.55), 0.20, 0.012, "#5c5d63", mat="metal", axis="y", seg=14)
    for i in range(4):
        b.plate((0.55, top + 0.004, 0.43 + i * 0.08), (0.30, 0.004, 0.03), shift(rgba(ASPHALT), 0.72))
    b.plate((-0.58, top + 0.003, -0.62), (0.36, 0.006, 0.26), shift(rgba(ASPHALT), 0.78))
    b.plate((0.30, top + 0.003, -0.42), (0.30, 0.006, 0.035), shift(rgba(ASPHALT), 1.22))
    b.plate((0.44, top + 0.003, -0.30), (0.035, 0.006, 0.22), shift(rgba(ASPHALT), 1.22))
    b.box((-0.34, top + 0.004, 0.30), (0.13, 0.008, 0.09), "#b5792f", mat="surface")

    b.normalize((2.0, None, 2.0))
    return b


def build_grass_tile() -> ModelBuilder:
    """2.0 x 2.0 m lawn tile (top face y = 0.14): symmetric clumps, moss, clover and
    tiny flowers that never cross the tile edge, so it repeats without seams.
    Place at y = -0.14 to put the lawn surface just under y = 0."""
    b = ModelBuilder("grass_tile")
    GRASS = "#6b8f43"
    GRASS_D = "#64873e"
    GRASS_L = "#719549"
    MOSS = "#62833d"
    SOIL = "#5b4a30"
    STONE = "#a9a18f"
    top = 0.132          # lawn surface; place the tile at y = -0.14 -> surface ~ y 0
    soil_top = 0.098

    # soil body + a fine, almost uniform lawn course (no visible patchwork)
    b.box((0, soil_top / 2, 0), (2.0, soil_top, 2.0), SOIL, mat="surface", shade=False)
    b.box((0, (soil_top + top) / 2, 0), (2.0, top - soil_top, 2.0), GRASS, mat="surface", shade=False)
    # mown streaks: thin, slightly darker blades of flattened grass (short, inset)
    for i in range(6):
        ang = (i * 37) % 180
        cx = -0.58 + ((i * 53) % 100) / 100 * 1.16
        cz = -0.58 + ((i * 29) % 100) / 100 * 1.16
        ln = 0.34 + 0.10 * (i % 3)
        b.plate((cx, top + 0.0015, cz), (ln, 0.003, 0.042), MOSS, rot=rot_matrix(0, ang, 0))
    for (px, pz) in ((0.30, -0.66), (-0.30, 0.66)):
        b.box((px, top + 0.004, pz), (0.14, 0.008, 0.10), STONE, mat="surface")
    # clover tufts (3 small blades per clump) reaching y = 0.14
    clumps = ((-0.44, 0.16), (0.44, 0.14), (0.16, -0.38), (-0.16, 0.62),
              (0.70, -0.08), (-0.72, -0.14), (0.08, 0.12), (-0.06, -0.70),
              (0.26, 0.42), (-0.32, -0.24), (0.56, 0.32), (-0.54, 0.40))
    for i, (cx, cz) in enumerate(clumps):
        for k in range(3):
            ox = (k - 1) * 0.05
            oz = ((k * 7) % 3 - 1) * 0.045
            b.box((cx + ox, top + 0.004, cz + oz), (0.042, 0.008, 0.042),
                  _tone(i * 5 + k, GRASS_L if k % 2 else GRASS, 0.04), mat="surface")
    for i, (fx, fz, col) in enumerate(((-0.28, 0.44, "#d9cf9c"), (0.36, 0.46, "#d5d0bd"),
                                       (0.52, -0.42, "#d9cf9c"), (-0.46, -0.28, "#cfa2af"))):
        b.box((fx, top + 0.004, fz), (0.042, 0.008, 0.042), col, mat="surface")
        b.box((fx, top + 0.001, fz), (0.026, 0.003, 0.026), GRASS_D, mat="surface")

    b.normalize((2.0, None, 2.0))
    return b


# ================================================================== PROPS ====
def build_props_streetlamp() -> ModelBuilder:
    """Wooden street lamp with a cross arm and three warm bulbs (emissive 3.0),
    plus a small hanging sign and a flower pot at the base."""
    b = ModelBuilder("props_streetlamp", front="+Z")
    WOOD = "#8a5f3c"
    WOOD_D = "#5f4128"
    METAL = "#4a4c50"
    STONE = "#8d8677"
    WARM = "#ffd79b"
    CREAM = "#f6e7c6"
    INK = "#3a2a1c"

    # stone base + post
    b.box((0, 0.07, 0), (0.56, 0.14, 0.56), STONE, mat="surface")
    b.box((0, 0.16, 0), (0.40, 0.06, 0.40), shift(rgba(STONE), 0.92), mat="surface")
    b.box((0, 1.55, 0), (0.17, 2.72, 0.17), WOOD, mat="wood")
    for i in range(4):
        b.box((0, 0.34 + i * 0.62, 0), (0.22, 0.07, 0.22), WOOD_D, mat="wood")
    # cross arm
    b.box((0, 2.86, 0), (1.32, 0.11, 0.13), WOOD_D, mat="wood")
    for sx in (-0.62, 0.62):
        b.box((sx, 3.00, 0), (0.09, 0.26, 0.09), WOOD_D, mat="wood", rot=rot_matrix(0, 0, 18 if sx < 0 else -18))
        b.box((sx * 0.98, 2.74, 0), (0.05, 0.20, 0.05), METAL, mat="metal")
        b.sphere((sx * 0.98, 2.58, 0), 0.095, WARM, mat="emissive_warm", seg=8, rings=4)
        b.box((sx * 0.98, 2.70, 0), (0.13, 0.05, 0.13), METAL, mat="metal")
    # top lantern
    b.box((0, 3.00, 0), (0.30, 0.30, 0.30), WARM, mat="emissive_warm")
    b.box((0, 3.17, 0), (0.38, 0.06, 0.38), WOOD_D, mat="wood")
    b.box((0, 2.84, 0), (0.38, 0.06, 0.38), WOOD_D, mat="wood")
    b.box((0, 3.26, 0), (0.10, 0.12, 0.10), WOOD_D, mat="wood")
    # hanging sign (+Z side)
    b.box((0.30, 2.20, 0.14), (0.03, 0.20, 0.03), METAL, mat="metal")
    b.box((0.30, 2.02, 0.14), (0.66, 0.38, 0.07), WOOD_D, mat="wood")
    b.box((0.30, 2.02, 0.18), (0.52, 0.26, 0.03), CREAM, mat="surface")
    for i, bx in enumerate((0.16, 0.30, 0.44)):
        b.box((bx, 2.04, 0.196), (0.10, 0.04, 0.02), INK, mat="surface")
        b.box((bx, 1.99, 0.196), (0.07, 0.03, 0.02), INK, mat="surface")
    # flower pot
    b.cylinder((0.34, 0.14, 0.34), 0.14, 0.20, "#a06a4a", mat="surface", axis="y", seg=10)
    b.box((0.34, 0.26, 0.34), (0.20, 0.10, 0.20), "#4f7a3a", mat="surface")
    b.box((0.34, 0.32, 0.34), (0.10, 0.07, 0.10), "#d9624a", mat="surface")
    b.cylinder((-0.34, 0.10, -0.30), 0.10, 0.14, "#7d8a6a", mat="metal", axis="y", seg=8)

    b.normalize(None)
    return b


def build_props_bench() -> ModelBuilder:
    """Wooden park bench with a backrest and iron side frames."""
    b = ModelBuilder("props_bench", front="+Z")
    WOOD = "#b07b4c"
    WOOD_L = "#c99663"
    WOOD_D = "#8a5c37"
    IRON = "#3f4145"

    # iron side frames: front leg, back leg, seat rail and a leaning back post (one profile)
    for sx in (-0.78, 0.78):
        b.box((sx, 0.21, 0.19), (0.08, 0.42, 0.08), IRON, mat="metal")
        b.box((sx, 0.21, -0.17), (0.08, 0.42, 0.08), IRON, mat="metal")
        b.box((sx, 0.05, 0.19), (0.15, 0.03, 0.15), IRON, mat="metal")
        b.box((sx, 0.05, -0.17), (0.15, 0.03, 0.15), IRON, mat="metal")
        b.box((sx, 0.42, 0.01), (0.08, 0.06, 0.46), IRON, mat="metal")
        b.box((sx, 0.68, -0.205), (0.08, 0.52, 0.07), IRON, mat="metal", rot=rot_matrix(-10, 0, 0))
    # seat: 3 planks from the front edge back over the back post
    for i, sz in enumerate((0.16, 0.0, -0.16)):
        b.box((0, 0.47, sz), (1.68, 0.055, 0.145), WOOD_L if i == 1 else WOOD, mat="wood")
    b.box((0, 0.435, -0.16), (1.66, 0.05, 0.10), WOOD_D, mat="wood")   # rear seat stringer
    # backrest: three planks sitting straight on the seat's rear edge
    for i, sy in enumerate((0.555, 0.665, 0.775)):
        b.box((0, sy, -0.205 - (sy - 0.555) * 0.17), (1.68, 0.10, 0.05), WOOD if i % 2 == 0 else WOOD_L,
              mat="wood", rot=rot_matrix(-10, 0, 0))
    b.box((0, 0.855, -0.258), (1.72, 0.06, 0.075), WOOD_D, mat="wood", rot=rot_matrix(-10, 0, 0))
    b.box((0, 0.505, -0.196), (1.62, 0.05, 0.06), WOOD_D, mat="wood")   # back support rail
    # armrests on the side frames
    for sx in (-0.83, 0.83):
        b.box((sx, 0.60, 0.0), (0.09, 0.05, 0.58), WOOD_D, mat="wood")
        b.box((sx, 0.52, 0.22), (0.055, 0.17, 0.055), IRON, mat="metal")
    # small details: two fallen leaves + a mug left behind
    b.box((-0.30, 0.500, 0.02), (0.11, 0.02, 0.08), "#b5792f", mat="surface", rot=rot_matrix(0, 22, 0))
    b.box((0.42, 0.505, -0.12), (0.09, 0.02, 0.07), "#c9552f", mat="surface", rot=rot_matrix(0, -14, 0))
    b.cylinder((0.58, 0.555, 0.04), 0.055, 0.11, "#e9e2d2", mat="surface", axis="y", seg=10)

    b.normalize(None)
    return b


# ==================================================================== NPCs ===
# Chibi voxel customers, authored facing +Z (no mirror). They sit on the same floor
# pivot as every other asset: min Y = 0, X/Z bbox centred. ~1.2 m tall, roughly
# 2.6 heads, so they read next to the 1.40 m sedan, the 0.45 m bench seat and the
# 0.95 m snack-stall counter.


def _npc_body(b: ModelBuilder, H: float, cols: dict, *, head_w=0.355, head_d=0.320,
              torso_w=0.458, torso_d=0.268, leg_w=0.132, leg_gap=0.048,
              arm_w=0.104, arm_len=0.300, hair=None) -> dict:
    """Legs / torso / arms / head / ears / hair for a chibi figure of body height H.
    Returns the Y levels and widths the caller hangs a face, hat, pack or tool on."""
    skin, skin_d = cols["skin"], cols["skin_d"]
    top, bottom, shoe = cols["top"], cols["bottom"], cols["shoe"]

    shoe_h = 0.048 * H
    leg_h = 0.250 * H
    torso_h = 0.305 * H
    neck_h = 0.022 * H
    head_h = 0.335 * H
    y_foot = shoe_h
    y_hip = y_foot + leg_h
    y_shoulder = y_hip + torso_h
    y_head_bot = y_shoulder + neck_h
    y_head_top = y_head_bot + head_h
    y_head_c = (y_head_bot + y_head_top) / 2
    leg_x = leg_w / 2 + leg_gap / 2

    # --- shoes (soles + toe cap, toes point +Z) ----------------------------
    for sx in (-1, 1):
        b.box((sx * leg_x, shoe_h * 0.5, 0.030), (leg_w * 1.14, shoe_h, torso_d * 0.84), shoe, mat="surface")
        b.box((sx * leg_x, shoe_h * 0.44, torso_d * 0.42 + 0.040), (leg_w * 1.06, shoe_h * 0.54, 0.055),
              shift(rgba(shoe), 0.78), mat="surface")
    # --- legs --------------------------------------------------------------
    for sx in (-1, 1):
        b.box((sx * leg_x, (y_foot + y_hip) / 2, 0), (leg_w, leg_h, torso_d * 0.66), bottom, mat="surface")
        b.box((sx * leg_x, y_foot + leg_h * 0.09, 0.002), (leg_w * 1.03, leg_h * 0.14, torso_d * 0.68),
              shift(rgba(bottom), 0.90), mat="surface")
    # --- torso + belt ------------------------------------------------------
    b.box((0, (y_hip + y_shoulder) / 2, 0), (torso_w, torso_h, torso_d), top, mat="surface")
    b.box((0, y_hip + 0.020, 0), (torso_w + 0.010, 0.040, torso_d + 0.010),
          cols.get("belt", shift(rgba(top), 0.72)), mat="surface")
    # --- arms + hands ------------------------------------------------------
    arm_top = y_shoulder - 0.018
    arm_bot = arm_top - arm_len
    arm_x = torso_w / 2 + arm_w / 2 - 0.004
    for sx in (-1, 1):
        b.box((sx * arm_x, (arm_top + arm_bot) / 2, 0), (arm_w, arm_len, torso_d * 0.70),
              cols.get("sleeve", top), mat="surface")
        b.box((sx * arm_x, arm_bot - 0.030, 0.010), (arm_w * 1.02, 0.060, torso_d * 0.58), skin, mat="surface")
    # --- neck + head + ears ------------------------------------------------
    b.box((0, (y_shoulder + y_head_bot) / 2, -0.006), (0.126, neck_h + 0.030, 0.126), skin_d, mat="surface")
    b.box((0, y_head_c, 0), (head_w, head_h, head_d), skin, mat="surface")
    b.box((0, y_head_top - 0.012, 0), (head_w * 0.935, 0.024, head_d * 0.935), skin, mat="surface")
    b.box((0, y_head_bot + head_h * 0.075, 0), (head_w * 0.94, head_h * 0.15, head_d * 0.97), skin_d, mat="surface")
    for sx in (-1, 1):
        b.box((sx * (head_w / 2 + 0.008), y_head_c - head_h * 0.02, -0.006),
              (0.028, head_h * 0.20, head_d * 0.26), skin_d, mat="surface")
    # --- hair (skipped when a hat covers the crown) -------------------------
    if hair:
        b.box((0, y_head_top - 0.014, -0.004), (head_w + 0.014, 0.044, head_d + 0.010), hair, mat="surface")
        b.box((0, y_head_c + head_h * 0.18, -head_d / 2 - 0.006), (head_w + 0.010, head_h * 0.58, 0.030),
              hair, mat="surface")
        for sx in (-1, 1):
            b.box((sx * (head_w / 2 + 0.004), y_head_c + head_h * 0.19, -head_d * 0.20),
                  (0.026, head_h * 0.30, head_d * 0.48), hair, mat="surface")
        b.box((0, y_head_c + head_h * 0.36, head_d / 2 - 0.052), (head_w * 0.88, 0.052, 0.132),
              hair, mat="surface")

    return {"H": H, "shoe": shoe_h, "hip": y_hip, "shoulder": y_shoulder,
            "head_bot": y_head_bot, "head_top": y_head_top, "head_c": y_head_c,
            "head_h": head_h, "head_w": head_w, "head_d": head_d,
            "torso_w": torso_w, "torso_d": torso_d,
            "arm_x": arm_x, "arm_top": arm_top, "arm_bot": arm_bot,
            "face_z": head_d / 2}


def _npc_face(b: ModelBuilder, y_c: float, z: float, *, eye="#3a2f27", brow=None,
              mouth="#9c5043", blush=None, glasses=None, stubble=None, smile=True,
              nose="#d8a97f") -> None:
    """Eyes, brows, nose, mouth and optional glasses / stubble / blush. Everything is a
    thin plate sitting 8-16 mm proud of the head front (+Z)."""
    zf = z + 0.008
    b.box((0, y_c - 0.042, zf), (0.028, 0.026, 0.016), nose, mat="surface")
    for sx in (-1, 1):
        ex = sx * 0.070
        b.box((ex, y_c + 0.008, zf), (0.060, 0.062, 0.014), eye, mat="surface")
        if brow:
            b.box((ex, y_c + 0.066, zf), (0.068, 0.013, 0.012), brow, mat="surface")
    if stubble:
        b.box((0, y_c - 0.066, zf), (0.104, 0.014, 0.012), stubble, mat="surface")
    b.box((0, y_c - 0.100, zf), (0.048, 0.017, 0.012), mouth, mat="surface")
    if smile:
        for sx in (-1, 1):
            b.box((sx * 0.034, y_c - 0.091, zf), (0.015, 0.013, 0.012), mouth, mat="surface")
    if blush:
        for sx in (-1, 1):
            b.box((sx * 0.120, y_c - 0.056, zf), (0.042, 0.024, 0.012), blush, mat="surface")
    if glasses:
        gz = zf + 0.012
        for sx in (-1, 1):
            ex = sx * 0.072
            b.box((ex, y_c + 0.054, gz), (0.110, 0.013, 0.012), glasses, mat="surface")   # top bar
            b.box((ex, y_c - 0.030, gz), (0.110, 0.013, 0.012), glasses, mat="surface")   # bottom bar
            b.box((ex + sx * 0.049, y_c + 0.012, gz), (0.013, 0.084, 0.012), glasses, mat="surface")
            b.box((ex - sx * 0.049, y_c + 0.012, gz), (0.013, 0.084, 0.012), glasses, mat="surface")
            b.box((sx * 0.122, y_c + 0.022, z - 0.030), (0.012, 0.015, 0.094), glasses, mat="surface")
        b.box((0, y_c + 0.026, gz), (0.046, 0.015, 0.012), glasses, mat="surface")           # bridge


def _npc_hat_bucket(b: ModelBuilder, y_top: float, w: float, d: float, col: str,
                    band: str, rise: float = 0.100) -> None:
    """Wide soft brim + a two-step crown that domes over (bucket / hiking hat)."""
    b.box((0, y_top + 0.014, 0.006), (w, 0.030, d), col, mat="surface")
    b.box((0, y_top + 0.004, 0.006), (w * 0.965, 0.018, d * 0.965), shift(rgba(col), 0.86), mat="surface")
    crown_h = rise * 0.70
    b.box((0, y_top + 0.030 + crown_h * 0.50, -0.004), (w * 0.660, crown_h, d * 0.690), col, mat="surface")
    b.box((0, y_top + 0.030 + crown_h + 0.018, -0.004), (w * 0.552, 0.040, d * 0.578),
          shift(rgba(col), 1.05), mat="surface")
    b.box((0, y_top + 0.030 + 0.018, -0.004), (w * 0.685, 0.034, d * 0.712), band, mat="surface")


def _npc_cap(b: ModelBuilder, y_top: float, w: float, d: float, col: str, band: str,
             visor: str, badge=None) -> None:
    """Baseball / work cap with a forward visor."""
    b.box((0, y_top + 0.046, -0.012), (w * 0.980, 0.070, d * 0.960), col, mat="surface")
    b.box((0, y_top + 0.092, -0.012), (w * 0.940, 0.026, d * 0.920), shift(rgba(col), 1.06), mat="surface")
    b.box((0, y_top + 0.012, -0.006), (w * 0.990, 0.030, d * 0.980), band, mat="surface")
    b.box((0, y_top + 0.024, d * 0.50), (w * 0.860, 0.022, d * 0.520), visor, mat="surface")
    if badge:
        b.box((0, y_top + 0.052, d * 0.48 + 0.004), (0.060, 0.036, 0.014), badge, mat="surface")


# ---------------------------------------------------------------- TRAVELER --
def build_npc_traveler() -> ModelBuilder:
    """Backpacker: soft khaki bucket hat, olive field jacket, big canvas pack with a
    bedroll on top, camera on a strap and a canteen on the hip."""
    b = ModelBuilder("npc_traveler", front="+Z")
    SKIN, SKIN_D = "#eec49c", "#d8a97f"
    HAT, HAT_D = "#c3ac78", "#8f7d55"
    JACKET, JACKET_D = "#7d8c60", "#5f6d48"
    JEANS = "#4c5769"
    BOOT = "#6d4c33"
    PACK, PACK_D = "#8d6242", "#6b4930"
    STRAP = "#4f3a29"
    CAM, LENS = "#2e3036", "#46596b"
    CANTEEN = "#5f7a5a"

    m = _npc_body(b, 1.150, {"skin": SKIN, "skin_d": SKIN_D, "top": JACKET,
                             "bottom": JEANS, "shoe": BOOT, "sleeve": JACKET_D,
                             "belt": "#3f3325"},
                  head_w=0.358, head_d=0.322, torso_w=0.458, torso_d=0.268)
    td, hc = m["torso_d"], m["head_c"]

    # jacket front: zip line, chest pockets, collar
    b.box((0, (m["hip"] + m["shoulder"]) / 2, td / 2 + 0.004), (0.026, m["shoulder"] - m["hip"] - 0.05, 0.012),
          JACKET_D, mat="surface")
    for sx in (-1, 1):
        b.box((sx * 0.118, m["hip"] + 0.250, td / 2 + 0.006), (0.120, 0.090, 0.016), JACKET_D, mat="surface")
        b.box((sx * 0.118, m["hip"] + 0.250, td / 2 + 0.014), (0.096, 0.014, 0.008), shift(rgba(JACKET_D), 1.18),
              mat="surface")
        b.box((sx * 0.070, m["shoulder"] - 0.010, td / 2 - 0.030), (0.110, 0.060, 0.090), JACKET, mat="surface",
              rot=rot_matrix(-14, 0, 0))

    # shoulder straps of the pack, over the shoulders and down the chest
    for sx in (-1, 1):
        b.box((sx * 0.112, m["shoulder"] - 0.004, td * 0.20), (0.052, 0.034, td * 0.62), STRAP, mat="surface")
        b.box((sx * 0.112, (m["hip"] + m["shoulder"]) / 2 + 0.02, td / 2 + 0.004), (0.050, 0.230, 0.014),
              STRAP, mat="surface")
        b.box((sx * 0.112, m["hip"] + 0.120, td / 2 + 0.012), (0.062, 0.040, 0.014), "#8a8f92", mat="metal")

    # canvas pack on the back, with a flap, a bedroll and a side pocket
    pack_z = -(td / 2 + 0.100)
    b.box((0, m["hip"] + 0.230, pack_z), (0.360, 0.400, 0.200), PACK, mat="surface")
    b.box((0, m["hip"] + 0.430, pack_z), (0.372, 0.100, 0.212), shift(rgba(PACK), 1.10), mat="surface")
    b.box((0, m["hip"] + 0.382, pack_z + 0.107), (0.300, 0.026, 0.014), PACK_D, mat="surface")
    b.cylinder((0, m["hip"] + 0.500, pack_z), 0.058, 0.330, "#b8a173", mat="surface", axis="x", seg=10)
    b.box((0, m["hip"] + 0.220, pack_z - 0.102), (0.300, 0.240, 0.026), PACK_D, mat="surface")
    b.box((-0.202, m["hip"] + 0.200, pack_z), (0.070, 0.170, 0.150), PACK_D, mat="surface")
    b.box((-0.206, m["hip"] + 0.200, pack_z + 0.062), (0.048, 0.100, 0.030), shift(rgba(PACK), 0.86), mat="surface")

    # camera on a chest strap
    cam_y = m["hip"] + 0.330
    b.box((0.020, cam_y, td / 2 + 0.048), (0.148, 0.096, 0.072), CAM, mat="surface")
    b.box((0.020, cam_y + 0.026, td / 2 + 0.086), (0.070, 0.026, 0.026), "#4a4c52", mat="surface")
    b.cylinder((0.020, cam_y - 0.004, td / 2 + 0.088), 0.036, 0.048, LENS, mat="glass", axis="z", seg=12)
    b.cylinder((0.020, cam_y - 0.004, td / 2 + 0.096), 0.020, 0.040, "#1c2732", mat="surface", axis="z", seg=10)
    b.box((0.020, cam_y + 0.048, td / 2 + 0.050), (0.020, 0.030, 0.030), LENS, mat="surface")
    for sx in (-1, 1):
        b.box((sx * 0.062, cam_y + 0.118, td / 2 + 0.030), (0.030, 0.230, 0.014), STRAP, mat="surface",
              rot=rot_matrix(0, 0, -sx * 13))

    # canteen + a small towel hanging on the other hip
    b.cylinder((-0.248, m["hip"] + 0.060, -0.020), 0.052, 0.140, CANTEEN, mat="surface", axis="y", seg=10)
    b.cylinder((-0.248, m["hip"] + 0.134, -0.020), 0.026, 0.040, "#8d8f92", mat="metal", axis="y", seg=8)
    b.box((0.244, m["hip"] + 0.050, 0.020), (0.032, 0.160, 0.090), "#e4dcc8", mat="surface")

    # head: face, a bit of dark hair under the brim, then the bucket hat
    _npc_face(b, hc, m["face_z"], eye="#3d3128", brow="#5a4632", mouth="#8a4a3f",
              blush="#d98f74", nose=SKIN_D)
    b.box((0, m["head_top"] - 0.010, m["head_d"] / 2 - 0.036), (0.352, 0.052, 0.120), "#4a3627", mat="surface")
    _npc_hat_bucket(b, m["head_top"], 0.436, 0.412, HAT, HAT_D, rise=0.100)

    b.normalize(None)
    return b


# ------------------------------------------------------------------ DRIVER --
def build_npc_driver() -> ModelBuilder:
    """Bus / truck driver: navy cap with a badge, hi-vis vest with reflective bands
    over a work shirt, stubby build, tumbler in one hand."""
    b = ModelBuilder("npc_driver", front="+Z")
    SKIN, SKIN_D = "#e0aa7c", "#c9915f"
    VEST, VEST_D = "#d9e04b", "#b0b730"
    SHIRT, SHIRT_D = "#5c6c7c", "#4b596a"
    REFL = "#d9dfdd"
    PANTS = "#343e4e"
    BOOT = "#2c2926"
    CAP, CAP_D = "#2b3550", "#1e2740"

    m = _npc_body(b, 1.210, {"skin": SKIN, "skin_d": SKIN_D, "top": SHIRT,
                             "bottom": PANTS, "shoe": BOOT, "sleeve": SHIRT_D,
                             "belt": "#232a36"},
                  head_w=0.368, head_d=0.330, torso_w=0.492, torso_d=0.292,
                  leg_w=0.142, arm_w=0.112)
    td = m["torso_d"]
    chest_y = m["hip"] + (m["shoulder"] - m["hip"]) * 0.55

    # work shirt collar + rolled short sleeves
    for sx in (-1, 1):
        b.box((sx * 0.062, m["shoulder"] - 0.014, td / 2 - 0.020), (0.104, 0.048, 0.086), SHIRT, mat="surface",
              rot=rot_matrix(-12, 0, 0))
    for sx in (-1, 1):
        b.box((sx * m["arm_x"], m["arm_top"] - 0.090, 0), (0.132, 0.070, td * 0.74), SHIRT_D, mat="surface")

    # hi-vis vest: front panels, shoulder caps and a back panel.
    # Each layer of the front stack sits in its own 4 mm slice of depth so no two
    # faces are ever coplanar (coplanar faces z-fight in the z-buffer renderer).
    z_panel = td / 2 + 0.011      # front panel  : td/2 .. td/2+0.022
    z_band = td / 2 + 0.028       # reflective band: +0.022 .. +0.034
    z_brace = td / 2 + 0.040      # brace        : +0.034 .. +0.046
    for sx in (-1, 1):
        b.box((sx * 0.116, (m["hip"] + m["shoulder"]) / 2 + 0.020, z_panel),
              (0.196, m["shoulder"] - m["hip"] - 0.060, 0.022), VEST, mat="surface")
        b.box((sx * 0.150, m["shoulder"] + 0.004, -0.004), (0.150, 0.050, td * 0.92), VEST, mat="surface")
    b.box((0, (m["hip"] + m["shoulder"]) / 2 + 0.020, -td / 2 - 0.011),
          (0.440, m["shoulder"] - m["hip"] - 0.060, 0.022), VEST, mat="surface")
    # reflective bands: two horizontal (chest, waist) + a brace on each front panel
    for yb in (chest_y, chest_y - 0.128):
        b.box((0, yb, z_band), (0.436, 0.034, 0.012), REFL, mat="surface")
        b.box((0, yb, -td / 2 - 0.028), (0.436, 0.034, 0.012), REFL, mat="surface")
        for sx in (-1, 1):
            b.box((sx * (m["torso_w"] / 2 + 0.002), yb, 0.0), (0.014, 0.038, td * 0.88), REFL, mat="surface")
    for sx in (-1, 1):
        b.box((sx * 0.116, (m["hip"] + m["shoulder"]) / 2 + 0.010, z_brace), (0.032, 0.300, 0.012),
              REFL, mat="surface")
    # vest zip
    b.box((0, (m["hip"] + m["shoulder"]) / 2 + 0.020, z_brace), (0.020, 0.300, 0.012), VEST_D,
          mat="surface")

    # name tag on the chest (reads as a small white plate)
    b.box((0.150, chest_y + 0.062, td / 2 + 0.052), (0.088, 0.034, 0.010), "#f4f1e6", mat="surface")

    # tumbler in the -X hand (the side the preview camera sees)
    tum_y = m["arm_bot"] + 0.010
    b.cylinder((-m["arm_x"] - 0.020, tum_y, td * 0.55), 0.050, 0.150, "#e7e0cf", mat="surface", axis="y", seg=12)
    b.cylinder((-m["arm_x"] - 0.020, tum_y + 0.086, td * 0.55), 0.052, 0.030, "#3b3d42", mat="surface", axis="y", seg=12)
    b.cylinder((-m["arm_x"] - 0.020, tum_y + 0.014, td * 0.55), 0.052, 0.040, "#8d8f92", mat="metal", axis="y", seg=12)

    # face: friendly, moustache + stubble, then the cap
    _npc_face(b, m["head_c"], m["face_z"], eye="#3a2f27", brow="#3d2f24", mouth="#8a4a3d",
              stubble="#7a5f4a", nose=SKIN_D)
    b.box((0, m["head_c"] - 0.070, m["face_z"] + 0.010), (0.090, 0.017, 0.014), "#4b3729", mat="surface")
    for sx in (-1, 1):
        b.box((sx * 0.034, m["head_c"] - 0.083, m["face_z"] + 0.010), (0.022, 0.013, 0.014), "#4b3729", mat="surface")
    _npc_cap(b, m["head_top"], 0.404, 0.360, CAP, CAP_D, "#151b2a", badge="#d9b24c")

    b.normalize(None)
    return b


# ------------------------------------------------------------------- HIKER --
def build_npc_hiker() -> ModelBuilder:
    """Hiker: wide khaki brim hat, red shell jacket with navy panels, beige cargo
    trousers with knee patches, blue daypack and a pair of trekking poles."""
    b = ModelBuilder("npc_hiker", front="+Z")
    SKIN, SKIN_D = "#e7b487", "#cf996a"
    HAT, HAT_D = "#a9a06b", "#7f7a4e"
    RED, RED_D = "#c14a34", "#9c3928"
    NAVY, NAVY_D = "#31435c", "#26364b"
    CARGO, CARGO_D = "#b1a173", "#918457"
    BOOT = "#5b4230"
    PACK, PACK_D = "#2f5570", "#26455c"
    POLE = "#4a4d52"

    m = _npc_body(b, 1.128, {"skin": SKIN, "skin_d": SKIN_D, "top": RED,
                             "bottom": CARGO, "shoe": BOOT, "sleeve": RED_D,
                             "belt": "#4a4030"},
                  head_w=0.356, head_d=0.322, torso_w=0.462, torso_d=0.270)
    td = m["torso_d"]

    # jacket colour blocking: navy yoke, side panels and a zip line
    b.box((0, m["shoulder"] - 0.070, 0), (m["torso_w"] + 0.012, 0.120, td + 0.012), NAVY, mat="surface")
    for sx in (-1, 1):
        b.box((sx * (m["torso_w"] / 2 + 0.003), m["hip"] + 0.130, 0), (0.020, 0.230, td * 0.86), NAVY_D,
              mat="surface")
        b.box((sx * 0.098, m["hip"] + 0.150, td / 2 + 0.008), (0.180, 0.150, 0.014), RED_D, mat="surface")
    b.box((0, (m["hip"] + m["shoulder"]) / 2, td / 2 + 0.006), (0.028, m["shoulder"] - m["hip"] - 0.06, 0.014),
          NAVY, mat="surface")
    for sx in (-1, 1):
        b.box((sx * 0.058, m["shoulder"] - 0.020, td / 2 - 0.026), (0.100, 0.052, 0.084), RED, mat="surface",
              rot=rot_matrix(-12, 0, 0))
    b.box((0, m["shoulder"] - 0.062, td / 2 + 0.010), (0.040, 0.030, 0.014), "#e0dcc8", mat="surface")

    # cargo pockets on the thighs + darker knee patches
    for sx in (-1, 1):
        b.box((sx * 0.098, m["hip"] - 0.080, td * 0.34 + 0.006), (0.110, 0.100, 0.018), CARGO_D, mat="surface")
        b.box((sx * 0.098, m["hip"] - 0.170, td * 0.34 + 0.006), (0.110, 0.060, 0.018), "#7d7550", mat="surface")

    # daypack
    pz = -(td / 2 + 0.082)
    b.box((0, m["hip"] + 0.210, pz), (0.300, 0.330, 0.160), PACK, mat="surface")
    b.box((0, m["hip"] + 0.372, pz), (0.310, 0.070, 0.170), PACK_D, mat="surface")
    b.box((0, m["hip"] + 0.170, pz - 0.084), (0.230, 0.180, 0.022), PACK_D, mat="surface")
    b.box((0, m["hip"] + 0.170, pz - 0.094), (0.180, 0.130, 0.014), "#5f7a52", mat="surface")
    for sx in (-1, 1):
        b.box((sx * 0.104, m["hip"] + 0.250, pz + 0.086), (0.046, 0.300, 0.020), PACK_D, mat="surface")
        b.box((sx * 0.104, m["shoulder"] - 0.004, td * 0.18), (0.048, 0.032, td * 0.60), PACK_D, mat="surface")

    # trekking poles, one in each hand, tips on the ground
    for sx in (-1, 1):
        px = sx * (m["arm_x"] + 0.040)
        b.box((px, m["arm_bot"] * 0.55, td * 0.30), (0.034, m["arm_bot"] * 1.10, 0.034), POLE, mat="metal",
              rot=rot_matrix(0, 0, -sx * 4))
        b.box((px + sx * 0.012, m["arm_bot"] + 0.010, td * 0.30), (0.052, 0.130, 0.052), "#2c2e31", mat="surface",
              rot=rot_matrix(0, 0, -sx * 4))
        b.box((px, 0.028, td * 0.30), (0.052, 0.014, 0.070), "#2c2e31", mat="surface")   # basket
        b.box((px, 0.008, td * 0.30), (0.016, 0.020, 0.016), "#8d9092", mat="metal")    # tip

    # face + hat
    _npc_face(b, m["head_c"], m["face_z"], eye="#3a2f27", brow="#4d3a28", mouth="#8a4a3f",
              blush="#d98f74", nose=SKIN_D)
    b.box((0, m["head_top"] - 0.012, m["head_d"] / 2 - 0.040), (0.348, 0.050, 0.110), "#4a3627", mat="surface")
    _npc_hat_bucket(b, m["head_top"], 0.462, 0.436, HAT, HAT_D, rise=0.112)

    b.normalize(None)
    return b


# ------------------------------------------------------------------ OFFICE --
def build_npc_office() -> ModelBuilder:
    """Business traveller: navy overcoat over a shirt and tie, glasses, neat dark
    hair, leather briefcase in the -X hand, phone in the other."""
    b = ModelBuilder("npc_office", front="+Z")
    SKIN, SKIN_D = "#f0c69f", "#d9ab81"
    HAIR = "#2c2622"
    COAT, COAT_D = "#303b53", "#263044"
    SHIRT = "#eef1f4"
    TIE = "#8e3b40"
    PANTS = "#3b4253"
    SHOE = "#20232a"
    CASE, CASE_D = "#6d4b34", "#553a29"
    FRAME = "#2b2926"

    m = _npc_body(b, 1.320, {"skin": SKIN, "skin_d": SKIN_D, "top": COAT,
                             "bottom": PANTS, "shoe": SHOE, "sleeve": COAT_D,
                             "belt": "#1c2230"}, hair=HAIR,
                  head_w=0.362, head_d=0.326, torso_w=0.470, torso_d=0.272)
    td = m["torso_d"]

    # overcoat skirt below the waist + two front edges with buttons
    b.box((0, m["hip"] - 0.030, 0), (m["torso_w"] + 0.020, 0.190, td + 0.016), COAT, mat="surface")
    b.box((0, m["hip"] - 0.128, 0), (m["torso_w"] + 0.008, 0.020, td + 0.006), COAT_D, mat="surface")
    for sx in (-1, 1):
        b.box((sx * 0.098, m["hip"] - 0.026, td / 2 + 0.008), (0.022, 0.210, 0.014), COAT_D, mat="surface")
        b.box((sx * 0.130, m["hip"] - 0.060 + (sx + 1) * 0.030, td / 2 + 0.010), (0.028, 0.028, 0.012),
              "#8c7a55", mat="metal")

    # open front: shirt panel, tie, lapels, coat zip edges
    b.box((0, (m["hip"] + m["shoulder"]) / 2 - 0.010, td / 2 + 0.004), (0.150, m["shoulder"] - m["hip"] - 0.030, 0.016),
          SHIRT, mat="surface")
    b.box((0, (m["hip"] + m["shoulder"]) / 2 + 0.030, td / 2 + 0.014), (0.048, 0.190, 0.014), TIE, mat="surface")
    b.box((0, m["shoulder"] - 0.062, td / 2 + 0.016), (0.070, 0.044, 0.014), TIE, mat="surface")
    for sx in (-1, 1):
        b.box((sx * 0.086, m["shoulder"] - 0.086, td / 2 + 0.010), (0.080, 0.170, 0.018), COAT_D, mat="surface",
              rot=rot_matrix(0, 0, sx * 9))
        b.box((sx * 0.050, m["shoulder"] - 0.012, td / 2 - 0.030), (0.108, 0.052, 0.090), SHIRT, mat="surface",
              rot=rot_matrix(-14, 0, 0))

    # briefcase hanging from the -X hand
    cs_y = m["arm_bot"] - 0.150
    cs_x = -m["arm_x"] - 0.070
    b.box((cs_x, cs_y, 0.030), (0.100, 0.250, 0.330), CASE, mat="surface")
    b.box((cs_x - 0.052, cs_y, 0.030), (0.014, 0.230, 0.310), CASE_D, mat="surface")
    b.box((cs_x, cs_y + 0.020, 0.030), (0.106, 0.016, 0.334), CASE_D, mat="surface")
    for sz in (-0.090, 0.150):
        b.box((cs_x - 0.055, cs_y + 0.010, sz), (0.016, 0.032, 0.036), "#a89a6e", mat="metal")
    b.box((cs_x + 0.010, cs_y + 0.152, 0.030), (0.026, 0.070, 0.090), CASE_D, mat="surface")   # handle
    b.box((cs_x + 0.010, cs_y + 0.190, 0.030), (0.030, 0.040, 0.050), SKIN_D, mat="surface")   # hand

    # phone in the other hand, held out in front of the hip
    b.box((m["arm_x"] - 0.030, m["arm_bot"] + 0.050, td / 2 + 0.030), (0.022, 0.130, 0.076), "#23262b",
          mat="surface", rot=rot_matrix(-16, 0, 0))
    b.box((m["arm_x"] - 0.030, m["arm_bot"] + 0.050, td / 2 + 0.042), (0.008, 0.108, 0.060),
          "#7fa6bd", mat="emissive_window", rot=rot_matrix(-16, 0, 0))

    # face with glasses
    _npc_face(b, m["head_c"], m["face_z"], eye="#342b25", brow=HAIR, mouth="#8a5048",
              glasses=FRAME, nose=SKIN_D)

    b.normalize(None)
    return b


# ============================================================ ANNEX (5차) ==
def _annex_door(b: ModelBuilder, cx: float, z: float, w: float, h: float,
                leaf: str, panel: str, knobs: bool = True, frame: str = WOOD_MID) -> None:
    """A framed door on a +Z wall, standing a little proud of `z`."""
    for sx in (-1, 1):
        b.box((cx + sx * (w / 2 + 0.04), h / 2 + 0.05, z + 0.015), (0.075, h + 0.10, 0.06), frame, mat="wood")
    b.box((cx, h + 0.05, z + 0.015), (w + 0.15, 0.09, 0.06), frame, mat="wood")
    b.box((cx, h / 2 + 0.03, z), (w, h, 0.05), leaf, mat="wood")
    # two recessed panels + a kick plate
    for py, ph in ((h * 0.70, h * 0.34), (h * 0.32, h * 0.30)):
        b.box((cx, py + ph / 2, z + 0.027), (w * 0.70, ph, 0.006), panel, mat="wood")
    b.box((cx, 0.16, z + 0.028), (w * 0.86, 0.14, 0.008), "#5a5f63", mat="surface")
    if knobs:
        b.box((cx + w * 0.34, h * 0.52, z + 0.05), (0.05, 0.05, 0.05), "#b9a471", mat="surface")


def _pictogram(b: ModelBuilder, cx: float, cy: float, z: float, plate: str, woman: bool) -> None:
    """Men / women door sign: a coloured plate with a white block figure."""
    b.box((cx, cy, z), (0.38, 0.34, 0.03), "#2f3237", mat="surface")
    b.box((cx, cy, z + 0.018), (0.34, 0.30, 0.02), plate, mat="surface")
    w = "#f6f2e8"
    zz = z + 0.031
    # head
    b.box((cx, cy + 0.088, zz), (0.072, 0.072, 0.010), w, mat="surface")
    if woman:
        b.box((cx, cy + 0.034, zz), (0.078, 0.052, 0.010), w, mat="surface")
        for sx in (-1, 1):
            b.box((cx + sx * 0.036, cy - 0.028, zz), (0.076, 0.095, 0.010), w, mat="surface",
                  rot=rot_matrix(0, 0, -sx * 13))
            b.box((cx + sx * 0.021, cy - 0.086, zz), (0.028, 0.048, 0.010), w, mat="surface")
            b.box((cx + sx * 0.070, cy + 0.020, zz), (0.024, 0.070, 0.010), w, mat="surface",
                  rot=rot_matrix(0, 0, -sx * 8))
    else:
        b.box((cx, cy + 0.014, zz), (0.088, 0.086, 0.010), w, mat="surface")
        for sx in (-1, 1):
            b.box((cx + sx * 0.064, cy + 0.020, zz), (0.026, 0.072, 0.010), w, mat="surface")
            b.box((cx + sx * 0.028, cy - 0.072, zz), (0.030, 0.078, 0.010), w, mat="surface")


def _annex_dot(b: ModelBuilder, cx: float, cy: float, z: float, r: float, color, mat: str) -> None:
    """Flat pixel dot (a thin box) used for pictogram heads / bulbs."""
    b.box((cx, cy, z), (r * 2, r * 2, 0.010), color, mat=mat)


def build_restroom() -> ModelBuilder:
    """Public restroom annex (뮤즈 5차 배치). Footprint exactly 2.00 x 2.00 m (1x1 tile).

    Two stalls, two doors on the +Z front with a men/woman pictogram plate over
    each, a blue-grey slate roof that reads apart from the main hall's warm tiles,
    an eave board + gutter, a louvered vent window, two warm wall lamps and a small
    hanging board. Authored facing +Z; only the shared M_Surface / M_Wood /
    M_EmissiveWindow / M_EmissiveWarm materials are used.
    """
    b = ModelBuilder("restroom", front="+Z")
    WX, ZF, ZB, T = 0.86, 0.78, -0.80, 0.12
    BASE, TOP = 0.06, 2.22

    # --- footing, floor and entry slabs -----------------------------------
    b.box((0, 0.03, 0), (1.96, 0.06, 1.96), STONE, mat="surface")
    b.box((0, 0.066, 0.0), (1.82, 0.014, 1.82), "#b6b0a2", mat="surface")
    for sx in (-0.42, 0.42):
        b.box((sx, 0.028, 0.90), (0.70, 0.056, 0.16), STONE, mat="surface")
        b.box((sx, 0.006, 0.965), (0.66, 0.040, 0.07), "#a8a193", mat="surface")

    # --- walls: plaster shell, two door openings in the front -------------
    wh = TOP - BASE
    wy = BASE + wh / 2
    b.box((0, wy, ZB), (WX * 2, wh, T), PLASTER, mat="surface")
    b.box((-WX, wy, -0.01), (T, wh, 1.60), PLASTER_SH, mat="surface")
    b.box((WX, wy, -0.01), (T, wh, 1.60), PLASTER_SH, mat="surface")
    b.box((-0.78, wy, ZF), (0.16, wh, T), PLASTER, mat="surface")
    b.box((0.0, wy, ZF), (0.28, wh, T), PLASTER, mat="surface")
    b.box((0.78, wy, ZF), (0.16, wh, T), PLASTER, mat="surface")
    b.box((0, 1.98, ZF), (1.72, 0.36, T), PLASTER, mat="surface")
    # --- white tiled wainscot on back / sides / front piers ---------------
    b.box((0, 0.52, ZB - T / 2 - 0.012), (1.72, 0.92, 0.024), TILE_WHITE, mat="surface")
    for sx in (-WX - T / 2 - 0.012, WX + T / 2 + 0.012):
        b.box((sx, 0.52, -0.01), (0.024, 0.92, 1.60), TILE_WHITE, mat="surface")
    for (fx, fw) in ((-0.78, 0.16), (0.0, 0.28), (0.78, 0.16)):
        b.box((fx, 0.52, ZF + T / 2 + 0.012), (fw, 0.92, 0.024), TILE_WHITE, mat="surface")
    for i in range(4):
        ty = 0.20 + i * 0.23
        b.box((0, ty, ZB - T / 2 - 0.026), (1.72, 0.012, 0.006), "#c3bdad", mat="surface")
        for sx in (-WX - T / 2 - 0.026, WX + T / 2 + 0.026):
            b.box((sx, ty, -0.01), (0.006, 0.012, 1.60), "#c3bdad", mat="surface")
        for (fx, fw) in ((-0.78, 0.16), (0.0, 0.28), (0.78, 0.16)):
            b.box((fx, ty, ZF + T / 2 + 0.026), (fw, 0.012, 0.006), "#c3bdad", mat="surface")

    # --- corner posts + top plate ring ------------------------------------
    for (px, pz) in ((-WX - 0.02, ZB - 0.02), (WX + 0.02, ZB - 0.02),
                     (-WX - 0.02, ZF + 0.02), (WX + 0.02, ZF + 0.02)):
        b.box((px, wy, pz), (0.16, wh + 0.04, 0.16), WOOD_DARK, mat="wood")
    b.box((0, TOP + 0.03, 0), (1.86, 0.10, 1.80), WOOD_MID, mat="wood")

    # --- two doors + pictogram plates -------------------------------------
    for sx, plate, woman in ((-0.42, PAINT_M, False), (0.42, PAINT_W, True)):
        _annex_door(b, sx, ZF + T / 2 + 0.01, 0.56, 1.74, "#9a8b72", "#87795f")
        # small lit window in the door leaf so the door reads at dusk
        b.box((sx, 1.48, ZF + T / 2 + 0.034), (0.30, 0.28, 0.010), LANTERN, mat="emissive_window")
        b.box((sx, 1.48, ZF + T / 2 + 0.042), (0.34, 0.32, 0.010), WOOD_MID, mat="wood")
        b.box((sx, 1.48, ZF + T / 2 + 0.048), (0.28, 0.26, 0.010), LANTERN, mat="emissive_window")
        _pictogram(b, sx, 1.99, ZF + T / 2 + 0.02, plate, woman)

    # --- name board on the front eave, above the doors --------------------
    for sx in (-0.34, 0.34):
        b.box((sx, 2.42, 0.995), (0.04, 0.20, 0.04), WOOD_DARK, mat="wood")
    b.box((0, 2.56, 0.99), (0.94, 0.24, 0.05), WOOD_DARK, mat="wood")
    b.box((0, 2.56, 1.019), (0.82, 0.15, 0.02), CREAM, mat="surface")
    for bx in (-0.26, 0.0, 0.26):
        b.box((bx, 2.58, 1.031), (0.14, 0.045, 0.010), INK, mat="surface")
        b.box((bx, 2.53, 1.031), (0.10, 0.030, 0.010), INK, mat="surface")

    # (the door windows carry most of the light; the two wall lamps are the
    # "벽등(발광)" detail Muz asked for, kept small so the signs stay readable)

    # --- warm wall lamps on the front piers --------------------------------
    for sx in (-0.78, 0.78):
        b.box((sx, 1.84, ZF + T / 2 + 0.03), (0.14, 0.22, 0.06), WOOD_DARK, mat="wood")
        b.box((sx, 1.82, ZF + T / 2 + 0.070), (0.075, 0.10, 0.05), LANTERN, mat="emissive_warm")
        b.box((sx, 1.955, ZF + T / 2 + 0.055), (0.18, 0.03, 0.12), WOOD_DEEP, mat="wood")
    # --- louvered vent window (back + -X side) ----------------------------
    b.box((0.10, 1.70, ZB - T / 2 - 0.004), (0.46, 0.30, 0.010), WARM_HI, mat="emissive_window")
    for i in range(4):
        b.box((0.10, 1.585 + i * 0.075, ZB - T / 2 - 0.022), (0.50, 0.036, 0.030), STEEL_B, mat="surface")
    b.box((-WX - T / 2 - 0.004, 1.64, -0.50), (0.010, 0.20, 0.26), WARM_HI, mat="emissive_window")
    for i in range(3):
        b.box((-WX - T / 2 - 0.022, 1.575 + i * 0.048, -0.50), (0.030, 0.028, 0.30), STEEL_B, mat="surface")

    # --- gutter + downpipe on the -X flank --------------------------------
    b.box((0, 2.26, 1.03), (1.98, 0.05, 0.06), STEEL_B, mat="surface")
    b.cylinder((-0.985, 1.12, 0.72), 0.035, 2.16, STEEL_B, mat="surface", axis="y", seg=8)
    b.box((-0.94, 2.24, 0.72), (0.09, 0.05, 0.05), STEEL_B, mat="surface")

    # --- slate roof: 6 stepped courses, slate joints + course lips --------
    base_y, step_y = 2.26, 0.105
    courses = 6
    for i in range(courses):
        y = base_y + i * step_y
        sx = 2.00 - i * 0.17
        sz = 2.00 - i * 0.33
        col = shift(rgba(SLATE_A if i % 2 == 0 else SLATE_B), 1.0 + 0.02 * (i % 2))
        b.plate((0, y + 0.055, 0), (sx, 0.10, sz), col)
        # slate joints every 0.50 m + a darker rim all round
        n_j = max(2, int(round(sx / 0.50)))
        for j in range(1, n_j):
            jx = -sx / 2 + j * (sx / n_j)
            b.plate((jx, y + 0.060, 0), (0.020, 0.09, sz * 0.99), shift(rgba(SLATE_D), 0.98))
        for lz in (-sz / 2 + 0.035, sz / 2 - 0.035):
            b.plate((0, y + 0.045, lz), (sx * 0.99, 0.04, 0.07), SLATE_D)
        if i == 0:
            b.box((0, y + 0.005, -sz / 2 - 0.01), (sx + 0.04, 0.14, 0.05), WOOD_DEEP, mat="wood")
            b.box((0, y + 0.005, sz / 2 + 0.01), (sx + 0.04, 0.14, 0.05), WOOD_DEEP, mat="wood")
            b.box((-sx / 2 - 0.01, y + 0.005, 0), (0.05, 0.14, sz + 0.04), WOOD_DEEP, mat="wood")
            b.box((sx / 2 + 0.01, y + 0.005, 0), (0.05, 0.14, sz + 0.04), WOOD_DEEP, mat="wood")
            for k in range(7):
                rx = -0.86 + k * 0.287
                for rz in (-sz / 2 - 0.03, sz / 2 + 0.03):
                    b.box((rx, y - 0.045, rz), (0.08, 0.09, 0.22), WOOD_MID, mat="wood")
    ridge_y = base_y + courses * step_y
    b.box((0, ridge_y + 0.005, 0), (1.18, 0.07, 0.30), SLATE_D, mat="surface")
    # vent stack on the back slope
    b.box((0.46, ridge_y - 0.10, -0.42), (0.11, 0.22, 0.11), STEEL_B, mat="surface")
    b.box((0.46, ridge_y + 0.01, -0.42), (0.17, 0.04, 0.17), STEEL_C, mat="surface")

    b.normalize((2.0, None, 2.0))
    return b


def build_storage() -> ModelBuilder:
    """Storage shed annex (뮤즈 5차 배치). Footprint exactly 4.00 x 2.00 m (2x1 tiles).

    One wide sliding door on the +Z front, plank + painted-steel walls, a ribbed
    steel gable roof whose front eave shelters the loading apron, and the props
    뮤즈 asked for — stacked crates, two drums and a handcart (the forklift is held
    for the level-2 upgrade). Uses only the shared M_Surface / M_Wood /
    M_EmissiveWindow / M_EmissiveWarm materials.
    """
    b = ModelBuilder("storage", front="+Z")
    WX, ZF, ZB, T = 1.90, 0.42, -0.98, 0.12
    BASE, TOP = 0.05, 2.28

    # --- footing + apron --------------------------------------------------
    b.box((0, 0.025, 0), (3.96, 0.05, 1.96), STONE, mat="surface")
    b.box((0, 0.055, 0.70), (3.80, 0.020, 0.56), "#a8a294", mat="surface")   # concrete apron

    # --- walls: weathered plank shell -------------------------------------
    wh = TOP - BASE
    wy = BASE + wh / 2
    b.box((0, wy, ZB), (WX * 2, wh, T), "#8a7a63", mat="wood")
    b.box((-WX, wy, -0.28), (T, wh, 1.40), "#8a7a63", mat="wood")
    b.box((WX, wy, -0.28), (T, wh, 1.40), "#8a7a63", mat="wood")
    # door opening x = -0.19 .. 1.23 (door 1.42 m wide, centre 0.52)
    b.box((-1.045, wy, ZF), (1.71, wh, T), "#8a7a63", mat="wood")
    b.box((1.565, wy, ZF), (0.67, wh, T), "#8a7a63", mat="wood")
    b.box((0.52, 2.17, ZF), (1.42, 0.22, T), "#8a7a63", mat="wood")
    # horizontal plank seams + vertical steel straps
    for i in range(6):
        py = 0.22 + i * 0.34
        b.box((0, py, ZB - T / 2 - 0.008), (3.80, 0.020, 0.016), "#5f5342", mat="wood")
        for sx in (-WX - T / 2 - 0.008, WX + T / 2 + 0.008):
            b.box((sx, py, -0.28), (0.016, 0.020, 1.40), "#5f5342", mat="wood")
    for sx in (-1.86, -1.02, 1.60, 1.86):
        b.box((sx, wy - 0.02, ZF + T / 2 + 0.012), (0.055, wh, 0.024), STEEL_B, mat="surface")
    # corner posts + top plate
    for (px, pz) in ((-WX - 0.02, ZB - 0.02), (WX + 0.02, ZB - 0.02),
                     (-WX - 0.02, ZF + 0.02), (WX + 0.02, ZF + 0.02)):
        b.box((px, wy, pz), (0.14, wh + 0.04, 0.14), STEEL_B, mat="surface")
    b.box((0, TOP - 0.06, -0.24), (3.86, 0.10, 1.30), WOOD_DARK, mat="wood")

    # --- sliding door + rail + high window --------------------------------
    b.box((0.52, 2.02, ZF + T / 2 + 0.00), (1.56, 0.10, 0.08), STEEL_B, mat="surface")   # rail
    for rx in (-0.16, 1.20):
        b.box((rx, 1.96, ZF + T / 2 + 0.055), (0.10, 0.10, 0.10), STEEL_A, mat="surface")  # rollers
    b.box((0.52, 0.95, ZF + T / 2 + 0.03), (1.42, 1.86, 0.05), "#5d6f6a", mat="surface")
    for i in range(3):
        b.box((-0.19 + 0.36 + i * 0.42, 0.95, ZF + T / 2 + 0.06), (0.05, 1.80, 0.020), "#6d8079", mat="surface")
    b.box((0.52, 1.55, ZF + T / 2 + 0.062), (0.96, 0.42, 0.020), "#546561", mat="surface")
    for i, wx in enumerate((0.20, 0.52, 0.84)):
        b.box((wx, 1.55, ZF + T / 2 + 0.075), (0.22, 0.30, 0.012), LANTERN, mat="emissive_window")
    b.box((0.52, 0.18, ZF + T / 2 + 0.062), (1.42, 0.14, 0.020), "#464d4a", mat="surface")
    b.box((1.12, 1.00, ZF + T / 2 + 0.08), (0.07, 0.26, 0.06), "#c2b183", mat="surface")   # handle
    b.box((-1.02, 1.76, ZF + T / 2 + 0.012), (0.54, 0.34, 0.02), WARM_HI, mat="emissive_window")
    for i in range(4):
        b.box((-1.02, 1.635 + i * 0.083, ZF + T / 2 + 0.03), (0.58, 0.032, 0.03), STEEL_B, mat="surface")
    # small board above the door
    b.box((0.52, 2.245, ZF + T / 2 + 0.03), (0.92, 0.22, 0.05), WOOD_DARK, mat="wood")
    b.box((0.52, 2.245, ZF + T / 2 + 0.062), (0.80, 0.14, 0.02), CREAM, mat="surface")
    for bx in (0.26, 0.52, 0.78):
        b.box((bx, 2.255, ZF + T / 2 + 0.076), (0.14, 0.045, 0.010), INK, mat="surface")
    # wall lamp over the door
    b.box((1.52, 2.10, ZF + T / 2 + 0.05), (0.13, 0.10, 0.16), WOOD_DARK, mat="wood")
    b.box((1.52, 2.01, ZF + T / 2 + 0.10), (0.10, 0.11, 0.09), LANTERN, mat="emissive_warm")

    # --- high back + stepped gable fillers under the single-pitch roof ----
    b.box((0, 2.50, ZB), (3.80, 0.46, T), "#8a7a63", mat="wood")
    b.box((0, 2.72, ZB), (3.84, 0.06, T + 0.02), WOOD_DARK, mat="wood")
    for sx in (-WX, WX):
        for k in range(5):
            cz = 0.28 - k * 0.28
            top = 2.40 + k * 0.085
            b.box((sx, (2.28 + top) / 2, cz), (T, top - 2.28, 0.28), "#83735d", mat="wood")

    # --- corrugated steel single-pitch roof (high at the back) ------------
    # Six shallow bands make one continuous slope (z +1.02 -> -1.02), and every
    # 0.25 m a raised rib strip gives the corrugation, so it reads as sheet steel
    # rather than as tile courses.
    bands = 6
    z_hi, z_lo = 1.02, -1.02
    for i in range(bands):
        zb = z_hi - (i + 1) * (z_hi - z_lo) / bands
        zf = z_hi - i * (z_hi - z_lo) / bands
        cz = (zb + zf) / 2
        ln = zf - zb
        yb = 2.38 + i * 0.072
        b.plate((0, yb, cz), (4.0, 0.06, ln + 0.04), STEEL_A)
        # low, fine corrugation ridges (same hue, so the roof reads as sheet steel)
        for r in range(12):
            rx = -1.83 + r * 0.333
            b.box((rx, yb + 0.035, cz), (0.038, 0.022, ln + 0.02), shift(rgba(STEEL_A), 1.10), mat="surface")
    # thin drip line only at the lowest band edge
    b.plate((0, 2.345, z_hi), (4.0, 0.03, 0.05), shift(rgba(STEEL_B), 0.78))
    # slope trim at both gable lines (three small steps instead of one big panel)
    for sx in (-1.995, 1.995):
        for i in range(bands):
            zb = z_hi - (i + 1) * (z_hi - z_lo) / bands
            zf = z_hi - i * (z_hi - z_lo) / bands
            b.box((sx, 2.38 + i * 0.072 + 0.005, (zb + zf) / 2), (0.03, 0.13, zf - zb), WOOD_DARK, mat="wood")
    # back flashing, front fascia, gutter + downpipes
    b.box((0, 2.80, -1.02), (4.06, 0.10, 0.08), STEEL_C, mat="surface")
    b.box((0, 2.31, 1.04), (4.04, 0.16, 0.06), WOOD_DARK, mat="wood")
    b.box((0, 2.30, 1.09), (4.06, 0.05, 0.07), STEEL_B, mat="surface")
    for sx in (-1.99, 1.99):
        b.cylinder((sx, 1.16, 1.06), 0.035, 2.30, STEEL_B, mat="surface", axis="y", seg=8)

    # --- props: crate stack, two drums, handcart --------------------------
    # crates (X -1.9 .. -1.2) with visible slats and lids
    b.box((-1.56, 0.25, 0.70), (0.52, 0.40, 0.44), "#b79a6a", mat="wood")
    b.box((-1.56, 0.455, 0.70), (0.54, 0.03, 0.46), "#9a7f54", mat="wood")
    for sy in (0.13, 0.25, 0.37):
        b.box((-1.56, sy, 0.923), (0.54, 0.055, 0.014), "#836c48", mat="wood")
    b.box((-1.52, 0.30, 0.70), (0.05, 0.40, 0.46), "#8d7550", mat="wood")
    b.box((-1.50, 0.60, 0.66), (0.40, 0.30, 0.36), "#a68b60", mat="wood", rot=rot_matrix(0, 14, 0))
    b.box((-1.50, 0.755, 0.66), (0.42, 0.03, 0.38), "#8d7550", mat="wood", rot=rot_matrix(0, 14, 0))
    b.box((-1.62, 0.82, 0.72), (0.28, 0.16, 0.26), "#c7b48c", mat="wood", rot=rot_matrix(0, -10, 0))
    # drums (X -1.05 .. -0.35)
    for (dx, dz, dc) in ((-1.02, 0.70, "#4f7a4a"), (-0.60, 0.84, "#7a5a3c")):
        b.cylinder((dx, 0.31, dz), 0.185, 0.52, dc, mat="surface", axis="y", seg=10)
        for by in (0.17, 0.45):
            b.cylinder((dx, by, dz), 0.195, 0.045, shift(rgba(dc), 1.22), mat="surface", axis="y", seg=10)
    # handcart (X 1.25 .. 1.95, apron) — tray, two wheels, pull handle
    b.box((1.57, 0.28, 0.70), (0.62, 0.08, 0.46), "#b79a6a", mat="wood")
    b.box((1.57, 0.36, 0.70), (0.56, 0.10, 0.42), "#9a7f54", mat="wood")
    for rz in (0.50, 0.90):
        b.box((1.57, 0.47, rz), (0.60, 0.16, 0.05), "#8d7550", mat="wood")
    for wx in (1.31, 1.83):
        b.cylinder((wx, 0.15, 0.70), 0.150, 0.06, "#33383c", mat="surface", axis="x", seg=10)
        b.cylinder((wx, 0.15, 0.70), 0.055, 0.065, "#a9b0b5", mat="surface", axis="x", seg=8)
    for rz in (0.52, 0.88):
        b.box((1.90, 0.72, rz), (0.045, 0.62, 0.045), STEEL_B, mat="surface", rot=rot_matrix(-20, 0, 0))
    b.box((1.94, 1.02, 0.70), (0.045, 0.045, 0.34), STEEL_B, mat="surface")

    b.normalize((4.0, None, 2.0))
    return b


# =================================================================== main ====
# =========================================================== 6차: SIGNAGE ====
# 안내 표지판 3종 (뮤즈 msg 170 확정 스펙).
#   * 글자 대신 픽토그램 + 색상 코딩: 화장실 파랑 / 주차 청록 / 정자·벤치 주황.
#     글자는 노을 게시판(sign_sunset)의 작은 명판 '노을전망' 4자만.
#   * 새 머티리얼 0개 — M_Surface / M_Wood / M_EmissiveWindow / M_EmissiveWarm 만.
#     픽토그램 획(면적이 작음)과 지주 상단 작은 등은 M_EmissiveWarm, 넓은 조명판은
#     더 부드러운 M_EmissiveWindow(1.15)를 씁니다.
#   * 발자국은 바닥 포장 패드가 정확히 타일 크기(2.0x2.0 / 4.0x2.0)를 채우므로
#     normalize 배율이 1.0 이고 원근 왜곡이 없습니다.
SIGN_Y0 = 0.07          # 포장 패드 윗면 높이


def _sign_pad(b: ModelBuilder, w: float, d: float, pad: str = STONE,
              curb: str = "#847d70", top: float = 0.06) -> None:
    """Paved footing that fixes the model footprint to the tile size."""
    b.box((0, top / 2, 0), (w, top, d), pad, mat="surface")
    b.box((0, top + 0.006, 0), (w - 0.34, 0.012, d - 0.34), GRAVEL, mat="surface")
    if w > 2.4 or d > 2.4:
        b.box((0, top + 0.011, 0), (w - 1.10, 0.010, d - 0.90), GRAVEL_D, mat="surface")
    for (cx, cz, sx, sz) in ((0, d / 2 - 0.055, w, 0.11), (0, -d / 2 + 0.055, w, 0.11),
                             (w / 2 - 0.055, 0, 0.11, d), (-w / 2 + 0.055, 0, 0.11, d)):
        b.box((cx, top + 0.010, cz), (sx, 0.020, sz), curb, mat="surface")


def _glyph(b: ModelBuilder, cx: float, cy: float, z: float, blocks, col,
           mat: str = "emissive_warm", thick: float = 0.012) -> None:
    """Flat pictogram built from (dx, dy, w, h) bars on a +Z face."""
    for dx, dy, w, h in blocks:
        b.box((cx + dx, cy + dy, z), (w, h, thick), col, mat=mat)


def _glyph_toilet(s: float):
    """Man + woman door-sign pair (metres, s = overall scale)."""
    out = []
    for sgn in (-1, 1):
        ox = sgn * 0.060 * s
        if sgn < 0:      # man: straight torso and legs
            out += [(ox, 0.070 * s, 0.044 * s, 0.044 * s),
                    (ox, -0.004 * s, 0.064 * s, 0.074 * s),
                    (ox - 0.018 * s, -0.078 * s, 0.022 * s, 0.056 * s),
                    (ox + 0.018 * s, -0.078 * s, 0.022 * s, 0.056 * s)]
        else:            # woman: narrower head and a flared dress
            out += [(ox, 0.074 * s, 0.038 * s, 0.038 * s),
                    (ox, 0.014 * s, 0.058 * s, 0.058 * s),
                    (ox, -0.038 * s, 0.086 * s, 0.048 * s),
                    (ox - 0.017 * s, -0.084 * s, 0.019 * s, 0.044 * s),
                    (ox + 0.017 * s, -0.084 * s, 0.019 * s, 0.044 * s)]
    return out


def _glyph_pavilion(s: float):
    """Lookout pavilion: stepped roof, two posts, floor slab."""
    return [(0.0, 0.080 * s, 0.208 * s, 0.036 * s),
            (0.0, 0.112 * s, 0.132 * s, 0.030 * s),
            (0.0, 0.138 * s, 0.060 * s, 0.024 * s),
            (-0.064 * s, -0.006 * s, 0.034 * s, 0.092 * s),
            (0.064 * s, -0.006 * s, 0.034 * s, 0.092 * s),
            (0.0, -0.058 * s, 0.184 * s, 0.028 * s)]


def _glyph_bench(s: float):
    return [(0.0, 0.052 * s, 0.198 * s, 0.028 * s),
            (0.0, 0.006 * s, 0.214 * s, 0.028 * s),
            (-0.076 * s, -0.046 * s, 0.028 * s, 0.074 * s),
            (0.076 * s, -0.046 * s, 0.028 * s, 0.074 * s)]


def _glyph_p(b: ModelBuilder, cx: float, cy: float, h: float, z: float, col,
             mat: str = "emissive_warm", thick: float = 0.012) -> None:
    """Big blocky 'P' (international parking pictogram), height h."""
    top = cy + h / 2.0
    t = 0.21 * h
    wd = 0.64 * h
    L = cx - wd / 2.0
    b.box((L + t / 2, cy, z), (t, h, thick), col, mat=mat)
    b.box((L + wd / 2, top - t / 2, z), (wd, t, thick), col, mat=mat)
    b.box((L + wd / 2, top - 0.52 * h, z), (wd, t, thick), col, mat=mat)
    b.box((L + wd - t / 2, top - 0.26 * h, z), (t, 0.52 * h, thick), col, mat=mat)


def _arrow_x(b: ModelBuilder, x_from: float, x_to: float, cy: float, z: float,
             thick: float, col, mat: str = "emissive_warm", head: float = 0.10) -> None:
    """Flat arrow on a +Z face, pointing to +X (or -X when x_to < x_from)."""
    sgn = 1.0 if x_to > x_from else -1.0
    b.box(((x_from + x_to) / 2, cy, z), (abs(x_to - x_from), thick, 0.012), col, mat=mat)
    xx = x_to
    for dw, hh in ((head, thick * 3.0), (head, thick * 2.0), (head, thick * 1.1)):
        b.box((xx + sgn * dw / 2, cy, z), (dw, hh, 0.012), col, mat=mat)
        xx += sgn * dw


def _blade_x(b: ModelBuilder, sgn: int, y: float, z: float, h: float,
             reach: float, col: str, col_d: str) -> None:
    """Direction blade in the XY plane from the post out to +-X, stepped voxel tip."""
    x0 = sgn * 0.085
    x1 = sgn * reach
    b.box(((x0 + x1) / 2, y, z), (abs(x1 - x0), h, 0.075), col, mat="surface")
    b.box(((x0 + x1) / 2, y - h / 2 + 0.022, z + 0.002), (abs(x1 - x0), 0.044, 0.079),
          col_d, mat="surface")
    xx = x1
    for dw, hh in ((0.095, 0.78), (0.095, 0.50), (0.095, 0.24)):
        b.box((xx + sgn * dw / 2, y, z), (dw, h * hh, 0.075), col, mat="surface")
        xx += sgn * dw


def _blade_z(b: ModelBuilder, y: float, z0: float, z1: float, h: float,
             col: str, col_d: str) -> None:
    """Direction blade in the YZ plane sticking out toward +Z (stepped voxel tip)."""
    b.box((0, y, (z0 + z1) / 2), (0.075, h, z1 - z0), col, mat="surface")
    b.box((0, y - h / 2 + 0.022, (z0 + z1) / 2), (0.079, 0.044, z1 - z0), col_d, mat="surface")
    zz = z1
    for dz, hh in ((0.090, 0.78), (0.090, 0.50), (0.090, 0.24)):
        b.box((0, y, zz + dz / 2), (0.075, h * hh, dz), col, mat="surface")
        zz += dz


def _disc(b: ModelBuilder, cx: float, cy: float, z: float, r: float, col,
          mat: str = "surface", steps: int = 5, thick: float = 0.012) -> None:
    """Stepped voxel disc (sun / moon) on a +Z face."""
    for i in range(steps):
        yy = ((i + 0.5) / steps * 2.0 - 1.0) * r
        half = r * math.sqrt(max(0.0, 1.0 - (yy / r) ** 2))
        b.box((cx, cy + yy, z), (half * 2.0, (2.0 * r) / steps + 0.004, thick), col, mat=mat)


# stroke table for the short Korean plaque on the sunset board (unit cell 0..1)
_HANGUL = {
    "노": [(0.50, 0.67, 0.80, 0.14), (0.50, 0.55, 0.14, 0.13),
           (0.19, 0.29, 0.14, 0.40), (0.50, 0.12, 0.70, 0.14)],
    "을": [(0.36, 0.83, 0.32, 0.13), (0.68, 0.83, 0.13, 0.23), (0.36, 0.60, 0.32, 0.13),
           (0.22, 0.72, 0.13, 0.18),
           (0.50, 0.48, 0.74, 0.13),
           (0.50, 0.35, 0.64, 0.12), (0.80, 0.25, 0.12, 0.16),
           (0.50, 0.14, 0.64, 0.12)],
    "전": [(0.45, 0.88, 0.66, 0.12), (0.30, 0.75, 0.14, 0.18), (0.19, 0.60, 0.14, 0.18),
           (0.62, 0.75, 0.14, 0.18), (0.73, 0.60, 0.14, 0.18),
           (0.82, 0.50, 0.13, 0.56), (0.64, 0.50, 0.24, 0.12),
           (0.22, 0.19, 0.13, 0.30), (0.50, 0.08, 0.66, 0.12)],
    "망": [(0.40, 0.79, 0.36, 0.12), (0.40, 0.55, 0.36, 0.12),
           (0.22, 0.67, 0.12, 0.36), (0.58, 0.67, 0.12, 0.36),
           (0.82, 0.62, 0.12, 0.55), (0.68, 0.62, 0.16, 0.12),
           (0.40, 0.30, 0.32, 0.11), (0.40, 0.08, 0.32, 0.11),
           (0.24, 0.19, 0.11, 0.22), (0.56, 0.19, 0.11, 0.22)],
}


def _hangul_run(b: ModelBuilder, x0: float, y0: float, size: float, z: float,
                text: str, col) -> None:
    """Small blocky Korean plaque text (each glyph from the stroke table above)."""
    for i, ch in enumerate(text):
        bx = x0 + i * size * 1.12
        for ux, uy, uw, uh in _HANGUL.get(ch, ()):
            b.box((bx + ux * size, y0 + (uy - 0.5) * size, z),
                  (uw * size, uh * size, 0.010), col, mat="surface")


# ------------------------------------------------------------------ 1) 이정표 --
def build_signpost() -> ModelBuilder:
    """Fingerpost (뮤즈 6차 배치) — one 2.0 x 2.0 m tile, 2.53 m tall.

    Three colour-coded direction blades on a wooden post: restroom (blue, -X),
    parking (teal, +X) and the gazebo (orange, +Z toward the walker). Each blade
    carries a stepped voxel arrow tip and a pictogram that is the glowing part; a
    small warm lamp caps the post so the sign reads at night. Shared materials only.
    """
    b = ModelBuilder("signpost", front="+Z")
    _sign_pad(b, 2.0, 2.0)

    # --- stone footing + wooden post --------------------------------------
    b.box((0, SIGN_Y0 + 0.065, 0), (0.60, 0.13, 0.60), "#8f887a", mat="surface")
    b.box((0, SIGN_Y0 + 0.155, 0), (0.44, 0.05, 0.44), shift(rgba("#8f887a"), 0.93),
          mat="surface")
    post_bot, post_top = SIGN_Y0 + 0.18, 2.22
    b.box((0, (post_bot + post_top) / 2, 0), (0.17, post_top - post_bot, 0.17),
          WOOD_LIGHT, mat="wood")
    for yy in (0.40, 0.78):
        b.box((0, post_bot + yy, 0), (0.21, 0.045, 0.21), WOOD_DARK, mat="wood")

    # --- top lamp (small warm box under a wooden cap) ---------------------
    b.box((0, 2.255, 0), (0.27, 0.07, 0.27), WOOD_DARK, mat="wood")
    b.box((0, 2.355, 0), (0.215, 0.16, 0.215), LANTERN, mat="emissive_warm")
    for sx in (-1, 1):
        for sz in (-1, 1):
            b.box((sx * 0.090, 2.355, sz * 0.090), (0.034, 0.175, 0.034), WOOD_DARK, mat="wood")
    b.box((0, 2.455, 0), (0.285, 0.05, 0.285), WOOD_MID, mat="wood")
    b.box((0, 2.492, 0), (0.105, 0.05, 0.105), WOOD_DARK, mat="wood")
    b.box((0, 2.525, 0), (0.055, 0.026, 0.055), "#b9a471", mat="surface")

    # --- restroom blade: blue, points -X ----------------------------------
    BY = 1.62
    _blade_x(b, -1, BY, 0.095, 0.30, 0.64, SIGN_BLUE, SIGN_BLUE_D)
    _glyph(b, -0.395, BY + 0.004, 0.140, _glyph_toilet(1.02), "#ffffff")

    # --- parking blade: teal, points +X -----------------------------------
    TY = 1.30
    _blade_x(b, 1, TY, 0.095, 0.30, 0.64, SIGN_TEAL, SIGN_TEAL_D)
    _glyph_p(b, 0.385, TY + 0.002, 0.205, 0.140, "#ffffff", thick=0.012)

    # --- gazebo blade: orange, points +Z (toward the walker) --------------
    GY = 2.04
    _blade_z(b, GY, 0.085, 0.500, 0.265, SIGN_ORANGE, SIGN_ORANGE_D)
    for dx, dy, w, h in _glyph_pavilion(1.05):
        b.box((-0.046, GY + dy, 0.300 + dx), (0.012, h, w), "#ffffff", mat="emissive_warm")

    b.normalize((2.0, None, 2.0))
    return b


# -------------------------------------------------------------- 2) 주차 표지 --
def build_sign_parking() -> ModelBuilder:
    """Parking entrance sign (뮤즈 6차 배치) — one 2.0 x 2.0 m tile, 2.51 m tall.

    A steel post on an asphalt foot with a white bay corner, one square panel with a
    softly lit face, a big teal 'P' and a lane arrow on its lower band, a warm lamp on
    top and a small panel downlight. Every surface uses the shared M_Surface /
    M_EmissiveWindow / M_EmissiveWarm materials - no new material is added.
    """
    b = ModelBuilder("sign_parking", front="+Z")
    _sign_pad(b, 2.0, 2.0, pad="#55565c", curb="#7d7f86")
    # white bay corner at the front edge + one short bay line, so it reads as a car park
    b.box((-0.28, SIGN_Y0 + 0.004, 0.56), (1.44, 0.012, 0.10), LINE, mat="surface")
    b.box((-0.95, SIGN_Y0 + 0.004, 0.20), (0.10, 0.012, 0.82), LINE, mat="surface")
    b.box((0.35, SIGN_Y0 + 0.004, 0.20), (0.10, 0.012, 0.40), LINE, mat="surface")

    # --- post -------------------------------------------------------------
    b.box((0, SIGN_Y0 + 0.05, 0), (0.46, 0.10, 0.46), "#6d7076", mat="surface")
    b.cylinder((0, SIGN_Y0 + 1.16, 0), 0.077, 2.12, "#5b6169", mat="surface", axis="y", seg=10,
               cap_color="#6a7078")
    b.box((0, SIGN_Y0 + 0.11, 0), (0.21, 0.07, 0.21), "#6d7076", mat="surface")

    # --- panel: frame, lit face, big P, lane band -------------------------
    PY, PH, face = 1.72, 1.12, 1.02
    b.box((0, PY, 0.015), (face + 0.10, PH + 0.10, 0.10), SIGN_FRAME, mat="surface")
    b.box((0, PY, 0.075), (face, PH, 0.030), "#eee0c2", mat="surface")
    # teal border band inside the frame
    for (cy, sy) in ((PY + PH / 2 - 0.045, 0.09), (PY - PH / 2 + 0.045, 0.09)):
        b.box((0, cy, 0.093), (face - 0.02, sy, 0.012), SIGN_TEAL, mat="surface")
    for (cx, sx) in ((-face / 2 + 0.045, 0.09), (face / 2 - 0.045, 0.09)):
        b.box((cx, PY, 0.093), (sx, PH - 0.02, 0.012), SIGN_TEAL, mat="surface")
    # thin warm trim inside the frame = the panel's soft backlight
    for (cy, sy) in ((PY + PH / 2 - 0.105, 0.022), (PY - PH / 2 + 0.105, 0.022)):
        b.box((0, cy, 0.094), (face - 0.30, sy, 0.012), LANTERN, mat="emissive_warm")
    for (cx, sx) in ((-face / 2 + 0.105, 0.022), (face / 2 - 0.105, 0.022)):
        b.box((cx, PY, 0.094), (sx, PH - 0.30, 0.012), LANTERN, mat="emissive_warm")
    # big P (dark teal on the lit face) + lower lane band with a cream arrow
    _glyph_p(b, 0.0, PY + 0.10, 0.64, 0.096, SIGN_TEAL_D, mat="surface", thick=0.014)
    b.box((-0.06, PY - 0.345, 0.095), (0.88, 0.19, 0.014), SIGN_TEAL, mat="surface")
    _arrow_x(b, -0.40, 0.02, PY - 0.345, 0.106, 0.040, "#fff3d9", mat="surface", head=0.062)

    # --- lamp on top + downlight over the panel ---------------------------
    b.box((0, 2.31, 0), (0.32, 0.05, 0.17), SIGN_FRAME, mat="surface")
    b.box((0, 2.385, 0.02), (0.20, 0.105, 0.17), LANTERN, mat="emissive_warm")
    b.box((0, 2.455, 0.02), (0.26, 0.045, 0.22), SIGN_FRAME, mat="surface")
    b.box((0, 2.49, 0.02), (0.055, 0.03, 0.055), "#b9a471", mat="surface")
    b.box((0, 2.285, 0.16), (0.13, 0.045, 0.11), SIGN_FRAME, mat="surface")
    b.box((0, 2.255, 0.19), (0.095, 0.022, 0.07), LANTERN, mat="emissive_warm")

    b.normalize((2.0, None, 2.0))
    return b


# ------------------------------------------------------- 3) 노을 전망 게시판 --
def build_sign_sunset() -> ModelBuilder:
    """Sunset viewpoint board (뮤즈 6차 배치) — two tiles wide, 4.00 x 2.00 m.

    Two posts on a paved viewing pad carry one framed board: a voxel sunset picture
    above (seven sky bands, low sun, three ridge layers, the road, pines, clouds) and
    an orange bench-direction band below with a bench pictogram and a lane arrow. A
    shallow wooden roof, two warm eave lamps and an under-eave light bar keep it
    readable at night; the only letters are the four-character plaque '노을전망'
    hanging under the frame. Shared materials only.
    """
    b = ModelBuilder("sign_sunset", front="+Z")
    _sign_pad(b, 4.0, 2.0)

    # --- posts -------------------------------------------------------------
    for px in (-1.30, 1.30):
        b.box((px, SIGN_Y0 + 0.07, -0.30), (0.32, 0.14, 0.32), "#8f887a", mat="surface")
        b.box((px, (SIGN_Y0 + 0.14 + 2.30) / 2, -0.30), (0.16, 2.30 - SIGN_Y0 - 0.14, 0.16),
              WOOD_LIGHT, mat="wood")
        b.box((px, 2.26, -0.30), (0.23, 0.07, 0.23), WOOD_DARK, mat="wood")
        b.box((px, 0.56, -0.30), (0.20, 0.06, 0.20), WOOD_DARK, mat="wood")

    # --- board shell -------------------------------------------------------
    BX, BW, BH = -0.17, 3.06, 1.32                       # board back plate
    b.box((0, 1.66, BX), (BW, BH, 0.14), WOOD_MID, mat="wood")
    b.box((0, 1.66, BX - 0.035), (BW - 0.10, BH - 0.10, 0.10), WOOD_DARK, mat="wood")
    ZA = -0.074                                          # art plane
    b.box((0, 1.83, -0.095), (2.86, 0.82, 0.030), "#f7dfb4", mat="surface")    # picture face
    b.box((0, 1.20, -0.095), (2.86, 0.28, 0.030), SIGN_ORANGE, mat="surface")  # arrow band
    b.box((0, 1.20, -0.093), (2.86, 0.045, 0.034), SIGN_ORANGE_D, mat="surface")
    b.box((0, 1.385, -0.088), (3.06, 0.075, 0.055), WOOD_MID, mat="wood")      # divider

    # --- picture: seven sky bands, gold at the horizon, violet at the top --
    PIC_B, PIC_T = 1.42, 2.24
    n_band = 7
    band_h = (PIC_T - PIC_B) / n_band
    for i in range(n_band):
        col = SUN_SKY[min(len(SUN_SKY) - 1, i * len(SUN_SKY) // n_band)]
        b.box((0, PIC_B + band_h * (i + 0.5), ZA), (2.84, band_h + 0.002, 0.012), col,
              mat="surface")
    # soft clouds
    for (ccx, ccy, cw) in ((-0.95, 2.10, 0.54), (0.70, 2.00, 0.64), (0.02, 2.16, 0.34),
                           (1.16, 2.11, 0.36)):
        b.box((ccx, ccy, ZA + 0.012), (cw, 0.040, 0.012), "#ffd0b0", mat="surface")
        b.box((ccx, ccy - 0.040, ZA + 0.012), (cw * 0.58, 0.030, 0.012), "#ffbe9c", mat="surface")
    # low sun: warm halo + glowing core just above the ridge line
    HOR = 1.63
    _disc(b, 0.48, HOR + 0.155, ZA + 0.020, 0.190, "#f8bb6c", mat="surface", steps=6)
    _disc(b, 0.48, HOR + 0.155, ZA + 0.026, 0.130, "#f2b366", mat="emissive_window", steps=5)
    # three stepped ridge layers, far (light) -> near (dark); they run to the
    # bottom edge of the picture so the valleys still read as sky
    for li, (top, span, amp, col, zoff) in enumerate((
            (HOR + 0.150, 0.128, 0.125, SUN_RIDGE[2], 0.016),
            (HOR + 0.115, 0.126, 0.100, SUN_RIDGE[1], 0.022),
            (HOR + 0.080, 0.124, 0.075, SUN_RIDGE[0], 0.028))):
        n = int(round(2.84 / span))
        x0 = -(n * span) / 2.0
        for k in range(n):
            top_y = top - amp * abs(math.sin(0.78 * k + 1.65 * li + 0.7))
            bot_y = PIC_B - 0.01
            b.box((x0 + span * (k + 0.5), (top_y + bot_y) / 2, ZA + zoff),
                  (span + 0.004, top_y - bot_y, 0.012), col, mat="surface")
    # road along the very bottom of the picture + lane dashes
    b.box((0, 1.452, ZA + 0.038), (2.82, 0.034, 0.012), "#ded7c6", mat="surface")
    for dx in (-1.14, -0.70, -0.26, 0.18, 0.62, 1.06):
        b.box((dx, 1.452, ZA + 0.044), (0.18, 0.016, 0.012), "#8d8778", mat="surface")
    # two pines on the near ridge, a bench on the viewpoint edge
    for (px_, ph) in ((-1.06, 0.30), (-0.86, 0.22)):
        b.box((px_, 1.590 + ph * 0.45, ZA + 0.046), (0.032, ph, 0.012), "#2f3a32", mat="surface")
        for t in range(3):
            b.box((px_, 1.605 + t * ph * 0.28, ZA + 0.050),
                  (0.132 - t * 0.032, ph * 0.20, 0.012), "#2f3a32", mat="surface")
    b.box((1.12, 1.585, ZA + 0.048), (0.24, 0.028, 0.012), "#3b2b30", mat="surface")
    b.box((1.12, 1.640, ZA + 0.048), (0.24, 0.024, 0.012), "#3b2b30", mat="surface")
    b.box((1.12, 1.552, ZA + 0.048), (0.20, 0.020, 0.012), "#3b2b30", mat="surface")

    # --- bench-direction band (orange, arrow to +X) -----------------------
    for dx, dy, w, h in _glyph_bench(1.12):
        b.box((-0.62 + dx, 1.20 + dy, ZA + 0.010), (w, h, 0.012), "#ffffff", mat="emissive_warm")
    _arrow_x(b, -0.20, 0.52, 1.20, ZA + 0.010, 0.046, "#ffffff", head=0.088)
    b.box((-1.16, 1.20, ZA + 0.010), (0.20, 0.026, 0.012), "#ffe8c8", mat="surface")

    # --- under-eave light bar (weak panel glow) ---------------------------
    b.box((0, 2.318, -0.055), (2.86, 0.030, 0.045), LANTERN, mat="emissive_warm")

    # --- hanging plaque: 노을전망 -----------------------------------------
    b.box((0, 0.88, -0.15), (1.56, 0.34, 0.06), WOOD_DARK, mat="wood")
    b.box((0, 0.88, -0.116), (1.46, 0.272, 0.02), "#f7efdd", mat="surface")
    _hangul_run(b, -0.470, 0.882, 0.235, -0.104, "노을전망", "#3a2a2c")
    for sx in (-0.52, 0.52):
        b.box((sx, 1.075, -0.17), (0.03, 0.10, 0.03), "#5b6169", mat="surface")

    # --- shallow wooden roof + two eave lamps -----------------------------
    b.box((0, 2.35, -0.20), (3.32, 0.08, 0.60), WOOD_MID, mat="wood")
    b.box((0, 2.35, 0.075), (3.32, 0.10, 0.06), WOOD_DARK, mat="wood")
    for i, (w, d, y) in enumerate(((3.06, 0.50, 2.41), (2.74, 0.38, 2.465))):
        b.plate((0, y, -0.21), (w, 0.07, d), ROOF_A if i % 2 == 0 else ROOF_B)
    b.box((0, 2.525, -0.22), (2.34, 0.075, 0.22), "#4f3527", mat="wood")
    for sx in (-1.04, 1.04):
        b.box((sx, 2.565, -0.22), (0.10, 0.09, 0.10), WOOD_DARK, mat="wood")
    for sx in (-1.56, 1.56):
        b.box((sx, 2.30, -0.03), (0.14, 0.10, 0.14), WOOD_DARK, mat="wood")
        b.box((sx, 2.225, -0.03), (0.09, 0.075, 0.09), LANTERN, mat="emissive_warm")
    # diagonal braces from the posts up to the board
    for sx in (-1.30, 1.30):
        b.box((sx * 0.88, 1.86, -0.30), (0.07, 0.66, 0.07), WOOD_DARK, mat="wood",
              rot=rot_matrix(0, 0, 26 if sx < 0 else -26))

    b.normalize((4.0, None, 2.0))
    return b


BUILDS = [
    ("reststop_main", build_reststop_main, {
        "role": "rest stop main building", "footprint_m": [8.0, 6.0], "footprint_tiles": [4, 3],
        "description": "Plaster wall with timber frame, 7-course stepped tile hip roof with cream eave board "
                       "and rafter ends, wooden signboard with warm backlight above the entrance, "
                       "3 entrance steps (+Z side), warm emissive windows, eave bulb strings, "
                       "flower boxes, bench and crates on the wooden deck.",
    }),
    ("reststop_main_lv2", build_reststop_main_lv2, {
        "role": "rest stop main building - level 2", "footprint_m": [8.0, 6.0], "footprint_tiles": [4, 3],
        "level": 2,
        "description": "Two-storey upgrade of reststop_main on the identical 4x3-tile footprint: timber balcony "
                       "across the front with railing, guest tables and warm lanterns, a big lit signboard hung on "
                       "the railing, an open-tread external stair on the -X flank, a plaster + timber upper "
                       "storey with a lit sliding door, and a 7-course stepped tile roof with eave bulbs "
                       "and hanging lanterns.",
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
    # --- batch 6: signage --------------------------------------------------
    ("signpost", build_signpost, {
        "role": "direction fingerpost", "footprint_m": [2.0, 2.0], "footprint_tiles": [1, 1],
        "height_m": 2.52, "directions": 3,
        "description": "Wooden fingerpost on a paved 1-tile foot: three colour-coded blades with stepped "
                       "voxel arrow tips and glowing pictograms - restroom (blue, -X), parking (teal, +X) "
                       "and the gazebo (orange, +Z toward the walker). Small warm lamp on top of the post.",
    }),
    ("sign_parking", build_sign_parking, {
        "role": "parking entrance sign", "footprint_m": [2.0, 2.0], "footprint_tiles": [1, 1],
        "height_m": 2.52,
        "description": "Steel post on an asphalt foot with a white bay corner; one square panel with a big "
                       "glowing P and a lane arrow, a warm lamp on top and a small panel downlight.",
    }),
    ("sign_sunset", build_sign_sunset, {
        "role": "sunset viewpoint board", "footprint_m": [4.0, 2.0], "footprint_tiles": [2, 1],
        "description": "Framed board on two posts over a paved viewing pad: voxel sunset picture (six sky "
                       "bands, stepped sun, three ridges, road, pines) plus a bench-direction arrow rail, "
                       "a four-character '노을전망' plaque and a shallow roof with two warm eave lamps.",
    }),
    # --- batch 1 expansion -------------------------------------------------
    ("car_bus", build_car_bus, {
        "role": "tourist coach", "bbox_m": [2.0, 2.3, 5.2],  # 1 x 2.6 tiles
        "description": "2.5-head voxel coach: cream enamel upper, teal lower livery with a red pinstripe, "
                       "six lit side windows (+X) and four plus an entrance door on -X, raked windshield, "
                       "warm LED destination sign, emissive head/fog/taillights, roof AC unit and hatch. Faces +Z.",
        "tile_step": "2.0 m grid: 1 x 2.6 tiles (drive it on road_tile, not in a parking bay)",
    }),
    ("car_suv", build_car_suv, {
        "role": "miniature SUV", "bbox_m": [1.75, 1.55, 3.7],
        "description": "2.5-head voxel SUV with fender flares, roof rails and a roof box, chunky wheels, "
                       "dark glass band, emissive headlights and taillights. Faces +Z.",
    }),
    ("tree_pine", build_tree_pine, {
        "role": "pine tree", "footprint_m": [1.9, 1.9],
        "description": "Tapered trunk with a root flare and five stepped needle tiers (clumped voxels, "
                       "deterministic tone variation), moss and stones at the base. Fits inside one 2x2 m tile.",
    }),
    ("tree_autumn", build_tree_autumn, {
        "role": "autumn maple", "footprint_m": [1.9, 1.9],
        "description": "Forked trunk under a rounded four-layer canopy of red/orange/gold voxels with a "
                       "ragged outline, fallen leaves scattered on the ground. Fits inside one 2x2 m tile.",
    }),
    ("gazebo", build_gazebo, {
        "role": "lookout pavilion", "footprint_m": [4.0, 4.0], "footprint_tiles": [2, 2],
        "description": "Stone plinth, plank deck, four posts with head beams, railings on three sides "
                       "(open +Z side for the view), front steps, bench and low table, five-course stepped "
                       "tile hip roof with ridge cap and finial, two warm lanterns and a wind chime.",
    }),
    ("road_tile", build_road_tile, {
        "role": "asphalt road tile", "footprint_m": [2.0, 2.0], "footprint_tiles": [1, 1],
        "description": "2.0 x 2.0 m asphalt tile, top face at y=0.14. Symmetric tone blocks + edge studs so "
                       "neighbouring tiles meet seamlessly; dashed centre line along Z (1 m dash / 1 m gap, "
                       "period = tile). Place at y = -0.14 so the road surface sits on y = 0.",
    }),
    ("grass_tile", build_grass_tile, {
        "role": "lawn tile", "footprint_m": [2.0, 2.0], "footprint_tiles": [1, 1],
        "description": "2.0 x 2.0 m lawn tile, top face at y=0.14. Symmetric grass blocks, moss patches, "
                       "clover tufts and tiny flowers kept away from the edges, so it repeats seamlessly. "
                       "Place at y = -0.14 so the lawn sits just under y = 0.",
    }),
    ("props_streetlamp", build_props_streetlamp, {
        "role": "street lamp prop",
        "description": "Wooden post on a stone base with a cross arm, three warm bulbs and a top lantern "
                       "(M_EmissiveWarm, strength 3.0), hanging sign and a flower pot.",
    }),
    ("props_bench", build_props_bench, {
        "role": "park bench prop",
        "description": "Wooden seat and backrest slats on iron side frames with armrests; two fallen leaves "
                       "and a mug left on the seat.",
    }),
    # --- batch 2: customers ------------------------------------------------
    ("npc_traveler", build_npc_traveler, {
        "role": "customer - backpacker", "height_m": 1.15,
        "description": "Chibi backpacker (~2.6 heads): khaki bucket hat, olive field jacket with chest "
                       "pockets, canvas pack with a bedroll and side pocket, camera on a chest strap, "
                       "canteen and a towel on the hips. Faces +Z.",
    }),
    ("npc_driver", build_npc_driver, {
        "role": "customer - bus/truck driver", "height_m": 1.21,
        "description": "Chibi driver, stockier: navy cap with a gold badge, hi-vis vest with reflective "
                       "chest/waist bands over a rolled-sleeve work shirt, moustache and stubble, tumbler "
                       "in the -X hand. Faces +Z.",
    }),
    ("npc_hiker", build_npc_hiker, {
        "role": "customer - hiker", "height_m": 1.13,
        "description": "Chibi hiker: wide khaki brim hat, red shell jacket with a navy yoke and side panels, "
                       "beige cargo trousers with knee patches, blue daypack, a trekking pole in each hand. "
                       "Faces +Z.",
    }),
    ("npc_office", build_npc_office, {
        "role": "customer - business traveller", "height_m": 1.23,
        "description": "Chibi business traveller, tallest: navy overcoat with lapels and buttons over a shirt "
                       "and tie, neat dark hair, glasses, leather briefcase in the -X hand and a phone in "
                       "the other. Faces +Z.",
    }),
    # --- batch 5: annex buildings ------------------------------------------
    ("restroom", build_restroom, {
        "role": "public restroom annex", "footprint_m": [2.0, 2.0], "footprint_tiles": [1, 1],
        "stalls": 2, "doors": 2,
        "description": "Public restroom on one 2x2 m tile: two stalls with two framed doors on the +Z front "
                       "(blue men / rose women pictogram plates), white tiled wainscot, plaster walls, "
                       "louvered vent window, two warm wall lamps, a hanging board, gutter + downpipe and a "
                       "4-course blue-grey slate roof that reads apart from the main hall's warm tiles.",
    }),
    ("storage", build_storage, {
        "role": "storage shed annex", "footprint_m": [4.0, 2.0], "footprint_tiles": [2, 1],
        "doors": 1,
        "description": "Storage shed on 2x1 tiles: one wide sliding door (+Z) with a rail and rollers, plank "
                       "walls with steel straps, a high louvered window, a ribbed steel gable roof whose front "
                       "eave shelters the loading apron, and the props - stacked crates, two drums and a "
                       "handcart (the forklift is held for the level-2 upgrade).",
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
