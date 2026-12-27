"""Write standard .glb copies of the ship models, for other local apps (three.js, model-viewer, Blender...).

build_ship_models.py runs this inside Blender (it only needs Blender's numpy):
    blender -b --factory-startup --python ship_glb.py -- <ships dir> <output dir>

Each file: real size in metres, Y up, nose towards +Z, gear up. Morph target "gear_down" (0..1) lowers the gear.
Needs a loader with KHR_mesh_quantization, which three.js and model-viewer have built in.
"""

import gzip
import json
import sys
from pathlib import Path

import numpy as np

src, out = (Path(a) for a in sys.argv[sys.argv.index("--") + 1:][:2])
out.mkdir(parents=True, exist_ok=True)
KINDS = [
    {"name": "hull", "pbrMetallicRoughness": {"metallicFactor": 0.1, "roughnessFactor": 0.6}, "doubleSided": True},
    {"name": "glass", "pbrMetallicRoughness": {"baseColorFactor": [0.1, 0.16, 0.2, 1], "metallicFactor": 0.2, "roughnessFactor": 0.1}, "doubleSided": True},
    {"name": "lights", "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 0.5}, "emissiveFactor": [0.35, 0.35, 0.35], "doubleSided": True},
]


def convert(path: Path, dest: Path) -> dict:
    d = gzip.decompress(path.read_bytes())
    hl = int.from_bytes(d[4:8], "little")
    h = json.loads(d[8:8 + hl])
    nv, nt = h["verts"], h["tris"]
    v = np.frombuffer(d, np.dtype([("p", "<i2", 3), ("a", "<i2"), ("u", "<i2", 3), ("b", "<i2"), ("n", "i1", 4), ("c", "u1", 4)]), nv, 8 + hl)
    idx = np.frombuffer(d, "<u4", nt * 3, 8 + hl + nv * 24).reshape(-1, 3)
    kind = np.minimum(v["c"][:, 3], 2)

    def pad4(a, fill=0):
        return np.concatenate([a, np.full((len(a), 1), fill, a.dtype)], 1)

    up = v["u"]
    delta = np.clip(v["p"].astype("i4") - up, -32767, 32767).astype("<i2")
    nr = v["n"][:, :3].astype("f4")
    nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-6)
    s = v["c"][:, :3] / 255.0                       # stored sRGB; glTF vertex colours are linear
    lin = np.where(s <= 0.04045, s / 12.92, ((s + 0.055) / 1.055) ** 2.4)
    lin[kind == 1] = 1.0                            # glass takes its colour from the material
    bin_, views, acc = b"", [], []

    def add(a, target, count, ctype, kind_, stride=None, norm=False, minmax=None):
        nonlocal bin_
        view = {"buffer": 0, "byteOffset": len(bin_), "byteLength": a.nbytes, "target": target}
        if stride:
            view["byteStride"] = stride
        views.append(view)
        bin_ += a.tobytes()
        bin_ += b"\0" * (-len(bin_) % 4)
        e = {"bufferView": len(views) - 1, "componentType": ctype, "count": count, "type": kind_}
        if norm:
            e["normalized"] = True
        if minmax is not None:
            e["min"], e["max"] = minmax.min(0).tolist(), minmax.max(0).tolist()
        acc.append(e)
        return len(acc) - 1

    attrs = {"POSITION": add(pad4(up), 34962, nv, 5122, "VEC3", 8, True, up),
             "NORMAL": add(pad4(np.round(nr * 127).astype("i1")), 34962, nv, 5120, "VEC3", 4, True),
             "COLOR_0": add(pad4(np.round(lin * 65535).astype("<u2"), 65535), 34962, nv, 5123, "VEC4", 8, True)}
    target = {"POSITION": add(pad4(delta), 34962, nv, 5122, "VEC3", 8, True, delta)} if h["gear"] else None
    prims, tri_kind = [], kind[idx[:, 0]]
    for k in range(3):
        f = idx[tri_kind == k]
        if len(f):
            p = {"attributes": attrs, "indices": add(f.astype("<u4").ravel(), 34963, len(f) * 3, 5125, "SCALAR"), "material": k}
            if target:
                p["targets"] = [target]
            prims.append(p)
    mesh = {"name": h["class"], "primitives": prims}
    if target:
        mesh |= {"weights": [0], "extras": {"targetNames": ["gear_down"]}}
    size = h["scale"] * max(h["metres"]) / 2
    doc = {
        "asset": {"version": "2.0", "generator": "Hangar Ledger ship_glb.py",
                  "copyright": "Model (c) Cloud Imperium Games. Made from the player's own game files for personal use. Not for redistribution."},
        "extensionsUsed": ["KHR_mesh_quantization"], "extensionsRequired": ["KHR_mesh_quantization"],
        "scene": 0, "scenes": [{"nodes": [0]}],
        # model space is x right, y forward, z up; a half turn about (0,1,1) makes it glTF's Y up, +Z forward
        "nodes": [{"name": h["class"], "mesh": 0, "scale": [size] * 3, "rotation": [0, 0.7071067811865476, 0.7071067811865476, 0]}],
        "meshes": [mesh], "materials": KINDS, "accessors": acc, "bufferViews": views, "buffers": [{"byteLength": len(bin_)}]}
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    total = 28 + len(js) + len(bin_)
    tmp = dest.with_suffix(".tmp")
    tmp.write_bytes(b"glTF" + (2).to_bytes(4, "little") + total.to_bytes(4, "little") + len(js).to_bytes(4, "little") + b"JSON" + js
                    + len(bin_).to_bytes(4, "little") + b"BIN\0" + bin_)
    tmp.replace(dest)
    return h


try:
    catalog = json.loads((src / "catalog.json").read_text(encoding="utf-8"))
except (OSError, ValueError):
    catalog = {}
ships, made = [], 0
for f in sorted(src.glob("*.ship")):
    dest = out / f"{f.stem}.glb"
    if not dest.exists() or dest.stat().st_mtime < f.stat().st_mtime:
        convert(f, dest)
        made += 1
    with gzip.open(f) as z:
        z.read(4)
        h = json.loads(z.read(int.from_bytes(z.read(4), "little")))
    info = catalog.get(f.stem, {})
    ships.append({"class": f.stem, "name": info.get("name", f.stem.replace("_", " ")), "manufacturer": info.get("manufacturer", ""),
                  "role": info.get("role", ""), "kind": info.get("kind", ""), "file": dest.name, "bytes": dest.stat().st_size,
                  "width_m": h["metres"][0], "length_m": h["metres"][1], "height_m": h["metres"][2], "gear": h["gear"]})
(out / "index.json").write_text(json.dumps({"version": 1, "ships": ships}, indent=1, ensure_ascii=False), encoding="utf-8")
print(f"GLB_DONE {made} written, {len(ships)} in index", flush=True)
