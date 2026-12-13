"""Minimal, dependency-light glTF 2.0 binary (.glb) builder for the
「시골 휴게소 힐링 타이쿤」 sample assets.

Design rules (agreed with 뮤즈 / Godot 4):
  * 1 tile = 2.0 m x 2.0 m, +X right, +Z toward the viewer's back, model front = -Z
  * pivot = center of the footprint on the floor (bbox center X/Z, bbox min Y = 0)
  * every box face is flat-shaded (own normal, own vertices) -> blocky voxel look
  * COLOR_0 vertex colors (LINEAR RGBA float) carry all surface variation
  * emissive parts (bulbs / windows / headlights) live in their own meshes+materials

Only numpy is required; the GLB container is written by hand.
"""
from __future__ import annotations

import json
import math
import struct
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np

# ---------------------------------------------------------------- colours ----


def srgb_to_linear(c: np.ndarray) -> np.ndarray:
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def rgba(hexcolor: str, alpha: float = 1.0) -> np.ndarray:
    h = hexcolor.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = srgb_to_linear(rgb)
    return np.array([lin[0], lin[1], lin[2], alpha], dtype=np.float32)


def mix(a: np.ndarray, b: np.ndarray, t: float) -> np.ndarray:
    return (a * (1.0 - t) + b * t).astype(np.float32)


def shift(color: np.ndarray, f: float) -> np.ndarray:
    """Multiply the linear rgb (f>1 lighten, f<1 darken), keep alpha."""
    out = color.copy()
    out[:3] = np.clip(out[:3] * f, 0.0, 1.0)
    return out


# ------------------------------------------------------------- materials ----

# key -> material description used by every model
MATERIALS: Dict[str, dict] = {
    "surface": dict(name="M_Surface", metallic=0.0, roughness=0.82),
    "wood": dict(name="M_Wood", metallic=0.0, roughness=0.72),
    "metal": dict(name="M_Metal", metallic=0.75, roughness=0.38),
    "glass": dict(name="M_Glass", metallic=0.15, roughness=0.12),
    "emissive_warm": dict(
        name="M_EmissiveWarm", metallic=0.0, roughness=0.45,
        emissive="#ffbf72", strength=3.0, base="#ffdfae",
    ),
    "emissive_window": dict(
        name="M_EmissiveWindow", metallic=0.0, roughness=0.55,
        emissive="#ffb45c", strength=1.15, base="#ffd79b",
    ),
    "emissive_head": dict(
        name="M_EmissiveHeadlight", metallic=0.0, roughness=0.30,
        emissive="#fff3d6", strength=3.5, base="#fffaf0",
    ),
    "emissive_tail": dict(
        name="M_EmissiveTaillight", metallic=0.0, roughness=0.30,
        emissive="#ff4b3a", strength=3.0, base="#ff7a6a",
    ),
}

MATERIAL_ORDER = [
    "surface", "wood", "metal", "glass",
    "emissive_window", "emissive_warm", "emissive_head", "emissive_tail",
]

# per-face multipliers (top faces catch the sunset a bit more, bottoms less)
FACE_SHADE = {"+Y": 1.06, "-Y": 0.74, "+X": 0.97, "-X": 0.94, "+Z": 0.99, "-Z": 1.0}

# box face definitions: name, unit normal, 4 corners in CCW-from-outside order
FACE_DEFS: List[Tuple[str, Tuple[float, float, float], List[Tuple[int, int, int]]]] = [
    ("+X", (1, 0, 0), [(1, -1, 1), (1, -1, -1), (1, 1, -1), (1, 1, 1)]),
    ("-X", (-1, 0, 0), [(-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)]),
    ("+Y", (0, 1, 0), [(-1, 1, 1), (1, 1, 1), (1, 1, -1), (-1, 1, -1)]),
    ("-Y", (0, -1, 0), [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)]),
    ("+Z", (0, 0, 1), [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]),
    ("-Z", (0, 0, -1), [(1, -1, -1), (-1, -1, -1), (-1, 1, -1), (1, 1, -1)]),
]


def rot_matrix(rx: float = 0.0, ry: float = 0.0, rz: float = 0.0) -> np.ndarray:
    """Euler XYZ in degrees -> 3x3 rotation matrix."""
    ax, ay, az = [math.radians(a) for a in (rx, ry, rz)]
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    mx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]], dtype=np.float64)
    my = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], dtype=np.float64)
    mz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]], dtype=np.float64)
    return mz @ my @ mx


# ---------------------------------------------------------------- builder ----

class _Group:
    def __init__(self) -> None:
        self.pos: List[np.ndarray] = []
        self.nrm: List[np.ndarray] = []
        self.col: List[np.ndarray] = []
        self.idx: List[int] = []
        self.count = 0

    def tri(self, p: Sequence[np.ndarray], uv_free_color: np.ndarray) -> None:
        e1 = p[1] - p[0]
        e2 = p[2] - p[0]
        n = np.cross(e1, e2)
        ln = np.linalg.norm(n)
        if ln < 1e-12:
            raise ValueError("degenerate triangle")
        n = n / ln
        for k in range(3):
            self.pos.append(np.asarray(p[k], dtype=np.float32))
            self.nrm.append(n.astype(np.float32))
            self.col.append(uv_free_color)
        base = self.count
        self.idx.extend([base, base + 1, base + 2])
        self.count += 3


class ModelBuilder:
    def __init__(self, name: str, front: str = "-Z", tile: float = 2.0) -> None:
        self.name = name
        self.front = front
        self.tile = tile
        self.groups: Dict[str, _Group] = {}
        self.tri_count = 0
        self.notes: List[str] = []

    # -- internal ---------------------------------------------------------
    def _g(self, mat: str) -> _Group:
        if mat not in self.groups:
            self.groups[mat] = _Group()
        return self.groups[mat]

    def _tri_oriented(self, mat: str, p: List[np.ndarray], color: np.ndarray, hint: np.ndarray) -> None:
        """Add a triangle, flipping winding so the flat normal points away from `hint`."""
        e1 = p[1] - p[0]
        e2 = p[2] - p[0]
        n = np.cross(e1, e2)
        ln = np.linalg.norm(n)
        if ln < 1e-12:
            raise ValueError(f"degenerate triangle in {self.name}")
        n = n / ln
        centroid = (p[0] + p[1] + p[2]) / 3.0
        if np.dot(n, centroid - hint) < 0:
            p = [p[0], p[2], p[1]]
            n = -n
        g = self._g(mat)
        for k in range(3):
            g.pos.append(np.asarray(p[k], dtype=np.float32))
            g.nrm.append(n.astype(np.float32))
            g.col.append(color)
        base = g.count
        g.idx.extend([base, base + 1, base + 2])
        g.count += 3
        self.tri_count += 1

    # -- primitives -------------------------------------------------------
    def box(
        self,
        center: Sequence[float],
        size: Sequence[float],
        color,
        mat: str = "surface",
        rot: Optional[np.ndarray] = None,
        face_colors: Optional[Dict[str, object]] = None,
        shade: bool = True,
    ) -> None:
        """Axis-aligned (or rotated) box. size = full extents (x, y, z)."""
        c = np.asarray(center, dtype=np.float64)
        h = np.asarray(size, dtype=np.float64) / 2.0
        col = color if isinstance(color, np.ndarray) else rgba(color)
        R = np.eye(3) if rot is None else np.asarray(rot, dtype=np.float64)
        for fname, _normal, corners in FACE_DEFS:
            fcol = col
            if face_colors and fname in face_colors:
                v = face_colors[fname]
                fcol = v if isinstance(v, np.ndarray) else rgba(v)
            if shade and not (face_colors and fname in face_colors):
                fcol = shift(fcol, FACE_SHADE[fname])
            quad = []
            for cx, cy, cz in corners:
                local = np.array([cx * h[0], cy * h[1], cz * h[2]], dtype=np.float64)
                quad.append(R @ local + c)
            self._tri_oriented(mat, [quad[0], quad[1], quad[2]], fcol, c)
            self._tri_oriented(mat, [quad[0], quad[2], quad[3]], fcol, c)

    def plate(self, center: Sequence[float], size: Sequence[float], color, mat: str = "surface", rot=None) -> None:
        self.box(center, size, color, mat=mat, rot=rot, shade=False)

    def sphere(
        self,
        center: Sequence[float],
        radius: float,
        color,
        mat: str = "surface",
        seg: int = 8,
        rings: int = 4,
        scale: Sequence[float] = (1.0, 1.0, 1.0),
    ) -> None:
        c = np.asarray(center, dtype=np.float64)
        sc = np.asarray(scale, dtype=np.float64)
        col = color if isinstance(color, np.ndarray) else rgba(color)

        def pt(theta: float, phi: float) -> np.ndarray:
            return c + np.array([
                math.cos(theta) * math.cos(phi),
                math.sin(theta),
                math.cos(theta) * math.sin(phi),
            ]) * radius * sc

        thetas = [-math.pi / 2 + math.pi * k / rings for k in range(rings + 1)]
        phis = [2 * math.pi * j / seg for j in range(seg + 1)]
        for k in range(rings):
            t0, t1 = thetas[k], thetas[k + 1]
            for j in range(seg):
                p00 = pt(t0, phis[j])
                p01 = pt(t0, phis[j + 1])
                p10 = pt(t1, phis[j])
                p11 = pt(t1, phis[j + 1])
                hint = c
                if k == 0:  # bottom pole ring
                    self._tri_oriented(mat, [p00, p10, p11], _shade_pole(col), hint)
                elif k == rings - 1:  # top pole ring
                    self._tri_oriented(mat, [p00, p10, p01], _shade_pole(col), hint)
                else:
                    self._tri_oriented(mat, [p00, p10, p11], col, hint)
                    self._tri_oriented(mat, [p00, p11, p01], col, hint)

    def cylinder(
        self,
        center: Sequence[float],
        radius: float,
        height: float,
        color,
        mat: str = "surface",
        axis: str = "y",
        seg: int = 12,
        cap_color=None,
    ) -> None:
        c = np.asarray(center, dtype=np.float64)
        col = color if isinstance(color, np.ndarray) else rgba(color)
        ccol = cap_color if cap_color is not None else shift(col, 1.08)
        if not isinstance(ccol, np.ndarray):
            ccol = rgba(ccol)
        ax = {"x": 0, "y": 1, "z": 2}[axis]
        u_ax, v_ax = [(1, 2), (0, 2), (0, 1)][ax]
        half = height / 2.0
        ang = [2 * math.pi * j / seg for j in range(seg)]
        ring: List[Tuple[np.ndarray, np.ndarray]] = []
        for a in ang:
            off = np.zeros(3)
            off[u_ax] = math.cos(a) * radius
            off[v_ax] = math.sin(a) * radius
            up = np.zeros(3)
            up[ax] = half
            ring.append((c + off - up, c + off + up))
        for j in range(seg):
            a0, a1 = ring[j], ring[(j + 1) % seg]
            hint = c
            for quad in ([a0[0], a1[0], a1[1]], [a0[0], a1[1], a0[1]]):
                self._tri_oriented(mat, quad, col, hint)
        # caps
        for sign, hcol in ((1, ccol), (-1, shift(ccol, 0.92))):
            cc = c.copy()
            cc[ax] += sign * half
            hint = cc.copy()
            hint[ax] -= sign * 0.001
            for j in range(seg):
                a0 = ring[j][1 if sign > 0 else 0]
                a1 = ring[(j + 1) % seg][1 if sign > 0 else 0]
                self._tri_oriented(mat, [cc, a0, a1], hcol, hint)

    # -- transforms -------------------------------------------------------
    def _all_vertices(self) -> List[np.ndarray]:
        out: List[np.ndarray] = []
        for g in self.groups.values():
            out.extend(g.pos)
        return out

    def bbox(self) -> Tuple[np.ndarray, np.ndarray]:
        v = np.array(self._all_vertices(), dtype=np.float64)
        return v.min(axis=0), v.max(axis=0)

    def normalize(self, target: Optional[Sequence[float]] = None, floor_y: bool = True) -> Dict[str, list]:
        """Scale so extents match `target` (x, y, z) when given in full metres,
        then centre X/Z on 0 and drop min Y to 0."""
        mins, maxs = self.bbox()
        ext = maxs - mins
        s = np.ones(3)
        if target is not None:
            for i in range(3):
                if target[i]:
                    s[i] = float(target[i]) / ext[i]
        for g in self.groups.values():
            for i, p in enumerate(g.pos):
                g.pos[i] = (p * s).astype(np.float32)
            for i, n in enumerate(g.nrm):
                nn = n / np.maximum(s, 1e-9)
                g.nrm[i] = (nn / np.linalg.norm(nn)).astype(np.float32)
        mins, maxs = self.bbox()
        offset = np.zeros(3, dtype=np.float32)
        offset[0] = -(mins[0] + maxs[0]) / 2.0
        offset[2] = -(mins[2] + maxs[2]) / 2.0
        if floor_y:
            offset[1] = -mins[1]
        for g in self.groups.values():
            for i, p in enumerate(g.pos):
                g.pos[i] = (p + offset).astype(np.float32)
        mins, maxs = self.bbox()
        return {"min": [round(float(x), 4) for x in mins], "max": [round(float(x), 4) for x in maxs],
                "size": [round(float(x), 4) for x in (maxs - mins)], "scale_applied": [round(float(x), 5) for x in s]}

    def mirror_z(self) -> None:
        """Mirror the model across the XY plane (z -> -z, winding + normals fixed).
        Used to turn a -Z-facing design into the +Z front that the yaw=-35 camera sees."""
        for g in self.groups.values():
            for i, p in enumerate(g.pos):
                g.pos[i] = np.array([p[0], p[1], -p[2]], dtype=np.float32)
            for i, n in enumerate(g.nrm):
                g.nrm[i] = np.array([n[0], n[1], -n[2]], dtype=np.float32)
            for t in range(0, len(g.idx), 3):
                g.idx[t + 1], g.idx[t + 2] = g.idx[t + 2], g.idx[t + 1]
        self.front = "+Z"

    # -- GLB --------------------------------------------------------------
    def write_glb(self, path: str, extras: Optional[dict] = None) -> Dict[str, object]:
        buf = bytearray()
        buffer_views: List[dict] = []
        accessors: List[dict] = []
        meshes: List[dict] = []
        nodes: List[dict] = []
        materials: List[dict] = []
        mat_index: Dict[str, int] = {}
        used_ext: List[str] = []

        def add_view(raw: bytes, target: Optional[int] = None) -> int:
            while len(buf) % 4:
                buf.append(0)
            offset = len(buf)
            buf.extend(raw)
            v = {"buffer": 0, "byteOffset": offset, "byteLength": len(raw)}
            if target:
                v["target"] = target
            buffer_views.append(v)
            return len(buffer_views) - 1

        def add_accessor(view: int, comp: int, count: int, typ: str, mn=None, mx=None) -> int:
            a = {"bufferView": view, "componentType": comp, "count": count, "type": typ}
            if mn is not None:
                a["min"] = mn
                a["max"] = mx
            accessors.append(a)
            return len(accessors) - 1

        for key in MATERIAL_ORDER:
            if key not in self.groups or self.groups[key].count == 0:
                continue
            g = self.groups[key]
            pos = np.array(g.pos, dtype=np.float32)
            nrm = np.array(g.nrm, dtype=np.float32)
            col = np.array(g.col, dtype=np.float32)
            idx = np.array(g.idx, dtype=np.uint32)
            pv = add_view(pos.tobytes(), 34962)
            nv = add_view(nrm.tobytes(), 34962)
            cv = add_view(col.tobytes(), 34962)
            iv = add_view(idx.tobytes(), 34963)
            mn = [round(float(x), 4) for x in pos.min(axis=0)]
            mx = [round(float(x), 4) for x in pos.max(axis=0)]
            a_pos = add_accessor(pv, 5126, len(pos), "VEC3", mn, mx)
            a_nrm = add_accessor(nv, 5126, len(nrm), "VEC3")
            a_col = add_accessor(cv, 5126, len(col), "VEC4")
            a_idx = add_accessor(iv, 5125, len(idx), "SCALAR")

            spec = MATERIALS[key]
            mat: dict = {
                "name": spec["name"],
                "pbrMetallicRoughness": {
                    "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
                    "metallicFactor": spec.get("metallic", 0.0),
                    "roughnessFactor": spec.get("roughness", 0.8),
                },
                "doubleSided": False,
            }
            if "emissive" in spec:
                em = rgba(spec["emissive"])
                mat["emissiveFactor"] = [round(float(x), 4) for x in em[:3]]
                mat["extensions"] = {"KHR_materials_emissive_strength": {"emissiveStrength": spec["strength"]}}
                if "KHR_materials_emissive_strength" not in used_ext:
                    used_ext.append("KHR_materials_emissive_strength")
            mat_index[key] = len(materials)
            materials.append(mat)

            meshes.append({
                "name": f"{self.name}_{key}",
                "primitives": [{
                    "attributes": {"POSITION": a_pos, "NORMAL": a_nrm, "COLOR_0": a_col},
                    "indices": a_idx,
                    "material": mat_index[key],
                    "mode": 4,
                }],
            })
            nodes.append({"name": f"{self.name}_{spec['name']}", "mesh": len(meshes) - 1})

        mins, maxs = self.bbox()
        gltf: dict = {
            "asset": {
                "version": "2.0",
                "generator": "reststop-tycoon glb_builder (hand-written glTF 2.0)",
                "copyright": "reststop-tycoon sample assets",
            },
            "scene": 0,
            "scenes": [{"name": self.name, "nodes": [0]}],
            "nodes": [{
                "name": self.name,
                "children": list(range(1, len(nodes) + 1)),
                "extras": extras or {},
            }] + nodes,
            "meshes": meshes,
            "materials": materials,
            "accessors": accessors,
            "bufferViews": buffer_views,
            "buffers": [{"byteLength": len(buf)}],
        }
        if used_ext:
            gltf["extensionsUsed"] = used_ext
        gltf["extras"] = {
            "units": "meters",
            "tile": self.tile,
            "front": self.front,
            "pivot": "bbox centre on X/Z, bbox min Y = 0 (floor)",
            "bbox_min": [round(float(x), 4) for x in mins],
            "bbox_max": [round(float(x), 4) for x in maxs],
            "vertex_colors": "COLOR_0, linear RGBA float32",
            "flat_shading": "per-face normals (no shared vertices)",
        }

        js = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
        while len(js) % 4:
            js += b" "
        while len(buf) % 4:
            buf.append(0)
        total = 12 + 8 + len(js) + 8 + len(buf)
        with open(path, "wb") as fh:
            fh.write(struct.pack("<III", 0x46546C67, 2, total))
            fh.write(struct.pack("<II", len(js), 0x4E4F534A))
            fh.write(js)
            fh.write(struct.pack("<II", len(buf), 0x004E4942))
            fh.write(bytes(buf))
        return {
            "path": path,
            "bytes": total,
            "triangles": sum(g.count // 3 for g in self.groups.values()),
            "vertices": sum(g.count for g in self.groups.values()),
            "materials": [MATERIALS[k]["name"] for k in MATERIAL_ORDER if k in self.groups],
            "bbox_min": [round(float(x), 4) for x in mins],
            "bbox_max": [round(float(x), 4) for x in maxs],
        }


def _shade_pole(col: np.ndarray) -> np.ndarray:
    return shift(col, 1.04)
