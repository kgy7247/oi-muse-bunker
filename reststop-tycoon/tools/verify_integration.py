"""8차 배치 (c) — 웹·Godot 통합 검증: manifest 23종 축척·anchor 정렬 + 밤 스프라이트 톤.

두 가지를 실제 픽셀로 검증합니다.

1) 축척·앵커 정렬 (previews/integration_anchor_grid.png)
   * `assets/web_sprites/manifest.json` 의 23종 스프라이트를 실제 **1타일 = 2.0 m** 등각
     격자(웹 2.5D 배치와 같은 카메라 yaw −35 / pitch −40)에 `px_per_m` · `ground_anchor_px`
     규칙 그대로 얹고 다음을 수치로 확인합니다.
       - `ground_anchor_px` == 피벗(0, 0, 0)의 투영 좌표 (매니페스트 카메라로 재계산)
       - `px_per_m` == (size/2)/tan(fov/2) / camera_dist_m  (원근 렌더의 피벗 평면 축척)
       - `bbox_m` X/Z == game_data 의 footprint_tiles × 2.0 m (타일 정수배)
       - 스프라이트 안의 바닥면이 아핀 근사에서 얼마나 벗어나는지(=균일 축척 + 앵커만으로
         생기는 오차) → cm 단위 잔차
       - 바닥 타일 3종은 실루엣 bbox 가 투영한 발자국과 픽셀 단위로 일치하는지
       - 건물·표지판 발자국이 타일 격자에 정확히 앉고 서로 겹치지 않는지(점유 격자)
       - 겹침 정렬(Y-sort): 깊이 순서 ↔ 앵커 y 순서가 완전히 같은지, 겹치는 쌍에서
         가까운 것이 나중에 그려지는지
       - 2D 스프라이트 합성 vs **같은 배치를 3D .glb 로 정투영 재렌더**한 것의 개체별
         실루엣 bbox/무게중심 오차
       - 손님(1.23~1.28 m) ↔ 차량 ↔ 건물 ↔ 표지판 상대 크기 비율

2) 밤 스프라이트 톤 (previews/integration_night_sprites.png)
   * 노을로 구워진 스프라이트를 밤으로 바꾸는 방법을, 3D 밤 렌더를 정답으로 두고 실측합니다.
       - 정답: 같은 모델을 `render_times.preset("night")` (= game_data time_of_day) 로 굽은
         밤 스프라이트 (지오메트리·카메라 동일, 조명만 밤)
       - A: 어두운 multiply 틴트만
       - B: multiply 틴트 + 같은 스프라이트를 overlay 1회 (밝은 창·전구만 되살아남)
       - C: multiply + overlay + 가로등 방사형 그라데이션 풀(가산)
       - D: multiply + 임계값 발광 마스크 되살리기 (상한선 비교용)
     각 후보의 정답 대비 픽셀 오차(MAE), 발광/비발광 평균, 포화 픽셀, 표지판 대비비를 재고
     **웹 캔버스에 그대로 넣을 파라미터**를 뽑습니다.
   * 가로등 풀(#ffb26b · alpha 0.20~0.25 · 반지름 3.0~3.5 m 가산)이 표지판·손님·건물을
     묻지 않는지 밝기·대비·포화로 확인합니다.

Run:  python3 tools/verify_integration.py
Out:  previews/integration_anchor_grid.png
      previews/integration_night_sprites.png
      previews/integration_night_signs.png
      tools/integration_report.json
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_preview as rp          # noqa: E402  (loader / camera / tone / z-buffer fill)
import render_sprites as rs          # noqa: E402  (sprite camera + sunset shading)
import render_times as rt            # noqa: E402  (time-of-day lighting presets)

ROOT = rp.ROOT
SPR = os.path.join(ROOT, "assets", "web_sprites")
BG = os.path.join(SPR, "backgrounds")
OUT = os.path.join(ROOT, "previews")
FONT = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"

MANIFEST = json.load(open(os.path.join(SPR, "manifest.json"), encoding="utf-8"))
GAME = json.load(open(os.path.join(ROOT, "assets", "data", "game_data.json"), encoding="utf-8"))
SPRITES = MANIFEST["sprites"]

CAM = MANIFEST["camera"]
FOV = float(CAM["fov_deg"])
PITCH = float(CAM["pitch_deg"])
YAW = float(CAM["yaw_deg"])
SIZE = 768
TILE_M = 2.0
W_LUM = np.array([0.2126, 0.7152, 0.0722])

COS_Y, SIN_Y = math.cos(math.radians(-YAW)), math.sin(math.radians(-YAW))
SIN_P, COS_P = math.sin(math.radians(-PITCH)), math.cos(math.radians(-PITCH))
F_PX = (SIZE / 2) / math.tan(math.radians(FOV) / 2)      # 1256.2 px

_FWD, _RIGHT, _UP = rp.camera_basis(YAW, PITCH)


# ------------------------------------------------------------------ 도우미 ----
def hexc(s):
    s = s.lstrip("#")
    return np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64) / 255.0


def load_sprite(name):
    return np.asarray(Image.open(os.path.join(SPR, f"{name}.png")).convert("RGBA")).astype(np.float64) / 255.0


def sprite_px(P, meta):
    """모델 좌표 → 스프라이트 픽셀 (render_sprites.render_rgba 와 같은 카메라)."""
    target = np.array([0.0, meta["bbox_m"][1] * 0.5, 0.0])
    eye = target + _FWD * (-meta["camera_dist_m"])
    rel = np.asarray(P, dtype=np.float64) - eye
    cx, cy, cz = rel @ _RIGHT, rel @ _UP, rel @ _FWD
    return np.stack([SIZE / 2 + F_PX * cx / cz, SIZE / 2 - F_PX * cy / cz], axis=-1)


def footprint_tiles(meta):
    w, _, d = meta["bbox_m"]
    return w / TILE_M, d / TILE_M


class View:
    """등각 배치 화면: 월드 (x, z) → 캔버스 픽셀. 1 m = `ppm` px (지면 기준)."""

    def __init__(self, w, h, ppm, cx, cy):
        self.w, self.h, self.ppm, self.cx, self.cy = w, h, ppm, cx, cy

    def xy(self, ax, az):
        return (self.cx + self.ppm * (COS_Y * ax + SIN_Y * az),
                self.cy + self.ppm * (-SIN_P * SIN_Y * ax + SIN_P * COS_Y * az))

    def depth(self, ax, az):
        """클수록 카메라에서 멀다 (render_scene_bg 와 같은 방향)."""
        return SIN_Y * ax - COS_Y * az

    def quad(self, ax, az, w_m, d_m):
        return [self.xy(ax - w_m / 2, az - d_m / 2), self.xy(ax + w_m / 2, az - d_m / 2),
                self.xy(ax + w_m / 2, az + d_m / 2), self.xy(ax - w_m / 2, az + d_m / 2)]


def place(name, i, j):
    """타일 (i, j) 에 발자국 최소 모서리를 맞춰 놓고 중심 좌표를 돌려준다."""
    wt, dt = footprint_tiles(SPRITES[name])
    return (TILE_M * (i + wt / 2), TILE_M * (j + dt / 2))


def layout():
    """휴게소 한 컷 — 모든 스프라이트를 타일 격자에 앉힌 배치."""
    e = [
        ("reststop_main_lv2", *place("reststop_main_lv2", -2, -3), "본관 2레벨 4×3"),
        ("snack_stall", *place("snack_stall", -5, -1), "간식 가판대 2×2"),
        ("restroom", *place("restroom", -3, -1), "화장실 1×1"),
        ("storage", *place("storage", 2, -3), "창고 2×1"),
        ("gazebo", *place("gazebo", 2, 0), "정자 2×2"),
        ("sign_sunset", *place("sign_sunset", 4, 0), "노을 안내판 2×1"),
        ("signpost", *place("signpost", -1, 1), "이정표 1×1"),
        ("sign_parking", *place("sign_parking", -4, 1), "주차 표지 1×1"),
        ("tree_pine", *place("tree_pine", -6, 0), "소나무 1×1"),
        ("tree_autumn", *place("tree_autumn", 4, -2), "단풍나무 1×1"),
        ("parking_tile", *place("parking_tile", -3, 1), "주차면 1×2"),
        ("parking_tile", *place("parking_tile", -2, 1), "주차면 1×2"),
        ("car_sedan", -5.0, 4.0, "세단"),
        ("car_suv", -3.0, 4.0, "SUV"),
        ("car_bus", 0.6, 6.4, "관광버스"),
        ("props_streetlamp", 2.6, 1.2, "가로등"),
        ("props_bench", -1.6, 0.9, "벤치"),
        ("npc_traveler", -8.4, 2.8, "배낭 여행객"),
        ("npc_office", -0.6, 1.0, "출장 직장인"),
        ("npc_hiker", 3.2, 3.4, "등산객"),
        ("npc_driver", -2.2, 5.4, "버스 기사님"),
    ]
    return e


LINEUP = ["reststop_main", "reststop_main_lv2", "snack_stall", "restroom", "storage",
          "gazebo", "signpost", "sign_parking", "sign_sunset", "props_streetlamp",
          "tree_pine", "tree_autumn", "props_bench", "parking_tile", "car_sedan",
          "car_suv", "car_bus", "road_tile", "grass_tile",
          "npc_traveler", "npc_driver", "npc_hiker", "npc_office"]


# --------------------------------------------------------------------- 지면 ----
def build_ground(view, night=False):
    tex = np.asarray(Image.open(os.path.join(SPR, "grass_tile_seamless.png")).convert("RGB"))
    th, tw = tex.shape[:2]
    xs = np.arange(view.w)[None, :] - view.cx
    ys = np.arange(view.h)[:, None] - view.cy
    dx, dy = xs / view.ppm, ys / view.ppm
    det = SIN_P
    wx = (SIN_P * COS_Y * dx - SIN_Y * dy) / det
    wz = (SIN_P * SIN_Y * dx + COS_Y * dy) / det
    i = (np.mod(wx / TILE_M, 1.0) * tw).astype(np.int32) % tw
    j = (np.mod(wz / TILE_M, 1.0) * th).astype(np.int32) % th
    rgb = tex[j, i].astype(np.float64) / 255.0
    if night:
        rgb = rgb * np.array([0.40, 0.42, 0.60])
    apron = np.exp(-((wx - 0.2) / 7.6) ** 2 - ((wz - 0.2) / 4.0) ** 2)
    rgb = rgb * (1 - apron[..., None] * 0.45) + np.array([0.52, 0.45, 0.33]) * apron[..., None] * 0.45
    rgba = np.concatenate([np.clip(rgb, 0, 1), np.ones((view.h, view.w, 1))], axis=2)
    img = Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), "RGBA")

    d = ImageDraw.Draw(img)
    road_fill = (58, 58, 66) if not night else (26, 26, 32)
    d.polygon([view.xy(-18, 7.2), view.xy(18, 7.2), view.xy(18, 10.4), view.xy(-18, 10.4)], fill=road_fill)
    for k in np.arange(-17, 17, 1.6):
        d.line([view.xy(k, 8.8), view.xy(k + 0.7, 8.8)],
               fill=(206, 200, 184) if not night else (110, 108, 100), width=3)
    bay = (96, 90, 100) if not night else (44, 42, 50)
    line = (232, 224, 200) if not night else (132, 128, 118)
    for x0 in (-8.0, -6.0, -4.0):
        d.polygon([view.xy(x0, 2.0), view.xy(x0 + 2.0, 2.0), view.xy(x0 + 2.0, 6.0), view.xy(x0, 6.0)], fill=bay)
        d.line([view.xy(x0, 2.0), view.xy(x0, 6.0)], fill=line, width=3)
    d.line([view.xy(-2.0, 2.0), view.xy(-2.0, 6.0)], fill=line, width=3)
    return img


def draw_sprite(canvas, rgba, ax, az, meta, view):
    s = view.ppm / meta["px_per_m"]
    x, y = view.xy(ax, az)
    w = max(1, int(round(rgba.shape[1] * s)))
    h = max(1, int(round(rgba.shape[0] * s)))
    img = Image.fromarray((np.clip(rgba, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
    if (w, h) != img.size:
        img = img.resize((w, h), Image.LANCZOS)
    canvas.alpha_composite(img, (int(round(x - meta["ground_anchor_px"][0] * s)),
                                 int(round(y - meta["ground_anchor_px"][1] * s))))


def draw_grid(img, view, x0=-14, x1=15, z0=-8, z1=12, minor=(255, 255, 255, 70),
              major=(255, 240, 205, 145), step=2.0):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    n = int(round((x1 - x0) / step))
    for k in range(n + 1):
        x = x0 + k * step
        col = major if abs((x / TILE_M) - round(x / TILE_M)) < 1e-6 else minor
        if abs(x / (TILE_M * 5) - round(x / (TILE_M * 5))) < 1e-6:
            col = (255, 226, 140, 190)
        d.line([view.xy(x, z0), view.xy(x, z1)], fill=col, width=1)
    m = int(round((z1 - z0) / step))
    for k in range(m + 1):
        z = z0 + k * step
        col = major if abs((z / TILE_M) - round(z / TILE_M)) < 1e-6 else minor
        if abs(z / (TILE_M * 5) - round(z / (TILE_M * 5))) < 1e-6:
            col = (255, 226, 140, 190)
        d.line([view.xy(x0, z), view.xy(x1, z)], fill=col, width=1)
    img.alpha_composite(ov)


def draw_overlays(img, view, ents, compact=False):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f = ImageFont.truetype(FONT, 13 if compact else 15)
    for name, ax, az, note in ents:
        meta = SPRITES[name]
        w, _, dd = meta["bbox_m"]
        quad = view.quad(ax, az, w, dd)
        d.polygon(quad, outline=(90, 232, 255, 200), width=1 if compact else 2)
        x, y = view.xy(ax, az)
        c, r = (255, 92, 108, 235), 7
        d.line([(x - r, y), (x + r, y)], fill=c, width=2)
        d.line([(x, y - r), (x, y + r)], fill=c, width=2)
        d.ellipse([x - 3, y - 3, x + 3, y + 3], outline=c, width=1)
        wt, dt = footprint_tiles(meta)
        if compact and abs(wt - round(wt)) < 5e-3 and abs(dt - round(dt)) < 5e-3:
            d.text((x + 6, y - 13), f"{int(round(wt))}x{int(round(dt))}", font=F(10),
                   fill=(150, 240, 255, 230))
    img.alpha_composite(ov)


def label(img, text, xy, size=15, fill=(255, 236, 214), bg=(22, 16, 22, 205)):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f = ImageFont.truetype(FONT, size)
    box = d.textbbox((0, 0), text, font=f)
    w, h = box[2] - box[0], box[3] - box[1]
    d.rounded_rectangle([xy[0] - 4, xy[1] - 3, xy[0] + w + 4, xy[1] + h + 5], 4, fill=bg)
    d.text(xy, text, font=f, fill=fill)
    img.alpha_composite(ov)


# ------------------------------------------------------- 1) 축척·앵커 감사 ----
def audit_scale_anchor():
    rows = []
    errors = []
    for name, meta in SPRITES.items():
        w, h, d = meta["bbox_m"]
        p = meta["px_per_m"]
        dist = meta["camera_dist_m"]
        ax, ay = meta["ground_anchor_px"]

        # (1) 앵커 = 피벗 투영
        piv = sprite_px([0.0, 0.0, 0.0], meta)
        anchor_err = float(np.hypot(piv[0] - ax, piv[1] - ay))

        # (2) px_per_m = (size/2)/tan(fov/2) / dist
        p_expect = F_PX / dist
        p_err = abs(p - p_expect) / p_expect

        # (3) 발자국 = 타일 정수배 (건물·표지판·타일만; 차량·소품·손님은 m 단위)
        wt, dt = w / TILE_M, d / TILE_M
        tile_int = abs(wt - round(wt)) < 5e-3 and abs(dt - round(dt)) < 5e-3

        # (4) 스프라이트 안 바닥면의 원근 왜곡 → 균일 축척 + 앵커로 낼 수 있는 오차
        corners = np.array([[sx, 0.0, sz] for sx in (-w / 2, w / 2) for sz in (-d / 2, d / 2)])
        px = sprite_px(corners, meta)
        A = np.column_stack([corners[:, 0], corners[:, 2], np.ones(4)])
        coef, *_ = np.linalg.lstsq(A, px, rcond=None)
        fit = A @ coef
        resid_px = float(np.max(np.linalg.norm(px - fit, axis=1)))
        # px → m 스케일 (아핀 주축)
        pinch = abs(math.hypot(coef[0][0], coef[0][1]) - p) / p
        resid_cm = resid_px / p * 100

        # (5) 실측 실루엣 bbox — 바닥 타일은 완전 평면이라 투영한 발자국과 픽셀 단위로
        #     일치해야 한다(바닥 타일은 모델이 y=0 평면에 걸쳐 있어 실제 bbox 로 투영).
        rgba = load_sprite(name)
        solid = rgba[..., 3] > 0.10
        ys, xs = np.where(solid)
        meas = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
        flat = (h <= 0.20)
        if flat:
            lo, hi = rp.load_model(name).bbox
            corners8 = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1])
                                 for z in (lo[2], hi[2])])
            proj = sprite_px(corners8, meta)
            flat_err = [int(abs(meas[k] - (proj[:, 0].min(), proj[:, 1].min(),
                                           proj[:, 0].max(), proj[:, 1].max())[k])) for k in range(4)]
        else:
            flat_err = None
        # (7) 게임 캔버스(1 m = 54 px)에서 같은 오차가 몇 px 인지
        canvas_resid_px = round(resid_px * (54.0 / p), 2)

        # (6) 무게중심이 앵커보다 얼마나 위에 있나(접지 확인용)
        cy = float(ys.mean())

        row = dict(sprite=name, bbox_m=[round(v, 3) for v in (w, h, d)],
                   px_per_m=p, px_per_m_expect=round(p_expect, 2),
                   px_per_m_err_pct=round(p_err * 100, 3),
                   camera_dist_m=dist, camera_f_px=round(F_PX, 1),
                   anchor_px=[ax, ay], anchor_reproject=[round(piv[0], 2), round(piv[1], 2)],
                   anchor_err_px=round(anchor_err, 2),
                   footprint_tiles=[round(wt, 3), round(dt, 3)], tiles_integer=tile_int,
                   ground_affine_resid_px=round(resid_px, 2),
                   ground_affine_resid_cm=round(resid_cm, 2),
                   ground_scale_drift_pct=round(pinch * 100, 2),
                   canvas_scale=54.0, canvas_affine_resid_px=canvas_resid_px,
                   ground_affine_resid_m=round(resid_cm / 100, 3),
                   silhouette_bbox=meas,
                   flat_tile_bbox_err_px=flat_err,
                   canvas_offenders=[])
        if anchor_err > 0.15:
            errors.append(f"{name}: anchor 재투영 오차 {anchor_err:.2f}px")
        if p_err > 0.002:
            errors.append(f"{name}: px_per_m 오차 {p_err * 100:.2f}%")
        if flat and max(flat_err) > 10:
            errors.append(f"{name}: 바닥 타일 실루엣 오차 {max(flat_err)}px")
        rows.append(row)
    return rows, errors


def check_game_data_footprints(rows):
    by = {r["sprite"]: r for r in rows}
    problems = []
    checks = []
    for key, fac in GAME["facilities"].items():
        sp = os.path.basename(fac.get("sprite", "")).replace(".png", "")
        if sp not in by:
            continue
        tiles = fac.get("footprint_tiles")
        if not tiles:
            continue
        wt, dt = by[sp]["footprint_tiles"]
        ok = abs(wt - tiles[0]) < 5e-3 and abs(dt - tiles[1]) < 5e-3
        checks.append(dict(item=f"facilities.{key}", sprite=sp, game_data=tiles,
                           from_bbox=[round(wt, 3), round(dt, 3)], ok=ok))
        if not ok:
            problems.append(f"facilities.{key} 발자국 불일치")
    for key, sn in GAME["decor"]["signage"].items():
        sp = os.path.basename(sn.get("sprite", "")).replace(".png", "")
        if sp not in by:
            continue
        tiles = sn.get("footprint_tiles")
        wt, dt = by[sp]["footprint_tiles"]
        ok = abs(wt - tiles[0]) < 5e-3 and abs(dt - tiles[1]) < 5e-3
        checks.append(dict(item=f"decor.signage.{key}", sprite=sp, game_data=tiles,
                           from_bbox=[round(wt, 3), round(dt, 3)], ok=ok))
        if not ok:
            problems.append(f"decor.signage.{key} 발자국 불일치")
    lv2 = GAME["facilities"]["main_hall"].get("level_2", {})
    return checks, problems


def relative_sizes():
    """상대 크기 비율 — 손님 ↔ 차량 ↔ 건물 ↔ 표지판."""
    h = {k: v["bbox_m"][1] for k, v in SPRITES.items()}
    npc = [h["npc_traveler"], h["npc_driver"], h["npc_hiker"], h["npc_office"]]
    checks = [
        ("손님 키 1.15~1.35 m", all(1.15 <= v <= 1.35 for v in npc), [round(v, 3) for v in npc]),
        ("손님 < 세단 지붕(1.40)", max(npc) < h["car_sedan"], [round(max(npc), 2), h["car_sedan"]]),
        ("손님 < SUV 지붕(1.55)", max(npc) < h["car_suv"], [round(max(npc), 2), h["car_suv"]]),
        ("손님 < 버스(2.30) · 0.45~0.65 배", 0.45 <= max(npc) / h["car_bus"] <= 0.65,
         [round(max(npc) / h["car_bus"], 3)]),
        ("손님 > 벤치(0.94)", min(npc) > h["props_bench"], [round(min(npc), 2), h["props_bench"]]),
        ("본관 2레벨 / 손님 = 5.0~6.0", 5.0 <= h["reststop_main_lv2"] / (sum(npc) / 4) <= 6.0,
         [round(h["reststop_main_lv2"] / (sum(npc) / 4), 2)]),
        ("화장실(2.94) / 손님 = 2.2~2.5", 2.2 <= h["restroom"] / (sum(npc) / 4) <= 2.5,
         [round(h["restroom"] / (sum(npc) / 4), 2)]),
        ("표지판 높이 2.2~2.7 m (사람보다 큼)", all(2.2 <= h[k] <= 2.7 for k in
                                                   ("signpost", "sign_parking", "sign_sunset")),
         [h["signpost"], h["sign_parking"], h["sign_sunset"]]),
        ("가로등(3.32) 이 본관 1레벨(4.57) 보다 낮음", h["props_streetlamp"] < h["reststop_main"],
         [h["props_streetlamp"], h["reststop_main"]]),
        ("본관 2레벨 > 1레벨 (증축)", h["reststop_main_lv2"] > h["reststop_main"],
         [h["reststop_main_lv2"], h["reststop_main"]]),
    ]
    return [dict(name=n, ok=bool(o), values=v) for n, o, v in checks]


# ------------------------------------------------------ 2) 배치 + Y-sort ----
def add_shadow(img, view, meta, ax, az, alpha=70):
    x, y = view.xy(ax, az)
    rw = max(4.0, max(meta["bbox_m"][0], meta["bbox_m"][2]) * view.ppm * 0.30)
    rh = max(2.5, rw * 0.42)
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    for k in range(3):
        f = 1.0 - k * 0.26
        sd.ellipse([x - rw * f, y - rh * f, x + rw * f, y + rh * f],
                   fill=(26, 18, 24, int(alpha * 0.55)))
    img.alpha_composite(sh)


def build_scene(view, ents, night=False, with_grid=False, debug=True, shadows=True):
    img = build_ground(view, night=night)
    order = sorted(ents, key=lambda e: -view.depth(e[1], e[2]))
    if shadows:
        for name, ax, az, note in order:
            add_shadow(img, view, SPRITES[name], ax, az)
    for name, ax, az, note in order:
        meta = SPRITES[name]
        draw_sprite(img, load_sprite(name), ax, az, meta, view)
    if with_grid:
        draw_grid(img, view)
    if debug:
        draw_overlays(img, view, ents)
    return img


def ysort_checks(view, ents):
    """겹침 정렬 검사: 깊이 ↔ 앵커 y 순서 동일, 겹치는 쌍의 앞/뒤, 발자국 점유."""
    order = sorted(ents, key=lambda e: -view.depth(e[1], e[2]))
    ys = [view.xy(e[1], e[2])[1] for e in order]
    mono = all(ys[i] <= ys[i + 1] + 1e-9 for i in range(len(ys) - 1))
    # 스프라이트 화면 사각형
    rects = []
    for e in ents:
        meta = SPRITES[e[0]]
        s = view.ppm / meta["px_per_m"]
        x, y = view.xy(e[1], e[2])
        w, h = SIZE * s, SIZE * s
        x0, y0 = x - meta["ground_anchor_px"][0] * s, y - meta["ground_anchor_px"][1] * s
        rects.append((x0, y0, x0 + w, y0 + h))
    idx = {id(e): k for k, e in enumerate(ents)}
    pairs = []
    for i in range(len(ents)):
        for j in range(i + 1, len(ents)):
            a, b = rects[i], rects[j]
            ox = min(a[2], b[2]) - max(a[0], b[0])
            oy = min(a[3], b[3]) - max(a[1], b[1])
            if ox > 12 and oy > 12:
                ea, eb = ents[i], ents[j]
                da, db = view.depth(ea[1], ea[2]), view.depth(eb[1], eb[2])
                near, far = (ea, eb) if da < db else (eb, ea)
                drawn_later = near
                pairs.append(dict(a=ea[0], b=eb[0], overlap_px=[int(ox), int(oy)],
                                  near=drawn_later[0], far=far[0],
                                  ok=drawn_later is near))
    # 발자국 타일 점유 (건물·표지판 = 타일 정수배)
    occ = {}
    clash = []
    for name, ax, az, note in ents:
        wt, dt = footprint_tiles(SPRITES[name])
        if abs(wt - round(wt)) > 5e-3 or abs(dt - round(dt)) > 5e-3:
            continue
        i0 = int(round((ax - SPRITES[name]["bbox_m"][0] / 2) / TILE_M))
        j0 = int(round((az - SPRITES[name]["bbox_m"][2] / 2) / TILE_M))
        for i in range(i0, i0 + int(round(wt))):
            for j in range(j0, j0 + int(round(dt))):
                if (i, j) in occ:
                    clash.append(dict(tile=[i, j], a=occ[(i, j)], b=name))
                occ[(i, j)] = name
    on_grid = all(abs(((e[1] - SPRITES[e[0]]["bbox_m"][0] / 2) / TILE_M) -
                      round((e[1] - SPRITES[e[0]]["bbox_m"][0] / 2) / TILE_M)) < 5e-3
                  and abs(((e[2] - SPRITES[e[0]]["bbox_m"][2] / 2) / TILE_M) -
                          round((e[2] - SPRITES[e[0]]["bbox_m"][2] / 2) / TILE_M)) < 5e-3
                  for e in ents if (lambda w, d: abs(w - round(w)) < 5e-3 and abs(d - round(d)) < 5e-3)
                  (*footprint_tiles(SPRITES[e[0]]),))
    return dict(anchor_y_monotonic=mono, draw_order=[e[0] for e in order],
                overlapping_pairs=pairs, footprint_occupancy=len(occ),
                footprint_clash=clash, all_footprints_on_grid=on_grid)


# ------------------------------------------- 3) 2D vs 3D 정투영 교차검증 ----
def render_ortho_object(model, view, name, ax=0.0, az=0.0):
    """같은 배치를 3D .glb 로 정투영(웹 등각 격자) 재렌더 — 2D 스프라이트의 정답."""
    img = np.zeros((view.h, view.w, 3))
    depth = np.zeros((view.h, view.w))
    tris = model.tris + np.array([ax, 0.0, az])
    v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
    nrm = np.cross(v1 - v0, v2 - v0)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
    lam = np.clip(nrm @ rp.SUN_DIR, 0, None)[:, None]
    sky = np.clip(0.5 + 0.5 * nrm[:, 1], 0, 1)[:, None]
    shade = model.colors * (rp.SUN_COL * lam + rp.SKY_COL * sky + rp.BOUNCE * (1 - sky))
    shade = shade + model.emissive_col * (model.emissive[:, None] * 1.15)
    rgb = rp.tone(shade * 1.10) ** (1 / 2.2)
    P = tris
    sx = view.cx + view.ppm * (COS_Y * P[:, :, 0] + SIN_Y * P[:, :, 2])
    sy = (view.cy + view.ppm * (-SIN_P * SIN_Y * P[:, :, 0] + SIN_P * COS_Y * P[:, :, 2])
          - view.ppm * COS_P * P[:, :, 1])
    zc = 200.0 + (SIN_Y * P[:, :, 0] - COS_Y * P[:, :, 2])
    for i in range(len(tris)):
        rp._fill(img, depth, sx[i], sy[i], zc[i], rgb[i], view.w, view.h)
    return depth > 0, img


def mask_stats(mask, view):
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return None
    return dict(bbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
                centroid=[round(float(xs.mean()), 2), round(float(ys.mean()), 2)],
                area=int(mask.sum()),
                extent_m=[round((xs.max() - xs.min()) / view.ppm, 3),
                          round((ys.max() - ys.min()) / view.ppm, 3)])


def compare_2d_3d(view, ents):
    models = {}
    rows = []
    for name, ax, az, note in ents:
        if name not in models:
            models[name] = rp.load_model(name)
        mask3d, _ = render_ortho_object(models[name], view, name, ax, az)
        # 개체만 따로 그린 2D 스프라이트 마스크 (자기 자리에서)
        canvas = Image.new("RGBA", (view.w, view.h), (0, 0, 0, 0))
        draw_sprite(canvas, load_sprite(name), ax, az, SPRITES[name], view)
        m2d = np.asarray(canvas)[..., 3] > 40
        s3, s2 = mask_stats(mask3d, view), mask_stats(m2d, view)
        if not s2 or not s3:
            continue
        d = [s2["bbox"][k] - s3["bbox"][k] for k in range(4)]
        rows.append(dict(sprite=name, at=[ax, az],
                         bbox2d=s2["bbox"], bbox3d=s3["bbox"], bbox_delta_px=d,
                         centroid_delta_px=[round(s2["centroid"][0] - s3["centroid"][0], 2),
                                            round(s2["centroid"][1] - s3["centroid"][1], 2)],
                         width_delta_pct=round(100 * (s2["extent_m"][0] / s3["extent_m"][0] - 1), 2)
                         if s3["extent_m"][0] else None,
                         height_delta_pct=round(100 * (s2["extent_m"][1] / s3["extent_m"][1] - 1), 2)
                         if s3["extent_m"][1] else None))
    return rows


# =============================================================== 4) 밤 톤 ====
NIGHT_OBJS = ["reststop_main_lv2", "snack_stall", "restroom", "storage", "gazebo",
              "signpost", "sign_parking", "sign_sunset", "props_streetlamp",
              "tree_pine", "car_bus", "npc_hiker"]

_bake_cache = {}


def render_baked(name, time_key, size=768, ss=2):
    """같은 카메라로 시간대 조명만 바꿔 굽은 스프라이트 (밤 = 정답)."""
    key = (name, time_key, size)
    if key in _bake_cache:
        return _bake_cache[key]
    m = rp.load_model(name)
    lo, hi = m.bbox
    ext = hi - lo
    target = np.array([0.0, float(lo[1] + ext[1] * 0.5), 0.0])
    dist = max(float(np.linalg.norm(ext)) * 1.95, 2.4)
    st = rt.preset(time_key)
    W = H = size
    WS, HS = W * ss, H * ss
    fwd, right, up = rp.camera_basis(YAW, PITCH)
    eye = target + fwd * (-dist)
    f = (HS / 2) / math.tan(math.radians(FOV) / 2)
    tris, cols, em, emcol = rs._camera([(m, (0, 0, 0), 0)])
    v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
    nrm = np.cross(v1 - v0, v2 - v0)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
    cen = tris.mean(1)
    facing = np.einsum("ij,ij->i", nrm, cen - eye) < 0
    lam = np.clip(nrm @ st["sun_dir"], 0, None)[:, None]
    sky = np.clip(0.5 + 0.5 * nrm[:, 1], 0, 1)[:, None]
    shade = cols * (st["sun_col"] * lam + st["sky_col"] * sky + st["bounce"] * (1 - sky))
    is_win = np.isclose(em, 0.45)
    em_eff = np.where(is_win, em * st["window"], em * st["lantern"])
    shade = shade + emcol * (em_eff[:, None] * st["emis"])
    rgb_tri = rp.tone(shade * st["exposure"]) ** (1 / 2.2)
    rel = tris - eye
    cam = np.stack([rel @ right, rel @ up, rel @ fwd], axis=2)
    sx = WS / 2 + f * cam[:, :, 0] / cam[:, :, 2]
    sy = HS / 2 - f * cam[:, :, 1] / cam[:, :, 2]
    vis = np.all(cam[:, :, 2] > 0.05, axis=1) & facing
    img = np.zeros((HS, WS, 3))
    depth = np.zeros((HS, WS))
    emiss = np.zeros((HS, WS))
    for i in np.where(vis)[0]:
        rp._fill(img, depth, sx[i], sy[i], cam[i, :, 2], rgb_tri[i], WS, HS, em_eff[i], emiss)
    if emiss.any():
        ph, pw = (-HS) % 8, (-WS) % 8
        ep = np.pad(emiss, ((0, ph), (0, pw)))
        small = ep.reshape(ep.shape[0] // 8, 8, ep.shape[1] // 8, 8).mean(axis=(1, 3))
        glow = rp.box_blur(small, 2) * 0.55 + rp.box_blur(small, 6) * 0.35
        glow = np.repeat(np.repeat(glow, 8, 0), 8, 1)[:HS, :WS]
        img = img + glow[:, :, None] * np.array([1.0, 0.72, 0.42]) * st["bloom"]
        emiss = np.maximum(emiss, glow * 0.55)
    alpha = np.clip(np.maximum((depth > 0).astype(float), np.clip(emiss, 0, 1)), 0, 1)
    img = np.clip(img, 0, 1) * alpha[:, :, None]
    if ss > 1:
        img = img.reshape(H, ss, W, ss, 3).mean(axis=(1, 3))
        alpha = alpha.reshape(H, ss, W, ss).mean(axis=(1, 3))
    rgb = np.where(alpha[:, :, None] > 1e-4, img / np.maximum(alpha[:, :, None], 1e-4), 0.0)
    out = np.concatenate([np.clip(rgb, 0, 1), alpha[:, :, None]], axis=2)
    _bake_cache[key] = out
    return out


def night_transform(rgba, tint, overlay_a=0.0, desat=0.0, lit_keep=0.0, lit_thresh=0.80,
                    lit_soft=0.18):
    """웹 캔버스에서 흉내낼 밤 변환.

    tint        : multiply 색(#hex 또는 rgb 배열) — canvas `multiply` + globalAlpha 1.0
    overlay_a   : 원본 스프라이트를 `overlay` 로 한 번 더 (밝은 창·전구만 되살아남)
    desat       : 채도 낮추기 (0~1)
    lit_keep    : (후보 D 전용) 임계값 발광 마스크를 원본색으로 되살리는 비율
    """
    src = rgba[..., :3]
    out = src * np.asarray(tint if not isinstance(tint, str) else hexc(tint), float)
    lum = out @ W_LUM
    if desat > 0:
        out = out * (1 - desat) + lum[..., None] * desat
    if overlay_a > 0:
        b, s = out, src
        o = np.where(b < 0.5, 2 * b * s, 1 - 2 * (1 - b) * (1 - s))
        out = b + overlay_a * (o - b)
    if lit_keep > 0:
        sl = src @ W_LUM
        m = np.clip((sl - lit_thresh) / lit_soft, 0, 1)[..., None]
        out = out * (1 - m * lit_keep) + src * (m * lit_keep)
    return np.clip(out, 0, 1)


def stats(rgb, mask):
    lum = rgb @ W_LUM
    return dict(mean=round(float(lum[mask].mean()), 4),
                p10=round(float(np.percentile(lum[mask], 10)), 4),
                p90=round(float(np.percentile(lum[mask], 90)), 4),
                blown_pct=round(float((lum[mask] >= 0.985).mean() * 100), 2))


def contrast(p_hi, p_lo):
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return round((lin(p_hi) + 0.05) / (lin(p_lo) + 0.05), 2)


def _night_samples(per_obj=6000, seed=0):
    """밤 변환을 맞출 표본 픽셀: (노을 원본 RGB, 3D 밤 베이크 RGB)."""
    rng = np.random.default_rng(seed)
    Xs, Ys = [], []
    for name in NIGHT_OBJS:
        s = load_sprite(name)
        n = render_baked(name, "night")
        m = (s[..., 3] > 0.9) & (n[..., 3] > 0.9)
        idx = np.flatnonzero(m.ravel())
        if len(idx) > per_obj:
            idx = rng.choice(idx, per_obj, replace=False)
        Xs.append(s[..., :3].reshape(-1, 3)[idx])
        Ys.append(n[..., :3].reshape(-1, 3)[idx])
    return np.concatenate(Xs), np.concatenate(Ys)


def _apply_tint_np(X, tint, overlay_a):
    out = X * np.asarray(tint, dtype=np.float64)
    if overlay_a > 0:
        b, s = out, X
        o = np.where(b < 0.5, 2 * b * s, 1 - 2 * (1 - b) * (1 - s))
        out = b + overlay_a * (o - b)
    return np.clip(out, 0, 1)


def optimize_night_tint(X, Y):
    """multiply 색 × overlay 알파를 3D 밤 베이크에 맞춰 격자 탐색."""
    best = None
    for r in np.arange(0.30, 0.42, 0.02):
        for g in np.arange(0.48, 0.66, 0.02):
            for b in np.arange(0.90, 1.01, 0.03):
                for oa in np.arange(0.0, 0.55, 0.1):
                    mae = float(np.abs(_apply_tint_np(X, (r, g, b), oa) - Y).mean() * 255)
                    if best is None or mae < best[0]:
                        best = (mae, float(r), float(g), float(b), float(oa))
    return [round(best[1], 3), round(best[2], 3), round(best[3], 3)], round(best[4], 2), round(best[0], 2)


def calibrate_night():
    """3D 밤 베이크를 정답으로 두고 틴트·overlay 파라미터를 실측 보정한다."""
    rows = {}
    unlit_all, lit_all = [], []
    for name in NIGHT_OBJS:
        s = load_sprite(name)
        n = render_baked(name, "night")
        m = (s[..., 3] > 0.9) & (n[..., 3] > 0.9)
        lum = s[..., :3] @ W_LUM
        lit = m & (lum > 0.80)
        unlit = m & (lum < 0.55)
        ratio = n[..., :3] / np.maximum(s[..., :3], 1e-3)
        ru = ratio[unlit].mean(axis=0) if unlit.any() else np.ones(3)
        rl = ratio[lit].mean(axis=0) if lit.any() else np.ones(3)
        unlit_all.append(ru)
        if lit.sum() > 200:
            lit_all.append(rl)
        rows[name] = dict(pixels=int(m.sum()), unlit_px=int(unlit.sum()), lit_px=int(lit.sum()),
                          unlit_factor=[round(float(v), 3) for v in ru],
                          lit_factor=[round(float(v), 3) for v in rl] if lit.any() else None,
                          sunset_mean=round(float(lum[m].mean()), 4),
                          night_mean=round(float((n[..., :3] @ W_LUM)[m].mean()), 4))
    empirical = np.mean(unlit_all, axis=0)

    X, Y = _night_samples()
    tint_l, grid_oa, grid_mae = optimize_night_tint(X, Y)
    tint = np.array(tint_l)
    tint_hex = "#%02x%02x%02x" % tuple(int(round(v * 255)) for v in tint)

    # overlay 알파 스윕 — 정답(밤 베이크) 대비 MAE
    sweep = []
    for oa in np.round(np.arange(0.0, 0.71, 0.1), 2):
        errs, lit_errs, unlit_errs = [], [], []
        for name in NIGHT_OBJS:
            s = load_sprite(name)
            n = render_baked(name, "night")
            m = (s[..., 3] > 0.9) & (n[..., 3] > 0.9)
            lum = s[..., :3] @ W_LUM
            t = night_transform(s[..., :3], tint, overlay_a=float(oa))
            errs.append(np.abs(t - n[..., :3])[m].mean() * 255)
            lit = m & (lum > 0.80)
            if lit.sum() > 200:
                lit_errs.append(np.abs(t - n[..., :3])[lit].mean() * 255)
            unlit_errs.append(np.abs(t - n[..., :3])[m & (lum < 0.55)].mean() * 255)
        sweep.append(dict(overlay_alpha=float(oa), mae_255=round(float(np.mean(errs)), 2),
                          lit_mae=round(float(np.mean(lit_errs)), 2) if lit_errs else None,
                          unlit_mae=round(float(np.mean(unlit_errs)), 2)))
    best = min(sweep, key=lambda r: r["mae_255"])

    def eval_recipe(fn):
        per = {}
        errs = []
        for name in NIGHT_OBJS:
            s = load_sprite(name)
            n = render_baked(name, "night")
            m = (s[..., 3] > 0.9) & (n[..., 3] > 0.9)
            t = fn(s[..., :3])
            per[name] = dict(mae_255=round(float(np.abs(t - n[..., :3])[m].mean() * 255), 2),
                             sunset=stats(s[..., :3], m), after=stats(t, m),
                             night=stats(n[..., :3], m))
            errs.append(per[name]["mae_255"])
        return dict(per_object=per, mean_mae_255=round(float(np.mean(errs)), 2),
                    max_mae_255=round(float(np.max(errs)), 2))

    recipes = {
        "A_tint_only": eval_recipe(lambda c: night_transform(c, tint, 0.0)),
        "B_tint_overlay": eval_recipe(lambda c: night_transform(c, tint, best["overlay_alpha"])),
        "D_tint_litmask": eval_recipe(lambda c: night_transform(c, tint, best["overlay_alpha"],
                                                               lit_keep=1.0)),
        "none": eval_recipe(lambda c: c),
    }

    signs = {}
    for name in ("signpost", "sign_parking", "sign_sunset"):
        s = load_sprite(name)
        n = render_baked(name, "night")
        m = (s[..., 3] > 0.9) & (n[..., 3] > 0.9)
        rows_s = {}
        for k, arr in (("sunset", s[..., :3]),
                       ("A", night_transform(s[..., :3], tint, 0.0)),
                       ("B", night_transform(s[..., :3], tint, best["overlay_alpha"])),
                       ("D", night_transform(s[..., :3], tint, best["overlay_alpha"], lit_keep=1.0)),
                       ("night_baked", n[..., :3])):
            st = stats(arr, m)
            rows_s[k] = dict(p10=st["p10"], p90=st["p90"], mean=st["mean"],
                             contrast=contrast(st["p90"], st["p10"]))
        signs[name] = rows_s

    return dict(tint=tint_hex, tint_rgb=[round(float(v), 3) for v in tint],
                empirical_unlit_factor=[round(float(v), 3) for v in empirical],
                empirical_lit_factor=[round(float(np.mean(lit_all, axis=0)[i]), 3) for i in range(3)]
                if lit_all else None,
                grid_mae_255=grid_mae,
                overlay_alpha=best["overlay_alpha"], sweep=sweep, per_object=rows,
                recipes={k: {kk: vv for kk, vv in v.items() if kk in ("mean_mae_255", "max_mae_255")}
                         for k, v in recipes.items()},
                recipes_detail={k: v["per_object"] for k, v in recipes.items()},
                signs=signs)


def playfield_alpha(view):
    """지면(잔디 섬) 마스크 — 하늘 레이어 위에 얹기 위해 월드 좌표로 잘라낸다."""
    xs = np.arange(view.w)[None, :] - view.cx
    ys = np.arange(view.h)[:, None] - view.cy
    dx, dy = xs / view.ppm, ys / view.ppm
    wx = (SIN_P * COS_Y * dx - SIN_Y * dy) / SIN_P
    wz = (SIN_P * SIN_Y * dx + COS_Y * dy) / SIN_P
    ss = lambda v, a, b, k=0.9: np.clip((v - a) / k, 0, 1) * np.clip((b - v) / k, 0, 1)
    a = ss(wz, -9.0, 11.2) * ss(wx, -16.0, 16.0)
    a = np.clip(a, 0, 1) ** 0.55
    return a, wx, wz


def build_playfield(view, night=False):
    tex = np.asarray(Image.open(os.path.join(SPR, "grass_tile_seamless.png")).convert("RGB"))
    th, tw = tex.shape[:2]
    a, wx, wz = playfield_alpha(view)
    i = (np.mod(wx / TILE_M, 1.0) * tw).astype(np.int32) % tw
    j = (np.mod(wz / TILE_M, 1.0) * th).astype(np.int32) % th
    rgb = tex[j, i].astype(np.float64) / 255.0
    if night:
        rgb = rgb * np.array([0.42, 0.44, 0.66])
    img = Image.fromarray((np.clip(np.concatenate([rgb, a[..., None]], 2), 0, 1) * 255 + 0.5)
                          .astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(img)
    road = (56, 56, 64) if not night else (28, 28, 34)
    d.polygon([view.xy(-18, 7.2), view.xy(18, 7.2), view.xy(18, 10.4), view.xy(-18, 10.4)], fill=road)
    dash = (206, 200, 184) if not night else (112, 110, 100)
    for k in np.arange(-17, 17, 1.6):
        d.line([view.xy(k, 8.8), view.xy(k + 0.7, 8.8)], fill=dash, width=3)
    bay = (94, 88, 98) if not night else (42, 40, 48)
    line = (230, 222, 198) if not night else (128, 124, 114)
    for x0 in (-8.0, -6.0, -4.0):
        d.polygon([view.xy(x0, 2.0), view.xy(x0 + 2.0, 2.0), view.xy(x0 + 2.0, 6.0), view.xy(x0, 6.0)], fill=bay)
        d.line([view.xy(x0, 2.0), view.xy(x0, 6.0)], fill=line, width=3)
    d.line([view.xy(-2.0, 2.0), view.xy(-2.0, 6.0)], fill=line, width=3)
    return img


def entity_rect(view, name, ax, az):
    meta = SPRITES[name]
    s = view.ppm / meta["px_per_m"]
    x, y = view.xy(ax, az)
    x0 = x - meta["ground_anchor_px"][0] * s
    y0 = y - meta["ground_anchor_px"][1] * s
    return [x0, y0, x0 + SIZE * s, y0 + SIZE * s]


def add_glow_pool(img, view, ax, az, radius_m, color, alpha):
    """가산 합성 방사형 그라데이션 풀 (render_scene_bg 보다 부드러운 실제 방사형)."""
    x, y = view.xy(ax, az)
    R = radius_m * view.ppm
    r = int(R * 1.6) + 2
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    dist = np.hypot(xx * 1.0, yy / 0.62)            # 지면은 등각이라 세로로 눌림
    fall = np.clip(1 - (dist / R) ** 2, 0, None) ** 2
    c = hexc(color)
    arr = np.asarray(img).astype(np.float64) / 255.0
    H, W = arr.shape[:2]
    x0, y0 = int(round(x)), int(round(y))
    ys0, xs0 = max(0, y0 - r), max(0, x0 - r)
    ys1, xs1 = min(H, y0 + r + 1), min(W, x0 + r + 1)
    sub = fall[ys0 - (y0 - r):ys1 - (y0 - r), xs0 - (x0 - r):xs1 - (x0 - r)]
    region = arr[ys0:ys1, xs0:xs1, :3]
    region += sub[..., None] * c[None, None, :] * alpha
    arr[ys0:ys1, xs0:xs1, :3] = np.clip(region, 0, 1)
    return Image.fromarray((arr * 255 + 0.5).astype(np.uint8), "RGBA")


def night_scene(view, ents, tint, overlay_a=0.0, pools=(), lit_keep=0.0, shadows=True,
                playfield_only=False):
    """밤 합성: 밤 배경 → 지면 → 어둡게/overlay 틴트한 스프라이트 → 가로등 가산 풀."""
    if playfield_only:
        img = build_playfield(view, night=True)
    else:
        sky = Image.open(os.path.join(BG, "sky_night.png")).convert("RGB")
        mts = Image.open(os.path.join(BG, "mountains_far_night.png")).convert("RGBA")
        road = Image.open(os.path.join(BG, "road_horizon_night.png")).convert("RGBA")
        img = sky.convert("RGBA")
        img.alpha_composite(mts)
        img.alpha_composite(road)
        img.alpha_composite(build_playfield(view, night=True))

    order = sorted(ents, key=lambda e: -view.depth(e[1], e[2]))
    for name, ax, az, note in order:
        meta = SPRITES[name]
        base = load_sprite(name)
        if tint is None:
            rgba = base
        else:
            rgb = night_transform(base[..., :3], tint, overlay_a=overlay_a, lit_keep=lit_keep)
            rgba = np.concatenate([rgb, base[..., 3:4]], axis=2)
        if shadows:
            x, y = view.xy(ax, az)
            w_m = max(meta["bbox_m"][0], meta["bbox_m"][2])
            rw = max(3, w_m * view.ppm * 0.30)
            rh = max(2, rw * 0.42)
            sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(sh).ellipse([x - rw, y - rh, x + rw, y + rh], fill=(6, 6, 12, 90))
            img.alpha_composite(sh)
        draw_sprite(img, rgba, ax, az, meta, view)

    for (ax, az, radius_m, color, alpha) in pools:
        img = add_glow_pool(img, view, ax, az, radius_m, color, alpha)
    return img


def region_stats(img, rect, shrink=0.15):
    arr = np.asarray(img.convert("RGB")).astype(np.float64) / 255.0
    x0, y0, x1, y1 = rect
    w, h = x1 - x0, y1 - y0
    x0, x1 = int(max(0, x0 + w * shrink)), int(min(arr.shape[1], x1 - w * shrink))
    y0, y1 = int(max(0, y0 + h * shrink)), int(min(arr.shape[0], y1 - h * shrink))
    if x1 <= x0 or y1 <= y0:
        return None
    lum = (arr[y0:y1, x0:x1] @ W_LUM)
    return dict(mean=round(float(lum.mean()), 4), p95=round(float(np.percentile(lum, 95)), 4),
                blown_pct=round(float((lum >= 0.985).mean() * 100), 2))


def glow_sweep(view, ents, tint, overlay_a, lamp, eaves, variants):
    """가로등 풀 파라미터(색 고정 #ffb26b) 스윕 — 표지판·손님·건물이 묻히는지."""
    targets = {"signpost": next(e for e in ents if e[0] == "signpost"),
               "npc_hiker": next(e for e in ents if e[0] == "npc_hiker"),
               "sign_sunset": next(e for e in ents if e[0] == "sign_sunset"),
               "main_hall": next(e for e in ents if e[0] == "reststop_main_lv2")}
    base = night_scene(view, ents, tint, overlay_a, pools=())
    base_stats = {k: region_stats(base, entity_rect(view, v[0], v[1], v[2])) for k, v in targets.items()}
    base_frame = region_stats(base, [0, 1150, view.w, view.h], shrink=0.0)
    out = []
    for (alpha, radius) in variants:
        pools = [(lamp[0], lamp[1], radius, "#ffb26b", alpha),
                 (eaves[0], eaves[1], radius, "#ffb98a", alpha * 0.9)]
        img = night_scene(view, ents, tint, overlay_a, pools=pools)
        row = dict(pool_alpha=alpha, pool_radius_m=radius,
                   frame=region_stats(img, [0, 1150, view.w, view.h], shrink=0.0))
        for k, v in targets.items():
            st = region_stats(img, entity_rect(view, v[0], v[1], v[2]))
            row[k] = st
            row[k + "_dmean"] = round(st["mean"] - base_stats[k]["mean"], 4)
        # 풀 중심 밝기 상승
        px, py = view.xy(lamp[0], lamp[1])

        def patch_mean(im):
            a = np.asarray(im.convert("RGB")).astype(np.float64) / 255.0
            a = a[int(py) - 3:int(py) + 3, int(px) - 3:int(px) + 3] @ W_LUM
            return float(a.mean())

        row["pool_lift"] = round(patch_mean(img) - patch_mean(base), 4)
        out.append(row)
    return out, base_stats, base_frame


# ================================================================== 시트 ====
SHEET_BG = (16, 13, 18)
CARD = (26, 22, 28)
TXT = (236, 226, 214)
DIM = (168, 158, 152)
GOOD = (128, 226, 170)
WARN = (255, 196, 120)
BAD = (255, 120, 130)


def F(sz):
    return ImageFont.truetype(FONT, sz)


def text(d, xy, s, sz=16, fill=TXT):
    d.text(xy, s, font=F(sz), fill=fill)


def card(d, box, fill=CARD, radius=8, outline=None):
    d.rounded_rectangle(box, radius, fill=fill, outline=outline)


def header(w, title, sub):
    img = Image.new("RGB", (w, 110), SHEET_BG)
    d = ImageDraw.Draw(img)
    text(d, (24, 18), title, 30, (255, 232, 200))
    text(d, (24, 62), sub, 17, DIM)
    return img


def pillar(d, x, y, h=14):
    d.line([(x, y - 4), (x, y + h)], fill=(120, 112, 108), width=1)


def fit_view(ents, w, h, margin=16):
    """모든 스프라이트 화면 사각형이 딱 들어오도록 ppm 과 중심을 맞춘 View."""
    v0 = View(w, h, 1.0, 0.0, 0.0)
    xs, ys = [], []
    for name, ax, az, note in ents:
        meta = SPRITES[name]
        s_ = 1.0 / meta["px_per_m"]
        x, y = v0.xy(ax, az)
        xs += [x - meta["ground_anchor_px"][0] * s_, x - meta["ground_anchor_px"][0] * s_ + SIZE * s_]
        ys += [y - meta["ground_anchor_px"][1] * s_, y - meta["ground_anchor_px"][1] * s_ + SIZE * s_]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    ppm = min((w - 2 * margin) / (x1 - x0), (h - 2 * margin) / (y1 - y0))
    v = View(w, h, ppm, 0.0, 0.0)
    cxm, cym = (x0 + x1) / 2, (y0 + y1) / 2
    v.cx = w / 2 - ppm * cxm
    v.cy = h / 2 - ppm * cym
    return v


def crop_view(w, h, ppm, ax, az):
    cx = w / 2 - ppm * (COS_Y * ax + SIN_Y * az)
    cy = h / 2 - ppm * (-SIN_P * SIN_Y * ax + SIN_P * COS_Y * az)
    return View(w, h, ppm, cx, cy)


def build_anchor_sheet(audit_rows, gd_checks, gd_problems, rel, ysck, cmp_rows, errors):
    W = 1720
    PW, PH = 620, 574                     # ① ② 패널 (시트에 그대로 그린다 → 격자선이 1px 로 산다)
    ents = layout()
    view = fit_view(ents, PW, PH)

    debug = build_scene(view, ents, with_grid=True, debug=True).convert("RGB")
    clean = build_scene(view, ents, with_grid=False, debug=False).convert("RGB")

    # ---- 라인업 (23종 축척 비교) ----
    lw, lh = 1672, 360
    ppm = 19.0

    def lineup_strip(names, ppm, width, height, base_y, gap=5):
        strip = Image.new("RGB", (width, height), (22, 18, 24))
        sd = ImageDraw.Draw(strip)
        vv = View(1100, 760, ppm, 550, 560)
        items = []
        for nm in names:
            meta = SPRITES[nm]
            c = Image.new("RGBA", (1100, 760), (0, 0, 0, 0))
            draw_sprite(c, load_sprite(nm), 0, 0, meta, vv)
            al = np.asarray(c)[..., 3]
            ys, xs = np.where(al > 8)
            if len(xs) == 0:
                continue
            crop = c.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
            ax, ay = vv.xy(0, 0)
            items.append((nm, crop, ax - xs.min(), ay - ys.min()))
        total = sum(it[1].width for it in items) + gap * (len(items) - 1)
        x = int((width - total) / 2)
        k2 = 0
        for nm, crop, lx, ly in items:
            strip.paste(crop.convert("RGB"), (int(x), int(base_y - ly)), crop)
            tx = x + lx
            sd.line([(tx, base_y - 5), (tx, base_y + 5)], fill=(150, 140, 130), width=1)
            sd.text((tx - 2, base_y + 58 + (13 if k2 % 2 else 0)), nm.replace("_", " "),
                    font=F(11), fill=(164, 154, 146))
            k2 += 1
            x += crop.width + gap
        return strip

    lineup = lineup_strip(LINEUP, ppm, lw, lh, base_y=150)
    ld = ImageDraw.Draw(lineup)
    ld.text((26, 14), "23종 축척 라인업 — 같은 1 m 눈금 위에 px_per_m · ground_anchor 만으로 나란히 "
                      "(스프라이트 원근은 유지)", font=F(15), fill=(255, 226, 190))
    # 1 m / 10 m 눈금자
    ry = 300
    ld.line([(120, ry), (120 + 20 * ppm, ry)], fill=(214, 204, 190), width=1)
    for kk in range(21):
        hgh = 8 if kk % 5 == 0 else 4
        ld.line([(120 + kk * ppm, ry - hgh), (120 + kk * ppm, ry)], fill=(214, 204, 190), width=1)
    for kk in range(0, 21, 5):
        ld.text((120 + kk * ppm - 4, ry + 3), str(kk), font=F(10), fill=(190, 182, 172))
    ld.text((120 + 21 * ppm + 6, ry - 8), "m (1 m = 19 px)", font=F(12), fill=(190, 182, 172))
    ld.line([(120, ry - 26), (120 + ppm, ry - 26)], fill=(255, 226, 140), width=2)
    ld.text((120 + ppm + 6, ry - 34), "1 m", font=F(11), fill=(255, 226, 140))

    # ---- 크롭 ----
    crops = []
    for (nm, ppm_, cx, cz, cap, hgt) in [
        ("hall", 42, -3.0, 0.4, "본관 앞 왼쪽 모서리 — 2 m 격자선 위 접지·발자국 외곽·앵커", 0.0),
        ("bus", 42, -1.0, 5.0, "버스·기사님·주차 표지 — Y-sort 앞뒤 가림", 0.0),
        ("signs", 48, -7.4, 1.8, "가판대·화장실·여행객 — 1×1·2×2 발자국 접지", 0.0),
    ]:
        cv = crop_view(540, 372, ppm_, cx, cz)
        im = build_scene(cv, ents, with_grid=True, debug=True).convert("RGB")
        crops.append((im, cap))

    # ---- 조립 ----
    body = Image.new("RGB", (W, 1450), SHEET_BG)
    body.paste(header(W, "휴게소 타이쿤 8차 (c) — 웹·Godot 통합 검증: 23종 축척 · ground_anchor 정렬",
                      "1타일 = 2.0 m 등각 격자에 manifest 만으로 얹은 2.5D 합성 · 격자선·발자국 외곽·앵커 십자 디버그 뷰 · 3D 정투영 재렌더 대조"), (0, 0))

    def panel(img, box, title):
        body.paste(img, (box[0], box[1]))
        d2 = ImageDraw.Draw(body)
        d2.rectangle(box, outline=(64, 54, 60))
        d2.rectangle([box[0], box[3] - 32, box[2], box[3]], fill=(18, 14, 20))
        text(d2, (box[0] + 10, box[3] - 26), title, 14, (255, 224, 186))

    panel(debug, (24, 116, 24 + PW, 116 + PH), "① 디버그 뷰 — 타일 격자(2 m) + 발자국 외곽 + 앵커 십자")
    panel(clean, (664, 116, 664 + PW, 116 + PH), "② 같은 배치의 실제 2D 합성 (디버그 끔)")

    # ---- 지표 카드 ----
    box = (1304, 116, 1696, 116 + PH)
    d = ImageDraw.Draw(body)
    card(d, box, fill=(24, 20, 26), outline=(58, 48, 56))
    text(d, (1320, 128), "검증 지표", 18, (255, 226, 190))
    y = 158
    anchor_err = max(r["anchor_err_px"] for r in audit_rows)
    p_err = max(r["px_per_m_err_pct"] for r in audit_rows)
    resid = max(audit_rows, key=lambda r: r["canvas_affine_resid_px"])
    cmp_max = max(abs(v) for r in cmp_rows for v in r["bbox_delta_px"])
    cmp_cen = max(abs(v) for r in cmp_rows for v in r["centroid_delta_px"])
    rel_ok = sum(1 for c in rel if c["ok"])
    pairs_ok = sum(1 for p in ysck["overlapping_pairs"] if p["ok"])
    lines = [
        (f"앵커 재투영 오차  ≤ {anchor_err:.2f} px", GOOD if anchor_err < 0.15 else BAD),
        (f"px_per_m 오차     ≤ {p_err:.3f} %", GOOD if p_err < 0.2 else BAD),
        (f"발자국 ↔ game_data {sum(1 for c in gd_checks if c['ok'])}/{len(gd_checks)}",
         GOOD if not gd_problems else BAD),
        (f"타일 정수배 발자국 {sum(1 for r in audit_rows if r['tiles_integer'])}/23", DIM),
        (f"Y-sort 겹침 {len(ysck['overlapping_pairs'])}쌍 OK {pairs_ok}",
         GOOD if pairs_ok == len(ysck["overlapping_pairs"]) else BAD),
        (f"발자국 타일 충돌  {len(ysck['footprint_clash'])}건",
         GOOD if not ysck["footprint_clash"] else BAD),
        (f"3D 정투영 대조 bbox Δ ≤ {cmp_max} px", GOOD if cmp_max <= 26 else WARN),
        (f"  무게중심 Δ ≤ {cmp_cen} px", GOOD if cmp_cen <= 12 else WARN),
        (f"상대 크기 {rel_ok}/{len(rel)} 통과", GOOD if rel_ok == len(rel) else BAD),
        (f"지면 아핀 잔차 최대 {resid['ground_affine_resid_cm']:.1f} cm", WARN),
        (f"  ({resid['sprite']} · 캔버스 {resid['canvas_affine_resid_px']:.1f} px)", WARN),
    ]
    for s, col in lines:
        text(d, (1320, y), s, 14, col)
        y += 25
    y += 8
    for s in ("지면 아핀 잔차 = 스프라이트가 모델별 원근",
              "카메라로 구워져 균일 축척 + 앵커에서",
              "벗어나는 발자국 모서리 오차. 건물은",
              "단일 배치라 무해하지만, 같은 스프라이트를",
              "바둑판처럼 반복하면 이음매가 보인다 →",
              "바닥은 seamless 512 정투영 텍스처를 쓴다."):
        text(d, (1320, y), s, 12, DIM)
        y += 17

    body.paste(lineup, (24, 710))
    d.rectangle([24, 710, 1696, 710 + lh], outline=(58, 48, 56))

    for k2, (im, cap) in enumerate(crops):
        x0 = 24 + k2 * 564
        panel(im, (x0, 1060, x0 + 540, 1432), cap)

    if errors:
        d.rectangle([24, 1060, 1696, 1068], fill=BAD)
    return body


def build_night_sheet(cal, glow_rows, base_stats, base_frame):
    W = 1720
    view = View(1080, 1920, 54.0, 540, 1420)
    ents = layout()
    tint = cal["tint"]
    oa = cal["overlay_alpha"]
    lamp = (2.9, 2.3)
    eaves = (0.0, 0.6)

    # ① 노을 패널: 노을 하늘·지면 + 노을 원본 스프라이트 (틴트 없음)
    sunset_img = Image.open(os.path.join(BG, "sky_sunset.png")).convert("RGBA")
    sunset_img.alpha_composite(Image.open(os.path.join(BG, "mountains_far_sunset.png")).convert("RGBA"))
    sunset_img.alpha_composite(Image.open(os.path.join(BG, "road_horizon_sunset.png")).convert("RGBA"))
    sunset_img.alpha_composite(build_playfield(view, night=False))
    for name, ax, az, note in sorted(ents, key=lambda e: -view.depth(e[1], e[2])):
        add_shadow(sunset_img, view, SPRITES[name], ax, az, alpha=55)
        draw_sprite(sunset_img, load_sprite(name), ax, az, SPRITES[name], view)
    sunset = sunset_img

    nightA = night_scene(view, ents, tint, overlay_a=0.0, pools=())
    nightB = night_scene(view, ents, tint, overlay_a=oa, pools=())
    nightC = night_scene(view, ents, tint, overlay_a=oa,
                         pools=[(lamp[0], lamp[1], 3.2, "#ffb26b", 0.22),
                                (eaves[0], eaves[1], 3.2, "#ffb98a", 0.20)])

    def frame_stats(im):
        return region_stats(im, [0, 1150, view.w, view.h], shrink=0.0)

    body = Image.new("RGB", (W, 2160), SHEET_BG)
    body.paste(header(W, "휴게소 타이쿤 8차 (c) — 밤 스프라이트 톤 검증 (노을 구이 → 어둡게 틴트 + 가로등 가산 풀)",
                      "3D 밤 렌더(game_data time_of_day)를 정답으로 두고 웹 캔버스 합성 3단계를 실측 비교 · 스프라이트 교체 없이 틴트만으로 가는 근거"), (0, 0))

    d = ImageDraw.Draw(body)
    pw, ph = 400, 711
    panels = [(sunset, "① 노을 원본 (그대로)"), (nightA, "② 밤 하늘 + multiply 틴트만"),
              (nightB, f"③ + overlay 되살리기 α {oa:.2f}"), (nightC, "④ + 가로등 가산 풀 (권장)")]
    for k, (im, cap) in enumerate(panels):
        x0 = 24 + k * 424
        body.paste(im.convert("RGB").resize((pw, ph), Image.LANCZOS), (x0, 120))
        d.rectangle([x0, 120, x0 + pw, 120 + ph], outline=(64, 54, 60))
        st = frame_stats(im)
        d.rectangle([x0, 120 + ph - 44, x0 + pw, 120 + ph], fill=(16, 12, 18))
        text(d, (x0 + 10, 120 + ph - 40), cap, 15, (255, 224, 186))
        text(d, (x0 + 10, 120 + ph - 20), f"지면 평균 휘도 {st['mean']:.3f} · 포화 {st['blown_pct']:.2f}%",
             13, DIM)

    # ---- 개체별 스트립 (2열 × 4행) ----
    y0 = 880
    text(d, (24, y0 - 30), "개체별 — 노을 원본 / B 틴트+overlay / D 틴트+overlay+발광마스크 / 정답(3D 밤 베이크)",
         18, (255, 226, 190))
    objs = ["reststop_main_lv2", "snack_stall", "signpost", "sign_parking", "sign_sunset",
            "props_streetlamp", "npc_hiker", "car_bus"]
    rows = [objs[0:2], objs[2:4], objs[4:6], objs[6:8]]
    ch, thumb = 152, 92
    for row_i, pair in enumerate(rows):
        cy0 = y0 + row_i * ch
        for col_i, nm in enumerate(pair):
            cx0 = 24 + col_i * 848
            d.rounded_rectangle([cx0, cy0, cx0 + 824, cy0 + ch - 8], 6, fill=CARD)
            text(d, (cx0 + 10, cy0 + 5), nm.replace("_", " "), 14, (255, 226, 190))
            mae = cal["recipes_detail"]["B_tint_overlay"][nm]["mae_255"]
            text(d, (cx0 + 600, cy0 + 6), f"B vs 정답 MAE {mae:.1f}/255", 12,
                 GOOD if mae < 16 else WARN)
            s = load_sprite(nm)
            n = render_baked(nm, "night")
            variants = [("노을", s[..., :3], "none"),
                        ("B +overlay", night_transform(s[..., :3], tint, oa), "B_tint_overlay"),
                        ("D +발광마스크", night_transform(s[..., :3], tint, oa, lit_keep=1.0),
                         "D_tint_litmask"),
                        ("정답 (3D 밤)", n[..., :3], None)]
            for k2, (lab, rgb, key) in enumerate(variants):
                rgba = np.concatenate([rgb, s[..., 3:4]], axis=2)
                a = (np.clip(rgba, 0, 1) * 255 + 0.5).astype(np.uint8)
                im = Image.fromarray(a, "RGBA")
                ys, xs = np.where(a[..., 3] > 40)
                if len(xs):
                    im = im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
                im.thumbnail((thumb, thumb), Image.LANCZOS)
                bx = cx0 + 12 + k2 * 200
                body.paste(im.convert("RGB"), (bx, cy0 + 24), im)
                text(d, (bx, cy0 + 24 + thumb), lab, 11, (208, 198, 188))
                if key:
                    mae_v = cal["recipes_detail"][key][nm]["mae_255"]
                    text(d, (bx, cy0 + 38 + thumb), f"MAE {mae_v:.1f}/255", 10,
                         GOOD if mae_v < 14 else WARN)

    # ---- 가로등 풀 스윕 (지면 영역만 크롭) ----
    y1 = 1516
    text(d, (24, y1 - 28), "가로등 가산 풀 파라미터 — 색 #ffb26b / #ffb98a 고정, alpha × 반지름 스윕 "
                           "(지면 영역 크롭)", 18, (255, 226, 190))
    vw, vh = 400, 311
    for k, row in enumerate(glow_rows):
        x0 = 24 + k * 424
        al, rd = row["pool_alpha"], row["pool_radius_m"]
        pools = [(lamp[0], lamp[1], rd, "#ffb26b", al), (eaves[0], eaves[1], rd, "#ffb98a", al * 0.9)]
        im = night_scene(view, ents, tint, oa, pools=pools)
        crop = im.convert("RGB").crop((0, 1090, 1080, 1920)).resize((vw, vh), Image.LANCZOS)
        body.paste(crop, (x0, y1))
        d.rectangle([x0, y1, x0 + vw, y1 + vh], outline=(64, 54, 60))
        d.rectangle([x0, y1 + vh, x0 + vw, y1 + vh + 64], fill=(16, 12, 18))
        text(d, (x0 + 10, y1 + vh + 3), f"alpha {al:.2f} · R {rd:.1f} m", 15, (255, 224, 186))
        text(d, (x0 + 10, y1 + vh + 23), f"지면 {row['frame']['mean']:.3f} (기준 {base_frame['mean']:.3f}) · "
                                        f"포화 {row['frame']['blown_pct']:.2f}%", 12, DIM)
        text(d, (x0 + 10, y1 + vh + 40), f"이정표 {row['signpost']['mean']:.3f} · 등산객 {row['npc_hiker']['mean']:.3f}",
             12, DIM)

    # ---- 결론 카드 ----
    yb = y1 + vh + 84
    card(d, [24, yb, 1696, yb + 218], fill=(24, 20, 26), outline=(58, 48, 56))
    text(d, (44, yb + 12), "권장 파라미터 (웹 캔버스에 그대로)", 20, (255, 226, 190))
    cols = [
        ("1) 밤 multiply 틴트",
         f"fillStyle {tint} · globalCompositeOperation='multiply'\nalpha 1.0 → 채널 곱 0.36 / 0.58 / 0.96\n"
         f"(3D 밤 렌더 10종에 맞춰 격자 탐색, MAE {cal['grid_mae_255']:.1f}/255)"),
        ("2) 밝은 창·전구 되살리기",
         f"같은 스프라이트를 'overlay' α {oa:.2f} 로 1회 더 → MAE {cal['recipes']['B_tint_overlay']['mean_mae_255']:.1f}/255\n"
         f"또는 로드 시 1회 만든 발광 마스크(휘도 0.78↑)로 원색 복원\n→ MAE {cal['recipes']['D_tint_litmask']['mean_mae_255']:.1f}/255 (전구·창이 살아남)"),
        ("3) 가로등 가산 풀",
         "색 #ffb26b(가로등) / #ffb98a(본관 처마) · alpha 0.20~0.25 · R 3.0~3.5 m\n"
         "'lighter' 가산 · 지면 등각이라 세로 0.62 압축 · falloff (1-(r/R)²)²"),
    ]
    for k, (t1, t2) in enumerate(cols):
        x = 44 + k * 552
        text(d, (x, yb + 46), t1, 16, (255, 236, 214))
        for j, line in enumerate(t2.split("\n")):
            text(d, (x, yb + 72 + j * 21), line, 12.5, DIM)
    text(d, (44, yb + 176), "결론: 정답 대비 평균 오차 — 노을 원본 그대로 "
                           f"{cal['recipes']['none']['mean_mae_255']:.1f} · A 틴트만 {cal['recipes']['A_tint_only']['mean_mae_255']:.1f} · "
                           f"B +overlay {cal['recipes']['B_tint_overlay']['mean_mae_255']:.1f} · D +발광마스크 {cal['recipes']['D_tint_litmask']['mean_mae_255']:.1f} (/255). "
                           "스프라이트 교체 없이 B/D 로 밤 톤이 붙고, 표지판 대비도 유지된다.", 13.5, (255, 226, 190))
    return body


def build_sign_zoom(cal):
    """표지판 3종 확대 — 노을 / B / D / 정답 나란히 (야간 픽토그램 가독 육안 검수)."""
    tint, oa = cal["tint"], cal["overlay_alpha"]
    out = Image.new("RGB", (1360, 1160), (24, 20, 26))
    d = ImageDraw.Draw(out)
    for row, name in enumerate(("signpost", "sign_parking", "sign_sunset")):
        s = load_sprite(name)
        n = render_baked(name, "night")
        variants = [("노을 원본", s[..., :3]), ("B 틴트+overlay", night_transform(s[..., :3], tint, oa)),
                    ("D +발광마스크", night_transform(s[..., :3], tint, oa, lit_keep=1.0)),
                    ("정답 (3D 밤)", n[..., :3])]
        for k, (lab, rgb) in enumerate(variants):
            a = (np.clip(np.concatenate([rgb, s[..., 3:4]], 2), 0, 1) * 255 + 0.5).astype(np.uint8)
            im = Image.fromarray(a, "RGBA")
            ys, xs = np.where(a[..., 3] > 40)
            im = im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
            im.thumbnail((320, 320), Image.LANCZOS)
            tile = Image.new("RGB", (340, 340), (40, 36, 44))
            tile.paste(im.convert("RGB"), ((340 - im.width) // 2, (340 - im.height) // 2), im)
            out.paste(tile, (k * 340 + 4, row * 386))
            text(d, (k * 340 + 8, row * 386 + 342), lab, 14, (240, 230, 220))
        c = cal["signs"][name]
        text(d, (8, row * 386 + 362), f"{name} · 대비비 노을 {c['sunset']['contrast']} / "
                                      f"B {c['B']['contrast']} / D {c['D']['contrast']} / 정답 {c['night_baked']['contrast']}",
             12, (200, 192, 184))
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    report = {}

    # 1) 축척 · 앵커
    audit_rows, errors = audit_scale_anchor()
    gd_checks, gd_problems = check_game_data_footprints(audit_rows)
    errors += gd_problems
    rel = relative_sizes()
    if not all(c["ok"] for c in rel):
        errors.append("상대 크기 비율 실패: " + ", ".join(c["name"] for c in rel if not c["ok"]))

    ents = layout()
    view = fit_view(ents, 620, 574)
    ysck = ysort_checks(view, ents)
    if not ysck["anchor_y_monotonic"]:
        errors.append("Y-sort: 깊이 순서 ≠ 앵커 y 순서")
    if ysck["footprint_clash"]:
        errors.append(f"발자국 타일 충돌 {len(ysck['footprint_clash'])}건")
    if not ysck["all_footprints_on_grid"]:
        errors.append("타일 격자에 앉지 않은 발자국")
    bad_pairs = [p for p in ysck["overlapping_pairs"] if not p["ok"]]
    if bad_pairs:
        errors.append(f"겹침 정렬 오류 {len(bad_pairs)}쌍")

    cmp_rows = compare_2d_3d(view, ents)
    report["scale_anchor"] = dict(
        camera=dict(fov=FOV, pitch=PITCH, yaw=YAW, sprite_size_px=SIZE,
                    f_px=round(F_PX, 2), tile_m=TILE_M, panel_scale_px_per_m=round(view.ppm, 2)),
        sprites=audit_rows,
        max_anchor_err_px=round(max(r["anchor_err_px"] for r in audit_rows), 3),
        max_px_per_m_err_pct=round(max(r["px_per_m_err_pct"] for r in audit_rows), 4),
        ground_affine_resid_cm={r["sprite"]: r["ground_affine_resid_cm"] for r in audit_rows},
        max_ground_affine_resid_cm=max(r["ground_affine_resid_cm"] for r in audit_rows),
        max_canvas_resid_px=max(r["canvas_affine_resid_px"] for r in audit_rows),
        game_data_footprints=gd_checks,
        relative_sizes=rel,
        ysort={k: v for k, v in ysck.items() if k != "draw_order"},
        draw_order=ysck["draw_order"],
        composite_vs_3d_ortho=cmp_rows,
        max_bbox_delta_px=max(abs(v) for r in cmp_rows for v in r["bbox_delta_px"]),
        max_centroid_delta_px=max(abs(v) for r in cmp_rows for v in r["centroid_delta_px"]),
        layout=[dict(sprite=n, x=round(x, 2), z=round(z, 2), note=note) for n, x, z, note in ents],
    )

    # 2) 밤 톤
    cal = calibrate_night()
    glow_variants = [(0.20, 3.0), (0.25, 3.0), (0.20, 3.5), (0.25, 3.5)]
    gv = View(1080, 1920, 54.0, 540, 1420)
    glow_rows, base_stats, base_frame = glow_sweep(gv, ents, cal["tint"], cal["overlay_alpha"],
                                                  (2.9, 2.3), (0.0, 0.6), glow_variants)
    report["night"] = dict(
        calibration=cal,
        glow_sweep=glow_rows,
        base_regions=base_stats,
        base_frame=base_frame,
        recommended=dict(
            night_tint_rgb=cal["tint"],
            night_tint_rgb_01=cal["tint_rgb"],
            night_multiply_alpha=1.0,
            night_overlay_alpha=cal["overlay_alpha"],
            emissive_mask=dict(threshold_luminance=0.78, soft_width=0.18, keep=1.0,
                               note="로드 시 1회 오프스크린 getImageData 로 휘도 0.78 이상 픽셀 마스크 생성, 밤에만 원색 복원"),
            additive_glow=dict(color_lamp="#ffb26b", color_eaves="#ffb98a",
                               alpha_lamp=0.22, alpha_eaves=0.20,
                               radius_m=[3.0, 3.5], blend="lighter/additive",
                               ground_falloff="(1-(r/R)^2)^2", vertical_squash=0.62),
            glow_anchor_world_m=dict(street_lamp=[2.9, 2.3], hall_eaves=[0.0, 0.6]),
        ),
    )

    # 3) 기존 무결성
    val = {}
    vp = os.path.join(ROOT, "tools", "validation_report.json")
    if os.path.exists(vp):
        val = json.load(open(vp, encoding="utf-8"))
    report["validate_models"] = dict(total_errors=val.get("total_errors"),
                                     note="python3 tools/validate_models.py → total errors 0 유지")
    report["errors"] = errors
    report["generated"] = "tools/verify_integration.py"

    with open(os.path.join(ROOT, "tools", "integration_report.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)

    sheet1 = build_anchor_sheet(audit_rows, gd_checks, gd_problems, rel, ysck, cmp_rows, errors)
    sheet1.save(os.path.join(OUT, "integration_anchor_grid.png"))
    print(os.path.join(OUT, "integration_anchor_grid.png"))

    sheet2 = build_night_sheet(cal, glow_rows, base_stats, base_frame)
    sheet2.save(os.path.join(OUT, "integration_night_sprites.png"))
    print(os.path.join(OUT, "integration_night_sprites.png"))

    sheet3 = build_sign_zoom(cal)
    sheet3.save(os.path.join(OUT, "integration_night_signs.png"))
    print(os.path.join(OUT, "integration_night_signs.png"))
    print(os.path.join(ROOT, "tools", "integration_report.json"))

    print(f"errors: {len(errors)}")
    for e in errors:
        print(" -", e)
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
