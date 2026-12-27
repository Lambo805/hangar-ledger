"""Turns mobiDex scene packages of armor into small models for the on-foot figure. Runs inside Blender (build_armor_models.py starts it):

    blender -b --factory-startup --python armor_convert.py -- <list.json>        [[package folder, out file, item code], ...]

Every suit part in the game uses one skeleton, so each part is posed the same way here and the browser only has to draw them together.
File: "ARM1", header length, header (JSON), vertices of 24 bytes, triangles, then the colour and surface pictures (one square per material).
"""
import gzip, json, re, sys, traceback
from pathlib import Path

import bpy
import numpy as np

TILE = 512
REACH = 2.5              # metres that a stored position of 1 stands for
HEAD, BACK = np.array([0.0, -0.001, 1.706]), np.array([0.0, -0.159, 1.455])      # where helmets and backpacks sit on the skeleton
BODY = (("Left(Arm|Fore|Hand|InHand|Finger|Thumb)", 3), ("Right(Arm|Fore|Hand|InHand|Finger|Thumb)", 4), ("Left(Up|Leg|Foot|Toe|Ankle|Ach|Thigh|Glut)", 5),
        ("Right(Up|Leg|Foot|Toe|Ankle|Ach|Thigh|Glut)", 6), ("Head|Neck1", 1), ("Hips|Spine|Neck|Left|Right", 2))


def turn_y(deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def lower(point, deg):
    m = np.eye(4); m[:3, :3] = turn_y(deg); m[:3, 3] = point - m[:3, :3] @ point
    return m


# the game's rest pose holds the arms out: let them hang (left is -x)
POSE = {"LeftShoulder": lower(np.array([-0.03, -0.02, 1.50]), -6), "LeftArm": lower(np.array([-0.196, -0.021, 1.502]), -32),
        "RightShoulder": lower(np.array([0.03, -0.02, 1.50]), 6), "RightArm": lower(np.array([0.196, -0.021, 1.502]), 32)}


def pixels(src, info, size):
    """A texture as linear numbers, top row first."""
    img = bpy.data.images.load(str(src / info["file"]))
    try:
        if img.size[0] < 1:
            return None
        img.scale(size, size)
        px = np.empty(size * size * 4, np.float32); img.pixels.foreach_get(px)
        px = px.reshape(size, size, 4)[::-1].copy()
        if info["grey"]:
            px[:, :, :3] = px[:, :, :1]
        if info["srgb"]:
            c = px[:, :, :3]; px[:, :, :3] = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        return px
    finally:
        bpy.data.images.remove(img)


def strip(tiles, path):
    """Squares under each other as one JPEG."""
    a = np.concatenate(tiles)[::-1]
    h, w = a.shape[:2]
    img = bpy.data.images.new("strip", w, h, float_buffer=False)
    img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(np.concatenate([np.clip(a, 0, 1), np.ones((h, w, 1))], 2).astype(np.float32).ravel())
    img.file_format = "JPEG"
    img.save(filepath=str(path), quality=88)
    bpy.data.images.remove(img)
    return path.read_bytes()


def convert(src, out, code):
    src, out = Path(src), Path(out)
    doc = json.loads((src / "scene.json").read_text(encoding="utf-8"))
    if doc.get("schema_version") != 2:
        raise ValueError(f"unsupported mobiDex package version {doc.get('schema_version')}")
    blob, nodes, mats = (src / "data.bin").read_bytes(), doc["nodes"], doc["materials"]
    arr = lambda ref, kind, n: np.frombuffer(blob, kind, ref["n"], ref["o"]).reshape(-1, n)
    world, moved, region = [], [], []
    for n in nodes:                                                      # parents come first
        m, up = np.array(n["matrix"], float).reshape(4, 4), n["parent"]
        world.append(m if up is None else world[up] @ m)
        same = up is not None and nodes[up]["name"] == n["name"]
        turn = np.eye(4) if up is None else moved[up]
        moved.append(turn @ POSE[n["name"]] if n["name"] in POSE and not same else turn)
        region.append(next((r for pattern, r in BODY if re.match(pattern, n["name"])), 0 if up is None else region[up]))
    by_name = {n["name"]: i for i, n in reversed(list(enumerate(nodes)))}
    place, whole = np.eye(4), None
    if "HelmetMount1" in by_name:
        place[:3, 3] = HEAD - world[by_name["HelmetMount1"]][:3, 3]; whole = 1
    elif not doc["skins"]:
        whole = 1 if "helmet" in code else 0
        hold = by_name.get("backpack_attach_1_loc")
        place[:3, 3] = HEAD - (0, 0, 0.11) if whole else BACK
        if whole == 0 and hold is not None:
            place = np.array([[-1, 0, 0, BACK[0]], [0, -1, 0, BACK[1]], [0, 0, 1, BACK[2]], [0, 0, 0, 1.0]]) @ np.linalg.inv(world[hold])
    keep = [m["pass"] not in ("decal", "relief", "hidden") and not m["hidden"] for m in mats]
    P, N, T, D, R, F, M = [], [], [], [], [], [], []
    base = 0
    for k, n in enumerate(nodes):
        if n["mesh"] is None or n["hidden"]:
            continue
        mesh = doc["meshes"][n["mesh"]]
        if not mesh["index"]["n"] or not mesh.get("uv0"):
            continue
        f, tm = arr(mesh["index"], "u4", 3).astype(int), arr(mesh["tri_material"], "u4", 1).ravel()
        ok = np.array(keep)[tm]
        p, nr = arr(mesh["position"], "f4", 3).astype(float), arr(mesh["normal"], "f4", 3).astype(float)
        if n["skin"] is not None and mesh.get("joints"):
            skin = doc["skins"][n["skin"]]
            ib = np.array(skin["inverse_bind"], float).reshape(-1, 4, 4)
            jm = np.stack([moved[j] @ world[j] @ ib[i] for i, j in enumerate(skin["joints"])])
            ji, w = np.minimum(arr(mesh["joints"], "u2", 4), len(jm) - 1), arr(mesh["weights"], "f4", 4).astype(float)
            w = w / np.maximum(w.sum(1, keepdims=True), 1e-9)
            m = np.einsum("vj,vjab->vab", w, jm[ji])
            r = np.array([region[j] for j in skin["joints"]])[ji[np.arange(len(ji)), w.argmax(1)]]
        else:
            m, r = np.repeat((place @ world[k])[None], len(p), 0), np.full(len(p), region[k])
        if whole is not None:
            r = np.full(len(p), whole)
        P.append(np.einsum("vab,vb->va", m[:, :3, :3], p) + m[:, :3, 3]); N.append(np.einsum("vab,vb->va", m[:, :3, :3], nr))
        T.append(arr(mesh["uv0"], "f4", 2)); D.append(arr(mesh["uv1"], "f4", 2) if mesh.get("uv1") and mesh["uv1"]["n"] else np.full((len(p), 2), -9999.0)); R.append(r); F.append(f[ok] + base); M.append(tm[ok])
        base += len(p)
    P, N, T, D, R, F, M = (np.concatenate(x) for x in (P, N, T, D, R, F, M))
    if not len(F) or not np.isfinite(P).all():
        raise ValueError("no usable shape")

    # a colour and a surface square for each material: mobiDex's layer blend, with the pattern of the big mask but not the fine fabric grain
    cache = {}

    def tex(i, size=TILE):
        if i is None or not 0 <= i < len(doc["textures"]) or not doc["textures"][i]:
            return None
        if (i, size) not in cache:
            try:
                cache[i, size] = pixels(src, doc["textures"][i], size)
            except RuntimeError:
                cache[i, size] = None
        return cache[i, size]

    def mean(i):
        t = tex(i, 16)
        return np.ones(3) if t is None else t[:, :, :3].mean((0, 1))
    used, colour, surface, kinds = sorted(set(M.tolist())), [], [], {}
    for i in used:
        m, g = mats[i], mats[i]["gpu"]
        gloss = np.full((TILE, TILE), 0.4); shade = shine = 1.0
        if g["family"] in (1, 2) and g["layer_count"] > 0:
            mask = tex(g["tex1"][1]) if g["family"] == 2 else None
            left, shares = np.ones((TILE, TILE)), []
            for a in ((mask[:, :, 0], mask[:, :, 1], mask[:, :, 2]) if mask is not None else (0 if g["family"] == 2 else 1,) * 1 + (0, 0)):
                shares.append(np.clip(a * left, 0, 1)); left = left - shares[-1]
            shares.append(left)
            col, metal, total, gl = np.zeros((TILE, TILE, 3)), np.zeros((TILE, TILE, 3)), np.zeros((TILE, TILE)), np.zeros((TILE, TILE))
            for layer, s in zip(g["layers"][:4], shares):
                if layer["albedo"][3] < -0.5:
                    continue
                col += s[..., None] * np.array(layer["albedo"][:3]) * mean(layer["tex0"][0]); metal += s[..., None] * np.array(layer["spec"][:3])
                gl += s * min(1, layer["spec"][3]); total += s
            total = np.maximum(total, 1e-4); col, metal, gloss = col / total[..., None], metal / total[..., None], gl / total
            hal = tex(g["tex3"][2]) if g["family"] == 2 else None                      # G: soft shadow in the folds, B: how bright metal is
            if hal is not None:
                shade, shine = hal[:, :, 1:2], 0.8 + 0.4 * hal[:, :, 2:3]
        else:
            t = tex(g["tex0"][0])
            col = np.array(g["base"][:3]) * (t[:, :, :3] if t is not None else np.full((TILE, TILE, 3), 0.2 if min(g["base"][:3]) > 0.9 else 1.0))
            metal = np.zeros((TILE, TILE, 3))
        bare = metal.max(2) > 0.12                                                 # bare metal has no colour of its own, so its shine is stored
        col = np.clip(np.where(bare[..., None], metal * shine, col) * shade, 0, 1)
        gloss = np.where(bare, 0.55 + 0.45 * gloss, 0.45 * gloss)                  # the upper half of the gloss range means metal
        colour.append(np.where(col <= 0.0031308, col * 12.92, 1.055 * np.power(np.maximum(col, 1e-9), 1 / 2.4) - 0.055))
        bump = next((t for j in (g["tex1"][3], g["tex0"][1]) if j is not None and 0 <= j < len(doc["textures"]) and doc["textures"][j]
                     and re.search("ddn|normal", doc["textures"][j]["path"], re.I) for t in [tex(j)] if t is not None), None)
        flat = np.full((TILE, TILE, 2), 0.5) if bump is None else bump[:, :, :2]
        surface.append(np.concatenate([flat, gloss[..., None]], 2))
        lit = re.search(r"emissive|glow|light_?bulb|leds?$|lights_m", m["name"], re.I) or (not g["layer_count"] and max(g["emissive"][:3]) > 0.5)
        kinds[i] = 1 if m["pass"] == "transparent" or "glass" in (m["family"] or "").lower() else 2 if lit else 0
    # printed patterns and logos: extra squares, placed by the second set of coordinates; how solid they are goes in the surface square's R
    sheets, on = {}, np.zeros(len(F), int)
    for i in used:
        j = mats[i]["gpu"]["tex3"][1]
        art = tex(j) if mats[i]["gpu"]["layer_count"] else None
        if art is None:
            continue
        d = D[F]
        there = (M == i) & ((d >= -0.001) & (d <= 1.001)).all((1, 2))
        if there.any():
            if j not in sheets:
                sheets[j] = len(colour)
                c = np.clip(art[:, :, :3], 0, 1)
                colour.append(np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 1e-9), 1 / 2.4) - 0.055))
                surface.append(np.repeat(art[:, :, 3:4], 3, 2))
            on[there] = sheets[j]
    D = np.where(D < -9, 0, D)
    v = np.zeros(F.size, np.dtype([("p", "<i2", 3), ("a", "<i2"), ("n", "i1", 4), ("m", "u1", 4), ("t", "<f4", 2), ("d", "<f4", 2)]))
    c = F.ravel()
    v["p"] = np.clip(np.round(P[c] / REACH * 32767), -32767, 32767); v["t"] = T[c]
    v["d"] = np.where(np.repeat(on, 3)[:, None] > 0, D[c], 0); v["m"][:, 3] = np.repeat(on, 3)
    v["n"][:, :3] = np.round(N[c] / np.maximum(np.linalg.norm(N[c], axis=1, keepdims=True), 1e-9) * 127)
    each = np.repeat(M, 3)
    v["m"][:, 0] = np.searchsorted(used, each); v["m"][:, 1] = R[c]; v["m"][:, 2] = np.array([kinds.get(i, 0) for i in range(len(mats))])[each]
    v, index = np.unique(v, return_inverse=True)
    index = index.reshape(-1, 3).astype("<u4")
    tmp = out.with_suffix(".jpg")
    pics = [strip(x, tmp) for x in (colour, surface)]
    tmp.unlink()
    lo, hi = P[c].min(0), P[c].max(0)
    head = json.dumps({"code": code, "verts": len(v), "tris": len(index), "reach": REACH, "tile": TILE, "layers": len(colour), "pics": [len(x) for x in pics],
                       "box": [[round(float(x), 3) for x in y] for y in (lo, hi)]}).encode()
    head += b" " * (-(len(head) + 8) % 16)
    tmp = out.with_suffix(".tmp")
    tmp.write_bytes(gzip.compress(b"ARM1" + len(head).to_bytes(4, "little") + head + v.tobytes() + index.tobytes() + b"".join(pics), 6))
    tmp.replace(out)
    print(f"ARMOR_DONE {code}: {len(index)} triangles, {len(used)} materials, {out.stat().st_size // 1024} KB, box {lo.round(2)} {hi.round(2)}", flush=True)


for job in json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8")):
    try:
        convert(*job)
    except Exception:  # noqa: BLE001 - one bad piece shouldn't stop the rest
        print(f"ARMOR_FAILED {job[2]}: {traceback.format_exc().strip().splitlines()[-1]}", flush=True)
