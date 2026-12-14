"""Transparent web sprites for the 「시골 휴게소 힐링 타이쿤」 sample assets.

Two outputs per the web team's request:

  assets/web_sprites/{model}.png             RGBA PNG, transparent background,
                                             fixed camera FOV 34 / pitch -40 / yaw -35
                                             (same sunset rig as previews/*.png), >= 512 px
  assets/web_sprites/{tile}_seamless.png     square, orthographic top-down render of a
                                             ground tile; repeats without a seam in X and Z

`assets/web_sprites/manifest.json` records, for every sprite, the camera used, the
pixels-per-metre scale at the pivot plane and the ground anchor pixel, so a 2D web
scene can line several sprites up on one common scale.

Run:  python3 tools/render_sprites.py
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_preview as rp  # noqa: E402  (shared loader / lighting / z-buffer fill)

ROOT = rp.ROOT
OUT = os.path.join(ROOT, "assets", "web_sprites")

SPRITE_SIZE = 768          # >= 512 px, square
TILE_SIZE = 512            # seamless ground tile textures
FOV = 34.0
PITCH = -40.0
YAW = -35.0
EM_GLOW = 0.55

# ── 12차: 차량 진행 방향 스프라이트 ────────────────────────────────────
# 카메라가 한 대각선(yaw -35°)에 고정돼 있어서, 스프라이트 하나로는 차가 도로를
# 따라 달릴 때 몸이 옆으로 미끄러져 보입니다(건엽님 "차도 막 옆으로가고").
# 그래서 차체가 바라보는 월드 축마다 따로 굽습니다. render_rgba 의 instances yaw 가
# 모델피벗(0,0,0)을 축으로 차체만 돌리므로 앵커·축척은 그대로 씁니다.
#   yaw   0 = +Z (정면·기본 스프라이트, 그대로 유지)
#   yaw  90 = +X (도로 오른쪽으로 주행)
#   yaw 135 = +X → -Z (주차칸으로 좌회전하는 중)
#   yaw 180 = -Z (주차칸 안쪽을 보고 전진 주차)
VEHICLE_DIRS = [("e", 90.0, "+X · 도로 오른쪽 주행"), ("d", 135.0, "+X→-Z 좌회전 중"),
                ("n", 180.0, "-Z · 주차칸 정면 진입")]
VEHICLE_MODELS = ["car_sedan", "car_suv", "car_bus"]
# 주의: 반드시 SPRITE_SIZE 와 같은 크기로 굽습니다. 게임 쪽 prepSprites 가
# MAX_SPRITE_PX(512) 로 줄일 때 k 를 한 번 더 곱하는 기존 스케일 규칙이 있어서,
# 다른 크기(512)로 구우면 같은 차가 1.5배 크게 그려집니다. (768 로 구우면 기존
# 기본 스프라이트와 픽셀 단위로 동일한 크기·앵커가 됩니다)
DIR_SIZE = SPRITE_SIZE


def _camera(instances):
    tris, cols, em, emcol = [], [], [], []
    for model, offset, iyaw in instances:
        a = math.radians(iyaw)
        R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
        tris.append(model.tris @ R.T + np.asarray(offset, dtype=np.float64))
        cols.append(model.colors)
        em.append(model.emissive)
        emcol.append(model.emissive_col)
    return (np.concatenate(tris), np.concatenate(cols), np.concatenate(em), np.concatenate(emcol))


def render_rgba(instances, size, target, dist, yaw=YAW, pitch=PITCH, fov=FOV, ss=3):
    """Perspective render with a transparent background; returns float RGBA + coverage."""
    W, H = size
    WS, HS = W * ss, H * ss
    fwd, right, up = rp.camera_basis(yaw, pitch)
    target = np.asarray(target, dtype=np.float64)
    eye = target + fwd * (-dist)
    f = (HS / 2) / math.tan(math.radians(fov) / 2)

    tris, cols, em, emcol = _camera(instances)
    v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
    geo = np.cross(v1 - v0, v2 - v0)
    ln = np.linalg.norm(geo, axis=1, keepdims=True)
    nrm = geo / np.maximum(ln, 1e-12)
    centroid = tris.mean(axis=1)
    facing = np.einsum("ij,ij->i", nrm, centroid - eye) < 0

    lam = np.clip(nrm @ rp.SUN_DIR, 0, None)[:, None]
    sky = np.clip(0.5 + 0.5 * nrm[:, 1], 0, 1)[:, None]
    shade = cols * (rp.SUN_COL * lam + rp.SKY_COL * sky + rp.BOUNCE * (1 - sky))
    shade = shade + emcol * (em[:, None] * 1.15)
    rgb_tri = rp.tone(shade * 1.10) ** (1 / 2.2)

    rel = tris - eye
    cam = np.stack([rel @ right, rel @ up, rel @ fwd], axis=2)
    with np.errstate(divide="ignore", invalid="ignore"):
        sx = WS / 2 + f * cam[:, :, 0] / cam[:, :, 2]
        sy = HS / 2 - f * cam[:, :, 1] / cam[:, :, 2]
    visible = np.all(cam[:, :, 2] > 0.05, axis=1) & facing

    img = np.zeros((HS, WS, 3))
    depth = np.zeros((HS, WS))          # 1/z, 0 = empty
    emiss = np.zeros((HS, WS))
    for i in np.where(visible)[0]:
        rp._fill(img, depth, sx[i], sy[i], cam[i, :, 2], rgb_tri[i], WS, HS, em[i], emiss)

    if emiss.any():                      # soft bloom, also lifts the alpha a little
        ph, pw = (-HS) % 8, (-WS) % 8
        ep = np.pad(emiss, ((0, ph), (0, pw)))
        small = ep.reshape(ep.shape[0] // 8, 8, ep.shape[1] // 8, 8).mean(axis=(1, 3))
        glow = rp.box_blur(small, 2) * 0.55 + rp.box_blur(small, 6) * 0.35
        glow = np.repeat(np.repeat(glow, 8, axis=0), 8, axis=1)[:HS, :WS]
        img = img + glow[:, :, None] * np.array([1.0, 0.72, 0.42]) * 1.15
        emiss = np.maximum(emiss, glow * EM_GLOW)

    cover = (depth > 0).astype(np.float64)
    alpha = np.clip(np.maximum(cover, np.clip(emiss, 0, 1)), 0, 1)
    img = np.clip(img, 0, 1) * alpha[:, :, None]      # premultiply, so edges carry no black fringe

    if ss > 1:
        img = img.reshape(H, ss, W, ss, 3).mean(axis=(1, 3))
        alpha = alpha.reshape(H, ss, W, ss).mean(axis=(1, 3))
    safe = np.maximum(alpha, 1e-4)[:, :, None]
    rgb = np.where(alpha[:, :, None] > 1e-4, img / safe, 0.0)
    rgba = np.concatenate([np.clip(rgb, 0, 1), alpha[:, :, None]], axis=2)
    return rgba, f / ss


def dim_taillights(model, factor=0.16):
    """차량 방향 스프라이트용 — 테일램프 발광만 줄입니다.

    렌더러의 블룸은 발광 색과 상관없이 따뜻한 흰색(1.0·0.72·0.42)으로 번집니다.
    그래서 뒤에서 본 차의 빨간 미등이 헤드라이트처럼 하얗게 보이고, 차가 거꾸로
    달리는 것처럼 읽혔습니다(12차 실기기 피드백). 주행 스프라이트에선 미등을 끄고,
    앞이 보이는 각도에서만 헤드라이트가 빛나게 합니다.
    """
    em = model.emissive.copy()
    tail = (em > 0.3) & (model.emissive_col[:, 1] <= 0.5)
    em[tail] *= factor
    return rp.Model(model.name, model.tris, model.colors, em, model.emissive_col, model.bbox)


def render_tile_topdown(instances, size, metres=2.0):
    """Orthographic top-down render (+X right, +Z down) so the tile repeats seamlessly."""
    S = size
    tris, cols, em, emcol = _camera(instances)
    v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
    geo = np.cross(v1 - v0, v2 - v0)
    nrm = geo / np.maximum(np.linalg.norm(geo, axis=1, keepdims=True), 1e-12)
    flip = nrm[:, 1] < 0                # keep every face facing up; flat tiles are 2-sided here
    nrm[flip] *= -1
    lam = np.clip(nrm @ rp.SUN_DIR, 0, None)[:, None]
    sky = np.clip(0.5 + 0.5 * nrm[:, 1], 0, 1)[:, None]
    shade = cols * (rp.SUN_COL * lam + rp.SKY_COL * sky + rp.BOUNCE * (1 - sky))
    shade = shade + emcol * (em[:, None] * 1.15)
    rgb_tri = rp.tone(shade * 1.32) ** (1 / 2.2)   # a flat top face catches less sun; lift it

    scale = S / metres
    sx = S / 2 + tris[:, :, 0] * scale
    sy = S / 2 + tris[:, :, 2] * scale
    img = np.zeros((S, S, 3))
    depth = np.zeros((S, S))
    for i in range(len(tris)):
        zc = -tris[i][:, 1] + 100.0      # higher = nearer the top camera
        rp._fill(img, depth, sx[i], sy[i], zc, rgb_tri[i], S, S)
    cover = (depth > 0).astype(np.float64)
    return np.concatenate([np.clip(img, 0, 1), cover[:, :, None]], axis=2)


def save_png(rgba, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    H, W = rgba.shape[:2]
    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.imshow(rgba, interpolation="nearest")
    ax.axis("off")
    fig.savefig(path, transparent=True)
    plt.close(fig)


def save_png8(rgba, path, colors=160):
    """Same pixels, palette PNG (8-bit). 768² RGBA 는 차 한 대당 40~90 KB 인데
    팔레트 160색으로 줄이면 12~18 KB — 화면에 55 px 로 그려지는 소품이라
    눈에 보이는 차이는 없습니다 (12차: 차량 방향 스프라이트 전송량 절감)."""
    from PIL import Image
    arr = (np.clip(rgba, 0, 1) * 255).astype(np.uint8)
    im = Image.fromarray(arr, "RGBA").quantize(colors=colors, method=Image.FASTOCTREE)
    im.save(path, optimize=True)


def emit(manifest, out_name, model, yaw, size, extra=None, png8=False):
    """Renders one sprite + writes its manifest entry (anchor at the model pivot)."""
    lo, hi = model.bbox
    ext = hi - lo
    diagonal = float(np.linalg.norm(ext))
    target = (0.0, float(lo[1] + ext[1] * 0.5), 0.0)
    dist = max(diagonal * 1.95, 2.4)
    rgba, f_px = render_rgba([(model, (0, 0, 0), yaw)], (size, size), target, dist)
    path = os.path.join(OUT, f"{out_name}.png")
    (save_png8 if png8 else save_png)(rgba, path)
    px_per_m = f_px / dist
    # ground anchor: project the pivot (0, 0, 0) through the same camera
    fwd, right, up = rp.camera_basis(YAW, PITCH)
    eye = np.asarray(target) + fwd * (-dist)
    rel = -eye
    cam = np.array([rel @ right, rel @ up, rel @ fwd])
    ax = size / 2 + f_px * cam[0] / cam[2]
    ay = size / 2 - f_px * cam[1] / cam[2]
    entry = {
        "file": f"assets/web_sprites/{out_name}.png",
        "size_px": size,
        "bbox_m": [round(float(v), 4) for v in ext],
        "camera_dist_m": round(dist, 3),
        "px_per_m": round(px_per_m, 2),
        "ground_anchor_px": [round(float(ax), 1), round(float(ay), 1)],
        "view_yaw_deg": yaw,
    }
    if extra:
        entry.update(extra)
    manifest["sprites"][out_name] = entry
    print(f"[sprite] {out_name:16s} {size}px yaw={yaw:5.1f}  bbox={np.round(ext, 2)}  px/m={px_per_m:6.1f}")
    return entry


def main():
    os.makedirs(OUT, exist_ok=True)
    names = ["reststop_main", "reststop_main_lv2", "snack_stall", "car_sedan", "parking_tile",
             "car_bus", "car_suv", "tree_pine", "tree_autumn", "gazebo",
             "road_tile", "grass_tile", "props_streetlamp", "props_bench",
             "npc_traveler", "npc_driver", "npc_hiker", "npc_office",
             "restroom", "storage",
             "signpost", "sign_parking", "sign_sunset"]
    models = {n: rp.load_model(n) for n in names}
    # manifest.json also carries the background layer section (4차 배치) written by
    # tools/patch_bg_data.py — carry it over so re-rendering sprites never drops it.
    man_path = os.path.join(OUT, "manifest.json")
    old = {}
    if os.path.exists(man_path):
        with open(man_path) as fh:
            old = json.load(fh)
    manifest = {"camera": {"fov_deg": FOV, "pitch_deg": PITCH, "yaw_deg": YAW,
                           "light": "sunset key #ffb07a (same as previews/)",
                           "background": "transparent (alpha 0)"},
                "sprites": {}, "seamless_tiles": {}}

    for name in names:
        emit(manifest, name, models[name], 0.0, SPRITE_SIZE)

    # 12차: 차량 진행 방향별 스프라이트 (도로 주행·좌회전·주차 진입)
    for base in VEHICLE_MODELS:
        mdl = dim_taillights(models[base])
        for suf, yaw, note in VEHICLE_DIRS:
            emit(manifest, f"{base}_{suf}", mdl, yaw, DIR_SIZE,
                 {"direction": note, "base": base}, png8=True)
    for tile in ("road_tile", "grass_tile"):
        rgba = render_tile_topdown([(models[tile], (0, 0, 0), 0)], TILE_SIZE, metres=2.0)
        path = os.path.join(OUT, f"{tile}_seamless.png")
        save_png(rgba, path)
        manifest["seamless_tiles"][tile] = {
            "file": f"assets/web_sprites/{tile}_seamless.png",
            "size_px": TILE_SIZE, "covers_m": [2.0, 2.0],
            "projection": "orthographic top-down (+X right, +Z down), repeats in X and Z",
        }
        print(f"[tile]   {tile}_seamless {TILE_SIZE}px")

    if "backgrounds" in old:
        manifest["backgrounds"] = old["backgrounds"]

    with open(man_path, "w") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)
    print(man_path)


if __name__ == "__main__":
    main()
