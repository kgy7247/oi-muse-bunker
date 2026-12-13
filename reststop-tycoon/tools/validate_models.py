"""Independent validation of the generated .glb files.

Three separate readers are used so a file has to be genuinely valid glTF 2.0, not
just bytes we happen to like:
  1. raw container + JSON accessor audit (hand-written) -- always runs
  2. pygltflib (strict glTF parser) -- optional, SKIP when not installed
  3. trimesh scene load (geometry level: finite bounds, faces, degenerate tris) -- optional, SKIP

The two external readers are a second opinion, not a requirement: if they are not
installed (`pip install -r requirements.txt` installs them) the model is still
checked by the built-in glTF binary parser, accessor/geometry audit, spec sizes and
pivot rules, and the run exits 0. Missing optional readers are reported as SKIP and
never as an error.

Run: python3 tools/validate_models.py  -> writes tools/validation_report.json
Exit code: 0 when there is no error (skips allowed), 1 otherwise.
"""
from __future__ import annotations

import json
import os
import struct
import sys

import numpy as np

# --- optional external readers -------------------------------------------
try:  # glTF reference implementation
    from pygltflib import GLTF2 as _GLTF2
    HAVE_PYGLTFLIB = True
    PYGLTFLIB_WHY = "ok"
except Exception as _exc:  # ImportError (and any broken install) -> SKIP
    _GLTF2 = None
    HAVE_PYGLTFLIB = False
    PYGLTFLIB_WHY = f"SKIP - pygltflib not available ({type(_exc).__name__})"

try:  # geometry reader
    import trimesh as _trimesh
    HAVE_TRIMESH = True
    TRIMESH_WHY = "ok"
except Exception as _exc:
    _trimesh = None
    HAVE_TRIMESH = False
    TRIMESH_WHY = f"SKIP - trimesh not available ({type(_exc).__name__})"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SPEC = {
    # name: expected (x, y, z) full extents in metres; None = only checked positive
    "reststop_main": (8.0, None, 6.0),
    "reststop_main_lv2": (8.0, None, 6.0),   # same 4x3-tile footprint, taller
    "snack_stall": (4.0, None, 4.0),
    "car_sedan": (1.6, 1.4, 3.4),
    "parking_tile": (2.0, None, 4.0),
    # --- batch 1 expansion -------------------------------------------------
    "car_bus": (2.0, 2.3, 5.2),
    "car_suv": (1.75, 1.55, 3.7),
    "tree_pine": (1.9, None, 1.9),
    "tree_autumn": (1.9, None, 1.9),
    "gazebo": (4.0, None, 4.0),
    "road_tile": (2.0, 0.14, 2.0),
    "grass_tile": (2.0, 0.14, 2.0),
    "props_streetlamp": (None, None, None),   # free size: only positive extents + pivot
    "props_bench": (None, None, None),
    # --- batch 2: customers (free footprint, height range checked below) ----
    "npc_traveler": (None, None, None),
    "npc_driver": (None, None, None),
    "npc_hiker": (None, None, None),
    "npc_office": (None, None, None),
    # --- batch 5: annex buildings -----------------------------------------
    "restroom": (2.0, None, 2.0),      # 1 x 1 tile
    "storage": (4.0, None, 2.0),       # 2 x 1 tiles
    # --- batch 6: signage (뮤즈 170) --------------------------------------
    "signpost": (2.0, None, 2.0),      # 1 x 1 tile fingerpost
    "sign_parking": (2.0, None, 2.0),   # 1 x 1 tile parking sign
    "sign_sunset": (4.0, None, 2.0),    # 2 x 1 tile viewpoint board
}
TOL = 0.002  # 2 mm

# signage: height band + material whitelist (뮤즈 170 — 새 머티리얼 0개)
SIGN_MODELS = {"signpost": (2.2, 2.6), "sign_parking": (2.2, 2.7), "sign_sunset": (2.4, 3.0)}
SIGN_MATERIALS = {"M_Surface", "M_Wood", "M_EmissiveWindow", "M_EmissiveWarm"}
# 뮤즈가 지정한 decor.signage 값 (그대로 들어가야 하는 값)
SIGNAGE_SPEC = {
    "signpost": {"build_cost": 8000, "maintenance_cost_per_day": 0, "unlock_chapter": 1,
                 "footprint_tiles": [1, 1], "satisfaction_bonus": 0.02},
    "sign_parking": {"build_cost": 6000, "maintenance_cost_per_day": 0, "unlock_chapter": 1,
                     "footprint_tiles": [1, 1], "satisfaction_bonus": 0.01},
    "sign_sunset": {"build_cost": 15000, "maintenance_cost_per_day": 0, "unlock_chapter": 2,
                    "footprint_tiles": [2, 1], "satisfaction_bonus": 0.03},
}

# chibi customers: 1.15-1.35 m tall, footprint that fits beside a parked car
NPC_MODELS = ("npc_traveler", "npc_driver", "npc_hiker", "npc_office")
NPC_HEIGHT_M = (1.15, 1.35)
NPC_FOOTPRINT_MAX = (0.95, 0.85)   # (x, z) in metres

# footprints that must land on the 2.0 m tile grid
TILE_MODELS = ("reststop_main", "reststop_main_lv2", "snack_stall", "parking_tile", "gazebo",
               "road_tile", "grass_tile", "restroom", "storage",
               "signpost", "sign_parking", "sign_sunset")

# an upgraded model must stand taller than the level it replaces (3차 배치)
HEIGHT_GT = {"reststop_main_lv2": "reststop_main"}


def read_glb(path: str):
    with open(path, "rb") as fh:
        blob = fh.read()
    magic, version, length = struct.unpack_from("<III", blob, 0)
    assert magic == 0x46546C67, "not a GLB (bad magic)"
    assert version == 2, f"glTF version {version} != 2"
    assert length == len(blob), f"header length {length} != file size {len(blob)}"
    off = 12
    chunks = []
    while off < len(blob):
        clen, ctype = struct.unpack_from("<II", blob, off)
        off += 8
        chunks.append((ctype, blob[off:off + clen]))
        off += clen
    jchunk = [c for t, c in chunks if t == 0x4E4F534A]
    bchunk = [c for t, c in chunks if t == 0x004E4942]
    assert jchunk, "missing JSON chunk"
    assert bchunk, "missing BIN chunk"
    gltf = json.loads(jchunk[0].decode("utf-8"))
    return gltf, bchunk[0]


def accessor_array(gltf, binbuf, index):
    acc = gltf["accessors"][index]
    bv = gltf["bufferViews"][acc["bufferView"]]
    comp = acc["componentType"]
    dtype = {5120: "i1", 5121: "u1", 5122: "i2", 5123: "u2", 5125: "u4", 5126: "f4"}[comp]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[acc["type"]]
    start = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = bv.get("byteStride")
    itemsize = np.dtype(dtype).itemsize * ncomp
    if stride and stride != itemsize:
        out = np.zeros((acc["count"], ncomp), dtype=dtype)
        for i in range(acc["count"]):
            out[i] = np.frombuffer(binbuf, dtype=dtype, count=ncomp, offset=start + i * stride)
        return out
    arr = np.frombuffer(binbuf, dtype=dtype, count=acc["count"] * ncomp, offset=start)
    return arr.reshape(acc["count"], ncomp)


def audit(name, path, expected):
    errors, warnings, info = [], [], {}
    gltf, binbuf = read_glb(path)
    info["generator"] = gltf["asset"].get("generator")
    info["bytes"] = os.path.getsize(path)

    # -- JSON / structure ------------------------------------------------
    if gltf["asset"]["version"] != "2.0":
        errors.append("asset.version is not 2.0")
    pos_accessors = []
    tri_total = 0
    vert_total = 0
    mats = set()
    for mi, mesh in enumerate(gltf["meshes"]):
        for prim in mesh["primitives"]:
            attrs = prim["attributes"]
            for need in ("POSITION", "NORMAL", "COLOR_0"):
                if need not in attrs:
                    errors.append(f"mesh {mesh['name']}: missing {need}")
            mats.add(gltf["materials"][prim["material"]]["name"])
            pos = accessor_array(gltf, binbuf, attrs["POSITION"])
            nrm = accessor_array(gltf, binbuf, attrs["NORMAL"])
            col = accessor_array(gltf, binbuf, attrs["COLOR_0"])
            idx = accessor_array(gltf, binbuf, prim["indices"]).reshape(-1)
            pos_accessors.append(pos)
            if not np.isfinite(pos).all() or not np.isfinite(nrm).all() or not np.isfinite(col).all():
                errors.append(f"{mesh['name']}: non-finite values")
            lens = np.linalg.norm(nrm, axis=1)
            if not np.allclose(lens, 1.0, atol=1e-4):
                errors.append(f"{mesh['name']}: {np.sum(~np.isclose(lens,1.0,atol=1e-4))} non-unit normals")
            if col.min() < -1e-6 or col.max() > 1.0 + 1e-6:
                errors.append(f"{mesh['name']}: COLOR_0 out of [0,1] ({col.min():.3f}..{col.max():.3f})")
            if idx.min() < 0 or idx.max() >= len(pos):
                errors.append(f"{mesh['name']}: index out of range")
            if len(idx) % 3:
                errors.append(f"{mesh['name']}: index count not divisible by 3")
            tri = pos[idx.reshape(-1, 3)]
            area = 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
            degen = int(np.sum(area < 1e-10))
            if degen:
                errors.append(f"{mesh['name']}: {degen} degenerate triangles")
            tri_total += len(idx) // 3
            vert_total += len(pos)
            # winding sanity: flat normal must agree with the geometric normal
            geo = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            geo /= np.maximum(np.linalg.norm(geo, axis=1, keepdims=True), 1e-12)
            vn = nrm[idx.reshape(-1, 3)][:, 0]
            agree = float(np.mean(np.sum(geo * vn, axis=1) > 0.99))
            if agree < 0.999:
                errors.append(f"{mesh['name']}: only {agree*100:.1f}% of triangles wound consistently")
    info["triangles"] = tri_total
    info["vertices"] = vert_total
    info["materials"] = sorted(mats)
    info["meshes"] = [m["name"] for m in gltf["meshes"]]
    info["extensionsUsed"] = gltf.get("extensionsUsed", [])

    allpos = np.concatenate(pos_accessors)
    mn, mx = allpos.min(axis=0), allpos.max(axis=0)
    ext = mx - mn
    if (ext <= 0).any():
        errors.append(f"degenerate bbox extents {np.round(ext, 4)}")
    info["bbox_min"] = [round(float(v), 4) for v in mn]
    info["bbox_max"] = [round(float(v), 4) for v in mx]
    info["extents"] = [round(float(v), 4) for v in ext]

    for i, axis in enumerate("xyz"):
        exp = expected[i]
        if exp is not None and abs(ext[i] - exp) > TOL:
            errors.append(f"{axis} extent {ext[i]:.4f} != spec {exp}")
    # pivot rules
    if abs((mn[0] + mx[0]) / 2) > TOL:
        errors.append(f"X bbox centre {(mn[0]+mx[0])/2:.4f} != 0 (pivot rule)")
    if abs((mn[2] + mx[2]) / 2) > TOL:
        errors.append(f"Z bbox centre {(mn[2]+mx[2])/2:.4f} != 0 (pivot rule)")
    if abs(mn[1]) > TOL:
        errors.append(f"min Y {mn[1]:.4f} != 0 (floor pivot rule)")
    # tile alignment on the 2 m grid for the footprints
    if name in TILE_MODELS:
        if abs(ext[0] / 2.0 - round(ext[0] / 2.0)) > 1e-6 or abs(ext[2] / 2.0 - round(ext[2] / 2.0)) > 1e-6:
            errors.append("footprint is not a whole number of 2.0 m tiles")
    # signage: height band and the shared material set only
    if name in SIGN_MODELS:
        lo, hi = SIGN_MODELS[name]
        if not (lo - 1e-6 <= ext[1] <= hi + 1e-6):
            errors.append(f"height {ext[1]:.3f} m outside the signage band {lo}..{hi} m")
        extra = sorted(mats - SIGN_MATERIALS)
        if extra:
            errors.append(f"new material(s) on a signage model: {', '.join(extra)} "
                          f"(only {sorted(SIGN_MATERIALS)} may be used)")

    # customer height range + standing footprint
    if name in NPC_MODELS:
        if not (NPC_HEIGHT_M[0] <= ext[1] <= NPC_HEIGHT_M[1]):
            errors.append(f"height {ext[1]:.3f} m outside the NPC range "
                          f"{NPC_HEIGHT_M[0]}..{NPC_HEIGHT_M[1]} m")
        if ext[0] > NPC_FOOTPRINT_MAX[0] or ext[2] > NPC_FOOTPRINT_MAX[1]:
            errors.append(f"footprint {ext[0]:.2f} x {ext[2]:.2f} m is wider than a customer may be "
                          f"({NPC_FOOTPRINT_MAX[0]} x {NPC_FOOTPRINT_MAX[1]} m)")

    # -- pygltflib (optional second reader) ------------------------------
    if not HAVE_PYGLTFLIB:
        info["pygltflib"] = PYGLTFLIB_WHY
        info["pygltflib_skipped"] = True
    else:
        try:
            g2 = _GLTF2().load(path)
            assert len(g2.meshes) == len(gltf["meshes"])
            assert len(g2.accessors) == len(gltf["accessors"])
            assert g2.buffers[0].byteLength <= len(binbuf)
            for a in g2.accessors:
                assert a.count and a.count > 0
            info["pygltflib"] = "ok"
        except Exception as exc:  # a real parse failure stays an error
            errors.append(f"pygltflib load failed: {exc}")
            info["pygltflib"] = "fail"

    # -- trimesh (optional third reader) ---------------------------------
    if not HAVE_TRIMESH:
        info["trimesh"] = TRIMESH_WHY
        info["trimesh_skipped"] = True
    else:
        try:
            scene = _trimesh.load(path, force="scene")
            geoms = list(scene.geometry.values())
            if not geoms:
                errors.append("trimesh: no geometry loaded")
            bad = 0
            for g in geoms:
                if len(g.faces) == 0:
                    bad += 1
                if not np.isfinite(g.bounds).all():
                    errors.append(f"trimesh: non-finite bounds in {g.name}")
                if not np.isfinite(g.vertices).all():
                    errors.append(f"trimesh: NaN vertices in {g.name}")
            info["trimesh"] = {
                "geometries": len(geoms),
                "faces": int(sum(len(g.faces) for g in geoms)),
                "empty_geometries": bad,
                "bounds_min": [round(float(v), 4) for v in scene.bounds[0]],
                "bounds_max": [round(float(v), 4) for v in scene.bounds[1]],
                "has_vertex_colors": bool(all(
                    g.visual.kind == "vertex" or (hasattr(g.visual, "vertex_colors") and g.visual.vertex_colors is not None)
                    for g in geoms)) if geoms else False,
            }
            tb_ext = scene.bounds[1] - scene.bounds[0]
            if np.max(np.abs(tb_ext - ext)) > TOL:
                errors.append(f"trimesh extents {np.round(tb_ext,4)} != raw extents {np.round(ext,4)}")
            if bad:
                errors.append(f"trimesh: {bad} empty geometries")
        except Exception as exc:  # pragma: no cover
            errors.append(f"trimesh load failed: {exc}")
            info["trimesh"] = "fail"

    return errors, warnings, info


def audit_data_refs():
    """Every model/sprite path referenced from assets/data/game_data.json must exist,
    and every web sprite must be an RGBA PNG of at least 512 px on both sides."""
    errors, info = [], {}
    data_path = os.path.join(ROOT, "assets", "data", "game_data.json")
    if not os.path.exists(data_path):
        return errors, {"game_data": "absent"}
    with open(data_path) as fh:
        data = json.load(fh)
    refs = []
    for group in ("vehicles", "facilities", "npcs"):
        for key, entry in data.get(group, {}).items():
            if not isinstance(entry, dict):
                continue
            # a facility may carry per-level visuals (level_1 / level_2 ...)
            targets = [(f"{group}.{key}", entry)]
            targets += [(f"{group}.{key}.{sub_key}", sub)
                        for sub_key, sub in entry.items()
                        if isinstance(sub, dict) and ("model" in sub or "sprite" in sub)]
            for label, sub in targets:
                for field in ("model", "sprite"):
                    if field in sub:
                        refs.append((f"{label}.{field}", sub[field]))
    # 6차 배치: signage lives under decor.signage (not facilities)
    for key, entry in (data.get("decor") or {}).get("signage", {}).items():
        if not isinstance(entry, dict):
            continue
        for field in ("model", "sprite"):
            if field in entry:
                refs.append((f"decor.signage.{key}.{field}", entry[field]))
    missing = [p for _, p in refs if not os.path.exists(os.path.join(ROOT, p))]
    for name, rel in refs:
        if not os.path.exists(os.path.join(ROOT, rel)):
            errors.append(f"game_data: {name} -> {rel} not found")
    info["refs"] = len(refs)
    info["missing"] = missing

    # level_2 deltas must add up to the absolute values it declares
    for key, entry in data.get("facilities", {}).items():
        if not isinstance(entry, dict):
            continue
        l1, l2 = entry.get("level_1"), entry.get("level_2")
        if not isinstance(l1, dict) or not isinstance(l2, dict):
            continue
        if {"seats", "seats_delta"} <= set(l1) | set(l2) and "seats" in l1 and "seats_delta" in l2:
            if l1["seats"] + l2["seats_delta"] != l2.get("seats", l1["seats"] + l2["seats_delta"]):
                errors.append(f"game_data: facilities.{key}.level_2 seats_delta does not match seats")
        if "serve_sec_per_customer" in l1 and "service_time_delta_sec" in l2:
            want = l1["serve_sec_per_customer"] + l2["service_time_delta_sec"]
            if abs(want - l2.get("serve_sec_per_customer", want)) > 1e-6:
                errors.append(f"game_data: facilities.{key}.level_2 service_time_delta_sec does not match")

    try:
        from PIL import Image
        bad = []
        for rel in sorted({p for _, p in refs if p.endswith(".png")}):
            full = os.path.join(ROOT, rel)
            if not os.path.exists(full):
                continue
            with Image.open(full) as im:
                if im.size[0] < 512 or im.size[1] < 512:
                    bad.append(f"{rel} is {im.size[0]}x{im.size[1]} (< 512)")
                if im.mode != "RGBA":
                    bad.append(f"{rel} mode {im.mode} (needs RGBA)")
        info["png_checked"] = True
        errors.extend(f"sprite: {b}" for b in bad)
    except Exception as exc:  # Pillow not installed -> reported, not an error
        info["png_checked"] = f"SKIP - {type(exc).__name__}"
    return errors, info


def audit_facility_keys():
    """5차 배치: the annex buildings' confirmed 1-level key set (뮤즈 167).

    뮤즈 fixed these keys for the web balance loop, so the data file has to carry all
    of them with usable values, the footprint has to be the tile count the model
    actually occupies, and neither annex may claim seats. First-level numbers for
    these two live at the facility's own level (as listed), not under `level_1`.
    """
    errors, info = [], {}
    data_path = os.path.join(ROOT, "assets", "data", "game_data.json")
    if not os.path.exists(data_path):
        return ["game_data.json missing for facility key check"], {}
    data = json.load(open(data_path))
    fac = data.get("facilities") or {}

    COMMON = ("build_cost", "repair_cost", "maintenance_cost_per_day", "unlock_chapter",
              "footprint_tiles", "power_use")
    SPECIFIC = {
        "restroom": ("capacity_users_per_hour", "cleanliness_decay_per_hour", "cleaning_time_min",
                     "complaint_threshold", "satisfaction_bonus"),
        "storage": ("storage_capacity", "spoilage_reduction_pct", "restock_speed_bonus_pct"),
    }
    # (min, max) bounds where a range is meaningful; None = unbounded on that side
    BOUNDS = {
        "build_cost": (1, None), "repair_cost": (0, None), "maintenance_cost_per_day": (0, None),
        "unlock_chapter": (1, None), "power_use": (0, 12),
        "capacity_users_per_hour": (1, None), "cleanliness_decay_per_hour": (0.1, 100),
        "cleaning_time_min": (0.1, 240), "complaint_threshold": (1, 99),
        "satisfaction_bonus": (-1, 1), "storage_capacity": (1, None),
        "spoilage_reduction_pct": (0, 95), "restock_speed_bonus_pct": (0, 200),
    }

    for key, extra in SPECIFIC.items():
        entry = fac.get(key)
        if not isinstance(entry, dict):
            errors.append(f"facilities.{key} missing")
            continue
        report = {}
        for field in ("display_name", "model", "sprite") + COMMON + extra:
            if field not in entry:
                errors.append(f"facilities.{key}: missing {field}")
        if "seats" not in entry:
            errors.append(f"facilities.{key}: missing seats")
        elif entry["seats"] != 0:
            errors.append(f"facilities.{key}.seats must be 0 (annex buildings seat nobody)")
        for field, (lo, hi) in BOUNDS.items():
            if field not in entry:
                continue
            val = entry[field]
            if not isinstance(val, (int, float)) or isinstance(val, bool):
                errors.append(f"facilities.{key}.{field} is not a number ({val!r})")
                continue
            if lo is not None and val < lo:
                errors.append(f"facilities.{key}.{field} {val} < {lo}")
            if hi is not None and val > hi:
                errors.append(f"facilities.{key}.{field} {val} > {hi}")
            report[field] = val
        # the declared tile footprint must match the model we actually built
        tiles = entry.get("footprint_tiles")
        if not (isinstance(tiles, list) and len(tiles) == 2 and all(isinstance(t, int) and t >= 1 for t in tiles)):
            errors.append(f"facilities.{key}.footprint_tiles must be [Nx, Nz]")
        elif key in SPEC:
            spec = SPEC[key]
            for axis, tile in zip((0, 2), tiles):
                if spec[axis] is not None and abs(tile * 2.0 - spec[axis]) > TOL:
                    errors.append(f"facilities.{key}.footprint_tiles {tiles} does not match "
                                  f"the {spec[axis]:.2f} m model")
        # a leftover level_1 copy would let web and Godot numbers drift apart
        if isinstance(entry.get("level_1"), dict):
            errors.append(f"facilities.{key}: level_1 block duplicates the confirmed keys "
                          f"(keep the 1-level numbers at the facility level)")
        info[key] = report

    # the two annexes must be reachable in the economy, not free or instant
    return errors, info


def audit_backgrounds():
    """Time-of-day background layers (4차 배치).

    Checks the layer set the web will actually stack: RGBA + canvas size + >= 512 px, the sky
    is fully opaque, the mountain / road layers really carry transparency (no black fringe,
    top corners empty), every tint variant is the *same silhouette* as its neutral base, the
    z_order matches the layer z_index values, and game_data.time_of_day points at the files
    that exist.
    """
    errors, info = [], {}
    man_path = os.path.join(ROOT, "assets", "web_sprites", "manifest.json")
    if not os.path.exists(man_path):
        return ["manifest.json missing"], {"backgrounds": "absent"}
    man = json.load(open(man_path))
    bg = man.get("backgrounds")
    if not bg:
        return ["manifest.json has no backgrounds section"], {"backgrounds": "absent"}

    canvas = tuple(bg.get("canvas_px") or ())
    if len(canvas) != 2:
        return ["backgrounds.canvas_px must be [w, h]"], {"backgrounds": "bad canvas"}
    if min(canvas) < 512:
        errors.append(f"backgrounds canvas {canvas} is below 512 px")
    for key in ("horizon_y_px", "ground_y_px"):
        if not isinstance(bg.get(key), int) or not 0 < bg[key] < canvas[1]:
            errors.append(f"backgrounds.{key} must be a y inside the canvas")
    if not isinstance(bg.get("ground_y_px"), int) or bg.get("ground_y_px", 0) <= bg.get("horizon_y_px", 0):
        errors.append("backgrounds.ground_y_px must sit below horizon_y_px")

    layers = bg.get("layers") or {}
    z_order = bg.get("z_order") or []
    if not layers:
        return ["backgrounds.layers is empty"], {"backgrounds": "no layers"}

    try:
        from PIL import Image
    except Exception as exc:  # Pillow missing -> cannot judge the PNGs
        return [], {"backgrounds": f"SKIP - Pillow not available ({type(exc).__name__})"}

    seen_alpha = {}
    sky_hashes = {}
    import hashlib
    for name, layer in sorted(layers.items()):
        rel = layer.get("file")
        if not rel:
            errors.append(f"backgrounds.layers.{name}: no file")
            continue
        full = os.path.join(ROOT, rel)
        if not os.path.exists(full):
            errors.append(f"backgrounds.layers.{name}: {rel} not found")
            continue
        with Image.open(full) as im:
            if im.mode != "RGBA":
                errors.append(f"backgrounds.layers.{name}: mode {im.mode} (needs RGBA)")
            if tuple(im.size) != canvas:
                errors.append(f"backgrounds.layers.{name}: size {im.size} != canvas {canvas}")
            if min(im.size) < 512:
                errors.append(f"backgrounds.layers.{name}: {im.size} below 512 px")
            arr = np.asarray(im).astype(np.int16)
        alpha = arr[..., 3]
        role = layer.get("role")
        if role not in z_order:
            errors.append(f"backgrounds.layers.{name}: role {role!r} not in z_order {z_order}")
        if role == "sky":
            if alpha.min() < 250:
                errors.append(f"backgrounds.layers.{name}: sky layer has transparent pixels "
                              f"(min alpha {int(alpha.min())})")
            sky_hashes[name] = hashlib.md5(arr[..., :3].tobytes()).hexdigest()
        else:
            if alpha.min() > 0:
                errors.append(f"backgrounds.layers.{name}: layer has no transparent pixels")
            if alpha.max() < 250:
                errors.append(f"backgrounds.layers.{name}: layer is never opaque")
            for (cx_, cy_) in ((0, 0), (canvas[0] - 1, 0)):
                if alpha[cy_, cx_] != 0:
                    errors.append(f"backgrounds.layers.{name}: top corner ({cx_},{cy_}) is not transparent")
            edge = (alpha > 8) & (alpha < 248)
            if edge.any():
                lum = arr[..., :3][edge].astype(np.float64).mean(axis=1) / 255.0
                dark = float((lum < 0.055).mean())
                if dark > 0.02:
                    errors.append(f"backgrounds.layers.{name}: {dark*100:.1f}% of the soft edge is "
                                  f"near-black (unpremultiplied fringe)")
            base = layer.get("tint_of")
            if base:
                if base not in seen_alpha:
                    errors.append(f"backgrounds.layers.{name}: tint_of {base} does not exist")
                elif not np.array_equal(alpha, seen_alpha[base]):
                    errors.append(f"backgrounds.layers.{name}: silhouette differs from {base}")
            else:
                seen_alpha[name] = alpha
        info.setdefault("layers", []).append({"name": name, "role": role,
                                              "size": list(canvas),
                                              "alpha_range": [int(alpha.min()), int(alpha.max())]})

    if len(set(sky_hashes.values())) != len(sky_hashes):
        errors.append("backgrounds: two sky layers are pixel-identical (time of day would not change)")
    info["skies"] = len(sky_hashes)

    # z_index must climb along z_order
    for i, role in enumerate(z_order):
        for name, layer in layers.items():
            if layer.get("role") == role:
                if layer.get("z_index") != i * 10:
                    errors.append(f"backgrounds.layers.{name}: z_index {layer.get('z_index')} "
                                  f"!= {i*10} for role {role}")
                break

    # manifest > time_of_day
    tod = bg.get("time_of_day") or {}
    times = ("morning", "day", "sunset", "night")
    if sorted(tod) != sorted(times):
        errors.append(f"backgrounds.time_of_day must list {times}, got {sorted(tod)}")
    for t, ent in tod.items():
        for role in ("sky", "mountains", "road"):
            key = ent.get(role)
            if key not in layers:
                errors.append(f"backgrounds.time_of_day.{t}.{role} -> {key!r} is not a layer")
                continue
            if layers[key].get("role") != role:
                errors.append(f"backgrounds.time_of_day.{t}.{role} -> {key} has role "
                              f"{layers[key].get('role')}")
    info["time_of_day"] = sorted(tod)

    # game_data > time_of_day must agree with the manifest and the files on disk
    data_path = os.path.join(ROOT, "assets", "data", "game_data.json")
    if os.path.exists(data_path):
        data = json.load(open(data_path))
        gtod = data.get("time_of_day") or {}
        if list(gtod.get("order", [])) != list(times):
            errors.append(f"game_data.time_of_day.order must be {list(times)}")
        shares = []
        for t in times:
            ent = gtod.get(t)
            if not isinstance(ent, dict):
                errors.append(f"game_data.time_of_day.{t} missing")
                continue
            for need in ("display_name", "sky", "ambient_color", "sun_color", "lantern_on",
                         "mood_text", "sun_screen_xy", "cycle_share"):
                if need not in ent:
                    errors.append(f"game_data.time_of_day.{t}: missing {need}")
            for role in ("sky", "mountains", "road"):
                rel = ent.get(role)
                if not rel:
                    continue
                if not os.path.exists(os.path.join(ROOT, rel)):
                    errors.append(f"game_data.time_of_day.{t}.{role} -> {rel} not found")
                    continue
                key = tod.get(t, {}).get(role)
                if key and layers.get(key, {}).get("file") != rel:
                    errors.append(f"game_data.time_of_day.{t}.{role} -> {rel} != manifest "
                                  f"layer {key} ({layers.get(key, {}).get('file')})")
            xy = ent.get("sun_screen_xy")
            if not (isinstance(xy, list) and len(xy) == 2 and all(0 <= v <= 1 for v in xy)):
                errors.append(f"game_data.time_of_day.{t}.sun_screen_xy must be two 0..1 values")
            if isinstance(ent.get("cycle_share"), (int, float)):
                shares.append(float(ent["cycle_share"]))
            if not str(ent.get("mood_text", "")).strip():
                errors.append(f"game_data.time_of_day.{t}.mood_text is empty")
        if shares and abs(sum(shares) - 1.0) > 1e-6:
            errors.append(f"game_data.time_of_day cycle_share sums to {sum(shares):.3f} (needs 1.0)")
        info["game_data_times"] = len([t for t in times if t in gtod])
    else:
        errors.append("game_data.json missing for time_of_day check")

    return [e for e in errors], info


def audit_signage():
    """6차 배치: `decor.signage` 아래 안내 표지판 3종 (뮤즈 170 확정).

    Checks that the three keys exist under decor.signage (not facilities), that the values
    뮤즈 fixed are exactly those values, that the declared tile footprint matches the model
    we actually built, that each entry points at its own model/sprite, that the sprite is
    registered in manifest.json at the shared 768 px camera, and that no duplicate entry
    is left behind in facilities.
    """
    errors, info = [], {}
    data_path = os.path.join(ROOT, "assets", "data", "game_data.json")
    if not os.path.exists(data_path):
        return ["game_data.json missing for signage check"], {}
    with open(data_path) as fh:
        data = json.load(fh)
    decor = data.get("decor")
    if not isinstance(decor, dict) or not isinstance(decor.get("signage"), dict):
        return ["game_data.json has no decor.signage block"], {}
    sig = decor["signage"]

    man = {}
    man_path = os.path.join(ROOT, "assets", "web_sprites", "manifest.json")
    if os.path.exists(man_path):
        with open(man_path) as fh:
            man = json.load(fh).get("sprites", {})

    REQUIRED = ("display_name", "model", "sprite", "footprint_tiles", "build_cost",
                "maintenance_cost_per_day", "unlock_chapter", "satisfaction_bonus")
    for key, fixed in SIGNAGE_SPEC.items():
        entry = sig.get(key)
        if not isinstance(entry, dict):
            errors.append(f"decor.signage.{key} missing")
            continue
        report = {}
        for field in REQUIRED:
            if field not in entry:
                errors.append(f"decor.signage.{key}: missing {field}")
        if entry.get("model") != f"assets/models/{key}.glb":
            errors.append(f"decor.signage.{key}.model {entry.get('model')!r} "
                          f"!= assets/models/{key}.glb")
        if entry.get("sprite") != f"assets/web_sprites/{key}.png":
            errors.append(f"decor.signage.{key}.sprite {entry.get('sprite')!r} "
                          f"!= assets/web_sprites/{key}.png")
        if man and key not in man:
            errors.append(f"manifest.json has no sprite entry for {key}")
        # the values 뮤즈 fixed have to be exactly these numbers
        for field, want in fixed.items():
            got = entry.get(field)
            if isinstance(want, list):
                if list(got or []) != want:
                    errors.append(f"decor.signage.{key}.{field} {got!r} != {want!r}")
            elif isinstance(got, bool) or not isinstance(got, (int, float)):
                errors.append(f"decor.signage.{key}.{field} is not a number ({got!r})")
            elif abs(float(got) - float(want)) > 1e-9:
                errors.append(f"decor.signage.{key}.{field} {got} != {want} (뮤즈 지정값)")
            report[field] = got
        # footprint has to match the model we actually shipped
        tiles = entry.get("footprint_tiles")
        spec = SPEC.get(key)
        if not (isinstance(tiles, list) and len(tiles) == 2 and all(isinstance(t, int) and t >= 1
                                                                  for t in tiles)):
            errors.append(f"decor.signage.{key}.footprint_tiles must be [Nx, Nz]")
        elif spec:
            for axis, tile in zip((0, 2), tiles):
                if spec[axis] is not None and abs(tile * 2.0 - spec[axis]) > TOL:
                    errors.append(f"decor.signage.{key}.footprint_tiles {tiles} does not match "
                                  f"the {spec[axis]:.2f} m model")
        # furniture-style decor has no seats and no running cost to be confused with facilities
        if "seats" in entry:
            errors.append(f"decor.signage.{key}: decor must not declare seats")
        info[key] = report

    # a second copy under facilities would let the web loop read the wrong block
    fac = data.get("facilities") or {}
    for key in SIGNAGE_SPEC:
        if key in fac:
            errors.append(f"facilities.{key} duplicates decor.signage.{key} "
                          f"(signage belongs under decor.signage)")
    extras = sorted(set(sig) - set(SIGNAGE_SPEC))
    if extras:
        errors.append(f"decor.signage carries unexpected keys: {', '.join(extras)}")
    return errors, info


def main():
    models_dir = os.path.join(ROOT, "assets", "models")
    report = {"models": {}, "errors": 0, "optional_readers": {
        "pygltflib": PYGLTFLIB_WHY, "trimesh": TRIMESH_WHY}}
    print(f"optional readers: pygltflib={PYGLTFLIB_WHY} | trimesh={TRIMESH_WHY}")
    print(f"{'model':16s} {'tris':>5s} {'verts':>6s} {'X':>5s} {'Y':>5s} {'Z':>5s}  status")
    for name, expected in SPEC.items():
        path = os.path.join(models_dir, f"{name}.glb")
        if not os.path.exists(path):
            print(f"{name:16s} MISSING")
            report["errors"] += 1
            continue
        errors, warnings, info = audit(name, path, expected)
        report["models"][name] = {"info": info, "errors": errors, "warnings": warnings}
        report["errors"] += len(errors)
        e = info["extents"]
        status = "OK" if not errors else f"FAIL ({len(errors)})"
        print(f"{name:16s} {info['triangles']:5d} {info['vertices']:6d} "
              f"{e[0]:5.2f} {e[1]:5.2f} {e[2]:5.2f}  {status}")
        for err in errors:
            print(f"    !! {err}")

    # an upgraded model must stand taller than the level it replaces
    for child, base in HEIGHT_GT.items():
        ci = report["models"].get(child, {}).get("info")
        bi = report["models"].get(base, {}).get("info")
        if not ci or not bi:
            continue
        ch, bh = ci["extents"][1], bi["extents"][1]
        if ch <= bh:
            msg = f"{child}: height {ch:.3f} m is not taller than {base} ({bh:.3f} m)"
            report["models"][child]["errors"].append(msg)
            report["errors"] += 1
            print(f"    !! {msg}")
        else:
            print(f"{child:16s} height {ch:.2f} m > {base} {bh:.2f} m  OK")

    bg_errors, bg_info = audit_backgrounds()
    report["backgrounds"] = {"info": bg_info, "errors": bg_errors}
    report["errors"] += len(bg_errors)
    print(f"backgrounds: {bg_info.get('skies', 0)} skies, "
          f"{len(bg_info.get('layers', []))} layers, {len(bg_errors)} problem(s)")
    for err in bg_errors:
        print(f"    !! {err}")

    data_errors, data_info = audit_data_refs()
    report["data_refs"] = {"info": data_info, "errors": data_errors}
    report["errors"] += len(data_errors)
    print(f"data refs: {data_info.get('refs', 0)} referenced files, "
          f"png check {data_info.get('png_checked')}, {len(data_errors)} problem(s)")
    for err in data_errors:
        print(f"    !! {err}")

    fac_errors, fac_info = audit_facility_keys()
    report["facilities"] = {"info": fac_info, "errors": fac_errors}
    report["errors"] += len(fac_errors)
    print(f"facility keys: {len(fac_info)} annex building(s), {len(fac_errors)} problem(s)")
    for err in fac_errors:
        print(f"    !! {err}")

    sig_errors, sig_info = audit_signage()
    report["signage"] = {"info": sig_info, "errors": sig_errors}
    report["errors"] += len(sig_errors)
    print(f"signage keys: {len(sig_info)} sign(s), {len(sig_errors)} problem(s)")
    for err in sig_errors:
        print(f"    !! {err}")

    with open(os.path.join(ROOT, "tools", "validation_report.json"), "w") as fh:
        json.dump(report, fh, indent=2)
    skipped = [k for k, v in report["optional_readers"].items() if v.startswith("SKIP")]
    note = f"  (skipped optional readers: {', '.join(skipped)})" if skipped else ""
    print(f"\ntotal errors: {report['errors']}{note}  (report: tools/validation_report.json)")
    return 0 if report["errors"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
