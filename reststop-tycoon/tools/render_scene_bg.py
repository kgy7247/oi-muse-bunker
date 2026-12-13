"""Full-scene previews of the time-of-day background set, for eyeball review.

The web build stacks the layers in this order, and this renderer does exactly the same so
what you see here is what the page will draw:

    sky_<time>.png  ->  mountains_far_<time>.png  ->  road_horizon_<time>.png
                    ->  ground (isometric grass / road / parking tiles)
                    ->  sprites, sorted back to front by depth

Sprites are placed with the manifest scale rule:  s = target_px_per_m / px_per_m, anchored
on ground_anchor_px, on an isometric grid whose basis is the sprite camera
(yaw -35 / pitch -40):  +X -> right+up, +Z -> right+down.

Out:
  previews/scene_bg_sunset.png   1080x1920, hero shot on the sunset sky
  previews/scene_bg_4times.png   2x2 comparison grid (morning / day / sunset / night)

Run:  python3 tools/render_scene_bg.py
"""
from __future__ import annotations

import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "assets", "web_sprites")
BG = os.path.join(SPR, "backgrounds")
OUT = os.path.join(ROOT, "previews")

W, H = 1080, 1920
GROUND_Y = 1200                    # playfield starts here (see manifest > backgrounds)
FONT_PATH = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"

# target scale: pixels per metre at the scene origin
TARGET_PX_PER_M = 54.0
CX, CY = 540, 1420

# sprite tint per time of day (the sprites themselves are rendered under the sunset rig)
SPRITE_TINT = {
    "morning": dict(mul=(1.00, 0.97, 0.97), lift=0.04, glow=0.05),
    "day":     dict(mul=(0.95, 0.99, 0.99), lift=0.09, glow=0.00),
    "sunset":  dict(mul=(1.00, 1.00, 1.00), lift=0.00, glow=0.00),
    "night":   dict(mul=(0.42, 0.47, 0.70), lift=0.00, glow=0.95, desat=0.40),
}

# the street lamp keeps a warm pool of light at night
LAMP_GLOW = dict(night=dict(x=3.0, z=1.1, r=3.2, color="#ffb066", a=0.40),
                 sunset=dict(x=3.0, z=1.1, r=2.4, color="#ffa860", a=0.14))

TIME_LABEL = {
    "morning": ("아침  06:10", "안개가 걷히는 조용한 아침"),
    "day": ("낮  12:40", "햇살이 내리쬐는 한낮"),
    "sunset": ("노을  18:20", "처마 알전구가 하나둘 켜지는 시간"),
    "night": ("밤  22:10", "가로등 불빛만 남은 고요한 밤"),
}


# ------------------------------------------------------------------ helpers ----
def load_rgba(path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGBA")).astype(np.float64) / 255.0


def hexc(s):
    s = s.lstrip("#")
    return np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64) / 255.0


def over_bg(base: np.ndarray, layer: np.ndarray) -> np.ndarray:
    a = layer[..., 3:4]
    return base * (1 - a) + layer[..., :3] * a


def ground_xy(ax, az, T=TARGET_PX_PER_M, cx=CX, cy=CY):
    """Isometric ground projection matching the sprite camera (yaw -35 / pitch -40)."""
    x = cx + T * (0.8192 * ax + 0.5736 * az)
    y = cy + T * (-0.3691 * ax + 0.5266 * az)
    return x, y


def depth(ax, az):
    """Larger = farther from the camera; draw farthest first."""
    return 0.4397 * ax - 0.6273 * az


def tint_sprite(rgba: np.ndarray, time: str) -> np.ndarray:
    t = SPRITE_TINT[time]
    out = rgba.copy()
    rgb = out[..., :3] * np.array(t["mul"])
    if t["lift"]:
        rgb = rgb + (1 - rgb) * t["lift"]
    if t.get("desat"):
        lum = rgb.mean(axis=2, keepdims=True)
        rgb = rgb * (1 - t["desat"]) + lum * t["desat"]
    if t["glow"]:
        lum = rgb.mean(axis=2, keepdims=True)
        keep = np.clip((lum - 0.55) / 0.35, 0, 1) ** 1.5      # lit windows stay lit
        rgb = rgb * (1 - keep * t["glow"]) + np.minimum(rgba[..., :3] * 1.05, 1) * keep * t["glow"]
    out[..., :3] = np.clip(rgb, 0, 1)
    return out


def sprite_image(name, px_per_m, time, scale_cache):
    key = (name, time)
    if key not in scale_cache:
        rgba = load_rgba(os.path.join(SPR, f"{name}.png"))
        scale_cache[key] = tint_sprite(rgba, time)
    return scale_cache[key]


def draw_sprite(canvas: Image.Image, rgba: np.ndarray, ax, az, anchor_px, px_per_m, time):
    s = TARGET_PX_PER_M / px_per_m
    x, y = ground_xy(ax, az)
    w = rgba.shape[1] * s
    h = rgba.shape[0] * s
    img = Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), "RGBA")
    img = img.resize((max(1, int(round(w))), max(1, int(round(h)))), Image.LANCZOS)
    canvas.alpha_composite(img, (int(round(x - anchor_px[0] * s)), int(round(y - anchor_px[1] * s))))


def shadow(canvas: Image.Image, ax, az, width_m, colour=(30, 20, 26, 46)):
    x, y = ground_xy(ax, az)
    T = TARGET_PX_PER_M
    rw = width_m * T * 0.62
    rh = rw * 0.42
    pad = int(max(rw, rh)) + 8
    layer = Image.new("RGBA", (pad * 2, pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse([pad - rw, pad - rh, pad + rw, pad + rh], fill=colour)
    layer = layer.filter(__import__("PIL.ImageFilter", fromlist=["GaussianBlur"]).GaussianBlur(6))
    canvas.alpha_composite(layer, (int(x - pad), int(y - pad)))


def glow(canvas: Image.Image, ax, az, radius_m, colour, strength, y_lift_m=0.0):
    x, y = ground_xy(ax, az)
    y -= y_lift_m * TARGET_PX_PER_M
    r = radius_m * TARGET_PX_PER_M
    pad = int(r * 2)
    layer = Image.new("RGBA", (pad * 2, pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    c = tuple(int(v * 255) for v in hexc(colour))
    for i in range(12):
        rr = r * (1 - i / 12.0)
        a = int(255 * strength * (i / 12.0) ** 2 / 2.6)
        d.ellipse([pad - rr, pad - rr * 0.75, pad + rr, pad + rr * 0.75], fill=c + (a,))
    layer = layer.filter(__import__("PIL.ImageFilter", fromlist=["GaussianBlur"]).GaussianBlur(r * 0.22))
    canvas.alpha_composite(layer, (int(x - pad), int(y - pad)))


# -------------------------------------------------------------------- scene ----
def scene_entities():
    """(sprite, x, z, shadow_width_m or None) — portrait layout: hall at the back,
    parking bays and the highway in front, pavilion on the right shoulder."""
    return [
        ("tree_pine", -8.4, -1.6, 1.4),
        ("reststop_main_lv2", 0.0, -3.0, 8.0),
        ("tree_autumn", 8.6, -0.2, 1.4),
        ("snack_stall", -6.2, 0.4, 4.0),
        ("gazebo", 7.2, 1.8, 4.0),
        ("props_streetlamp", 3.2, 1.0, 0.7),
        ("props_bench", -1.6, 0.8, 1.6),
        ("car_suv", -5.0, 2.6, 1.9),
        ("car_sedan", -3.0, 2.6, 1.7),
        ("car_sedan", 1.2, 2.6, 1.7),
        ("car_bus", 3.4, 5.2, 2.2),
        ("npc_traveler", -7.2, 1.6, 0.55),
        ("npc_office", -0.4, 1.0, 0.55),
        ("npc_driver", 1.4, 4.4, 0.55),
        ("npc_hiker", 5.6, 2.9, 0.55),
    ]


IX, IZ = 0.8192, 0.5736      # screen-x per metre of world +X / +Z
IY, IZ2 = -0.3691, 0.5266    # screen-y per metre of world +X / +Z


def world_to_screen(ax, az):
    return CX + TARGET_PX_PER_M * (IX * ax + IZ * az), CY + TARGET_PX_PER_M * (IY * ax + IZ2 * az)


def build_ground(time: str) -> Image.Image:
    """Iso playfield sampled from the seamless ground textures, so there is no tile seam.

    For every screen pixel the world coordinate is recovered with the inverse of the iso
    basis, then the seamless grass / road texture is sampled with a 2 m repeat.
    """
    T = TARGET_PX_PER_M
    xs = np.arange(W, dtype=np.float64)[None, :] - CX
    ys = np.arange(H, dtype=np.float64)[:, None] - CY
    dx, dy = xs / T, ys / T
    det = IX * IZ2 - IZ * IY
    wx = (IZ2 * dx - IZ * dy) / det
    wz = (-IY * dx + IX * dy) / det

    def sample(tex, u, v, rotate=False):
        if rotate:
            u, v = v, u
        th, tw = tex.shape[:2]
        i = (np.mod(u, 1.0) * tw).astype(np.int32) % tw
        j = (np.mod(v, 1.0) * th).astype(np.int32) % th
        return tex[j, i]

    grass_tex = load_rgba(os.path.join(SPR, "grass_tile_seamless.png"))
    road_tex = load_rgba(os.path.join(SPR, "road_tile_seamless.png"))

    # two grass samples at different rotations/scales: the 2 m repeat stops reading as a grid
    u, v = wx / 2.0, wz / 2.0
    ang = 0.42
    ca, sa = math.cos(ang), math.sin(ang)
    u2 = (u * ca - v * sa) * 1.37 + 0.31
    v2 = (u * sa + v * ca) * 1.37 + 0.17
    g1 = sample(grass_tex, u, v)[..., :3]
    g2 = sample(grass_tex, u2, v2)[..., :3]
    rgb = g1 * 0.55 + g2 * 0.45

    # trampled dirt apron right around the buildings
    apron = np.exp(-((wx - 0.4) / 7.2) ** 2 - ((wz + 0.6) / 3.4) ** 2)
    dirt = hexc("#8a7350")[None, None, :] * 0.92
    rgb = rgb * (1 - apron[..., None] * 0.42) + dirt * apron[..., None] * 0.42

    # highway lane running along +X between z = 3 and z = 5
    lane = (wz >= 3.0) & (wz < 5.0)
    road_rgb = sample(road_tex, wx / 2.0, wz / 2.0, rotate=True)[..., :3]
    rgb = np.where(lane[..., None], road_rgb, rgb)

    # parking bays z = 1..3, x = -8..0 (painted stalls, hard shoulder line)
    bay = (wz >= 1.0) & (wz < 3.0) & (wx >= -8.0) & (wx < 0.0)
    pad = hexc("#6c6270")[None, None, :]
    rgb = np.where(bay[..., None], rgb * 0.25 + pad * 0.75, rgb)
    stripe = bay & ((np.abs(np.mod(wx + 8.0, 2.0)) < 0.09) | (np.abs(wx + 8.0) < 0.09))
    rgb = np.where(stripe[..., None], hexc("#e8dfc8")[None, None, :], rgb)
    edge = bay & (np.abs(wz - 1.0) < 0.08)
    rgb = np.where(edge[..., None], hexc("#d9cfb6")[None, None, :], rgb)

    # time tint + a little grain so the field does not read as flat paint
    t = SPRITE_TINT[time]
    rgb = rgb * np.array(t["mul"])
    if t.get("desat"):
        lum = rgb.mean(axis=2, keepdims=True)
        rgb = rgb * (1 - t["desat"]) + lum * t["desat"]
    if t["lift"]:
        rgb = rgb + (1 - rgb) * (t["lift"] * 0.7)
    grain = (np.random.default_rng(7 + len(time)).random((H, W, 1)) - 0.5) * 0.035
    rgb = np.clip(rgb + grain, 0, 1)

    # fade the first two metres into the mountain haze
    ramp = np.broadcast_to(np.clip((ys + CY - (GROUND_Y - 70)) / 80.0, 0, 1) ** 1.2, (H, W))
    sky_tint = hexc("#ffd3ac") if time != "night" else hexc("#2b3550")
    haze = (1 - ramp) * 0.55
    rgb = rgb * (1 - haze[..., None]) + sky_tint[None, None, :] * haze[..., None]

    rgba = np.concatenate([np.clip(rgb, 0, 1), ramp[..., None]], axis=2)
    return Image.fromarray((rgba * 255).astype(np.uint8), "RGBA")


def compose(time: str, label: bool = False) -> Image.Image:
    sky = load_rgba(os.path.join(BG, f"sky_{time}.png"))
    mts = load_rgba(os.path.join(BG, f"mountains_far_{time}.png"))
    road = load_rgba(os.path.join(BG, f"road_horizon_{time}.png"))

    base = over_bg(sky[..., :3], mts)
    base = over_bg(base, road)
    canvas = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8), "RGB").convert("RGBA")

    ground = build_ground(time)
    canvas.alpha_composite(ground)

    # warm pool of lamp light on the tarmac / gravel, behind the props
    if time in LAMP_GLOW:
        g = LAMP_GLOW[time]
        glow(canvas, g["x"], g["z"], g["r"], g["color"], g["a"], y_lift_m=0.05)

    manifest = json.load(open(os.path.join(SPR, "manifest.json")))
    ents = sorted(scene_entities(), key=lambda e: -depth(e[1], e[2]))

    # ground shadows first (they all sit on the ground plane)
    for name, ax, az, sh in ents:
        if sh:
            shadow(canvas, ax, az, sh)

    cache = {}
    for name, ax, az, _ in ents:
        meta = manifest["sprites"][name]
        rgba = sprite_image(name, meta["px_per_m"], time, cache)
        draw_sprite(canvas, rgba, ax, az, meta["ground_anchor_px"], meta["px_per_m"], time)

    out = canvas.convert("RGB")

    if label:
        d = ImageDraw.Draw(out)
        f = ImageFont.truetype(FONT_PATH, 30)
        title, mood = TIME_LABEL[time]
        d.rounded_rectangle([24, H - 96, 24 + 470, H - 34], 12, fill=(24, 18, 24))
        d.text((44, H - 84), title, font=f, fill=(255, 226, 190))
        f2 = ImageFont.truetype(FONT_PATH, 20)
        d.text((44, H - 48), mood, font=f2, fill=(226, 210, 200))
    return out


def main():
    os.makedirs(OUT, exist_ok=True)

    hero = compose("sunset", label=True)
    hero.save(os.path.join(OUT, "scene_bg_sunset.png"))
    print(os.path.join(OUT, "scene_bg_sunset.png"))

    panels = [(t, compose(t)) for t in ("morning", "day", "sunset", "night")]
    pw, ph = 720, 1280
    gap, pad, head = 22, 26, 62
    gw = pad * 2 + pw * 2 + gap
    gh = head + pad + (ph + 56) + gap + (ph + 56) + pad
    grid = Image.new("RGB", (gw, gh), (18, 15, 20))
    d = ImageDraw.Draw(grid)
    fh = ImageFont.truetype(FONT_PATH, 30)
    fl = ImageFont.truetype(FONT_PATH, 26)
    fm = ImageFont.truetype(FONT_PATH, 19)
    d.text((pad, 20), "휴게소 타이쿤 · 4시간대 배경 레이어 비교 (1080×1920 원본)", font=fh,
           fill=(255, 232, 200))
    for i, (t, img) in enumerate(panels):
        px = pad + (i % 2) * (pw + gap)
        py = head + (i // 2) * (ph + gap + 56)
        grid.paste(img.resize((pw, ph), Image.LANCZOS), (px, py))
        title, mood = TIME_LABEL[t]
        d.text((px + 4, py + ph + 8), title, font=fl, fill=(255, 222, 186))
        d.text((px + 4, py + ph + 38), mood, font=fm, fill=(198, 186, 182))
        d.rectangle([px, py, px + pw - 1, py + ph - 1], outline=(58, 48, 56))
    grid.save(os.path.join(OUT, "scene_bg_4times.png"))
    print(os.path.join(OUT, "scene_bg_4times.png"))


if __name__ == "__main__":
    main()
