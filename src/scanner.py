"""Screen scans for Hangar Ledger.

Takes a screenshot (or reads an existing image), runs the OCR engine built into
Windows on it (scan.ps1, twice: as-is and contrast-boosted), and turns the text into:
  - an ASOP scan: every ship row on the Fleet Manager with location and status, or
  - a loadout scan: the slots and equipped items in the left column of the
    mobiGlas Vehicle Loadout Manager (one tab per scan), plus the livery.
Names are matched against the Star Citizen Wiki lists in sc_names.json, with
tolerance for typical OCR mistakes (l/1, O/0, stray characters).
"""
import json, re, subprocess
from difflib import SequenceMatcher
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAMES = json.loads((HERE / "sc_names.json").read_text(encoding="utf-8"))


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", str(s).lower()).strip()


_CANON = str.maketrans({"l": "1", "i": "1", "|": "1", "o": "0", "s": "5", "z": "2", "b": "8", "g": "9"})


def canon(s):
    """Fold characters OCR often confuses, so 'Areal8' and 'Area18' compare equal."""
    return norm(s).replace(" ", "").translate(_CANON)


def _table(pairs):
    return sorted(((norm(alias), canon(alias), name) for alias, name in pairs), key=lambda a: -len(a[0]))


SHIPS = _table([(f"{m} {n}".strip(), f"{m} {n}".strip()) for n, m in NAMES["ships"]] +
               [(n, f"{m} {n}".strip()) for n, m in NAMES["ships"] if len(norm(n)) >= 4])
LOCS = _table([(n, n) for n in NAMES["locations"]] + [("Area 18", "Area18")])
WEAPONS = _table([(n, n) for n, _c, _s in NAMES["ship_weapons"]])


def find(text, table, fuzzy=0.82):
    """Best name in table for some run of words in text. Returns (name, score) or (None, 0)."""
    t = f" {norm(text)} "
    for key, _c, name in table:
        if key and f" {key} " in t:
            return name, 1.0
    words = norm(text).split()
    if not words or sum(ch.isalpha() for ch in "".join(words)) < 5:
        return None, 0
    best, score = None, 0.0
    for key, ckey, name in table:
        n = len(key.split())
        for size in {max(1, n - 1), n, n + 1}:
            for i in range(0, max(1, len(words) - size + 1)):
                cand = canon(" ".join(words[i:i + size]))
                if not cand:
                    continue
                sm = SequenceMatcher(None, ckey, cand)
                if sm.real_quick_ratio() < score or sm.quick_ratio() < score:
                    continue
                r = sm.ratio()
                if r > score:
                    best, score = name, r
    return (best, score) if score >= fuzzy else (None, 0)


def has(text, *keys):
    t = norm(text)
    return any(k in t for k in keys)


# --- ASOP / Fleet Manager -----------------------------------------------------
STATUS_WORDS = [("destroy", "Destroyed"), ("impound", "Impounded"), ("on pad", "On pad"), ("stored", "Stored"),
                ("retrieving", "Being retrieved"), ("deliver", "Delivered"), ("in use", "In use"),
                ("in flight", "In flight"), ("unavailable", "Unavailable")]
STATUS_WORDS.insert(0, ("deliverab", "Deliverable"))   # not parked anywhere; can be delivered to any ASOP


def _join_names(lines, loc_x):
    """Join a ship name that wraps onto a second line ("Crusader A2 Hercules" / "Starlifter")."""
    if loc_x is None:
        return lines
    out = []
    left = sorted((l for l in lines if l["x"] + l["w"] < loc_x), key=lambda l: l["y"])
    rest = [l for l in lines if l["x"] + l["w"] >= loc_x]
    for l in left:
        p = out[-1] if out else None
        if p and 0 < l["y"] - p["y2"] < 1.9 * max(p["h"], l["h"]) and abs(l["x"] - p["x"]) < 40:
            p.update(t=p["t"] + " " + l["t"], y2=l["y"], w=max(p["w"], l["w"]))
        else:
            out.append({**l, "y2": l["y"]})
    return out + rest


COPY = re.compile(r"(?:\s*[-\u2013\u2014\u2022]\s*|\s+)([2-9]|[1-9]\d)$")


def parse_asop(lines):
    """One row per ship: the ship name sets the row; everything below it until the next ship belongs to it."""
    head = {norm(l["t"]).split()[0]: l["x"] for l in lines if norm(l["t"]).split()[:1] and norm(l["t"]).split()[0] in
            ("location", "info", "status", "focus")}
    lines = _join_names(lines, head.get("location"))
    ships = []
    for l in lines:
        name, sc = find(l["t"], SHIPS)
        m = COPY.search(l["t"])                   # the game numbers a second one of the same ship: "Greycat PTV - 2"
        copy = int(m[1]) if m and name and not re.search(r" \d+$", norm(name)) else 0
        extra = norm(COPY.sub("", l["t"]) if copy else l["t"])
        if name and sc == 1.0 and extra.startswith(norm(name) + " ") and re.fullmatch(r"[a-z ]{5,}", extra[len(norm(name)):]) and " mk " not in f"{extra} ":
            name = (COPY.sub("", l["t"]) if copy else l["t"]).strip()      # "Drake Vulture Teach's Special" isn't on the wiki list
        if "wikelo" in norm(l["t"]):              # special editions aren't on the wiki list: keep the game's own name
            name, sc = re.sub(r"\bF 7\b", "F7", l["t"]).strip(), 0.9
        elif name and re.search(r" Mk [IVX]+$", name) and not re.search(r"\bm[kh]\b", norm(l["t"])):
            name = re.sub(r" Mk [IVX]+$", "", name)     # the "Mk" line wasn't read, so don't guess which one
        if name:
            ships.append({"line": l, "ship": name, "score": sc, "copy": copy})
    if not ships:
        return []
    # ship names all sit in the left-hand Vehicle column: drop matches far from it
    sure = sorted(s["line"]["x"] for s in ships if s["score"] >= 0.9) or sorted(s["line"]["x"] for s in ships)
    col_x = sure[len(sure) // 2]
    ships = [s for s in ships if abs(s["line"]["x"] - col_x) <= 140]
    # a name we don't know still starts its own row; otherwise its details would land on the ship above
    known = {id(s["line"]) for s in ships}
    top_y = min(s["line"]["y"] for s in ships) if ships else 0
    for l in lines:
        if id(l) not in known and "y2" in l and l["y"] > top_y and abs(l["x"] - col_x) <= 100 and sum(c.isalpha() for c in l["t"]) >= 6:
            ships.append({"line": l, "ship": l["t"].strip(), "score": 0.5})
    ships.sort(key=lambda s: s["line"]["y"])
    rows = []
    for s in ships:  # same ship read twice, or a name wrapped onto two lines
        if rows and abs(s["line"]["y"] - rows[-1]["line"]["y"]) < 1.6 * max(rows[-1]["line"]["h"], 10) \
                and abs(s["line"]["x"] - rows[-1]["line"]["x"]) < 120:
            if s["score"] > rows[-1]["score"] or len(s["ship"]) > len(rows[-1]["ship"]):
                rows[-1].update(ship=s["ship"], score=s["score"])
            continue
        rows.append(dict(s))
    gaps = [b["line"]["y"] - a["line"]["y"] for a, b in zip(rows, rows[1:])]
    gap = sorted(gaps)[len(gaps) // 2] if gaps else 80
    top = rows[0]["line"]["y"] - 0.25 * gap
    for r in rows:
        r["texts"] = []
    for l in sorted(lines, key=lambda l: l["y"]):
        if l["y"] < top:
            continue
        row = None
        for r in rows:
            if r["line"]["y"] <= l["y"] + 0.25 * gap:
                row = r
        if row and l["y"] - row["line"]["y"] <= 1.2 * gap:
            row["texts"].append(l)
    out = []
    for r in rows:
        x0 = r["line"]["x"] + r["line"]["w"]
        loc, best = None, 0
        status = None
        # Location column runs from its header to halfway to the next one; the columns after Status only hold role and buttons
        loc_end = (head["location"] + head["info"]) / 2 if "location" in head and "info" in head else None
        info_end = (head["status"] + head["focus"]) / 2 if "status" in head and "focus" in head else None
        blob = " ".join(t["t"] for t in r["texts"] if t["x"] >= x0 - 20 and (info_end is None or t["x"] < info_end))
        spot = []
        for t in r["texts"]:
            if t is r["line"] or t["x"] < x0 - 20:
                continue                      # name column
            if loc_end is not None and t["x"] >= loc_end:
                continue                      # not in the Location column
            if loc_end is not None and t["x"] < head["location"] - 160:
                continue
            spot.append(t["t"])
        whole = " ".join(spot)                    # long places wrap: "Wikelo" / "Emporium Dasi" / "Station"
        if re.search(r"emporium|wi ?kelo", norm(whole)):
            m = re.search(r"dasi|selo|kinga", norm(whole))
            loc = "Wikelo Emporium" + (f" {m[0].title()} Station" if m else "")
        else:
            loc, best = find(whole, LOCS, fuzzy=0.74)
            for t in spot if loc is None else []:
                name, sc = find(t, LOCS, fuzzy=0.82)
                if name and sc > best:
                    loc, best = name, sc
        for key, label in STATUS_WORDS:
            if key in norm(blob):
                status = label
                break
        if status is None and re.search(r"\bpad\b", norm(blob)):
            status = "On pad"
        if status == "Deliverable":
            loc = None
        # the row's button says the same as a status that wasn't read
        acts = {norm(t["t"]) for t in r["texts"] if t["x"] > x0 + 100}
        if status is None and loc is None and "deliver" in acts:
            status = "Deliverable"
        elif status is None and acts & {"retrieve", "claim"}:
            status = "Stored"
        copy = r.get("copy") or next((int(m[1]) for t in r["texts"] if t is not r["line"] and abs(t["y"] - r["line"]["y"]) < 0.8 * max(r["line"]["h"], 12)
                                      and x0 - 10 < t["x"] < (head["location"] - 60 if "location" in head else x0 + 200)
                                      for m in [re.fullmatch(r"\W*([2-9]|[1-9]\d)", t["t"].strip())] if m), 1)
        hangar = loc is None and status != "Deliverable" and bool(re.search(r"\bhangar\b", norm(blob)))
        out.append({"ship": r["ship"], "loc": loc, "status": status, "hangar": hangar, "n": copy, "cut": r is rows[-1] and len(rows) > 3 and loc is None and status is None,
                    "raw": [t["t"] for t in r["texts"]][:12]})
    return out


# --- Vehicle Loadout Manager --------------------------------------------------
SLOT_WORDS = [("livery", "Livery"), ("paint", "Livery"), ("power plant", "Power plant"), ("powerplant", "Power plant"),
              ("cooler", "Cooler"), ("shield", "Shield"), ("quantum", "Quantum drive"), ("quantum drive", "Quantum drive"), ("jump", "Jump drive"),
              ("radar", "Radar"), ("scanner", "Scanner"), ("turret", "Turret weapon"), ("missile", "Missile rack"),
              ("torpedo", "Missile rack"), ("countermeasure", "Countermeasure"), ("weapon", "Weapon"), ("gun", "Weapon"),
              ("thruster", "Thruster"), ("fuel", "Fuel"), ("mining", "Mining head"), ("tractor", "Tractor beam"),
              ("salvage", "Salvage head"), ("flight", "Flight controller"), ("life support", "Life support"),
              ("self destruct", "Self-destruct"), ("emp", "EMP"), ("module", "Module"), ("configurable", "Module")]
TABS = ["module", "liveries", "propulsion", "systems", "vhcl", "avionics", "misc"]
EMPTY = re.compile(r"^(empty|none|no item.*|not equipped|unequipped)$")
PREFIX = re.compile(r"^(\W*(mil|civ|ind|cmp|stl|sth|mi[il1]?v)\w*\W|[a-z]{3}/\S)", re.I)   # "Mil/1/A Glacier": some text packs put class/size/grade first
STRICT = re.compile(r"^(Mil|Civ|Ind|Cmp|Stl|Sth)/(\d+)/([A-D])\s+", re.I)


MINING = """Arbor MH1|Arbor MH2|Arbor MHV|Helix 0|Helix I|Helix II|Hofstede-S0|Hofstede-S1|Hofstede-S2|Impact I|Impact II|Klein-S0|Klein-S1|Klein-S2
Lancet MH1|Lancet MH2""".replace("\n", "|").split("|")
MODULES = """Brandt|FLTR|FLTR-L|FLTR-XL|Focus|Focus II|Focus III|Forel|Lifeline|Optimum|Rieger|Rieger-C2|Rieger-C3|Rime|Stampede|Surge|Torpid|Torrent|Torrent II
Torrent III|Vaux|Vaux-C2|Vaux-C3|XTR|XTR-L|XTR-XL""".replace("\n", "|").split("|")
SHIP_GUN = re.compile(r"_\w*(repeater|cannon|gatling|scattergun|massdriver)\w*_s\d", re.I)


def _parts():
    """Real part names by slot, from the item list that comes with the app."""
    kinds = {"cool": "Cooler", "powr": "Power plant", "shld": "Shield", "qdrv": "Quantum drive", "radr": "Radar",
             "mrck": "Missile rack", "misl": "Missile"}
    out = {}
    try:
        names = json.loads((HERE / "item_names.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        names = {}
    guns = {name: canon(name) for _k, _c, name in WEAPONS}
    for code, name in names.items():
        name = STRICT.sub("", name)
        slot = kinds.get(code.split("_")[0])
        if name.endswith(" Livery") and "_paint" in code:
            out.setdefault("Livery", {})[name[:-7]] = canon(name[:-7])
        elif slot and len(canon(name)) >= 3:
            out.setdefault(slot, {})[name] = canon(name)
        elif SHIP_GUN.search(code):
            guns[name] = canon(name)
    out["Weapon"] = out["Turret weapon"] = guns
    out["Mining head"] = {f"{n} Mining Laser": canon(f"{n} Mining Laser") for n in MINING}
    out["Mining module"] = {f"{n} Module": canon(f"{n} Module") for n in MODULES}
    out["Gimbal mount"] = {f"VariPuck S{n} Gimbal Mount": canon(f"VariPuck S{n} Gimbal Mount") for n in range(1, 8)}
    return out


PARTS = _parts()


def _like(a, b):
    return SequenceMatcher(None, a, b).ratio()


def slot_of(text):
    t = f" {norm(text)} "
    for key, slot in SLOT_WORDS:
        if f" {key} " in t or f" {key}s " in t or (len(key) >= 5 and key in t):
            return slot
    words = norm(text).split()
    best, score = None, 0.8                       # "Ouentum Drive", "Power Plent"
    for key, slot in SLOT_WORDS:
        n = len(key.split())
        if len(key) < 5:
            continue
        for i in range(len(words) - n + 1):
            r = _like(canon(key), canon(" ".join(words[i:i + n])))
            if r >= score:
                best, score = slot, r + 1e-9
    return best


def _merge_rows(lines):
    """Put pieces of the same printed line back together."""
    out = []
    for l in sorted(lines, key=lambda l: l["y"]):
        p = next((o for o in out if abs((o["y"] + o["h"] / 2) - (l["y"] + l["h"] / 2)) < 0.6 * min(o["h"], l["h"])), None)
        if p is None:
            out.append({"x": l["x"], "y": l["y"], "h": l["h"], "bits": [(l["x"], l["t"])]})
        else:
            p["bits"].append((l["x"], l["t"]))
            p["h"] = max(p["h"], l["h"])
    for o in out:
        o["t"] = " ".join(t for _x, t in sorted(o["bits"])).strip()
    return out


def _tab_row(lines):
    """The row of tabs: (y, left edge of the parts list, right edge, tab width), or None when it wasn't found."""
    # the title is large and always read, and everything below it keeps the same proportions
    title = next((l for l in lines if norm(l["t"]) == "vehicle loadout manager" and l["w"] > 7 * l["h"]), None)
    if title:
        w = title["w"]
        left = title["x"] - 0.28 * w
        return title["y"] + 0.32 * w, left, left + 0.72 * w, 0.277 * w
    hits = []
    for l in lines:
        for w in (l.get("words") or [l]):
            t = norm(w["t"]).replace(" ", "")
            for i, tab in enumerate(TABS):
                if len(t) >= 4 and (t.startswith(tab) or _like(t, tab) >= 0.8):
                    hits.append({"i": i, "x": w["x"] + w["w"] / 2, "y": w["y"], "h": w["h"]})
                    break
    best = []
    for h in hits:                               # "MISC" and "module" also appear elsewhere: take the fullest row
        row = {}
        for o in hits:
            if abs(o["y"] - h["y"]) <= 1.5 * max(h["h"], 10):
                row.setdefault(o["i"], o)
        if len(row) > len(best):
            best = list(row.values())
    if len(best) < 3:
        return None
    best.sort(key=lambda o: o["x"])
    even = [o for o in best if TABS[o["i"]] != "vhcl"]
    steps = sorted((b["x"] - a["x"]) / (b["i"] - a["i"]) for a, b in zip(even, even[1:]) if b["i"] > a["i"]) or [best[1]["x"] - best[0]["x"]]
    pitch = steps[len(steps) // 2]
    left = best[0]["x"] - pitch / 2
    title = next((l for l in lines if "loadout manager" in norm(l["t"]) and l["y"] < best[0]["y"]), None)
    if title:                                    # covers a first tab that wasn't read
        left = min(left, title["x"] - 0.25 * title["w"])
    return min(o["y"] for o in best), left, left + 2.6 * pitch, pitch


def _ship(lines, tab_y, known):
    """The ship in the drop-down above the tabs."""
    title = next((l for l in lines if "loadout manager" in norm(l["t"])), None)
    best, score = None, 0.0
    for l in lines:
        t = norm(l["t"])
        if l["y"] > tab_y - 0.5 * l["h"] or l is title or len(t) < 4 or "customize" in t or "located in" in t or "full list" in t:
            continue
        if title and l["x"] < title["x"] + 0.7 * title["w"]:
            continue
        c = canon(t)
        for name in known:                       # ships the game has already named for us, special editions included
            r = _like(canon(name), c)
            if r >= 0.86 and r + 0.02 > score:
                best, score = name, r + 0.02
        if "wikelo" in t and score < 0.86:       # special editions aren't on the wiki list: keep the game's own name
            best, score = re.sub(r"\b[XNM]k\b", "Mk", re.sub(r"\bF[l1I'’?]?(?= Hornet)", "F7", l["t"].strip().title())), 0.86
            continue
        for _k, ck, name in SHIPS:
            r = _like(ck, c)
            if r >= 0.84 and r > score:
                best, score = name, r
        if score < 0.84 and len(c) >= 8 and " " in t:      # only the start was read: "ANVIL F8C"
            starts = sorted((n for _k, ck, n in SHIPS if ck.startswith(c) and " Mk " not in n), key=len)
            if starts and all(n.startswith(starts[0]) for n in starts):
                best, score = starts[0], 0.84
        if score < 0.84 and "wikelo" not in t:
            name, sc = find(l["t"], SHIPS)
            if name and sc > score:
                best, score = name, sc
    return best


def _known(slot, body, least=None):
    """(real name, how alike) for the part in this slot that reads most like the text."""
    c = canon(body)
    best, score = None, 0.0
    for name, ck in PARTS.get(slot, {}).items() if c else ():
        r = 1.0 if ck == c else _like(ck, c)
        if r > score or (r == score and best and len(name) < len(best)):
            best, score = name, r
    least = least or (0.75 if len(c) >= 6 else 0.8 if len(c) == 5 else 0.85)
    return (best, score) if best and score >= least else (None, 0.0)


def _tidy(text):
    text = re.sub(r"\s{2,}", " ", text).strip()
    text = re.sub(r"\bMk (11|1l|l1|ll|Il|lI)\b", "Mk II", re.sub(r"\bMk [1l]\b", "Mk I", text))
    return re.sub(r"\bFBC\b", "F8C", re.sub(r"\bI[Il1]{2}\b", "III", text))


def _code(raw):
    """Splits "Mil/1/A Glacier" into (grade, name, how it was read: 2 clearly, 1 roughly, 0 no such code)."""
    m = STRICT.match(raw)
    if m:
        return m[3].upper(), raw[m.end():].strip(), 2
    if PREFIX.match(raw) and " " in raw:
        head, body = raw.split(" ", 1)
        while len(body.split()) > 1 and re.match(r"^[\dIVl|/]{1,4}[A-D]?$", body.split()[0]):   # "Mill IVA FR-66"
            extra, body = body.split(" ", 1)
            head += extra
        return head[-1] if head[-1] in "ABCD" else "", body, 1
    return "", raw, 0


def _part(slot, text):
    """(slot, name, grade, how sure) for a fitted part. The part itself can correct the slot, and slot may be None:
    the game leaves some headings blank, such as the radar's and the ones for mining modules."""
    raw = _tidy(text)
    n, blank = norm(raw), slot is None
    if slot == "Livery" or re.search(r" (livery|paint)$", n):
        body = re.sub(r"\s+(Livery|Paint)$", "", raw, flags=re.I)
        name, r = _known("Livery", body, 0.85)
        return "Livery", name or body, "", 1 + r if name else 0.7
    if re.search(r"\bmining laser$", n):
        slot = "Mining head"
    elif re.search(r"\bgimb|puck\b", n):
        slot = "Gimbal mount"
        m = re.search(r"\bs([1-7azb])\b", n)
        if m:
            size = {"a": "3", "z": "2", "b": "6"}.get(m[1], m[1])
            return slot, f"VariPuck S{size} Gimbal Mount", "", 2.0 if m[1].isdigit() else 1.0
    elif slot != "Module" and re.search(r"^\S.* module$", n) and "configurable" not in n:
        slot = "Mining module"
    elif re.search(r" missile rack$", n):
        slot = "Missile rack"
    elif re.search(r" (missile|torpedo)$", n):
        slot = "Missile"
    elif slot in ("Weapon", "Turret weapon") and n.endswith(" turret"):
        slot = "Turret"
    elif "tractor beam" in n:
        slot = "Tractor beam"
    if slot == "Missile":                        # "[IR2] Ignite Missile", with the brackets read as anything
        tail = " ".join(raw.split()[-2:])
        name, r = max((_known(slot, b, 0.8) for b in (raw, tail)), key=lambda k: k[1])
        return slot, name or re.sub(r"^\W*\w{2,5}\W+(?=\w+ \w)", "", raw), "", 1 + r if name else 0.5
    grade, body, coded = _code(raw)
    if slot is None:
        hits = [(r, k, name) for k in ("Radar", "Cooler", "Power plant", "Shield", "Quantum drive", "Weapon")
                for name, r in [_known(k, body, 0.8 if coded and len(canon(body)) >= 5 else 0.9)] if name]
        if hits:
            r, slot, name = max(hits, key=lambda h: h[0])
            return slot, name, grade, 1 + r
        return (None, body, grade, 0.4) if coded else (None, "", "", 0)
    name, r = _known(slot, body, 1.0 if slot.startswith("Mining") else None)      # their names differ by one character
    if name:
        return slot, name, grade, 1 + r + (0.5 if coded == 2 else 0.2 if grade else 0)
    return slot, body, grade, (0.9 if coded == 2 else 0.6 if coded else 0.5) - (0.3 if blank else 0)


HEADINGS = {canon(k) for k, _s in SLOT_WORDS} | {canon(x) for x in ("shield generator", "missile rack", "turret weapon", "flight blade", "configurable")}
CHILD = re.compile(r"^[LlI|\[\u2514][\s\-\u2014\u2013_]*(?=S[lI1i|]|Mi|M[l1I]|Tu|We|Wee|Tor|Con|Mod)")   # the corner drawn before a part fitted to the part above
BARE = re.compile(r"^s[l1i|][o0a]t$", re.I)


def _heading(text):
    """(slot, number, fitted to the part above?) from a row's heading."""
    child = bool(CHILD.match(text))
    text = CHILD.sub("", text).strip()
    m = re.search(r"\s([\dIl|B]{1,2})$", text)
    number = m[1].replace("B", "8").translate(str.maketrans("Il|", "111")) if m else ""
    return ("same" if BARE.match(text) else slot_of(text)), number, child


def _slots(lines, box):
    """The rows of the parts list: a heading with the fitted part under it. Either can be missing from the reading."""
    tab_y, left, right, pitch = box
    col = [l for l in lines if tab_y + 0.25 * pitch < l["y"] < tab_y + 7.2 * pitch and left - 0.1 * pitch <= l["x"] < right and norm(l["t"])]
    merged = _merge_rows(col)
    high = sorted(l["h"] for l in merged)[len(merged) // 4] if merged else 0
    rows = []
    for l in merged:
        if rows and l["y"] - rows[-1]["last"] < 2.4 * max(high, 8):
            rows[-1]["texts"].append(l["t"])
            rows[-1]["last"] = l["y"]
        else:
            rows.append({"y": l["y"], "last": l["y"], "texts": [l["t"]]})
    out = []
    for r in rows:
        texts = [t.strip() for t in r["texts"]]
        if EMPTY.match(norm(texts[-1])):
            continue
        if len(texts) == 1 and canon(re.sub(r"\bslot\b|\d+$", "", norm(texts[0]))) in HEADINGS:
            continue
        if len(texts) == 1:                      # a part with no heading, or the heading of an empty slot
            slot, number, child, text = None, "", False, texts[0]
        else:
            (slot, number, child), text = _heading(texts[0]), " ".join(texts[1:])
        kind, name, grade, how = _part(None if slot == "same" else slot, text)
        if len(norm(name)) < 2 or (kind is None and len(texts) == 1 and how < 0.4):
            continue
        out.append({"y": r["last"], "h": max(high, 8), "slot": kind, "head": slot, "n": number, "child": child or kind == "Mining module",
                    "item": name, "grade": grade, "text": texts[0], "sure": how + (1.0 if slot else 0.0)})
    return out


def _finish(rows):
    """Settle the slots that depend on the rows around them, and name each row by where it is fitted."""
    top = last = None                            # the row others are fitted to, and the last mount, turret or weapon slot
    flight, count = any(r["slot"] == "Flight controller" for r in rows), {}
    for r in rows:
        same = r["head"] == "same"               # just "Slot": the gun on the mount or turret above
        if r["slot"] is None or (same and r["slot"] == "Other"):
            r["slot"] = ("Turret weapon" if last and last["head"] == "Turret weapon" else "Weapon") if same else "Radar" if flight else "Other"
            if same:
                r["item"] = _known(r["slot"], r["item"])[0] or r["item"]
        elif same and r["slot"] == "Weapon" and last and last["head"] == "Turret weapon":
            r["slot"] = "Turret weapon"
        over = None if not r["child"] else last if same else top
        if r["child"] and not r["n"]:
            key = (id(over), r["slot"])
            count[key] = count.get(key, 0) + 1
            r["n"] = str(count[key])
        own = f"{r['slot']} {r['n']}".strip()
        r["label"] = f"{over['label'] if over else ''} > {own}".strip() if r["child"] else own
        if not r["child"]:
            top = r
        if not same and r["slot"] not in ("Missile", "Mining module"):
            last = r
        r["grade"] = r["grade"] or next((o["grade"] for o in rows if o["grade"] and o["item"] == r["item"] and o["slot"] == r["slot"]), "")
    return rows


def parse_loadout(variants, known=()):
    """Both readings of the screenshot are used: each row comes from whichever read it better."""
    ship, rows, found = None, [], False
    boxes = [_tab_row(lines) for lines in variants.values()]
    for lines, box in zip(variants.values(), boxes):
        box = box or next((b for b in boxes if b), None)      # both readings are of the same picture
        if not box:
            continue
        found = True
        ship = ship or _ship(lines, box[0], known)
        for r in _slots(lines, box):
            same = next((i for i, o in enumerate(rows) if abs(o["y"] - r["y"]) < 1.8 * max(o["h"], r["h"])), None)
            if same is None:
                rows.append(r)
            else:
                a, b = sorted((rows[same], r), key=lambda o: -o["sure"])
                a = {**a, "child": a["child"] or b["child"], "head": a["head"] or b["head"], "n": a["n"] or b["n"]}
                a["grade"] = a["grade"] or (b["grade"] if b["item"] == a["item"] else "")
                if a["slot"] == b["slot"] and a["sure"] == b["sure"] and len(b["item"]) > len(a["item"]):
                    a["item"] = b["item"]
                rows[same] = a
    rows = _finish(sorted(rows, key=lambda r: r["y"]))
    livery = next((r["item"] for r in rows if r["slot"] == "Livery"), None)
    comps = [{k: r[k] for k in ("slot", "item", "grade", "label")} for r in rows if r["slot"] != "Livery"]
    return {"ship": ship, "livery": livery, "comps": comps[:60], "screen": found}


# --- capture -----------------------------------------------------------------
def ocr(out_png, image=None):
    cmd = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(HERE / "scan.ps1"), "-Out", str(out_png)]
    if image:
        cmd += ["-Image", str(image)]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if p.returncode != 0:
        raise RuntimeError((p.stderr or p.stdout).strip()[-400:])
    data = json.loads(p.stdout.strip() or "{}")
    return {k: (v if isinstance(v, list) else [v]) for k, v in data.items() if v}


def _quality(result):
    return sum(1 + (e["loc"] is not None or e["status"] == "Deliverable") for e in result)


def reparse(kind, folder, stamp, known=()):
    """Read a stored scan again from its saved text, without the screenshot."""
    return _best(kind, json.loads((folder / f"{stamp}-{kind}.json").read_text(encoding="utf-8")), f"{stamp}-{kind}.png", known)


def scan(kind, folder, stamp, image=None, known=()):
    folder.mkdir(parents=True, exist_ok=True)
    png = folder / f"{stamp}-{kind}.png"
    variants = ocr(png, image)
    (folder / f"{stamp}-{kind}.json").write_text(json.dumps(variants, ensure_ascii=False, indent=1), encoding="utf-8")
    return _best(kind, variants, png.name, known)


VERSION = 4                      # goes up when scans are read differently, so the ledger reads saved ones again


def _best(kind, variants, name, known=()):
    out = {"kind": kind, "file": name, "v": VERSION, "lines": sum(len(v) for v in variants.values())}
    if kind == "loadout":
        return {**out, "variant": "both", "result": parse_loadout(variants, known)}
    results = {k: parse_asop(lines) for k, lines in variants.items()}
    best = max(results, key=lambda k: _quality(results[k])) if results else None
    return {**out, "variant": best, "result": results.get(best) if best else []}
