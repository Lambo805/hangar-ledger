"""Draws the app's own body figure and plain light, medium and heavy armor: src/web/generic-figure.bin.

An original design made only of the numbers below, with nothing from a game, so it may be shared. It has the same height and stance as
the real armor models from build_armor_models.py, which are drawn over it where they exist. Run: python tools/make_generic_figure.py
"""
import gzip, json, math, struct
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "src" / "web" / "generic-figure.bin"
COLOURS = [(150, 164, 178), (46, 54, 64), (172, 182, 192), (38, 150, 178), (28, 34, 42), (20, 40, 56)]
SKIN, SUIT, PLATE, TRIM, DARK, GLASS = range(6)
HEAD, TORSO, LARM, RARM, LLEG, RLEG = 1, 2, 3, 4, 5, 6
REACH = 2.5
parts, tris = {}, []            # name -> [first, count]; (region, layer, kind, three corners, three normals)


def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def unit(a):
    n = math.hypot(*a) or 1
    return tuple(x / n for x in a)


def part(name, draw):
    start = len(tris)
    draw()
    if name in parts:
        raise ValueError(name)
    parts[name] = [start * 3, (len(tris) - start) * 3]


def loft(rows, region, paint, around=28, power=2.2, fine=5, side=(1, 0, 0)):
    """A smooth body through rows of (centre, half width, half depth). paint(t) gives the layer, t running 0 to 1 along it."""
    cut = []
    for k in range(len(rows) - 1):
        p = [rows[max(0, min(len(rows) - 1, k + j))] for j in (-1, 0, 1, 2)]
        for i in range(fine + (k == len(rows) - 2)):
            t = i / fine
            f = lambda a, b, c, d: 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
            cut.append((tuple(f(*(q[0][n] for q in p)) for n in range(3)), max(0.002, f(*(q[1] for q in p))), max(0.002, f(*(q[2] for q in p)))))
    rings = []
    for k, (c, w, d) in enumerate(cut):
        along = unit(sub(cut[min(k + 1, len(cut) - 1)][0], cut[max(k - 1, 0)][0]))
        deep = unit(cross(along, side)); wide = unit(cross(deep, along))
        ring = []
        for i in range(around):
            a = 2 * math.pi * i / around; x, y = math.cos(a), math.sin(a)
            x, y = math.copysign(abs(x) ** (2 / power), x) * w, math.copysign(abs(y) ** (2 / power), y) * d
            ring.append(tuple(c[n] + wide[n] * x + deep[n] * y for n in range(3)))
        rings.append(ring)
    n = len(rings)

    def normal(k, i):
        a, b = rings[max(k - 1, 0)][i % around], rings[min(k + 1, n - 1)][i % around]
        v = unit(cross(sub(rings[k][(i + 1) % around], rings[k][i - 1]), sub(b, a)))
        out = sub(rings[k][i % around], cut[k][0])
        return v if sum(p * q for p, q in zip(v, out)) >= 0 else tuple(-x for x in v)
    for k in range(n - 1):
        got = paint((k + 0.5) / (n - 1)); layer, kind = got if isinstance(got, tuple) else (got, 0)
        for i in range(around):
            j = i + 1
            a, b, c, d = ((rings[r][q % around], normal(r, q)) for r, q in ((k, i), (k, j), (k + 1, j), (k + 1, i)))
            for t in ((a, b, c), (a, c, d)):
                tris.append((region, layer, kind, [q[0] for q in t], [q[1] for q in t]))
    for k, to in ((0, -1), (n - 1, 1)):
        along = unit(sub(cut[k][0], cut[k - to][0]))
        got = paint(0 if k == 0 else 1); layer, kind = got if isinstance(got, tuple) else (got, 0)
        for i in range(around):
            tris.append((region, layer, kind, [cut[k][0], rings[k][i], rings[k][(i + 1) % around]], [along] * 3))


def turn(p, pivot, deg):
    a = math.radians(deg); x, z = p[0] - pivot[0], p[2] - pivot[2]
    return (pivot[0] + math.cos(a) * x + math.sin(a) * z, p[1], pivot[2] - math.sin(a) * x + math.cos(a) * z)


def arm(p):                       # the same lowered arms as in armor_convert.py, right side
    return turn(turn(p, (0.196, 0, 1.502), 32), (0.03, 0, 1.50), 6)


SHOULDER, ELBOW, WRIST = arm((0.196, -0.021, 1.502)), arm((0.449, 0.011, 1.347)), arm((0.601, 0.229, 1.24))
HIP, KNEE, ANKLE = (0.099, 0.006, 0.93), (0.124, 0.05, 0.538), (0.144, -0.005, 0.10)
mix = lambda a, b, t: tuple(x + (y - x) * t for x, y in zip(a, b))
flip = lambda p, s: (p[0] * s, p[1], p[2])


def torso(rows, grow, paint, region=TORSO, power=2.5):
    loft([((0, y, z), w + grow, d + grow) for z, w, d, y in rows], region, paint, around=36, power=power)


BODY = [(0.88, 0.120, 0.095, 0.005), (0.97, 0.165, 0.110, 0.005), (1.08, 0.145, 0.098, 0.005), (1.18, 0.142, 0.096, 0.0), (1.32, 0.168, 0.112, -0.005),
        (1.42, 0.178, 0.112, -0.012), (1.49, 0.150, 0.090, -0.018), (1.54, 0.080, 0.066, -0.016), (1.57, 0.056, 0.058, -0.012)]


def head(grow=0.0, paint=lambda t: SKIN):
    loft([((0, 0.022, 1.625), 0.030 + grow, 0.040 + grow), ((0, 0.040, 1.645), 0.050 + grow, 0.066 + grow), ((0, 0.036, 1.69), 0.066 + grow, 0.086 + grow),
          ((0, 0.026, 1.75), 0.075 + grow, 0.098 + grow), ((0, 0.016, 1.80), 0.072 + grow, 0.094 + grow), ((0, 0.010, 1.838 + grow / 2), 0.048 + grow * 0.8, 0.064 + grow * 0.8),
          ((0, 0.008, 1.853 + grow), 0.012 + grow / 3, 0.016 + grow / 3)], HEAD, paint, around=36)


def limbs(grow, layer):
    for s, ra, rl in ((1, RARM, RLEG), (-1, LARM, LLEG)):
        F = lambda p: flip(p, s)
        loft([(F(mix(SHOULDER, ELBOW, t)), w + grow, d + grow) for t, w, d in ((-0.12, 0.040, 0.044), (0.02, 0.060, 0.060), (0.35, 0.052, 0.054), (0.8, 0.041, 0.043), (1.0, 0.040, 0.042))]
             + [(F(mix(ELBOW, WRIST, t)), w + grow, d + grow) for t, w, d in ((0.25, 0.042, 0.042), (0.7, 0.033, 0.030), (1.0, 0.027, 0.023))], ra, lambda t: layer)
        away = mix(WRIST, ELBOW, -0.30), mix(WRIST, ELBOW, -0.62)
        loft([(F(WRIST), 0.024 + grow, 0.021 + grow), (F(mix(WRIST, away[0], 0.6)), 0.024 + grow, 0.040 + grow), (F(away[0]), 0.021 + grow, 0.040 + grow),
              (F(mix(*away, 0.6)), 0.016 + grow, 0.031 + grow), (F(away[1]), 0.008, 0.016)], ra, lambda t: DARK if layer == SUIT else layer)
        loft([(F(mix(HIP, KNEE, t)), w + grow, d + grow) for t, w, d in ((-0.08, 0.070, 0.085), (0.1, 0.082, 0.092), (0.55, 0.066, 0.074), (0.95, 0.050, 0.055))]
             + [(F(mix(KNEE, ANKLE, t)), w + grow, d + grow) for t, w, d in ((0.08, 0.048, 0.054), (0.32, 0.054, 0.060), (0.75, 0.036, 0.040), (1.0, 0.034, 0.040))], rl, lambda t: layer)
        loft([(F((0.146, -0.075, 0.045)), 0.026 + grow, 0.032 + grow), (F((0.147, -0.03, 0.055)), 0.038 + grow, 0.050 + grow), (F((0.150, 0.06, 0.044)), 0.043 + grow, 0.040 + grow),
              (F((0.153, 0.14, 0.032)), 0.045 + grow, 0.028 + grow), (F((0.153, 0.185, 0.027)), 0.026 + grow, 0.018 + grow)], rl, lambda t: DARK if layer == SUIT else layer)


def body(): torso(BODY, 0, lambda t: SKIN); limbs(0, SKIN)
def suit(): torso(BODY, 0.007, lambda t: TRIM if 0.985 < t else SUIT); limbs(0.007, SUIT)


part("head", lambda: (head(), loft([((0, -0.012, 1.55), 0.052, 0.054), ((0, 0.0, 1.60), 0.049, 0.053), ((0, 0.012, 1.66), 0.050, 0.056)], HEAD, lambda t: SKIN)))
part("body", body)
part("suit", suit)
for weight, g in (("light", 0.018), ("medium", 0.032), ("heavy", 0.050)):
    big = {"light": 0, "medium": 1, "heavy": 2}[weight]
    band = lambda lo, hi: lambda t: TRIM if lo < t < hi else PLATE

    def helmet():
        head(g * 0.75, lambda t: DARK if t < 0.12 else PLATE)
        # the visor: a glass band across the face
        loft([((0, 0.052 + g * 0.75, 1.67), 0.040 + g * 0.6, 0.055), ((0, 0.052 + g * 0.75, 1.705), 0.060 + g * 0.6, 0.074), ((0, 0.048 + g * 0.75, 1.75), 0.062 + g * 0.6, 0.076),
              ((0, 0.036 + g * 0.75, 1.788), 0.044 + g * 0.6, 0.062)], HEAD, lambda t: (GLASS, 1), power=2.4)

    def core():
        torso([r for r in BODY if 1.15 < r[0] < 1.50], g, lambda t: DARK if t < 0.06 else TRIM if 0.52 < t < 0.60 else PLATE, power=3)
        torso([(0.985, 0.166, 0.110, 0.005), (1.03, 0.162, 0.108, 0.005), (1.07, 0.152, 0.103, 0.005)], g * 0.7, lambda t: DARK, power=2.8)
        if big:
            torso([(1.47, 0.115, 0.095, -0.016), (1.52, 0.100, 0.088, -0.014), (1.555 + 0.02 * big, 0.092, 0.086, -0.012)], g * 0.5, lambda t: PLATE)

    def arms():
        for s, r in ((1, RARM), (-1, LARM)):
            F = lambda p: flip(p, s)
            up = (0.012 * s, 0, 0.012)
            loft([(tuple(a + b for a, b in zip(F(mix(SHOULDER, ELBOW, t)), up)), w + g, d + g) for t, w, d in ((-0.16, 0.034, 0.040), (0.0, 0.060, 0.062), (0.22, 0.058, 0.060), (0.34 + 0.05 * big, 0.050, 0.054))],
                 r, lambda t: DARK if t > 0.92 else PLATE, power=2.6)
            loft([(F(mix(ELBOW, WRIST, t)), w + g * 0.8, d + g * 0.8) for t, w, d in ((0.12, 0.042, 0.043), (0.35, 0.041, 0.041), (0.8, 0.032, 0.029), (0.95, 0.030, 0.026))], r, band(0.72, 0.84), power=2.8)

    def legs():
        for s, r in ((1, RLEG), (-1, LLEG)):
            F = lambda p: flip(p, s)
            loft([(F(mix(HIP, KNEE, t)), w + g * 0.8, d + g * 0.8) for t, w, d in ((0.22, 0.079, 0.089), (0.5, 0.068, 0.077), (0.74, 0.059, 0.066))], r, band(0.12, 0.24), power=2.7)
            loft([(F((0.124, 0.062 + g * 0.5, z)), w + g * 0.5, 0.045 + g * 0.5) for z, w in ((0.475, 0.030), (0.51, 0.044), (0.565, 0.044), (0.60, 0.028))], r, lambda t: DARK, power=2.8)
            loft([(F(mix(KNEE, ANKLE, t)), w + g * 0.8, d + g * 0.8) for t, w, d in ((0.17, 0.050, 0.057), (0.36, 0.054, 0.060), (0.72, 0.038, 0.042), (0.93, 0.036, 0.041))], r, band(0.78, 0.88), power=2.7)

    def pack():
        w, d, top = 0.115 + 0.02 * big, 0.055 + 0.018 * big, 1.50 + 0.02 * big
        y = -0.125 - g - d
        loft([((0, y, 1.17 - 0.03 * big), w * 0.8, d * 0.7), ((0, y, 1.21 - 0.03 * big), w, d), ((0, y, 1.36), w, d), ((0, y, top - 0.03), w, d), ((0, y, top), w * 0.8, d * 0.7)],
             0, lambda t: TRIM if 0.70 < t < 0.76 else DARK if t < 0.12 else PLATE, power=5, around=40)
    for name, draw in (("helmet", helmet), ("torso", core), ("arms", arms), ("legs", legs), ("backpack", pack)):
        part(f"{name}-{weight}", draw)

verts, index, seen = [], [], {}
for region, layer, kind, corners, normals in tris:
    for p, n in zip(corners, normals):
        row = struct.pack("<4h4b4B4f", *(round(max(-1, min(1, v / REACH)) * 32767) for v in p), 0, *(round(v * 127) for v in n), 0, layer, region, kind, 0, 0.5, 0.5, 0, 0)
        if row not in seen:
            seen[row] = len(verts); verts.append(row)
        index.append(seen[row])
head_ = json.dumps({"verts": len(verts), "tris": len(index) // 3, "reach": REACH, "layers": len(COLOURS), "colours": COLOURS, "parts": parts}).encode()
head_ += b" " * (-(len(head_) + 8) % 16)
OUT.write_bytes(gzip.compress(b"ARM1" + len(head_).to_bytes(4, "little") + head_ + b"".join(verts) + struct.pack(f"<{len(index)}I", *index), 9, mtime=0))
print(f"{OUT.name}: {len(index) // 3} triangles, {OUT.stat().st_size // 1024} KB, {', '.join(parts)}")
