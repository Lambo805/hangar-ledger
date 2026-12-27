"""Turn one mobiDex scene package into a small model for the 3D ship view.

Runs inside Blender (build_ship_models.py starts it):
    blender -b --factory-startup --python ship_convert.py -- <package dir> <out.ship> <class name>

What it does: poses the landing gear down and up, drops triangles that can't be seen from
outside, simplifies the hull to a triangle budget and writes a gzipped binary (see write()).
"""

import gzip
import json
import math
import re
import sys
from pathlib import Path

import bpy
import gpu
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HULL_TRIS = 130_000   # triangle budgets after hidden parts are removed
GEAR_TRIS = 30_000
VIEW_PX = 2048        # size of each visibility render
VIEWS = 40

src, out_path, class_name = sys.argv[sys.argv.index("--") + 1:][:3]
src = Path(src)
doc = json.loads((src / "scene.json").read_text(encoding="utf-8"))
if doc.get("schema_version") != 2:
    raise SystemExit(f"unsupported mobiDex package version {doc.get('schema_version')}")
blob = (src / "data.bin").read_bytes()
nodes = doc["nodes"]


def arr(ref, dtype, width):
    return np.frombuffer(blob, dtype=dtype, count=ref["n"], offset=ref["o"]).reshape(-1, width)


# ------------------------------------------------------------------ colours
_means = {}


def tex_mean(i):
    if not 0 <= i < len(doc["textures"]):
        return np.ones(3)
    if i not in _means:
        info = doc["textures"][i]
        rgb = np.ones(3)
        if not info:            # mobiDex lists a texture it couldn't read as null (seen on the Shiv)
            _means[i] = rgb
            return rgb
        try:
            img = bpy.data.images.load(str(src / info["file"]))
            img.scale(16, 16)
            px = np.array(img.pixels[:], dtype=np.float32).reshape(-1, 4)[:, :3]
            if info["grey"]:
                px = px[:, [0, 0, 0]]
            if info["srgb"]:
                px = np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4)
            rgb = px.mean(axis=0)
            bpy.data.images.remove(img)
        except (RuntimeError, ValueError):
            pass
        _means[i] = rgb
    return _means[i]


def material_colour(m):
    """Average linear colour, using the same layer blend as mobiDex's own importer."""
    g = m["gpu"]
    f0 = np.array(g["spec"][:3])
    if g["family"] in (1, 2) and g["layer_count"] > 0:
        shares = [1.0, 0.0, 0.0, 0.0]
        if g["family"] == 2:
            cover = tex_mean(g["tex1"][1]) if g["tex1"][1] >= 0 else (1.0, 0.0, 0.0)
            left, shares = 1.0, []
            for a in (*cover, 1.0):
                shares.append(float(a) * left)
                left -= shares[-1]
        col, f0, total = np.zeros(3), np.zeros(3), 0.0
        for layer, s in zip(g["layers"][:4], shares):
            if layer["albedo"][3] < -0.5 or s <= 0:
                continue
            col += s * np.array(layer["albedo"][:3]) * tex_mean(layer["tex0"][0])
            f0 += s * np.array(layer["spec"][:3])
            total += s
        if total > 1e-4:
            col, f0 = col / total, f0 / total
    else:
        col = np.array(g["base"][:3]) * tex_mean(g["tex0"][0])
        if g["tex0"][0] < 0 and col.min() > 0.9:
            col = np.full(3, 0.2)      # untextured effect surfaces would come out pure white
        f0 = np.minimum(f0, 0.08)
    # bare metal has no diffuse colour, so its reflectance stands in for it
    return np.clip(col + np.where(f0 > 0.12, f0 * 0.45, 0), 0, 1)


SKIP_PASSES = {"decal", "relief", "hidden"}
materials = doc["materials"]
keep_mat = np.array([m["pass"] not in SKIP_PASSES and not m["hidden"] for m in materials] or [False])
mat_kind = np.zeros(len(materials), np.uint8)   # 0 paint, 1 glass, 2 light
for i, m in enumerate(materials):
    if m["pass"] == "transparent" or "glass" in (m["family"] or "").lower():
        mat_kind[i] = 1
    elif re.search(r"emissive|glow|light_?bulb", m["name"], re.I) or max(m["gpu"]["emissive"][:3]) > 0.5:
        mat_kind[i] = 2


# ------------------------------------------------------------------ gear poses
def pick_gear_clips():
    """{owner: (clip, first-frame-is-gear-down)} for every part with a gear animation."""
    best = {}
    for c in doc["clips"]:
        name = c["name"].lower()
        about_gear = "gear" in name or (not c["root"] and "gear" in c["owner"].lower())
        if not about_gear or re.search(r"compress|idle|damage|destroy", name):
            continue
        if re.search(r"retract|close|stow", name):
            rank, down_first = 0, True
        elif re.search(r"extend|deploy|open", name):
            rank, down_first = 1, False
        else:
            continue
        if ".caf" in name:
            rank += 2
        key = ("", ) if c["root"] else (c["owner"].lower(), )
        if key not in best or rank < best[key][0]:
            best[key] = (rank, c, down_first)
    return [(c, d) for _, c, d in best.values()]


children = {}
for i, n in enumerate(nodes):
    children.setdefault(n["parent"], []).append(i)


def subtree(root):
    todo, seen = [root], []
    while todo:
        k = todo.pop()
        seen.append(k)
        todo += children.get(k, [])
    return seen


rest = [np.array(n["matrix"], np.float64).reshape(4, 4) for n in nodes]
local = {"down": list(rest), "up": list(rest)}
animated = set()
for clip, down_first in pick_gear_clips():
    if clip["root"]:
        scope = range(len(nodes))
    else:
        roots = [i for i, n in enumerate(nodes) if n["name"].lower() == clip["owner"].lower()]
        scope = {k for r in roots for k in subtree(r)}
    names = {}
    for k in scope:
        names.setdefault(nodes[k]["name"].lower(), []).append(k)
    for t in clip["tracks"]:
        for k in names.get(t["bone"].lower(), []):
            for pose, at in (("down", 0 if down_first else -1), ("up", -1 if down_first else 0)):
                loc, rot, sca = Matrix(rest[k].tolist()).decompose()
                if t.get("translation"):
                    loc = Vector(t["translation"]["values"][at])
                if t.get("rotation"):
                    rot = Quaternion(t["rotation"]["values"][at])
                local[pose][k] = np.array(Matrix.LocRotScale(loc, rot, sca))
            animated.add(k)


def worlds(mats):
    w = [None] * len(nodes)
    for i, n in enumerate(nodes):     # parents come first
        w[i] = mats[i] if n["parent"] is None else w[n["parent"]] @ mats[i]
    return w


world = {p: worlds(local[p]) for p in local}
world_rest = worlds(rest)


def own_joint(k, j):
    """mobiDex can tie a left gear leg to the same-named bone of the right one. That is invisible at
    rest but tears the part once the gear moves, so use the bone inside the mesh's own assembly."""
    a = k
    while a is not None and not nodes[a]["name"].lower().endswith(".cdf"):
        a = nodes[a]["parent"]
    if a is None or nodes[j]["id"].startswith(nodes[a]["id"] + "/"):
        return j
    return next((i for i in subtree(a) if nodes[i]["name"] == nodes[j]["name"]), j)


def posed(k, pose):
    """World positions and normals of node k's mesh."""
    n, mesh = nodes[k], doc["meshes"][nodes[k]["mesh"]]
    p, nr = arr(mesh["position"], "f4", 3).astype("f8"), arr(mesh["normal"], "f4", 3).astype("f8")
    if n["skin"] is None or "joints" not in mesh:
        m = world[pose][k]
        nm = np.linalg.inv(m[:3, :3]).T if abs(np.linalg.det(m[:3, :3])) > 1e-12 else m[:3, :3]
        return p @ m[:3, :3].T + m[:3, 3], nr @ nm.T
    skin = doc["skins"][n["skin"]]
    ib = np.array(skin["inverse_bind"], np.float64).reshape(-1, 4, 4)
    jm = []
    for i, j in enumerate(skin["joints"]):
        own = own_joint(k, j)
        jm.append(world[pose][own] @ np.linalg.pinv(world_rest[own]) @ world_rest[j] @ ib[i])
    jm = np.stack(jm)
    ji, w = arr(mesh["joints"], "u2", 4), arr(mesh["weights"], "f4", 4).astype("f8")
    w = w / np.maximum(w.sum(1, keepdims=True), 1e-9)
    m = np.einsum("vj,vjab->vab", w, jm[np.minimum(ji, len(jm) - 1)])
    return np.einsum("vab,vb->va", m[:, :3, :3], p) + m[:, :3, 3], np.einsum("vab,vb->va", m[:, :3, :3], nr)


# ------------------------------------------------------------------ gather
P, U, N, F, M, G = [], [], [], [], [], []
base = 0
for k, n in enumerate(nodes):
    if n["mesh"] is None or n["hidden"]:
        continue
    mesh = doc["meshes"][n["mesh"]]
    if not mesh["index"]["n"]:
        continue
    f, tm = arr(mesh["index"], "u4", 3).astype("i8"), arr(mesh["tri_material"], "u4", 1).ravel()
    ok = keep_mat[tm]
    if not ok.any():
        continue
    pd, nd = posed(k, "down")
    pu, _ = posed(k, "up")
    if not (np.isfinite(pd).all() and np.isfinite(pu).all()):
        continue
    moves = bool(animated) and float(np.abs(pd - pu).max()) > 0.01
    if world["down"][k][0:3, 0:3].any() and np.linalg.det(world["down"][k][:3, :3]) < 0:
        f = f[:, ::-1]
    P.append(pd); U.append(pu); N.append(nd)
    F.append(f[ok] + base); M.append(tm[ok]); G.append(np.full(int(ok.sum()), moves))
    base += len(pd)
P, U, N = np.concatenate(P), np.concatenate(U), np.concatenate(N)
F, M, G = np.concatenate(F), np.concatenate(M), np.concatenate(G)
total_tris = len(F)


# ------------------------------------------------------------------ visibility
def visible(pos, tris, glass):
    """Mask of the triangles seen from outside, from VIEWS directions. Glass doesn't hide what's behind it."""
    shader_info = gpu.types.GPUShaderCreateInfo()
    shader_info.push_constant("MAT4", "mvp")
    shader_info.vertex_in(0, "VEC3", "pos")
    shader_info.vertex_in(1, "VEC4", "id")
    face = gpu.types.GPUStageInterfaceInfo("face_iface")
    face.flat("VEC4", "vid")
    shader_info.vertex_out(face)
    shader_info.fragment_out(0, "VEC4", "col")
    shader_info.vertex_source("void main(){ vid=id; gl_Position=mvp*vec4(pos,1.0); }")
    shader_info.fragment_source("void main(){ col=vid; }")
    shader = gpu.shader.create_from_info(shader_info)
    lo, hi = pos[tris].min((0, 1)), pos[tris].max((0, 1))
    c, r = (lo + hi) / 2, float(np.linalg.norm(hi - lo)) / 2 * 1.01
    seen = np.zeros(len(tris), bool)
    batches = []
    for mask in (~glass, np.ones(len(tris), bool)):
        ids = np.nonzero(mask)[0]
        if not len(ids):
            continue
        fmt = gpu.types.GPUVertFormat()
        fmt.attr_add(id="pos", comp_type="F32", len=3, fetch_mode="FLOAT")
        fmt.attr_add(id="id", comp_type="F32", len=4, fetch_mode="FLOAT")
        vb = gpu.types.GPUVertBuf(fmt, len(ids) * 3)
        vb.attr_fill("pos", ((pos[tris[ids]].reshape(-1, 3) - c) / r).astype("f4"))
        q = np.repeat(ids + 1, 3)
        vb.attr_fill("id", np.stack([q & 255, (q >> 8) & 255, (q >> 16) & 255, np.full(len(q), 255)], 1).astype("f4") / 255.0)
        batches.append(gpu.types.GPUBatch(type="TRIS", buf=vb))
    off = gpu.types.GPUOffScreen(VIEW_PX, VIEW_PX, format="RGBA8")
    with off.bind():
        fb = gpu.state.active_framebuffer_get()
        gpu.state.depth_test_set("LESS")
        gpu.state.depth_mask_set(True)
        gpu.state.face_culling_set("NONE")
        gpu.state.blend_set("NONE")
        for i in range(VIEWS):            # evenly spread directions (Fibonacci sphere)
            z = 1 - 2 * (i + 0.5) / VIEWS
            a = i * math.pi * (3 - math.sqrt(5))
            s = math.sqrt(1 - z * z)
            view = Vector((s * math.cos(a), s * math.sin(a), z)).to_track_quat("Z", "Y").to_matrix().to_4x4().inverted()
            proj = Matrix(((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, -0.98, 0), (0, 0, 0, 1)))
            for b in batches:
                fb.clear(color=(0, 0, 0, 0), depth=1.0)
                shader.bind()
                shader.uniform_float("mvp", proj @ view)
                b.draw(shader)
                buf = fb.read_color(0, 0, VIEW_PX, VIEW_PX, 4, 0, "UBYTE")
                buf.dimensions = VIEW_PX * VIEW_PX * 4
                px = np.frombuffer(buf, dtype=np.uint8).reshape(-1, 4).astype(np.uint32)
                v = px[:, 0] | (px[:, 1] << 8) | (px[:, 2] << 16)
                hit = np.flatnonzero(np.bincount(v, minlength=len(tris) + 1)[1:len(tris) + 1])
                seen[hit] = True
    off.free()
    return seen


gpu.init()
glass_tri = mat_kind[M] == 1
seen = visible(P, F, glass_tri)
if G.any():
    seen |= visible(U, F, glass_tri)
# keep small neighbours of visible triangles, so thin strips don't leave pinholes
touched = np.zeros(len(P), bool)
touched[F[seen]] = True
area = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1) / 2
size = float(np.linalg.norm(np.ptp(P[F[seen]].reshape(-1, 3), axis=0)))
seen |= touched[F].all(1) & (area < (size * 0.002) ** 2)
F, M, G = F[seen], M[seen], G[seen]
visible_tris = len(F)


# ------------------------------------------------------------------ simplify
def simplify(tris, mats, budget):
    """Decimate with Blender; returns per-corner position, normal and per-triangle material."""
    if not len(tris):
        return np.zeros((0, 3, 3)), np.zeros((0, 3, 3)), np.zeros(0, int)
    # weld by position so the surface is connected
    pts, inv = np.unique(np.round(P[tris].reshape(-1, 3) / 0.0005).astype("i8"), axis=0, return_inverse=True)
    f = inv.reshape(-1, 3)
    good = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    f, mats = f[good], mats[good]
    me = bpy.data.meshes.new("m")
    me.vertices.add(len(pts)); me.vertices.foreach_set("co", (pts * 0.0005).astype("f4").ravel())
    me.loops.add(len(f) * 3); me.loops.foreach_set("vertex_index", f.astype("i4").ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, len(f) * 3, 3, dtype="i4"))
    at = me.attributes.new("mat", "INT", "FACE"); at.data.foreach_set("value", mats.astype("i4"))
    me.update(calc_edges=True)
    ob = bpy.data.objects.new("m", me)
    bpy.context.scene.collection.objects.link(ob)
    if len(f) > budget:
        d = ob.modifiers.new("d", "DECIMATE"); d.ratio = budget / len(f); d.use_collapse_triangulate = True
    me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me2.polygons.foreach_set("use_smooth", np.ones(len(me2.polygons), bool))
    me2.set_sharp_from_angle(angle=math.radians(35))
    me2.calc_loop_triangles()
    nt = len(me2.loop_triangles)
    vi, li, pi = np.empty(nt * 3, "i4"), np.empty(nt * 3, "i4"), np.empty(nt, "i4")
    me2.loop_triangles.foreach_get("vertices", vi); me2.loop_triangles.foreach_get("loops", li)
    me2.loop_triangles.foreach_get("polygon_index", pi)
    co = np.empty(len(me2.vertices) * 3, "f4"); me2.vertices.foreach_get("co", co)
    nr = np.empty(len(me2.loops) * 3, "f4"); me2.corner_normals.foreach_get("vector", nr)
    mm = np.empty(len(me2.polygons), "i4"); me2.attributes["mat"].data.foreach_get("value", mm)
    return co.reshape(-1, 3)[vi].reshape(-1, 3, 3), nr.reshape(-1, 3)[li].reshape(-1, 3, 3), mm[pi]


hull_p, hull_n, hull_m = simplify(F[~G], M[~G], HULL_TRIS)
gf, gm = F[G], M[G]
if len(gf) > GEAR_TRIS:            # moving parts keep their exact shape in both poses: keep the largest pieces
    a = np.linalg.norm(np.cross(P[gf[:, 1]] - P[gf[:, 0]], P[gf[:, 2]] - P[gf[:, 0]]), axis=1)
    sel = np.sort(np.argsort(-a)[:GEAR_TRIS]); gf, gm = gf[sel], gm[sel]
unit = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)

# ------------------------------------------------------------------ write
pos = np.concatenate([hull_p.reshape(-1, 3), P[gf].reshape(-1, 3)])
up = np.concatenate([hull_p.reshape(-1, 3), U[gf].reshape(-1, 3)])
nor = np.concatenate([hull_n.reshape(-1, 3), unit[gf].reshape(-1, 3)])
mat = np.concatenate([np.repeat(hull_m, 3), np.repeat(gm, 3)]).astype(int)
# size and centre come from the flying ship (gear up), which is what the shield wraps
lo, hi = up.min(0), up.max(0)
centre, scale = (lo + hi) / 2, float((hi - lo).max()) / 2
lim = 1.25                          # room for lowered gear outside the flying ship's box


def q16(v):
    return np.clip(np.round((v - centre) / (scale * lim) * 32767), -32767, 32767).astype("<i2")


cols = {}
for i in np.unique(mat):
    c = material_colour(materials[i])
    s = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 1e-9), 1 / 2.4) - 0.055)
    cols[i] = [*(np.clip(s, 0, 1) * 255).astype(int), int(mat_kind[i])]
colour = np.array([cols[i] for i in mat], np.uint8)

verts = np.zeros(len(pos), np.dtype([("p", "<i2", 3), ("a", "<i2"), ("u", "<i2", 3), ("b", "<i2"), ("n", "i1", 4), ("c", "u1", 4)]))
verts["p"], verts["u"], verts["c"] = q16(pos), q16(up), colour
verts["n"][:, :3] = np.clip(np.round(nor * 127), -127, 127)
verts, index = np.unique(verts, return_inverse=True)
index = index.reshape(-1, 3)
index = index[np.argsort(index.min(1), kind="stable")].astype("<u4")

head = json.dumps({
    "class": class_name, "verts": len(verts), "tris": len(index), "scale": lim,
    "half": [round(float(v), 4) for v in (hi - lo) / 2 / scale],       # x right, y forward, z up; longest = 1
    "metres": [round(float(v), 2) for v in hi - lo],
    "gear": bool(len(gf)),
}).encode()
head += b" " * (-(len(head) + 8) % 16)
data = b"SHP1" + len(head).to_bytes(4, "little") + head + verts.tobytes() + index.tobytes()
tmp = Path(out_path).with_suffix(".tmp")
tmp.write_bytes(gzip.compress(data, 6))
tmp.replace(out_path)
print(f"SHIP_DONE {class_name}: {total_tris} -> visible {visible_tris} -> {len(index)} tris "
      f"({len(gf)} gear), {len(data) / 1e6:.1f} MB, gz {Path(out_path).stat().st_size / 1e6:.1f} MB", flush=True)
