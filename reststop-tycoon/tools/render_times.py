"""Time-of-day verification renders — 낮 / 노을 / 밤 on the same camera and placement.

Purpose (7차 배치 (b) 밤·가로등 연출 검증): render the 6차 표지판 배치 장면
(`previews/scene_signage.png`) again with the day / sunset / night lighting, so we can
check that

  * the three signs (`signpost`, `sign_parking`, `sign_sunset`) stay readable at night,
  * the emissive bloom does not smear the pictograms into white blobs,
  * the street lamp / eaves bulbs do not drown the buildings, the gazebo or the NPCs,
  * and the sunset -> night change is continuous (no pop).

Lighting numbers are NOT invented here. They come from
`assets/data/game_data.json > time_of_day` (sun_color / ambient_color /
ambient_strength / light_intensity / lantern_on / window_glow / fog_color) and are
expressed **relative to the approved sunset rig in render_preview.py**, so the sunset
panel reproduces the approved preview. `lantern_on` is the on/off switch for the
`M_EmissiveWarm` bulbs (street lamp, sign lamps, eaves bulbs, head/tail lights) and
`window_glow > 0` is the switch for `M_EmissiveWindow`; emissive strength itself is a
material property and is not touched. No model, material, sprite or data file is
modified — this tool only renders and measures.

Run: python3 tools/render_times.py
Out: previews/scene_day_sunset_night.png   낮/노을/밤 3단 비교 (같은 카메라)
     previews/scene_night.png              밤 전체 장면 (scene_signage.png와 같은 프레임)
     previews/scene_night_signs.png        밤 표지판 3종 클로즈업
     previews/scene_dusk_transition.png    노을 -> 밤 전환 5단 (연속성)
     tools/night_report.json               구역별 휘도·블룸 측정값
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_preview as rp  # noqa: E402  (loader, camera, tone curve, z-buffer fill)

ROOT = rp.ROOT
OUT = os.path.join(ROOT, "previews")
GAME = json.load(open(os.path.join(ROOT, "assets", "data", "game_data.json"), encoding="utf-8"))
TOD = GAME["time_of_day"]

FONT_R = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"

# same camera as previews/scene_signage.png (6차 배치) ------------------------
CAM = dict(target=np.array([0.35, 1.15, 3.2]), dist=25.5, yaw=-35.0, pitch=-35.0,
           fov=34.0, ground=(-19, 19, -10, 17))

# key-light direction per time of day (direction the light travels in, like rp.SUN_DIR).
# sunset keeps the approved rig value untouched.
SUN_DIRS = {
    "day": np.array([-0.22, 0.90, 0.38]),     # high noon, slightly from the front-left
    "sunset": rp.SUN_DIR,                     # approved rig
    "night": np.array([-0.30, 0.72, 0.62]),   # "moon": high and from the front, so facades
}                                             # stay readable while warm lamps dominate

# the approved sunset look, exactly as render_preview.render() draws it
BASE = dict(
    sun_col=rp.SUN_COL, sky_col=rp.SKY_COL, bounce=rp.BOUNCE,
    sky_top=rp.SKY_TOP, sky_bot=rp.SKY_BOT, bg_mul=np.array([1.0, 0.98, 0.96]),
    exposure=1.10, emis=1.15, bloom=1.15, fog=0.0, fog_col=None,
    lantern=1.0, window=1.0,
)


def hex_lin(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return rp.srgb_to_linear([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def sky_sample(time_key: str):
    """Top / horizon colour of the actual sky layer for that time of day."""
    path = os.path.join(ROOT, "assets", "web_sprites", "backgrounds", f"sky_{time_key}.png")
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.float64) / 255.0
    return a[40:90].reshape(-1, 3).mean(axis=0), a[1080:1130].reshape(-1, 3).mean(axis=0)


def preset(name: str, mix: float = 0.0) -> dict:
    """Lighting preset for day / sunset / night.

    mix=0 -> that time of day, mix=1 -> the next time of day in the cycle
    (used for the sunset -> night transition strip).
    """
    order = TOD["order"]
    i = order.index(name) if name in order else order.index("sunset")
    a = _preset_exact(order[i])
    if mix <= 0:
        return a
    b = _preset_exact(order[(i + 1) % len(order)])
    out = {}
    for k, v in a.items():
        if isinstance(v, np.ndarray):
            out[k] = v * (1 - mix) + b[k] * mix
        elif isinstance(v, (int, float)):
            out[k] = v * (1 - mix) + b[k] * mix
        else:
            out[k] = v
    out["label"] = f"{a['label']} > {b['label']} {int(round(mix * 100))}%"
    return out


def _preset_exact(name: str) -> dict:
    if name == "sunset":
        st = dict(BASE)
        st["sun_dir"] = SUN_DIRS["sunset"]
        st["fog_col"] = hex_lin(TOD["sunset"]["fog_color"])
        st["label"] = "노을 18:20"
        st["clock"] = TOD["sunset"]["clock"]
        return st
    t, s = TOD[name], TOD["sunset"]
    st = dict(BASE)
    k_sun = t["light_intensity"] / s["light_intensity"]
    k_amb = t["ambient_strength"] / s["ambient_strength"]
    # colour ratios against the approved sunset rig x game_data strength ratios
    st["sun_col"] = (hex_lin(t["sun_color"]) / np.maximum(hex_lin(s["sun_color"]), 1e-6)
                     * rp.SUN_COL * k_sun)
    st["sky_col"] = (hex_lin(t["ambient_color"]) / np.maximum(hex_lin(s["ambient_color"]), 1e-6)
                     * rp.SKY_COL * k_amb)
    st["bounce"] = (hex_lin(t["fog_color"]) / np.maximum(hex_lin(s["fog_color"]), 1e-6)
                    * rp.BOUNCE * k_amb)
    top, bot = sky_sample(name)
    st["sky_top"], st["sky_bot"] = rp.srgb_to_linear(top), rp.srgb_to_linear(bot)
    st["bg_mul"] = np.array([1.0, 1.0, 1.0])
    st["fog"] = {"day": 0.06, "night": 0.30}.get(name, 0.0)
    st["fog_col"] = hex_lin(t["fog_color"])
    st["lantern"] = 1.0 if t["lantern_on"] else 0.0
    st["window"] = 1.0 if t["window_glow"] > 0 else 0.0
    st["sun_dir"] = SUN_DIRS[name]
    st["label"] = f"{t['display_name']} {t['clock']}"
    st["clock"] = t["clock"]
    return st


def render(instances, st, target, dist, size, yaw=-35.0, pitch=-35.0, fov=34.0,
           ground=None, ss=2, omni=()):
    """rp.render() with the light constants swapped for a time-of-day preset.

    Returns (img float HxWx3, depth 1/z HxW, emissive buffer HxW, project(world pts) -> px).
    """
    W, H = size
    WS, HS = int(W * ss), int(H * ss)
    fwd, right, up = rp.camera_basis(yaw, pitch)
    target = np.asarray(target, dtype=np.float64)
    eye = target + fwd * (-dist)
    f = (HS / 2) / math.tan(math.radians(fov) / 2)

    tris, cols, em, emcol = [], [], [], []
    for model, offset, iyaw in instances:
        a = math.radians(iyaw)
        R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
        tris.append(model.tris @ R.T + np.asarray(offset, dtype=np.float64))
        cols.append(model.colors)
        em.append(model.emissive)
        emcol.append(model.emissive_col)
    tris, cols, em, emcol = map(np.concatenate, (tris, cols, em, emcol))

    v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
    geo = np.cross(v1 - v0, v2 - v0)
    ln = np.linalg.norm(geo, axis=1, keepdims=True)
    nrm = geo / np.maximum(ln, 1e-12)
    centroid = tris.mean(axis=1)
    facing = np.einsum("ij,ij->i", nrm, centroid - eye) < 0

    lam = np.clip(nrm @ st["sun_dir"], 0, None)[:, None]
    sky = np.clip(0.5 + 0.5 * nrm[:, 1], 0, 1)[:, None]
    shade = cols * (st["sun_col"] * lam + st["sky_col"] * sky + st["bounce"] * (1 - sky))

    # optional omni / point pools (proposal renders only — the shipped rig has none)
    for (pos, energy, radius, col) in omni:
        L = np.asarray(pos, dtype=np.float64)[None, :] - centroid
        d = np.linalg.norm(L, axis=1, keepdims=True)
        ndl = np.clip(np.einsum("ij,ij->i", nrm, L / np.maximum(d, 1e-9)), 0, None)[:, None]
        att = (energy / (1 + (d / radius) ** 2)) * ndl * np.clip(1 - (d / radius) ** 4, 0, None)
        shade = shade + cols * (np.asarray(col)[None, :] * att)

    # warm bulbs (M_EmissiveWarm / head / tail lights) follow lantern_on,
    # windows (M_EmissiveWindow = power 0.45) follow window_glow
    is_window = np.isclose(em, 0.45)
    em_eff = np.where(is_window, em * st["window"], em * st["lantern"])
    shade = shade + emcol * (em_eff[:, None] * st["emis"])
    rgb_tri = rp.tone(shade * st["exposure"]) ** (1 / 2.2)

    rel = tris - eye
    cam = np.stack([rel @ right, rel @ up, rel @ fwd], axis=2)
    with np.errstate(divide="ignore", invalid="ignore"):
        sx = WS / 2 + f * cam[:, :, 0] / cam[:, :, 2]
        sy = HS / 2 - f * cam[:, :, 1] / cam[:, :, 2]
    visible = np.all(cam[:, :, 2] > 0.05, axis=1) & facing

    grad = np.linspace(0, 1, HS)[:, None, None]
    base = st["sky_top"][None, None, :] * (1 - grad) + st["sky_bot"][None, None, :] * grad
    img = np.repeat(base, WS, axis=1) ** (1 / 2.2) * st["bg_mul"]
    depth = np.zeros((HS, WS))
    emiss = np.zeros((HS, WS))

    if ground is not None:
        x0, x1, z0, z1 = ground
        gy = -0.05
        quad = np.array([[x0, gy, z0], [x1, gy, z0], [x1, gy, z1], [x0, gy, z1]], dtype=np.float64)
        gcol = rp.srgb_to_linear([0.50, 0.57, 0.32]) * (st["sky_col"] * 0.85 + st["sun_col"] * 0.62)
        gtri = np.stack([[quad[0], quad[1], quad[2]], [quad[0], quad[2], quad[3]]])
        grel = gtri - eye
        gcam = np.stack([grel @ right, grel @ up, grel @ fwd], axis=2)
        if np.all(gcam[:, :, 2] > 0.05):
            gsx = WS / 2 + f * gcam[:, :, 0] / gcam[:, :, 2]
            gsy = HS / 2 - f * gcam[:, :, 1] / gcam[:, :, 2]
            gcolor = rp.tone(gcol) ** (1 / 2.2)
            for t in range(2):
                rp._fill(img, depth, gsx[t], gsy[t], gcam[t, :, 2], gcolor, WS, HS)

    for i in np.where(visible)[0]:
        rp._fill(img, depth, sx[i], sy[i], cam[i, :, 2], rgb_tri[i], WS, HS, em_eff[i], emiss)

    # bloom on emissive — same curve as render_preview.render()
    if emiss.any():
        ph, pw = (-HS) % 8, (-WS) % 8
        ep = np.pad(emiss, ((0, ph), (0, pw)))
        small = ep.reshape(ep.shape[0] // 8, 8, ep.shape[1] // 8, 8).mean(axis=(1, 3))
        glow = rp.box_blur(small, 2) * 0.55 + rp.box_blur(small, 6) * 0.35
        glow = np.repeat(np.repeat(glow, 8, axis=0), 8, axis=1)[:HS, :WS]
        img = img + glow[:, :, None] * np.array([1.0, 0.72, 0.42]) * st["bloom"]

    img = np.clip(img, 0, 1)
    if ss > 1:
        img = img.reshape(H, ss, W, ss, 3).mean(axis=(1, 3))
        depth = depth.reshape(H, ss, W, ss).max(axis=(1, 3))
        emiss = emiss.reshape(H, ss, W, ss).max(axis=(1, 3))

    # fog by depth (the sunset panel keeps 0 so it stays the approved frame)
    if st["fog"] > 0:
        with np.errstate(divide="ignore"):
            z = np.where(depth > 0, 1.0 / np.maximum(depth, 1e-9), 1e9)
        k = (np.clip((z - 20.0) / 30.0, 0, 1) ** 1.2 * st["fog"])[:, :, None]
        fog_rgb = rp.srgb_to_linear(st["fog_col"]) ** (1 / 2.2)
        img = img * (1 - k) + fog_rgb[None, None, :] * k

    def project(pts):
        pts = np.asarray(pts, dtype=np.float64).reshape(-1, 3)
        r = pts - eye
        c = np.stack([r @ right, r @ up, r @ fwd], axis=1)
        x = (WS / 2 + f * c[:, 0] / c[:, 2]) / ss
        y = (HS / 2 - f * c[:, 1] / c[:, 2]) / ss
        return np.stack([x, y], axis=1), c[:, 2]

    return np.clip(img, 0, 1), depth, emiss, project


# ------------------------------------------------------------------ measure --
def obj_box(model, offset, iyaw, project, clip):
    a = math.radians(iyaw)
    R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    lo, hi = model.bbox
    corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1])
                        for z in (lo[2], hi[2])]) @ R.T + np.asarray(offset, dtype=np.float64)
    px, _ = project(corners)
    x0, y0 = np.floor(px.min(axis=0)).astype(int)
    x1, y1 = np.ceil(px.max(axis=0)).astype(int)
    W, H = clip
    return int(max(0, x0)), int(max(0, y0)), int(min(W, x1)), int(min(H, y1))


def stats(img, emiss, box):
    x0, y0, x1, y1 = box
    if x1 <= x0 or y1 <= y0:
        return None
    a = img[y0:y1, x0:x1]
    lum = 0.2126 * a[:, :, 0] + 0.7152 * a[:, :, 1] + 0.0722 * a[:, :, 2]
    e = emiss[y0:y1, x0:x1]
    lit = e > 0.2
    blown = a.max(axis=2) >= 0.985
    out = dict(box=[int(x0), int(y0), int(x1), int(y1)],
               mean=round(float(lum.mean()), 3),
               p10=round(float(np.percentile(lum, 10)), 3),
               p50=round(float(np.percentile(lum, 50)), 3),
               p95=round(float(np.percentile(lum, 95)), 3),
               blown_pct=round(float(blown.mean() * 100), 2),
               lit_pct=round(float(lit.mean() * 100), 1))
    if lit.any():
        out["lit_mean"] = round(float(lum[lit].mean()), 3)
        out["unlit_p50"] = round(float(np.percentile(lum[~lit], 50)) if (~lit).any() else 0.0, 3)
        if (~lit).any() and out["unlit_p50"] > 1e-4:
            out["lit_over_unlit"] = round(out["lit_mean"] / out["unlit_p50"], 2)
    return out


def contrast(img, box, dark_band=(0.02, 0.30), bright_band=(0.45, 0.90)):
    """Rough two-tone contrast inside a box: median of the dark band vs the bright band.

    Used for the night sign close-ups: for the parking sign the dark tone is the P stroke
    and the bright tone is the lit panel field; for the fingerpost it is the other way
    round (dark blade / glowing pictogram).
    """
    x0, y0, x1, y1 = box
    a = img[y0:y1, x0:x1]
    lum = 0.2126 * a[:, :, 0] + 0.7152 * a[:, :, 1] + 0.0722 * a[:, :, 2]
    out = {}
    for key, (lo, hi) in (("dark", dark_band), ("bright", bright_band)):
        sel = (lum >= lo) & (lum <= hi)
        out[key] = round(float(np.median(lum[sel])), 3) if sel.any() else None
        out[key + "_pct"] = round(float(sel.mean() * 100), 1)
    if out["dark"] and out["bright"]:
        out["ratio"] = round((out["bright"] + 0.05) / (out["dark"] + 0.05), 2)
    return out


# ---------------------------------------------------------------- compose ---
def to_pil(img):
    return Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8))


def label_font(size):
    return ImageFont.truetype(FONT_R, size)


def compose_strip(panels, path, header_h=54, gap=6, footer=None, bg="#12161f",
                  title=None, title_h=0):
    """panels: list of (PIL image, caption, subcaption)."""
    pw, ph = panels[0][0].size
    W = pw * len(panels) + gap * (len(panels) - 1)
    H = header_h + ph + (34 if footer else 0) + title_h
    canvas = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(canvas)
    y = 0
    if title_h:
        d.text((14, 12), title, font=label_font(26), fill="#f2ead8")
        y += title_h
    f_main, f_sub = label_font(23), label_font(17)
    for i, (im, cap, sub) in enumerate(panels):
        x = i * (pw + gap)
        canvas.paste(im.convert("RGB"), (x, y + header_h))
        d.text((x + 12, y + 7), cap, font=f_main, fill="#ffe2b0")
        if sub:
            tw = d.textlength(cap, font=f_main)
            d.text((x + 16 + tw + 10, y + 11), sub, font=f_sub, fill="#a8b4c8")
    if footer:
        d.text((14, y + header_h + ph + 8), footer, font=label_font(16), fill="#9aa6b8")
    canvas.save(path)
    return path


def main():
    os.makedirs(OUT, exist_ok=True)
    m = {n: rp.load_model(n) for n in (
        "reststop_main", "reststop_main_lv2", "snack_stall", "car_sedan", "parking_tile",
        "car_bus", "car_suv", "tree_pine", "tree_autumn", "gazebo",
        "road_tile", "grass_tile", "props_streetlamp", "props_bench",
        "npc_traveler", "npc_driver", "npc_hiker", "npc_office",
        "restroom", "storage", "signpost", "sign_parking", "sign_sunset")}
    scene = rp.signage_instances(m)

    times = ["day", "sunset", "night"]
    imgs, ems, projs, boxes = {}, {}, {}, {}

    PW, PH = 1200, 686
    for t in times:
        st = preset(t)
        img, depth, em, proj = render(scene, st, CAM["target"], CAM["dist"], (PW, PH), CAM["yaw"],
                                      CAM["pitch"], CAM["fov"], ground=CAM["ground"])
        imgs[t], ems[t], projs[t] = img, em, proj
        boxes[t] = {
            "main_hall": obj_box(m["reststop_main_lv2"], (0, 0, -3.2), 0, proj, (PW, PH)),
            "gazebo": obj_box(m["gazebo"], (6.70, 0, 7.60), 0, proj, (PW, PH)),
            "signpost": obj_box(m["signpost"], (-1.05, 0, 1.65), 10, proj, (PW, PH)),
            "sign_parking": obj_box(m["sign_parking"], (-7.0, 0, 0.10), -6, proj, (PW, PH)),
            "sign_sunset": obj_box(m["sign_sunset"], (4.20, 0, 3.85), -20, proj, (PW, PH)),
            "streetlamp": obj_box(m["props_streetlamp"], (1.60, 0, 5.60), 0, proj, (PW, PH)),
            "npc_hiker": obj_box(m["npc_hiker"], (2.55, 0, 6.05), -34, proj, (PW, PH)),
            "npc_traveler": obj_box(m["npc_traveler"], (-1.95, 0, 3.15), 128, proj, (PW, PH)),
            "npc_office": obj_box(m["npc_office"], (0.30, 0, 0.55), 186, proj, (PW, PH)),
        }

    # ---- 3-panel comparison -------------------------------------------------
    caps = [("낮  DAY", "12:40 · 창문·가로등 OFF"), ("노을  SUNSET", "18:20 · 발광 ON (승인 프리뷰 기준)"),
            ("밤  NIGHT", "22:10 · 발광 ON · 달빛 0.35")]
    panels = [(to_pil(imgs[t]), c, s) for t, (c, s) in zip(times, caps)]
    p = compose_strip(panels, os.path.join(OUT, "scene_day_sunset_night.png"),
                      footer="휴게소 타이쿤 — 6차 표지판 배치 장면, 동일 카메라(FOV 34 / pitch -35 / yaw -35) · "
                             "조명 = game_data.time_of_day 값 · 새 머티리얼/모델 변경 없음")
    print(p)

    # ---- night full frame, same framing as scene_signage.png ----------------
    st = preset("night")
    night, ndepth, nem, nproj = render(scene, st, CAM["target"], CAM["dist"], (1750, 1000),
                                       CAM["yaw"], CAM["pitch"], CAM["fov"], ground=CAM["ground"])
    to_pil(night).save(os.path.join(OUT, "scene_night.png"))
    print(os.path.join(OUT, "scene_night.png"))
    big_boxes = {
        "main_hall": obj_box(m["reststop_main_lv2"], (0, 0, -3.2), 0, nproj, (1750, 1000)),
        "gazebo": obj_box(m["gazebo"], (6.70, 0, 7.60), 0, nproj, (1750, 1000)),
        "signpost": obj_box(m["signpost"], (-1.05, 0, 1.65), 10, nproj, (1750, 1000)),
        "sign_parking": obj_box(m["sign_parking"], (-7.0, 0, 0.10), -6, nproj, (1750, 1000)),
        "sign_sunset": obj_box(m["sign_sunset"], (4.20, 0, 3.85), -20, nproj, (1750, 1000)),
        "streetlamp": obj_box(m["props_streetlamp"], (1.60, 0, 5.60), 0, nproj, (1750, 1000)),
        "npc_hiker": obj_box(m["npc_hiker"], (2.55, 0, 6.05), -34, nproj, (1750, 1000)),
    }

    # ---- night close-ups of the three signs ---------------------------------
    close = [
        ("signpost", "이정표 signpost", dict(target=(0, 1.30, 0), dist=6.4, yaw=-35, pitch=-38,
                                        size=(1200, 1000), ground=(-3, 3, -3, 3))),
        ("sign_parking", "주차 표지 sign_parking", dict(target=(0, 1.35, 0), dist=6.4, yaw=-35,
                                                     pitch=-38, size=(1100, 1000), ground=(-3, 3, -3, 3))),
        ("sign_sunset", "노을 전망 안내판 sign_sunset", dict(target=(0, 1.45, 0), dist=8.6, yaw=-30,
                                                       pitch=-34, size=(1500, 1000), ground=(-5, 5, -4, 4))),
    ]
    thumbs, close_stats = [], {}
    for name, cap, cam in close:
        img, _, _, cproj = render([(m[name], (0, 0, 0), 0)], preset("night"),
                                  np.array(cam["target"], dtype=float), cam["dist"], cam["size"],
                                  cam["yaw"], cam["pitch"], 34.0, ground=cam["ground"])
        to_pil(img).save(os.path.join(OUT, f"scene_night_{name}.png"))
        # the sign face itself: upper 72% of the projected bbox, inside the post base
        bx = obj_box(m[name], (0, 0, 0), 0, cproj, cam["size"])
        x0, y0, x1, y1 = bx
        face = (x0, y0, x1, y0 + int((y1 - y0) * 0.72))
        close_stats[name] = dict(box=face, contrast=contrast(img, face), stats=stats(img, np.zeros(img.shape[:2]), face))
        thumbs.append((to_pil(img).resize((900, 750), Image.LANCZOS), cap, "밤 22:10"))
    p = compose_strip(thumbs, os.path.join(OUT, "scene_night_signs.png"),
                      footer="밤 클로즈업 — 픽토그램·'노을전망' 명판이 식별되는지 / 발광이 흰 덩어리로 번지지 않는지 확인용")
    print(p)

    # ---- sunset -> night transition (5 steps) -------------------------------
    trans, tr_stats = [], []
    for i in range(5):
        st = preset("sunset", mix=i / 4)
        img, _, _, _ = render(scene, st, CAM["target"], CAM["dist"], (760, 434), CAM["yaw"],
                              CAM["pitch"], CAM["fov"], ground=CAM["ground"])
        lum = 0.2126 * img[:, :, 0] + 0.7152 * img[:, :, 1] + 0.0722 * img[:, :, 2]
        tr_stats.append(dict(step=i / 4, frame_mean=round(float(lum.mean()), 3),
                             hall_mean=round(float(lum[0:int(434 * 0.55), :int(760 * 0.55)].mean()), 3)))
        trans.append((to_pil(img), f"{int(round(i / 4 * 100))}%", st["label"]))
    p = compose_strip(trans, os.path.join(OUT, "scene_dusk_transition.png"),
                      footer="노을 -> 밤 전환 5단 — 조명 파라미터를 선형 보간했을 때 중간 프레임에 튐/암전 구간이 없는지 확인")
    print(p)

    # ---- proposal: two warm omni pools (NOT in the shipped rig — 후보안) ------
    # G안 (보고용 후보값): 가로등 1.00 / 3.2 m · 본관 처마 0.65 / 3.0 m (2개, 옴니 예산 6개 이내)
    omni = [((1.60, 3.15, 5.60), 1.00, 3.2, hex_lin("#ffb26b")),     # street lamp head
            ((0.00, 2.70, -0.15), 0.65, 3.0, hex_lin("#ffb98a"))]    # hall entrance eaves
    prop, _, prop_em, prop_proj = render(scene, preset("night"), CAM["target"], CAM["dist"],
                                         (PW, PH), CAM["yaw"], CAM["pitch"], CAM["fov"],
                                         ground=CAM["ground"], omni=omni)
    to_pil(prop).save(os.path.join(OUT, "scene_night_omniproposal.png"))
    prop_boxes = {
        "main_hall": obj_box(m["reststop_main_lv2"], (0, 0, -3.2), 0, prop_proj, (PW, PH)),
        "gazebo": obj_box(m["gazebo"], (6.70, 0, 7.60), 0, prop_proj, (PW, PH)),
        "npc_hiker": obj_box(m["npc_hiker"], (2.55, 0, 6.05), -34, prop_proj, (PW, PH)),
        "signpost": obj_box(m["signpost"], (-1.05, 0, 1.65), 10, prop_proj, (PW, PH)),
    }

    # ---- measurements -------------------------------------------------------
    rep = dict(note="휘도는 0~1 sRGB 기준. box는 화면 픽셀 영역. lit = 발광(Emissive) 픽셀.",
               panel_px=[PW, PH], times={}, presets={})
    for t in times:
        rep["presets"][t] = dict(
            sun_color=[round(float(x), 4) for x in preset(t)["sun_col"]],
            ambient=[round(float(x), 4) for x in preset(t)["sky_col"]],
            lantern=preset(t)["lantern"], window=preset(t)["window"],
            fog=preset(t)["fog"])
        rep["times"][t] = {k: stats(imgs[t], ems[t], bx) for k, bx in boxes[t].items()}
        rep["times"][t]["_frame"] = dict(
            mean=round(float((0.2126 * imgs[t][:, :, 0] + 0.7152 * imgs[t][:, :, 1]
                              + 0.0722 * imgs[t][:, :, 2]).mean()), 3),
            blown_pct=round(float((imgs[t].max(axis=2) >= 0.985).mean() * 100), 2))
    rep["night_full"] = {k: stats(night, nem, bx) for k, bx in big_boxes.items()}
    rep["night_sign_closeups"] = close_stats
    rep["dusk_transition"] = tr_stats
    rep["omni_proposal"] = dict(
        note="실제 씬에는 없는 후보안(G). 가로등·본관 처마 2개 웜 포인트/옴니로 지면 풀을 넣었을 때.",
        lights=[[list(p), e, r] for (p, e, r, _c) in omni],
        boxes={k: stats(prop, prop_em, bx) for k, bx in prop_boxes.items()})
    p = compose_strip([(to_pil(imgs["night"]), "밤 — 현재(발광만, 옴니 0개)", "22:10"),
                       (to_pil(prop), "밤 — 옴니 2개 후보안", "가로등 1.00/3.2m · 본관 처마 0.65/3.0m")],
                      os.path.join(OUT, "scene_night_omniproposal.png").replace("omniproposal", "omniproposal_compare"),
                      footer="후보안(G) — 모델·머티리얼은 그대로, 씬에 웜 포인트 라이트 2개만 추가했을 때의 밝기 분포(웹은 같은 자리에 방사형 그라데이션 풀)")
    print(p)
    with open(os.path.join(ROOT, "tools", "night_report.json"), "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1)
    print(os.path.join(ROOT, "tools", "night_report.json"))

    for k, v in close_stats.items():
        print(f"[night close] {k:14s} dark {v['contrast']['dark']} bright {v['contrast']['bright']} "
              f"ratio {v['contrast'].get('ratio')}")
    print("[dusk]", [t["frame_mean"] for t in tr_stats])

    # console digest
    for t in times:
        fr = rep["times"][t]["_frame"]
        print(f"[{t}] frame mean {fr['mean']} blown {fr['blown_pct']}%")
        for k, v in rep["times"][t].items():
            if k.startswith("_"):
                continue
            print(f"   {k:14s} mean {v['mean']:.3f} p95 {v['p95']:.3f} blown {v['blown_pct']:.2f}% "
                  f"lit {v['lit_pct']:.1f}% lit/unlit {v.get('lit_over_unlit', '-')}")


if __name__ == "__main__":
    main()
