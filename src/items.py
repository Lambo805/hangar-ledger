"""Readable names for the item codes Star Citizen writes to its log.

Reads the game's own text file (Data\\Localization\\english\\global.ini) when it's there,
on top of the list that comes with the app (item_names.json). Codes in neither are tidied up. Read-only.
"""
import json
import re
from pathlib import Path

GRADE = re.compile(r"^(Mil|Civ|Ind|Cmp|Stl)/(\d+)/([A-D])\s+", re.I)      # some text packs put class/size/grade first
SLOTS = {"SHLD": "Shield", "POWR": "Power plant", "COOL": "Cooler", "QDRV": "Quantum drive", "RADR": "Radar",
         "MRCK": "Missile rack", "MISL": "Missile rack"}
GEAR = re.compile(r"undersuit|flightsuit|helmet|armou?r|backpack|_(light|medium|(super)?heavy)_(core|arms|legs|suit|unified)(_|$)|_(rifle|pistol|smg|sniper|shotgun|lmg|hmg|crossbow|melee|knife|medgun|multitool|tractor|glasses|"
                  r"gren|launcher|railgun|glauncher|jacket|shirt|pants|shoes|boots|gloves|hat|mask|optics)(_|$)", re.I)
SKIP = re.compile(r"_mag($|_)|^(drink|food)|consumable|necksock|default|_vial|^carryable|^harvestable|tractorbeam$|_salvage|_mining$|_mag_", re.I)

ALIAS = {"bmbrck_crus_starl_s03_left": "Starlifter Bomb Rack (left)", "bmbrck_crus_starl_s03_right": "Starlifter Bomb Rack (right)", "turret_pdc_behr_a": "Behring PDC Turret",
         "hrst_laserbeam_bespoke": "Exodus Laser Beam", "radr_gnrp_s03_idris_temp": "Idris Radar", "gmni_sniper_ballistic_01_iae2201": "A03 \"Red Alert\" Sniper Rifle"}      # not in the text file
NAMES, LOOSE = {}, {}


def _bag(code):
    return tuple(sorted(t for t in code.lower().split("_") if t and not t.isdigit()))


def load(path):
    """Load the bundled names, then the game's own global.ini if there is one. Returns how many the second one gave."""
    NAMES.clear()
    LOOSE.clear()
    try:
        NAMES.update(json.loads((Path(__file__).resolve().parent / "item_names.json").read_text(encoding="utf-8")))
    except (OSError, ValueError):
        pass
    fresh = {}
    try:
        f = open(path, encoding="utf-8-sig", errors="replace")
    except OSError:
        f = []
    if f:
        for line in f:
            if line[:9].lower() not in ("item_name", "itemname_") and not line[:10].lower() == "item_name_":
                continue
            key, eq, val = line.partition("=")
            key = key.split(",")[0].strip().lower()
            val = val.strip()
            if not eq or not val or key.endswith("_short"):
                continue
            code = re.sub(r"^item_?name_?", "", key)
            fresh.setdefault(code, val)
        f.close()
    NAMES.update(fresh)
    for code, val in NAMES.items():
        LOOSE.setdefault(_bag(code), set()).add(val)
    return len(fresh)


def lookup(code):
    c = re.sub(r"_scitem$", "", str(code).lower())
    if c in ALIAS:
        return ALIAS[c]
    for k in (c, c + "_scitem", re.sub(r"_store\d+$", "", c)):      # the text file writes some codes with the ending
        if k in NAMES:
            return NAMES[k]
    m = re.match(r"paint_([a-z0-9]+)_(.+)$", c)            # Paint_Mole_Dolivine_Green -> mole_paint_dolivine_green
    if m and f"{m[1]}_paint_{m[2]}" in NAMES:
        return NAMES[f"{m[1]}_paint_{m[2]}"]
    if not re.search(r"\d$", c):                           # special editions sometimes order the words differently
        hit = LOOSE.get(_bag(c), ())
        if len(hit) == 1:
            return next(iter(hit))
    return None


def describe(code, port=""):
    """{'code', 'name', 'slot', 'size', 'grade', 'known'} for an item code."""
    raw = lookup(code)
    size, grade = "", ""
    m = re.search(r"_S0?(\d+)(?:_|$)", str(code), re.I)
    if m:
        size = "S" + m[1]
    name = raw
    if raw and (g := GRADE.match(raw)):
        size, grade, name = "S" + g[2], g[3].upper(), raw[g.end():]
    if not name:
        name = re.sub(r"_SCItem$|(_\d+)+$", "", str(code), flags=re.I).replace("_", " ").strip()
        name = name if name != name.lower() else name.title().replace("Rsi ", "RSI ")
    p, c = port.lower(), str(code)
    head = c.split("_")[0].upper()
    if "paint" in p or head == "PAINT" or "_paint_" in c.lower():
        slot = "Livery"
        name = re.sub(r"\s+(Livery|Paint)$", "", name)
    elif head in SLOTS:
        slot = SLOTS[head]
    elif re.search(r"cannon|repeater|gatling|scattergun|laserbeam|railgun|massdriver", c, re.I) and not GEAR.search(c):
        slot = "Weapon"
    elif re.search(r"missile|bomb", c + p, re.I):
        slot = "Missile rack"
    elif re.search(r"mining", c + p, re.I):
        slot = "Mining head"
    elif re.search(r"tractor", c + p, re.I) and p:
        slot = "Tractor beam"
    elif re.search(r"class_\d|weapon|gun", p):
        slot = "Weapon"
    else:
        slot = "Other"
    return {"code": c, "name": name.strip(), "slot": slot, "size": size, "grade": grade, "known": bool(raw)}


def is_gear(code):
    return bool(GEAR.search(str(code))) and not SKIP.search(str(code)) and str(code).split("_")[0].upper() not in SLOTS


LOOSE_PART = re.compile(r"^(bmbrck|bomb|turret|salvage_modifier|salvage_head|mining_(laser|head|modifier|module)|mininglaser|gmbl|gimbal|emp|qed|jdrv|lfsp)_", re.I)


def is_loose_part(code):
    """A ship part you can hold or keep in an inventory, including kinds a shop purchase never names."""
    c = str(code)
    return bool(is_part(c) or LOOSE_PART.search(c)) and not re.search(r"_mag($|_)|gadget|consumable|controller", c, re.I)


def is_part(code):
    c = str(code)
    return c.split("_")[0].upper() in SLOTS or (describe(c)["slot"] == "Weapon" and not GEAR.search(c))
