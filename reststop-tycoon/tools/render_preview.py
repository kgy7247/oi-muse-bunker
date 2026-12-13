"""Off-screen preview renderer with a real z-buffer (numpy only, no GL context).

Same camera/light numbers as assets/godot_spec/scene_spec.md:
FOV 34°, pitch -40°, yaw -35°, key light #ffb07a low sunset, emissive bulbs lit.
A z-buffer is used (not painter's algorithm) so coplanar/flat surfaces are judged
truthfully instead of producing sorting artefacts.

Run: python3 tools/render_preview.py
Out: previews/*.png
"""
from __future__ import annotations

import json
import math
import os
import struct
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(ROOT, "assets", "models")
OUT = os.path.join(ROOT, "previews")

# ---------------------------------------------------------------- glTF read --
_COMP = {5120: "i1", 5121: "u1", 5122: "i2", 5123: "u2", 5125: "u4", 5126: "f4"}
_NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
EM_POWER = {"M_EmissiveWarm": 1.0, "M_EmissiveWindow": 0.45,
            "M_EmissiveHeadlight": 1.0, "M_EmissiveTaillight": 1.0}


def _accessor(gltf, binbuf, i):
    acc = gltf["accessors"][i]
    bv = gltf["bufferViews"][acc["bufferView"]]
    dtype = _COMP[acc["componentType"]]
    n = _NCOMP[acc["type"]]
    start = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    return np.frombuffer(binbuf, dtype=dtype, count=acc["count"] * n, offset=start).reshape(acc["count"], n)


def srgb_to_linear(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


class Model:
    def __init__(self, name, tris, colors, emissive, emissive_col, bbox):
        self.name = name
        self.tris = tris
        self.colors = colors
        self.emissive = emissive
        self.emissive_col = emissive_col
        self.bbox = bbox


def load_model(name: str) -> Model:
    path = os.path.join(MODELS, f"{name}.glb")
    blob = open(path, "rb").read()
    off, gltf, binbuf = 12, None, None
    while off < len(blob):
        clen, ctype = struct.unpack_from("<II", blob, off)
        off += 8
        chunk = blob[off:off + clen]
        off += clen
        if ctype == 0x4E4F534A:
            gltf = json.loads(chunk.decode("utf-8"))
        elif ctype == 0x004E4942:
            binbuf = chunk
    T, C, E, EC = [], [], [], []
    for mesh in gltf["meshes"]:
        for prim in mesh["primitives"]:
            mat = gltf["materials"][prim["material"]]
            pos = _accessor(gltf, binbuf, prim["attributes"]["POSITION"]).astype(np.float64)
            col = _accessor(gltf, binbuf, prim["attributes"]["COLOR_0"]).astype(np.float64)[:, :3]
            idx = _accessor(gltf, binbuf, prim["indices"]).reshape(-1, 3)
            T.append(pos[idx])
            C.append(col[idx][:, 0])
            E.append(np.full(len(idx), EM_POWER.get(mat["name"], 0.0)))
            EC.append(np.tile(np.array(mat.get("emissiveFactor", [0, 0, 0])), (len(idx), 1)))
    tris = np.concatenate(T)
    bbox = (tris.reshape(-1, 3).min(axis=0), tris.reshape(-1, 3).max(axis=0))
    return Model(name, tris, np.concatenate(C), np.concatenate(E), np.concatenate(EC), bbox)


# ------------------------------------------------------------------ camera ---
SUN_DIR = np.array([-0.46, 0.40, 0.79])
SUN_DIR /= np.linalg.norm(SUN_DIR)
SUN_COL = srgb_to_linear([1.0, 0.72, 0.53]) * 1.45
SKY_COL = srgb_to_linear([0.48, 0.56, 0.72]) * 0.95
BOUNCE = srgb_to_linear([1.0, 0.62, 0.45]) * 0.34
SKY_TOP = srgb_to_linear([1.00, 0.60, 0.45])
SKY_BOT = srgb_to_linear([1.00, 0.86, 0.70])


def camera_basis(yaw_deg, pitch_deg):
    yaw, pitch = math.radians(yaw_deg), math.radians(-pitch_deg)
    fwd = np.array([-math.cos(pitch) * math.sin(yaw), -math.sin(pitch),
                    -math.cos(pitch) * math.cos(yaw)])
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, np.array([0.0, 1.0, 0.0]))
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    return fwd, right, up


def tone(c):
    c = np.maximum(c, 0.0)
    return np.clip(c * (2.51 * c + 0.03) / (c * (2.43 * c + 0.59) + 0.14), 0, 1)


def box_blur(img, r):
    if r < 1:
        return img
    k = 2 * r + 1
    p = np.pad(img, ((r, r), (r, r)), mode="edge")
    c = np.cumsum(np.cumsum(p, axis=0), axis=1)
    c = np.pad(c, ((1, 0), (1, 0)))
    out = (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)
    return out


def render(instances, out_path, target, dist, size=(1440, 1080), yaw=-35.0, pitch=-40.0,
           fov=34.0, title=None, ground=None, ss=2, bg=True, labels=None):
    W, H = size
    WS, HS = W * ss, H * ss
    fwd, right, up = camera_basis(yaw, pitch)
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
    if np.any(ln < 1e-12):
        raise ValueError("degenerate triangle in render input")
    nrm = geo / ln
    centroid = tris.mean(axis=1)
    facing = np.einsum("ij,ij->i", nrm, centroid - eye) < 0      # front facing

    lam = np.clip(nrm @ SUN_DIR, 0, None)[:, None]
    sky = np.clip(0.5 + 0.5 * nrm[:, 1], 0, 1)[:, None]
    shade = cols * (SUN_COL * lam + SKY_COL * sky + BOUNCE * (1 - sky))
    shade = shade + emcol * (em[:, None] * 1.15)
    rgb_tri = tone(shade * 1.10) ** (1 / 2.2)

    rel = tris - eye
    cam = np.stack([rel @ right, rel @ up, rel @ fwd], axis=2)
    with np.errstate(divide="ignore", invalid="ignore"):
        sx = WS / 2 + f * cam[:, :, 0] / cam[:, :, 2]
        sy = HS / 2 - f * cam[:, :, 1] / cam[:, :, 2]
    visible = np.all(cam[:, :, 2] > 0.05, axis=1) & facing

    # ---- background ----
    grad = np.linspace(0, 1, HS)[:, None, None]
    base = (SKY_TOP[None, None, :] * (1 - grad) + SKY_BOT[None, None, :] * grad)
    img = np.repeat(base, WS, axis=1) ** (1 / 2.2) * np.array([1.0, 0.98, 0.96])
    depth = np.zeros((HS, WS))   # stores 1/z, so empty = 0
    emiss = np.zeros((HS, WS))

    # ---- optional ground plane ----
    if ground is not None:
        x0, x1, z0, z1 = ground
        # the backdrop plane sits a few cm below y=0, so ground tiles whose top face
        # is exactly y=0 win the depth test instead of z-fighting with it
        gy = -0.05
        quad = np.array([[x0, gy, z0], [x1, gy, z0], [x1, gy, z1], [x0, gy, z1]], dtype=np.float64)
        gcol = srgb_to_linear([0.50, 0.57, 0.32]) * (SKY_COL * 0.85 + SUN_COL * 0.62)
        gtri = np.stack([[quad[0], quad[1], quad[2]], [quad[0], quad[2], quad[3]]])
        grel = gtri - eye
        gcam = np.stack([grel @ right, grel @ up, grel @ fwd], axis=2)
        if np.all(gcam[:, :, 2] > 0.05):
            gsx = WS / 2 + f * gcam[:, :, 0] / gcam[:, :, 2]
            gsy = HS / 2 - f * gcam[:, :, 1] / gcam[:, :, 2]
            gcolor = tone(gcol) ** (1 / 2.2)
            for t in range(2):
                _fill(img, depth, gsx[t], gsy[t], gcam[t, :, 2], gcolor, WS, HS)

    # ---- triangles, far to near does not matter with a z-buffer ----
    for i in np.where(visible)[0]:
        _fill(img, depth, sx[i], sy[i], cam[i, :, 2], rgb_tri[i], WS, HS, em[i], emiss)

    # ---- bloom on emissive ----
    if emiss.any():
        ph, pw = (-HS) % 8, (-WS) % 8
        ep = np.pad(emiss, ((0, ph), (0, pw)))
        small = ep.reshape(ep.shape[0] // 8, 8, ep.shape[1] // 8, 8).mean(axis=(1, 3))
        glow = box_blur(small, 2) * 0.55 + box_blur(small, 6) * 0.35
        glow = np.repeat(np.repeat(glow, 8, axis=0), 8, axis=1)[:HS, :WS]
        img = img + glow[:, :, None] * np.array([1.0, 0.72, 0.42]) * 1.15

    # ---- downsample + save ----
    img = np.clip(img, 0, 1)
    if ss > 1:
        img = img.reshape(H, ss, W, ss, 3).mean(axis=(1, 3))
    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.imshow(img, interpolation="lanczos")
    ax.axis("off")
    if title:
        ax.text(24, H - 26, title, color="#3b2a20", fontsize=16, family="sans-serif",
                bbox=dict(facecolor=(1, 1, 1, 0.62), edgecolor="none", pad=6))
    for (fx, fy, text) in (labels or []):
        ax.text(fx, fy, text, transform=ax.transAxes, color="#3b2a20", fontsize=22,
                fontweight="bold", family="sans-serif", ha="center", va="center",
                bbox=dict(facecolor=(1.0, 0.96, 0.88, 0.88), edgecolor="none", pad=6))
    fig.savefig(out_path, facecolor="#f3c6a5")
    plt.close(fig)
    return out_path


def _fill(img, depth, X, Y, Z, color, W, H, emissive=0.0, emiss_buf=None):
    minx = max(0, int(math.floor(X.min())))
    maxx = min(W - 1, int(math.ceil(X.max())))
    miny = max(0, int(math.floor(Y.min())))
    maxy = min(H - 1, int(math.ceil(Y.max())))
    if minx > maxx or miny > maxy:
        return
    xs = np.arange(minx, maxx + 1) + 0.5
    ys = np.arange(miny, maxy + 1) + 0.5
    PX, PY = np.meshgrid(xs, ys)
    d = (Y[1] - Y[2]) * (X[0] - X[2]) + (X[2] - X[1]) * (Y[0] - Y[2])
    if abs(d) < 1e-9:
        return
    l0 = ((Y[1] - Y[2]) * (PX - X[2]) + (X[2] - X[1]) * (PY - Y[2])) / d
    l1 = ((Y[2] - Y[0]) * (PX - X[2]) + (X[0] - X[2]) * (PY - Y[2])) / d
    l2 = 1.0 - l0 - l1
    inside = (l0 >= -1e-9) & (l1 >= -1e-9) & (l2 >= -1e-9)
    if not inside.any():
        return
    invz = l0 / Z[0] + l1 / Z[1] + l2 / Z[2]
    sub = depth[miny:maxy + 1, minx:maxx + 1]
    m = inside & (invz > sub)
    if not m.any():
        return
    sub[m] = invz[m]
    block = img[miny:maxy + 1, minx:maxx + 1]
    block[m] = color
    if emissive > 0 and emiss_buf is not None:
        eb = emiss_buf[miny:maxy + 1, minx:maxx + 1]
        eb[m] = np.maximum(eb[m], emissive)


def signage_instances(m):
    """Signage placement scene (6차 배치) — shared by scene_signage.png and
    tools/render_times.py, so the time-of-day panels keep the exact same placement."""
    sig = [(m["grass_tile"], (x, -0.14, z), 0)
           for x in range(-10, 10, 2) for z in (0, 2, 4, 6)]
    sig += [(m["reststop_main_lv2"], (0, 0, -3.2), 0),
            (m["parking_tile"], (-7.0, 0, 3.0), 0),
            (m["parking_tile"], (-5.0, 0, 3.0), 0),
            (m["parking_tile"], (-3.0, 0, 3.0), 0),
            (m["car_sedan"], (-7.0, 0, 3.0), 4),
            (m["car_suv"], (-5.0, 0, 3.0), -3),
            (m["car_sedan"], (-3.0, 0, 3.0), 180),
            (m["signpost"], (-1.05, 0, 1.65), 10),         # in front of the hall entrance
            (m["sign_parking"], (-7.0, 0, 0.10), -6),      # corner of the parking lot
            (m["sign_sunset"], (4.20, 0, 3.85), -20),      # on the way to the gazebo
            (m["gazebo"], (6.70, 0, 7.60), 0),
            (m["props_streetlamp"], (1.60, 0, 5.60), 0),
            (m["props_bench"], (1.55, 0, 4.05), -72),
            (m["tree_pine"], (-9.4, 0, 0.2), 0),
            (m["tree_autumn"], (8.9, 0, 2.6), 0),
            (m["tree_pine"], (-4.9, 0, 6.6), 0),
            (m["npc_traveler"], (-1.95, 0, 3.15), 128),   # reading the fingerpost
            (m["npc_hiker"], (2.55, 0, 6.05), -34),       # heading for the gazebo
            (m["npc_office"], (0.30, 0, 0.55), 186)]      # into the hall
    return sig


def main():
    os.makedirs(OUT, exist_ok=True)
    m = {n: load_model(n) for n in (
        "reststop_main", "reststop_main_lv2", "snack_stall", "car_sedan", "parking_tile",
        "car_bus", "car_suv", "tree_pine", "tree_autumn", "gazebo",
        "road_tile", "grass_tile", "props_streetlamp", "props_bench",
        "npc_traveler", "npc_driver", "npc_hiker", "npc_office",
        "restroom", "storage", "signpost", "sign_parking", "sign_sunset")}

    jobs = [
        ("reststop_main.png", [(m["reststop_main"], (0, 0, 0), 0)], (0, 1.95, 0), 19.0, (1440, 1080),
         -35, -40, "reststop_main   8.00 x 4.57 x 6.00 m (4x3 tiles)", (-7, 7, -6, 6)),
        ("reststop_main_front.png", [(m["reststop_main"], (0, 0, 0), 0)], (0, 1.9, 0), 16.5, (1440, 1080),
         -4, -13, "reststop_main   front (+Z) elevation", (-7, 7, -6, 6)),
        ("reststop_main_lv2.png", [(m["reststop_main_lv2"], (0, 0, 0), 0)], (0, 2.95, 0), 22.5, (1440, 1080),
         -35, -40, "reststop_main_lv2   8.00 x 6.90 x 6.00 m (4x3 tiles, level 2)", (-7, 7, -6, 6)),
        ("snack_stall.png", [(m["snack_stall"], (0, 0, 0), 0)], (0, 1.15, 0.2), 10.4, (1200, 900),
         -35, -40, "snack_stall   4.00 x 2.89 x 4.00 m (2x2 tiles)", (-4, 4, -4, 4)),
        ("car_sedan.png", [(m["car_sedan"], (0, 0, 0), 0)], (0, 0.62, 0), 6.2, (1200, 900),
         -35, -40, "car_sedan   1.60 x 1.40 x 3.40 m", (-3, 3, -3, 3)),
        ("parking_tile.png", [(m["parking_tile"], (0, 0, 0), 0)], (0, 0, 0), 7.5, (1000, 1000),
         -35, -40, "parking_tile   2.00 x 0.14 x 4.00 m (1x2 tiles)", (-3, 3, -4, 4)),
        # --- batch 1 expansion -------------------------------------------
        ("car_bus.png", [(m["car_bus"], (0, 0, 0), 0)], (0, 1.05, 0), 11.5, (1400, 950),
         -35, -40, "car_bus   2.00 x 2.30 x 5.20 m", (-6, 6, -6, 6)),
        ("car_suv.png", [(m["car_suv"], (0, 0, 0), 0)], (0, 0.72, 0), 8.4, (1200, 900),
         -35, -40, "car_suv   1.75 x 1.55 x 3.70 m", (-4, 4, -4, 4)),
        ("tree_pine.png", [(m["tree_pine"], (0, 0, 0), 0)], (0, 1.45, 0), 9.2, (1000, 1100),
         -35, -40, "tree_pine   1.90 x 2.88 x 1.90 m (fits 1 tile)", (-4, 4, -4, 4)),
        ("tree_autumn.png", [(m["tree_autumn"], (0, 0, 0), 0)], (0, 1.45, 0), 9.2, (1000, 1100),
         -35, -40, "tree_autumn   1.90 x 3.14 x 1.90 m (fits 1 tile)", (-4, 4, -4, 4)),
        ("gazebo.png", [(m["gazebo"], (0, 0, 0), 0)], (0, 1.70, 0), 15.5, (1300, 1050),
         -35, -40, "gazebo   4.00 x 4.61 x 4.00 m (2x2 tiles)", (-6, 6, -6, 6)),
        ("road_tile.png", [(m["road_tile"], (0, 0, 0), 0)], (0, 0, 0), 7.0, (1000, 1000),
         -35, -40, "road_tile   2.00 x 0.14 x 2.00 m (1 tile)", (-3, 3, -3, 3)),
        ("grass_tile.png", [(m["grass_tile"], (0, 0, 0), 0)], (0, 0, 0), 7.0, (1000, 1000),
         -35, -40, "grass_tile   2.00 x 0.14 x 2.00 m (1 tile)", (-3, 3, -3, 3)),
        ("props_streetlamp.png", [(m["props_streetlamp"], (0, 0, 0), 0)], (0, 1.55, 0), 9.0, (900, 1100),
         -35, -40, "props_streetlamp   1.41 x 3.32 x 0.87 m", (-3, 3, -3, 3)),
        ("props_bench.png", [(m["props_bench"], (0, 0, 0), 0)], (0, 0.42, 0), 5.4, (1100, 800),
         -35, -40, "props_bench   1.75 x 0.94 x 0.59 m", (-3, 3, -3, 3)),
        # --- batch 2: customers -----------------------------------------
        ("npc_traveler.png", [(m["npc_traveler"], (0, 0, 0), 0)], (0, 0.62, 0), 3.9, (900, 1150),
         -35, -40, "npc_traveler   0.66 x 1.24 x 0.60 m (~2.6 heads)", (-2, 2, -2, 2)),
        ("npc_driver.png", [(m["npc_driver"], (0, 0, 0), 0)], (0, 0.63, 0), 3.9, (900, 1150),
         -35, -40, "npc_driver   0.73 x 1.27 x 0.46 m (~2.6 heads)", (-2, 2, -2, 2)),
        ("npc_hiker.png", [(m["npc_hiker"], (0, 0, 0), 0)], (0, 0.62, 0), 3.9, (900, 1150),
         -35, -40, "npc_hiker   0.72 x 1.23 x 0.54 m (~2.6 heads)", (-2, 2, -2, 2)),
        ("npc_office.png", [(m["npc_office"], (0, 0, 0), 0)], (0, 0.59, 0), 3.9, (900, 1150),
         -35, -40, "npc_office   0.75 x 1.28 x 0.41 m (~2.6 heads)", (-2, 2, -2, 2)),
        # --- batch 5: annex buildings -----------------------------------
        ("restroom.png", [(m["restroom"], (0, 0, 0), 0)], (0, 1.40, 0.1), 7.6, (1100, 1000),
         -35, -40, "restroom   2.00 x 2.94 x 2.00 m (1x1 tile · 2 stalls · 2 doors)", (-3, 3, -3, 3)),
        ("storage.png", [(m["storage"], (0, 0, 0), 0)], (0, 1.40, -0.1), 9.8, (1400, 900),
         -35, -40, "storage   4.00 x 2.85 x 2.00 m (2x1 tiles · 1 door + crates/drums/handcart)", (-5, 5, -4, 4)),
        # --- batch 6: signage -------------------------------------------
        ("signpost.png", [(m["signpost"], (0, 0, 0), 0)], (0, 1.30, 0), 6.4, (1200, 1000),
         -35, -38, "signpost   2.00 x 2.54 x 2.00 m (1x1 tile · 3 blades: restroom/parking/gazebo)", (-3, 3, -3, 3)),
        ("sign_parking.png", [(m["sign_parking"], (0, 0, 0), 0)], (0, 1.35, 0), 6.4, (1100, 1000),
         -35, -38, "sign_parking   2.00 x 2.51 x 2.00 m (1x1 tile · big P + lane arrow)", (-3, 3, -3, 3)),
        ("sign_sunset.png", [(m["sign_sunset"], (0, 0, 0), 0)], (0, 1.45, 0), 8.6, (1500, 1000),
         -30, -34, "sign_sunset   4.00 x 2.61 x 2.00 m (2x1 tiles · sunset board + bench arrow)", (-5, 5, -4, 4)),
    ]
    for name, inst, target, dist, size, yw, pt, title, ground in jobs:
        p = render(inst, os.path.join(OUT, name), np.array(target, dtype=float), dist, size=size,
                   yaw=yw, pitch=pt, title=title, ground=ground)
        print(p)

    # ---- level 1 vs level 2: the same footprint, side by side -----------
    p = render([(m["reststop_main"], (-5.6, 0, 0), 0), (m["reststop_main_lv2"], (5.6, 0, 0), 0)],
               os.path.join(OUT, "scene_lv1_vs_lv2.png"), np.array([0, 2.45, 0]), 33.0,
               size=(1700, 1000), yaw=-35, pitch=-38, ground=(-14, 14, -9, 9),
               title="reststop_main (level 1, 4.57 m)  vs  reststop_main_lv2 (level 2, 6.90 m) - same 4x3-tile footprint",
               labels=[(0.447, 0.162, "Lv.1"), (0.706, 0.387, "Lv.2")])
    print(p)

    # ---- composed diorama (1 tile = 2.0 m, every model on its floor pivot) ----
    # ground tiles are sunk by their own height so their top faces land on y = 0:
    #   road_tile / grass_tile (0.14 tall) -> y = -0.14   |   parking_tile (pad, top 0.04) -> y = 0
    inst = [(m["road_tile"], (x, -0.14, 4.0), 90) for x in range(-7, 10, 2)]   # lane dashes run along X
    inst += [(m["grass_tile"], (x, -0.14, z), 0)
             for (x, z) in ((6, 0), (8, 0), (6, 2), (8, 2),
                            (4, 6), (6, 6), (8, 6), (4, 8), (6, 8), (8, 8), (2, 0))]
    inst += [(m["parking_tile"], (x, 0, 2.0), 0) for x in (-7.0, -5.0, -3.0, -1.0, 1.0)]
    inst.append((m["reststop_main"], (0, 0, -3.0), 0))
    inst.append((m["snack_stall"], (-6.0, 0, 0.0), 0))          # beside the main hall, on the front side
    inst.append((m["gazebo"], (6.5, 0, 7.5), 0))
    inst.append((m["car_suv"], (-5.0, 0, 2.2), 0))
    inst.append((m["car_sedan"], (-3.0, 0, 2.2), 0))
    inst.append((m["car_sedan"], (1.0, 0, 2.2), 0))
    inst.append((m["car_bus"], (3.5, 0, 4.0), 90))               # driving on the road, along +X
    inst.append((m["car_suv"], (-4.0, 0, 4.0), 90))
    inst.append((m["tree_pine"], (-8.6, 0, -0.4), 0))
    inst.append((m["tree_autumn"], (8.6, 0, 1.4), 0))
    inst.append((m["props_streetlamp"], (3.0, 0, 1.1), 0))
    inst.append((m["props_bench"], (-1.4, 0, 0.65), 0))
    # --- batch 2: four customers using the rest stop ------------------------
    inst.append((m["npc_traveler"], (-7.15, 0.06, 1.15), 178))   # ordering at the snack stall
    inst.append((m["npc_office"], (-0.20, 0, 0.76), 186))       # heading into the main hall
    inst.append((m["npc_hiker"], (4.05, 0, 6.35), -28))         # strolling over to the gazebo
    inst.append((m["npc_driver"], (0.55, 0, 4.30), 104))        # just stepped off the coach
    p = render(inst, os.path.join(OUT, "scene_grid_test.png"), np.array([1.8, 1.15, 2.2]), 30.0,
               size=(1600, 1050), yaw=-35, pitch=-40, ground=(-15, 15, -8, 14),
               title="Grid test — 1 tile = 2.0 m, every model placed by its floor-centre pivot")
    print(p)

    # ---- customers close-up: the same scene, framed on the four NPCs ----
    p = render(inst, os.path.join(OUT, "scene_npcs.png"), np.array([-2.1, 1.0, 2.3]), 20.0,
               size=(1650, 980), yaw=-35, pitch=-33, ground=(-15, 15, -8, 14),
               title="Customers — npc_traveler (stall) · npc_office (hall) · npc_driver (coach) · npc_hiker (gazebo)")
    print(p)

    # ---- annex buildings flanking the level-2 main hall (5차 배치) ------
    annex = [(m["reststop_main_lv2"], (0, 0, -3.0), 0),
             (m["restroom"], (-5.5, 0, 0.4), 0),          # 1x1 tile, left of the entrance
             (m["storage"], (5.4, 0, 0.7), 0),            # 2x1 tiles, right of the entrance
             (m["props_streetlamp"], (-3.4, 0, 2.5), 0),
             (m["props_bench"], (-2.0, 0, 1.5), 8),
             (m["npc_traveler"], (-4.55, 0, 1.95), 172),  # walking to the restroom
             (m["npc_hiker"], (3.05, 0, 2.55), -24),
             (m["npc_office"], (0.25, 0, 0.95), 184)]     # heading into the hall
    p = render(annex, os.path.join(OUT, "scene_annexes.png"), np.array([0.35, 1.45, -0.5]), 25.0,
               size=(1700, 1000), yaw=-35, pitch=-38, ground=(-16, 16, -9, 12),
               title="Annex action — restroom (1x1 tile) + storage (2x1 tiles) beside the level-2 main hall")
    print(p)

    # ---- signage placement (6차 배치) ---------------------------------
    sig = signage_instances(m)
    p = render(sig, os.path.join(OUT, "scene_signage.png"), np.array([0.35, 1.15, 3.2]), 25.5,
               size=(1750, 1000), yaw=-35, pitch=-35, ground=(-19, 19, -10, 17),
               title="Signage placement — signpost at the entrance · parking sign at the lot corner · "
                     "sunset board on the way to the gazebo")
    print(p)


if __name__ == "__main__":
    main()
