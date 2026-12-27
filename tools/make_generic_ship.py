"""Draws the app's own spaceship, src/web/generic-ship.bin: the demo ship, and the stand-in for ships without a 3D model.

It is an original design made only of the numbers below. Nothing in it comes from a game, so unlike the models from
build_ship_models.py it may be shared. Run: python tools/make_generic_ship.py
"""
import gzip, json, math, struct
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "src" / "web" / "generic-ship.bin"
HULL, BELLY, TRIM, DARK, METAL = (176, 186, 196), (92, 104, 118), (38, 150, 178), (44, 52, 62), (120, 130, 142)
GLASS, GLOW = (20, 40, 56, 1), (150, 225, 255, 2)       # the fourth number: 0 paint, 1 glass, 2 light
faces = []                                              # (part, colour, three corners flying, three corners landed)
part = 0


def tri(colour, a, b, c, down=None):
    faces.append((part, (*colour, 0)[:4], (a, b, c), down or (a, b, c)))


def quad(colour, a, b, c, d):
    tri(colour, a, b, c)
    tri(colour, a, c, d)


def new_part():
    global part
    part += 1


def smooth(keys, y):
    """The row for y, eased between the given rows (each starts with its own y, falling)."""
    for a, b in zip(keys, keys[1:]):
        if a[0] >= y >= b[0]:
            t = (a[0] - y) / (a[0] - b[0])
            t = t * t * (3 - 2 * t) * 0.5 + t * 0.5
            return [p + (q - p) * t for p, q in zip(a, b)]
    return list(keys[-1] if y < keys[-1][0] else keys[0])


def tube(keys, paint, step=0.1, around=40, power=2.5, x0=0.0):
    """A hull through rows of (y, half width, height above, depth below, middle z)."""
    new_part()
    ys = [keys[0][0] - i * step for i in range(int(round((keys[0][0] - keys[-1][0]) / step)) + 1)]
    rings = []
    for y in ys:
        _, w, up, down, z = smooth(keys, y)
        ring = []
        for i in range(around):
            a = 2 * math.pi * i / around
            c, s = math.cos(a), math.sin(a)
            ring.append((x0 + w * math.copysign(abs(c) ** (2 / power), c), y, z + (up if s > 0 else down) * math.copysign(abs(s) ** (2 / power), s)))
        rings.append(ring)
    for r, (one, two) in enumerate(zip(rings, rings[1:])):
        for i in range(around):
            j = (i + 1) % around
            quad(paint((ys[r] + ys[r + 1]) / 2, math.sin(2 * math.pi * (i + 0.5) / around)), one[i], one[j], two[j], two[i])
    for ring, y in ((rings[0], ys[0]), (rings[-1], ys[-1])):
        mid = tuple(sum(p[k] for p in ring) / around for k in range(3))
        for i in range(around):
            tri(paint(y, 0), mid, ring[i], ring[(i + 1) % around])


def blade(root, tip, paint, steps=16):
    """A wing or fin. root and tip: (middle front point, middle back point, half thickness, direction of the thickness)."""
    new_part()
    shape = [(0, 0), (0.12, 0.7), (0.35, 1), (0.7, 0.62), (1, 0.06), (1, -0.06), (0.7, -0.62), (0.35, -1), (0.12, -0.7)]

    def ring(t):
        front, back = ([p + (q - p) * t for p, q in zip(root[k], tip[k])] for k in (0, 1))
        thick = root[2] + (tip[2] - root[2]) * t
        return [tuple(front[k] + (back[k] - front[k]) * u + root[3][k] * thick * v for k in range(3)) for u, v in shape]
    rings = [ring(i / steps) for i in range(steps + 1)]
    for r, (one, two) in enumerate(zip(rings, rings[1:])):
        for i in range(len(shape)):
            j = (i + 1) % len(shape)
            quad(paint((r + 0.5) / steps, i), one[i], one[j], two[j], two[i])
    for i in range(1, len(shape) - 1):
        tri(paint(1, i), rings[-1][0], rings[-1][i], rings[-1][i + 1])


def box(colour, lo, hi, lift):
    """Part of the landing gear: drawn where it stands, and folded up by `lift` in flight."""
    new_part()
    p = [(x, y, z) for z in (lo[2], hi[2]) for y in (lo[1], hi[1]) for x in (lo[0], hi[0])]
    top = lift + hi[2]
    fold = [(x, y, top + (z - hi[2]) * 0.15) for x, y, z in p]
    for a, b, c, d in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)):
        for t in ((a, b, c), (a, c, d)):
            tri(colour, *(fold[i] for i in t), down=tuple(p[i] for i in t))


def build():
    # body: a plain rounded hull, light above and dark below, with one coloured band
    tube([(5.0, 0.10, 0.07, 0.07, -0.12), (4.4, 0.48, 0.30, 0.26, -0.08), (3.0, 0.92, 0.66, 0.50, 0.0), (1.0, 1.20, 0.92, 0.66, 0.05),
          (-1.4, 1.22, 0.94, 0.68, 0.06), (-3.2, 0.95, 0.74, 0.52, 0.12), (-4.0, 0.72, 0.54, 0.36, 0.16)],
         lambda y, s: DARK if y < -3.85 else TRIM if -0.75 < y < -0.35 and s > -0.3 else DARK if -0.95 < y < -0.75 and s > -0.3
         else BELLY if s < -0.3 else HULL)
    # cockpit window
    tube([(3.75, 0.10, 0.05, 0.10, 0.50), (3.3, 0.46, 0.34, 0.20, 0.55), (2.3, 0.66, 0.54, 0.20, 0.66), (1.3, 0.58, 0.44, 0.20, 0.76), (0.6, 0.20, 0.10, 0.10, 0.86)],
         lambda y, s: DARK if 1.95 < y < 2.05 or y < 1.0 else GLASS, around=28, power=2.1)
    for side in (-1, 1):
        # wing, with a coloured tip
        blade(((side * 0.9, 0.9, -0.05), (side * 0.9, -2.9, -0.05), 0.20, (0, 0, 1)), ((side * 4.1, -1.5, -0.35), (side * 4.1, -2.9, -0.35), 0.06, (0, 0, 1)),
              lambda t, i: TRIM if t > 0.86 else DARK if i in (3, 4, 5) else HULL if i < 4 else BELLY)
        # engine on the wing, its intake and its light
        tube([(0.75, 0.40, 0.40, 0.40, 0.02), (0.3, 0.50, 0.50, 0.50, 0.02), (-1.6, 0.56, 0.56, 0.56, 0.04), (-3.4, 0.46, 0.46, 0.46, 0.06), (-4.1, 0.38, 0.38, 0.38, 0.06)],
             lambda y, s: DARK if y > 0.6 else METAL if y < -3.4 else TRIM if -2.0 < y < -1.8 else BELLY if s < -0.45 else HULL, around=28, power=2.0, x0=side * 2.0)
        tube([(-4.05, 0.28, 0.28, 0.28, 0.06), (-4.16, 0.27, 0.27, 0.27, 0.06)], lambda y, s: GLOW, step=0.11, around=24, power=2.0, x0=side * 2.0)
        # tail fin, leaning outward
        blade(((side * 0.55, -2.0, 0.62), (side * 0.55, -3.8, 0.55), 0.10, (0.86, 0, -side * 0.5)), ((side * 1.35, -3.2, 2.0), (side * 1.35, -4.2, 2.0), 0.04, (0.86, 0, -side * 0.5)),
              lambda t, i: TRIM if t > 0.8 else HULL)
        # main landing gear
        box(METAL, (side * 2.0 - 0.09, -1.75, -1.25), (side * 2.0 + 0.09, -1.45, -0.3), 0.25)
        box(DARK, (side * 2.0 - 0.24, -2.1, -1.38), (side * 2.0 + 0.24, -1.1, -1.25), 1.2)
    box(METAL, (-0.09, 2.75, -1.25), (0.09, 3.0, -0.3), 0.25)
    box(DARK, (-0.22, 2.45, -1.38), (0.22, 3.3, -1.25), 1.2)


def normal(a, b, c):
    u, v = [q - p for p, q in zip(a, b)], [q - p for p, q in zip(a, c)]
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    return n, math.hypot(*n)


def write():
    build()
    flying = [p for f in faces for p in f[2]]
    lo, hi = ([m(p[k] for p in flying) for k in range(3)] for m in (min, max))
    mid, size = [(a + b) / 2 for a, b in zip(lo, hi)], max(b - a for a, b in zip(lo, hi)) / 2
    put = lambda p: tuple((v - m) / size for v, m in zip(p, mid))
    reach = max(abs(v) for f in faces for p in (*f[2], *f[3]) for v in put(p))
    whole = lambda p: tuple(round(v / reach * 32767) for v in put(p))
    near, sizes = {}, []                                # soft shading between faces of a part that meet at a shallow angle
    for i, (which, _, up, down) in enumerate(faces):
        n, long = normal(*down)
        sizes.append((n, long))
        for p in down:
            if long > 1e-9:
                near.setdefault((which, whole(p)), []).append(i)
    verts, index, seen = [], [], {}
    for (which, colour, up, down), (n, long) in zip(faces, sizes):
        if long <= 1e-9:
            continue
        for u, d in zip(up, down):
            total = [0.0, 0.0, 0.0]
            for other in near[which, whole(d)]:
                m, ml = sizes[other]
                dot = sum(a * b for a, b in zip(n, m)) / (long * ml)
                if dot > 0.8:
                    total = [t + v for t, v in zip(total, m)]
            size_n = math.hypot(*total)
            row = struct.pack("<4h4h4b4B", *whole(d), 0, *whole(u), 0, *(round(v / size_n * 127) for v in total), 0, *colour)
            if row not in seen:
                seen[row] = len(verts)
                verts.append(row)
            index.append(seen[row])
    head = json.dumps({"class": "generic", "verts": len(verts), "tris": len(index) // 3, "scale": reach,
                       "half": [round((b - a) / 2 / size, 4) for a, b in zip(lo, hi)]}).encode()
    head += b" " * (-(len(head) + 8) % 16)
    data = b"SHP1" + len(head).to_bytes(4, "little") + head + b"".join(verts) + struct.pack(f"<{len(index)}I", *index)
    OUT.write_bytes(gzip.compress(data, 9, mtime=0))
    print(f"{OUT.name}: {len(index) // 3} triangles, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    write()
