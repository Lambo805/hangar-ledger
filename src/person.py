"""What the dashboard shows about you on foot: injuries and worn armor (both from Game.log, see tracker.py), armor stats and armor models.

The stats come from the Star Citizen Wiki (tools/get_armor_stats.py). The models are made on this PC by tools/build_armor_models.py and are
never part of the app: they are game artwork, which may not be shared. The app's own figure stands in for missing ones."""
import json, re, time
from datetime import datetime, timezone
from pathlib import Path

PARTS = ("head", "torso", "left arm", "right arm", "left leg", "right leg")
SLOTS = ("helmet", "torso", "arms", "legs", "undersuit", "backpack")
DEFAULT = Path(r"D:\mobiDex\armor_models")
FORGET = 24 * 3600           # an injury that may have been treated is dropped after a day
_stats = None


def stats(code):
    global _stats
    if _stats is None:
        try:
            _stats = json.loads((Path(__file__).resolve().parent / "armor_stats.json").read_text(encoding="utf-8"))["items"]
        except (OSError, ValueError, KeyError):
            _stats = {}
    return _stats.get(code.lower())


def model(code, ships, data):
    """The model file for an item code, or None."""
    if not re.fullmatch(r"[A-Za-z0-9_]{3,120}", code or ""):
        return None
    for folder in (Path(data) / "armor", Path(ships).parent / "armor_models", DEFAULT):
        p = folder / f"{code.lower()}.armor"
        if p.is_file():
            return p
    return None


def slot(code, port=""):
    """helmet, torso, arms, legs, undersuit or backpack, else None. A helmet hanging from the belt isn't on your head."""
    if port == "helmethook_attach":
        return None
    low = code.lower()
    if port.startswith("Armor_"):
        return port[6:].lower() if port[6:].lower() in SLOTS else None
    if "backpack" in low:
        return "backpack"
    if "undersuit" in low and "helmet" not in low or "flightsuit" in low:
        return "undersuit"
    m = re.search(r"helmet|core|torso|arms|legs", low)
    return {"core": "torso"}.get(m[0], m[0]) if m and (m[0] == "helmet" or re.search("armor|_(light|medium|heavy)_", low)) else None


def piece(code, name, where):
    s = stats(code) or {}
    m = re.search(r"light|medium|heavy", f"{s.get('type', '')} {code}", re.I)
    return {"slot": where, "code": code, "name": name, "weight": m[0].lower() if m else "", "stats": {k: v for k, v in s.items() if k != "name"}}


def age(t):
    try:
        return time.time() - datetime.fromisoformat(str(t).replace("Z", "+00:00")).astimezone(timezone.utc).timestamp()
    except ValueError:
        return 0


def now(st, healed):
    """{"worn": [...], "also": [names of weapons and tools], "hurt": [...]} for the dashboard."""
    worn, also = {}, []
    for g in list(st.gear.values()):
        if not g["worn"]:
            continue
        where = slot(g["code"], g.get("port") or "")
        if where:
            if where not in worn or (g["t"] or "") >= worn[where][0]:
                worn[where] = (g["t"] or "", piece(g["code"], g["name"], where))
        else:
            also.append(g["name"])
    hurt = [{"part": p, **{k: h[k] for k in ("level", "tier", "maybe")}} for p, h in list(st.hurt.items())
            if h["t"] > healed.get(p, "") and not (h["maybe"] and age(h["t"]) > FORGET)]
    return {"worn": [worn[s][1] for s in SLOTS if s in worn], "also": also[:12], "hurt": hurt}


# the demo wears the app's own plain armor
DEMO = {"worn": [{"slot": s, "code": "", "name": f"Demo {n}", "weight": w, "stats": {"type": t, "resist": r, "temp": [-40, 70], "rad": 26000, **x}} for s, n, w, t, r, x in (
    ("helmet", "helmet", "medium", "Medium Helmet", dict.fromkeys(("physical", "energy", "distortion", "thermal", "biochemical"), 30) | {"stun": 40, "impact": 25}, {}),
    ("torso", "chest", "medium", "Medium Armor", dict.fromkeys(("physical", "energy", "distortion", "thermal", "biochemical"), 30) | {"stun": 40, "impact": 25}, {"store": 9000, "ports": {"magazine": 6, "throwable": 4}}),
    ("arms", "arms", "light", "Light Armor", dict.fromkeys(("physical", "energy", "distortion", "thermal", "biochemical"), 20) | {"stun": 30, "impact": 10}, {}),
    ("legs", "legs", "medium", "Medium Armor", dict.fromkeys(("physical", "energy", "distortion", "thermal", "biochemical"), 30) | {"stun": 40, "impact": 25}, {"ports": {"MedPen": 2, "sidearm": 1}}),
    ("undersuit", "undersuit", "", "Undersuit", dict.fromkeys(("physical", "energy", "distortion", "thermal", "biochemical"), 5) | {"stun": 10}, {}))],
    "also": ["Demo rifle"], "hurt": [{"part": "left arm", "level": "severe", "tier": 1, "maybe": False}, {"part": "right leg", "level": "minor", "tier": 3, "maybe": False}]}
