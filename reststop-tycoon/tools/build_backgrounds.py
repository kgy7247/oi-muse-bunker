"""Time-of-day background layers for the 「시골 휴게소 힐링 타이쿤」 web scene.

The web build swaps only the sky, so the layers are separated and share one canvas:

  assets/web_sprites/backgrounds/sky_morning.png   1080x1920 RGBA, fully opaque
  assets/web_sprites/backgrounds/sky_day.png       "
  assets/web_sprites/backgrounds/sky_sunset.png    "
  assets/web_sprites/backgrounds/sky_night.png     "
  assets/web_sprites/backgrounds/mountains_far.png 1080x1920 RGBA, transparent above
                                                   the 3 ridge lines (shared silhouette —
                                                   time of day tints it, see manifest)
  assets/web_sprites/backgrounds/road_horizon.png  1080x1920 RGBA, transparent except the
                                                   distant highway + guardrail band

Style: the same warm sunset palette and flat voxel look as the 3D assets. Everything is
drawn on a 4 px art grid (clouds, stars, guardrail) over a soft dithered gradient, so the
background sits next to the pixel-clean sprites without a different rendering language.

Canvas layout (documented in manifest.json > backgrounds):
  horizon_y_px   1150  far sky meets the mountain base / road band
  ground_y_px    1200  where the web playfield starts below the haze band
  ridges          far tops ~ y 780-890, mid ~ 930-1010, near ~ 1040-1110
  road band       asphalt y 1104-1152, guardrail at y 1094

Run:  python3 tools/build_backgrounds.py
"""
from __future__ import annotations

import json
import math
import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "web_sprites", "backgrounds")

W, H = 1080, 1920
HORIZON = 1150
GROUND_Y = 1200
ART = 4                      # px per art pixel (clouds, stars, guardrail posts, rocks)

BAYER4 = np.array([[0, 8, 2, 10],
                   [12, 4, 14, 6],
                   [3, 11, 1, 9],
                   [15, 7, 13, 5]], dtype=np.float64) / 16.0


# ----------------------------------------------------------------- helpers ----
def hexc(s: str) -> np.ndarray:
    s = s.lstrip("#")
    return np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64) / 255.0


def lerp_stops(t: np.ndarray, stops) -> np.ndarray:
    """stops: [(pos, '#rrggbb'), ...] sorted by pos -> (len(t), 3) sRGB."""
    pos = np.array([p for p, _ in stops], dtype=np.float64)
    cols = np.stack([hexc(c) for _, c in stops])
    out = np.zeros((len(t), 3))
    for ch in range(3):
        out[:, ch] = np.interp(t, pos, cols[:, ch])
    return out


def grid_xy():
    ys, xs = np.mgrid[0:H, 0:W]
    return xs.astype(np.float64), ys.astype(np.float64)


def art_upscale(mask_small: np.ndarray) -> np.ndarray:
    """(Hb, Wb) -> (H, W) nearest-neighbour, ART px per art pixel."""
    return np.repeat(np.repeat(mask_small, ART, axis=0), ART, axis=1)[:H, :W]


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def over(dst: np.ndarray, rgb: np.ndarray, alpha: np.ndarray):
    """Straight-alpha 'rgb over dst' on float arrays in place."""
    a = alpha[..., None]
    dst *= (1 - a)
    dst += rgb * a
    return dst


# -------------------------------------------------------------------- sky ----
SKY = {
    "morning": [(0.00, "#4f5e8c"), (0.22, "#6f7499"), (0.42, "#93839c"), (0.60, "#b8939f"),
                (0.76, "#dda892"), (0.88, "#f6c39c"), (0.96, "#ffd9b4"), (1.00, "#ffe6c6")],
    "day":     [(0.00, "#3f79ae"), (0.22, "#5b93c2"), (0.44, "#7fb1cd"), (0.62, "#a8c8cd"),
                (0.78, "#cdd6c4"), (0.90, "#e6dcbd"), (0.97, "#f2e4c4"), (1.00, "#f7ebcd")],
    "sunset":  [(0.00, "#4c3c60"), (0.14, "#6a4866"), (0.30, "#94516b"), (0.46, "#c05f60"),
                (0.62, "#e37e50"), (0.76, "#f79c62"), (0.88, "#ffbe85"), (0.96, "#ffd8a8"),
                (1.00, "#ffe6c0")],
    "night":   [(0.00, "#080e1a"), (0.18, "#101a2e"), (0.38, "#182440"), (0.56, "#22304d"),
                (0.72, "#2e3a56"), (0.85, "#3c435c"), (0.94, "#494a60"), (1.00, "#544e60")],
}

# how visible the banding is: fewer levels = chunkier retro bands
SKY_LEVELS = {"morning": 64, "day": 60, "sunset": 72, "night": 40}


def sky_gradient(name: str) -> np.ndarray:
    ys = np.arange(H, dtype=np.float64)
    t = ys / (HORIZON - 1)                      # reach the last stop at the horizon
    t = np.clip(t, 0, 1)
    rgb = lerp_stops(t, SKY[name])

    # retro banding: quantise the gradient, dither the band edges on the 4 px art grid
    levels = SKY_LEVELS[name]
    dith = np.tile(np.tile(BAYER4, (H // ART // 4 + 1, W // ART // 4 + 1))[:H // ART, :W // ART],
                   (1, 1))
    dith = np.repeat(np.repeat(dith, ART, axis=0), ART, axis=1)[:H, :W]
    band = np.floor(t[:, None] * levels + (dith[:, 0:1] - 0.5) * 0.9) / levels
    rgb_q = lerp_stops(np.clip(band[:, 0], 0, 1), SKY[name])

    img = np.repeat(rgb_q[:, None, :], W, axis=1)
    img[HORIZON:] = rgb_q[-1]                    # flat below the horizon (hidden by terrain)
    return img


def add_sun(img, cx, cy, r, disc, glow, glow_r, streak=0.0):
    xx, yy = grid_xy()
    d = np.hypot(xx - cx, yy - cy)
    halo = np.exp(-(d / glow_r) ** 2) * 0.85 + np.exp(-(d / (glow_r * 0.35)) ** 2) * 0.55
    halo = np.clip(halo, 0, 1)
    over(img, np.repeat(hexc(glow)[None, None, :], H, 0).repeat(W, 1), halo * 0.9)
    if streak > 0:
        band = np.exp(-((yy - cy) / (r * 0.9)) ** 2) * np.exp(-(np.abs(xx - cx) / (W * 0.42)) ** 2)
        over(img, np.repeat(hexc(glow)[None, None, :], H, 0).repeat(W, 1), band * streak)
    core = smoothstep(r + 1.2, r - 1.2, d)
    over(img, np.repeat(hexc(disc)[None, None, :], H, 0).repeat(W, 1), core)


def add_moon(img, cx, cy, r, disc="#f6f2de", glow="#c8d2e6"):
    xx, yy = grid_xy()
    d = np.hypot(xx - cx, yy - cy)
    halo = np.clip(np.exp(-(d / (r * 5.0)) ** 2) * 0.55 + np.exp(-(d / (r * 1.9)) ** 2) * 0.45, 0, 1)
    over(img, np.repeat(hexc(glow)[None, None, :], H, 0).repeat(W, 1), halo * 0.7)
    full = smoothstep(r + 1.2, r - 1.2, d)
    bite = smoothstep(r * 0.96, r * 0.86, np.hypot(xx - (cx + r * 0.52), yy - (cy - r * 0.30)))
    over(img, np.repeat(hexc(disc)[None, None, :], H, 0).repeat(W, 1), np.clip(full - bite, 0, 1))


CLOUDS = {
    # (cx, cy, width, height, puffs, style) — all in fractions of the canvas
    "morning": [(0.22, 0.20, 0.26, 0.020, 6, "wisp"), (0.60, 0.13, 0.24, 0.016, 5, "wisp"),
                (0.82, 0.27, 0.18, 0.014, 4, "wisp"), (0.42, 0.32, 0.30, 0.014, 6, "wisp"),
                (0.10, 0.35, 0.16, 0.012, 4, "wisp")],
    "day":     [(0.19, 0.15, 0.26, 0.038, 6, "puff"), (0.58, 0.10, 0.30, 0.034, 7, "puff"),
                (0.85, 0.23, 0.20, 0.028, 5, "puff"), (0.34, 0.30, 0.22, 0.026, 5, "puff"),
                (0.06, 0.06, 0.16, 0.022, 4, "puff")],
    "sunset":  [(0.22, 0.19, 0.28, 0.022, 7, "streak"), (0.62, 0.12, 0.26, 0.017, 6, "streak"),
                (0.86, 0.26, 0.20, 0.018, 5, "streak"), (0.40, 0.33, 0.26, 0.016, 6, "streak"),
                (0.10, 0.34, 0.18, 0.014, 4, "streak"), (0.72, 0.38, 0.20, 0.014, 5, "streak")],
    "night":   [(0.24, 0.22, 0.28, 0.024, 6, "dark"), (0.66, 0.15, 0.26, 0.020, 6, "dark"),
                (0.44, 0.36, 0.30, 0.020, 6, "dark"), (0.88, 0.30, 0.20, 0.018, 5, "dark")],
}

CLOUD_COLORS = {
    "morning": dict(lit="#ffd6c2", mid="#f3b3a8", shade="#c98f9a", edge="#ffe7d6", a=0.85),
    "day":     dict(lit="#ffffff", mid="#f2f7fa", shade="#cfdde7", edge="#ffffff", a=0.92),
    "sunset":  dict(lit="#ffc08a", mid="#e8895f", shade="#8a5064", edge="#ffdcaa", a=0.90),
    "night":   dict(lit="#2a3550", mid="#1b2338", shade="#121827", edge="#4d5a7c", a=0.92),
}


def add_clouds(img, name: str, rng):
    Wb, Hb = W // ART, H // ART
    xs = (np.arange(Wb) + 0.5) * ART
    ys = (np.arange(Hb) + 0.5) * ART
    gx, gy = np.meshgrid(xs, ys)
    col = CLOUD_COLORS[name]
    lit, mid, shade, edge = hexc(col["lit"]), hexc(col["mid"]), hexc(col["shade"]), hexc(col["edge"])
    dith = np.tile(BAYER4, (Hb // 4 + 1, Wb // 4 + 1))[:Hb, :Wb]

    for (cx, cy, w, h, n, style) in CLOUDS[name]:
        cx, cy, w, h = cx * W, cy * H, w * W, h * H
        mask = np.zeros((Hb, Wb), dtype=bool)
        for _ in range(n):
            px = cx + (rng.random() - 0.5) * w * 0.8
            py = cy + (rng.random() - 0.5) * h * 0.9
            if style == "puff":
                rw = w * (0.13 + 0.13 * rng.random())
                rh = h * (0.55 + 0.55 * rng.random())
            elif style == "wisp":
                rw = w * (0.20 + 0.16 * rng.random())
                rh = h * (0.45 + 0.40 * rng.random())
            elif style == "streak":
                rw = w * (0.24 + 0.16 * rng.random())
                rh = h * (0.50 + 0.45 * rng.random())
            else:
                rw = w * (0.16 + 0.14 * rng.random())
                rh = h * (0.55 + 0.50 * rng.random())
            e = ((gx - px) / max(rw, 1)) ** 2 + ((gy - py) / max(rh, 1)) ** 2
            mask |= e <= 1.0

        if not mask.any():
            continue

        # shade each column against its own top/bottom so every puff has a lit crown
        rows = np.arange(Hb)[:, None]
        col_top = np.where(mask, rows, Hb).min(axis=0)[None, :]
        col_bot = np.where(mask, rows, -1).max(axis=0)[None, :]
        rel = np.clip((rows - col_top) / np.maximum(col_bot - col_top, 1), 0, 1)
        rel = np.broadcast_to(rel, (Hb, Wb)).copy()

        rgb = (lit[None, None, :] * (1 - rel[..., None]) + mid[None, None, :] * rel[..., None])
        rgb = rgb + (shade - mid)[None, None, :] * (np.clip(rel - 0.45, 0, 1)[..., None] ** 1.4) * 1.6
        rgb = np.broadcast_to(rgb, (Hb, Wb, 3)).copy()
        # sun-facing crown catches the key light (blended, not a hard outline)
        crown = mask & ~np.roll(mask, 1, axis=0)
        rgb[crown] = rgb[crown] * 0.45 + edge * 0.55


        a_full = art_upscale(mask.astype(np.float64))
        rgb_full = np.repeat(np.repeat(rgb, ART, axis=0), ART, axis=1)[:H, :W]
        over(img, rgb_full, a_full * col["a"])


def add_stars(img, rng):
    Wb, Hb = W // ART, H // ART
    mask = np.zeros((Hb, Wb), dtype=np.float64)
    for _ in range(230):
        bx = int(rng.integers(0, Wb))
        by = int(rng.integers(2, int(HORIZON * 0.86 / ART)))
        b = 0.25 + 0.75 * rng.random() ** 2
        mask[by, bx] = max(mask[by, bx], b)
        if rng.random() < 0.06:                      # a few brighter 4-point stars
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if 0 <= bx + dx < Wb and 0 <= by + dy < Hb:
                    mask[by + dy, bx + dx] = max(mask[by + dy, bx + dx], b * 0.55)
    # milky way: a faint diagonal drift of dim stars
    xs = (np.arange(Wb) + 0.5) * ART
    ys = (np.arange(Hb) + 0.5) * ART
    gx, gy = np.meshgrid(xs, ys)
    band = np.exp(-((gy - (0.30 * H + (gx - W / 2) * -0.18)) / 160.0) ** 2)
    extra = (rng.random((Hb, Wb)) < band * 0.040).astype(np.float64) * 0.30
    mask = np.maximum(mask, extra)
    full = art_upscale(mask)
    star = np.repeat(hexc("#eef1ff")[None, None, :], H, 0).repeat(W, 1)
    over(img, star, np.clip(full, 0, 1) ** 0.9 * 0.95)


# --------------------------------------------------------------- mountains ----
# Each layer = a massif envelope (where the big mountains sit) shaped by fractal noise.
RIDGES = {
    "far": dict(base=1188, height=330, jag=9.0, rim="#ffe7cf", rim_a=0.34,
                color=("#b7a9ab", "#8e8085"),
                massifs=[(0.20, 0.19, 1.00), (0.47, 0.15, 0.72), (0.66, 0.20, 0.90),
                         (0.90, 0.13, 0.62)]),
    "mid": dict(base=1206, height=250, jag=8.0, rim="#ffdcbd", rim_a=0.30,
                color=("#857378", "#62555c"),
                massifs=[(0.10, 0.16, 0.80), (0.38, 0.21, 1.00), (0.63, 0.15, 0.66),
                         (0.84, 0.18, 0.88)]),
    "near": dict(base=1222, height=180, jag=6.5, rim="#ffd3b2", rim_a=0.24,
                 color=("#544a52", "#39333a"),
                 massifs=[(0.17, 0.19, 1.00), (0.45, 0.15, 0.70), (0.72, 0.18, 0.86),
                          (0.95, 0.12, 0.60)]),
}
SUN_X = 0.615


def value_noise(n, cells, rng):
    pts = rng.random(cells + 1)
    x = np.linspace(0, cells, n)
    i = np.floor(x).astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    return pts[i] * (1 - f) + pts[np.minimum(i + 1, cells)] * f


def mountain_profile(spec, rng):
    n = W
    xs = np.arange(n) / n
    # fractal detail: several octaves of value noise, biggest shapes first
    fbm = np.zeros(n)
    amp, cells, norm = 1.0, 3, 0.0
    for _ in range(6):
        fbm += amp * value_noise(n, cells, rng)
        norm += amp
        amp *= 0.56
        cells *= 2
    fbm = (fbm - fbm.min()) / max(fbm.max() - fbm.min(), 1e-9)

    env = np.zeros(n)
    for (c, w, a) in spec["massifs"]:
        env += a * np.exp(-((xs - c) / w) ** 2)
    env = env / max(env.max(), 1e-9)

    shape = 0.60 * env + 0.40 * fbm * (0.35 + 0.65 * env)
    shape = np.clip(shape, 0, 1.05) / 1.05
    prof = spec["base"] - spec["height"] * shape
    # small crags only near the crest, so the flanks stay readable
    crag = value_noise(n, 90, rng) - 0.5 + 0.6 * (value_noise(n, 24, rng) - 0.5)
    prof = prof - crag * spec["jag"] * np.clip(shape * 1.6, 0, 1)
    prof = np.clip(prof, 800, spec["base"])
    return np.round(prof / ART) * ART


def layer_image(prof, spec):
    xx, yy = grid_xy()
    d = yy - prof[None, :]
    inside = d >= 0
    dith = np.tile(np.tile(BAYER4, (H // 4 + 1, W // 4 + 1))[:H, :W], 1)
    a = np.clip(d / 2.0, 0, 1)
    a = np.clip(a + (dith - 0.5) * 0.5, 0, 1)
    a = np.where(inside, a, 0.0)

    span = 460.0                                   # each crest fades over ~460 px downwards
    depth = np.clip((yy - prof[None, :]) / span, 0, 1)
    ct, cb = hexc(spec["color"][0]), hexc(spec["color"][1])
    rgb = ct[None, None, :] * (1 - depth[..., None]) + cb[None, None, :] * depth[..., None]
    rgb = np.broadcast_to(rgb, (H, W, 3)).copy()

    # rim light: 2 art px on the crest, warmest on the sun side, gone 8 px down
    band = 8.0
    grad = np.clip(1 - d / band, 0, 1) ** 1.4
    sun_w = 0.40 + 0.60 * np.exp(-(((np.arange(W) / W) - SUN_X) / 0.38) ** 2)
    rim_a = spec["rim_a"] * grad * sun_w[None, :] * inside
    rgb = rgb * (1 - rim_a[..., None]) + hexc(spec["rim"])[None, None, :] * rim_a[..., None]
    return np.clip(rgb, 0, 1), a


def comp(rgb, alpha, srgb, sa):
    out_a = sa + alpha * (1 - sa)
    safe = np.maximum(out_a, 1e-6)
    rgb = (srgb * sa[..., None] + rgb * (alpha * (1 - sa))[..., None]) / safe[..., None]
    return rgb, out_a


def build_mountains(rng):
    rgb = np.zeros((H, W, 3))
    alpha = np.zeros((H, W))
    for key in ("far", "mid", "near"):
        spec = RIDGES[key]
        prof = mountain_profile(spec, rng)
        lrgb, la = layer_image(prof, spec)
        rgb, alpha = comp(rgb, alpha, lrgb, la)

    # a single band of valley haze where the road and the playfield meet the range
    yy = np.arange(H, dtype=np.float64)[:, None]
    haze = smoothstep(1040, 1205, yy) * 0.18
    haze = np.broadcast_to(haze, (H, W))
    rgb = rgb * (1 - haze[..., None]) + hexc("#ffd3ac")[None, None, :] * haze[..., None]
    return np.clip(rgb, 0, 1), np.clip(alpha, 0, 1)


# --------------------------------------------------------------------- road ----
def build_road(rng):
    rgb = np.zeros((H, W, 3))
    alpha = np.zeros((H, W))
    xs = np.arange(W, dtype=np.float64)
    yy = np.arange(H, dtype=np.float64)[:, None]

    # the highway bends gently so it reads as a road receding behind the rest stop
    bend = 9 * np.sin((xs / W) * math.pi * 1.15 + 0.4) + 4 * np.sin((xs / W) * math.pi * 3.1)
    top = (1126 + bend)[None, :]
    thick = (36 + 2.5 * np.sin((xs / W) * math.pi * 2.0))[None, :]
    ybot = top + thick
    inside = (yy >= top) & (yy < ybot)

    rel = np.clip((yy - top) / np.maximum(thick, 1), 0, 1)
    c_top, c_bot = hexc("#7d7380"), hexc("#4c4552")
    rgb = c_top[None, None, :] * (1 - rel[..., None]) + c_bot[None, None, :] * rel[..., None]
    rgb = np.broadcast_to(rgb, (H, W, 3)).copy()

    # lane dashes + worn shoulder line
    lane_y = top + thick * 0.56
    dash = (np.arange(W) // 34) % 2 == 0
    lane = (np.abs(yy - lane_y) < 1.5) & dash[None, :]
    rgb[lane] = hexc("#efe6cd") * 0.9
    shoulder = np.abs(yy - (top + 4)) < 1.3
    rgb[shoulder] = hexc("#d5c9ae") * 0.8

    # guardrail: two rails + posts, snapped to the 4 px art grid
    rail1 = np.abs(yy - (top - 10)) < 1.4
    rail2 = np.abs(yy - (top - 4)) < 1.2
    posts = np.zeros((H, W), dtype=bool)
    for px in range(ART * 3, W, ART * 8):
        posts[:, px:px + ART - 1] = True
    posts &= (yy >= (top - 10)) & (yy < top)
    rgb[posts] = hexc("#9c8f7b")
    rgb[rail2] = hexc("#bfb29b")
    rgb[rail1] = hexc("#ddcfb6")

    alpha = np.clip(inside | posts | rail1 | rail2, 0, 1).astype(np.float64)
    # dissolve both edges into the terrain haze so the band never shows a hard cut
    fade_top = smoothstep(top - 1.0, top + 7.0, yy)
    fade_bot = smoothstep(ybot - 4.0, ybot + 12.0, yy)
    alpha = alpha * fade_top * (1 - 0.75 * fade_bot)
    alpha[posts | rail1 | rail2] = np.maximum(alpha[posts | rail1 | rail2], 0.85)

    # two tiny distant vehicles with warm tail lights (4 px blocks)
    for (fx, tail) in ((0.27, True), (0.71, False)):
        cx = int(W * fx)
        cy = int(1126 + bend[np.clip(cx, 0, W - 1)] + 36 * 0.34)
        bw, bh = ART * 4, ART * 2
        rgb[cy:cy + bh, cx:cx + bw] = hexc("#3f4453")
        rgb[cy:cy + ART, cx:cx + bw] = hexc("#5d6272")
        if tail:
            rgb[cy + ART:cy + bh, cx:cx + ART] = hexc("#ff8a60")
        else:
            rgb[cy + ART:cy + bh, cx + bw - ART:cx + bw] = hexc("#ffd9a0")
        alpha[cy:cy + bh, cx:cx + bw] = 1.0

    return rgb, alpha


# ---------------------------------------------------------- time-of-day tints ----
# The silhouette is shared; only the tone changes. Each entry is written out as its own
# PNG (mountains_far_<time>.png / road_horizon_<time>.png) AND published as numbers in
# game_data.json > time_of_day so the web can tint the neutral layer instead if it prefers.
TINTS = {
    "morning": dict(mul=(1.00, 0.97, 1.00), haze="#ffdcc6", haze_a=0.20),
    "day":     dict(mul=(0.88, 0.96, 1.00), haze="#cfe2e4", haze_a=0.30),
    "sunset":  dict(mul=(1.02, 0.88, 0.84), haze="#ffc9a0", haze_a=0.18),
    "night":   dict(mul=(0.34, 0.40, 0.62), haze="#26314c", haze_a=0.26),
}


def tint_layer(rgb, time):
    t = TINTS[time]
    out = rgb * np.array(t["mul"], dtype=np.float64)
    out = out * (1 - t["haze_a"]) + hexc(t["haze"])[None, None, :] * t["haze_a"]
    return np.clip(out, 0, 1)


# --------------------------------------------------------------------- main ----
def save(rgb, alpha, path):
    a = np.clip(alpha, 0, 1)
    straight = np.clip(rgb, 0, 1)
    rgba = np.concatenate([straight * 255.0 + 0.5, a[..., None] * 255.0 + 0.5], axis=2)
    Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), "RGBA").save(path, optimize=True)
    print(f"[bg] {os.path.basename(path):24s} {os.path.getsize(path)/1024:7.1f} KB")


def main():
    os.makedirs(OUT, exist_ok=True)

    for i, name in enumerate(("morning", "day", "sunset", "night")):
        rng = np.random.default_rng(20261214 + i * 7919)
        img = sky_gradient(name)

        if name == "morning":
            add_sun(img, 0.30 * W, 872, 32, disc="#ffeac8", glow="#ffc79c",
                    glow_r=180, streak=0.30)
        elif name == "day":
            add_sun(img, 0.70 * W, 520, 26, disc="#fffce9", glow="#ffe9be",
                    glow_r=190, streak=0.26)
        elif name == "sunset":
            add_sun(img, SUN_X * W, 958, 46, disc="#ffe6ac", glow="#ff9f63",
                    glow_r=360, streak=0.55)
        else:
            add_moon(img, 0.735 * W, 470, 26)

        if name == "night":
            add_stars(img, rng)
        add_clouds(img, name, rng)

        save(img, np.ones((H, W)), os.path.join(OUT, f"sky_{name}.png"))

    rng = np.random.default_rng(424242)
    mrgb, malpha = build_mountains(rng)
    save(mrgb, malpha, os.path.join(OUT, "mountains_far.png"))
    for name in ("morning", "day", "sunset", "night"):
        save(tint_layer(mrgb, name), malpha, os.path.join(OUT, f"mountains_far_{name}.png"))

    rng = np.random.default_rng(171717)
    rrgb, ralpha = build_road(rng)
    save(rrgb, ralpha, os.path.join(OUT, "road_horizon.png"))
    for name in ("morning", "day", "sunset", "night"):
        save(tint_layer(rrgb, name), ralpha, os.path.join(OUT, f"road_horizon_{name}.png"))


if __name__ == "__main__":
    main()
