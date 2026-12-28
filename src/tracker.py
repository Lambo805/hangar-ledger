"""The part of Hangar Ledger that follows Star Citizen's Game.log.

Read-only: it only reads Game.log and the logbackups folder. It never touches the game
process, its memory or its files, and sends nothing anywhere.
"""
import json, os, re, string, threading, time, traceback
from datetime import datetime, timezone
from pathlib import Path

import items

VERSION = 1

MFR = {"AEGS": "Aegis", "ANVL": "Anvil", "ARGO": "Argo", "BANU": "Banu", "CNOU": "Consolidated Outland",
       "CRUS": "Crusader", "DRAK": "Drake", "ESPR": "Esperia", "GAMA": "Gatac", "GRIN": "Greycat",
       "KRIG": "Kruger", "MISC": "MISC", "MRAI": "Mirai", "ORIG": "Origin", "RSI": "RSI",
       "TMBL": "Tumbril", "VNCL": "Vanduul", "XIAN": "Aopoa", "XNAA": "Aopoa"}
SHIP_RE = re.compile(r"\b((?:%s)_[A-Za-z0-9_]+?)_(\d{9,})\b" % "|".join(MFR))

# Location codes as Game.log writes them -> names used by Hangar Ledger (Star Citizen Wiki names).
LAGRANGE = {"HUR-L1": "Green Glade Station", "HUR-L2": "Faithful Dream Station", "HUR-L3": "Thundering Express Station",
            "HUR-L4": "Melodic Fields Station", "HUR-L5": "High Course Station", "CRU-L1": "Ambitious Dream Station",
            "CRU-L4": "Shallow Fields Station", "CRU-L5": "Beautiful Glen Station", "ARC-L1": "Wide Forest Station",
            "ARC-L2": "Lively Pathway Station", "ARC-L3": "Modern Express Station", "ARC-L4": "Faint Glen Station",
            "ARC-L5": "Yellow Core Station", "MIC-L1": "Shallow Frontier Station", "MIC-L2": "Long Forest Station",
            "MIC-L3": "Endless Odyssey Station", "MIC-L4": "Red Crossroads Station", "MIC-L5": "Modern Icarus Station"}
STANTON_N = {"1": "HUR", "2": "CRU", "3": "ARC", "4": "MIC"}
LEO = {"HUR": "Everus Harbor", "CRU": "Seraphim Station", "ARC": "Baijini Point", "MIC": "Port Tressler",
       "P3": "Orbituary", "P6": "Ruin Station"}
PYRO_L = {("2", "4"): "Checkmate Station", ("3", "1"): "Starlight Service Station", ("3", "3"): "Patch City",
          ("5", "2"): "Gaslight", ("5", "4"): "Rod's Fuel 'N Supplies", ("5", "5"): "Rat's Nest",
          ("6", "3"): "Endgame", ("6", "4"): "Dudley & Daughters", ("6", "5"): "Megumi Refueling"}
PLANET_ZONE = {"arccorp": "ARC", "hurston": "HUR", "crusader": "CRU", "microtech": "MIC"}
CITY = [("area18", "Area18"), ("a18", "Area18"), ("lorville", "Lorville"), ("newbabbage", "New Babbage"),
        ("newbab", "New Babbage"), ("orison", "Orison"), ("levski", "Levski"), ("grimhex", "Grim HEX"), ("gh", "Grim HEX")]
SYS = {"stanton": "Stanton", "pyro": "Pyro", "nyx": "Nyx", "castra": "Castra", "magnus": "Magnus", "terra": "Terra"}


def lagrange(planet, n):
    key = f"{planet}-L{n}"
    return f"{key} {LAGRANGE[key]}" if key in LAGRANGE else None


def place(code):
    """Readable location for a code from an inventory request, hangar or zone name. None if unknown."""
    if not code:
        return None
    c = str(code).strip()
    low = c.lower()
    m = re.match(r"rr_jp_([a-z]+?)(stanton|pyro|nyx|castra|magnus|terra)$", low)
    if m:
        return f"{SYS[m.group(2)]} Gateway ({SYS.get(m.group(1), m.group(1).title())})"
    m = re.search(r"jumppoint_([a-z]+)_([a-z]+)", low)
    if m:
        return f"{SYS.get(m.group(2), m.group(2).title())} Gateway ({SYS.get(m.group(1), m.group(1).title())})"
    m = re.search(r"rr_(hur|cru|arc|mic|p\d)_(leo|l(\d))", low)
    if m:
        p = m.group(1).upper()
        if m.group(2) == "leo":
            return LEO.get(p)
        if p.startswith("P"):
            return PYRO_L.get((p[1:], m.group(3)))
        return lagrange(p, m.group(3))
    m = re.search(r"stanton_?(\d)_?l(\d)\b", low)
    if m and m.group(1) in STANTON_N:
        return lagrange(STANTON_N[m.group(1)], m.group(2))
    m = re.search(r"rs_ext_(hur|cru|arc|mic)-leo", low)
    if m:
        return LEO[m.group(1).upper()]
    flat = re.sub(r"[^a-z0-9]", "", low)
    for key, name in CITY:
        if key in flat and (len(key) > 2 or re.search(rf"(^|_){key}($|_)", low)):
            return name
    if "seraphim" in flat: return "Seraphim Station"
    if "baijini" in flat: return "Baijini Point"
    if "everus" in flat: return "Everus Harbor"
    if "tressler" in flat: return "Port Tressler"
    if "checkmate" in flat: return "Checkmate Station"
    if "ruin" in flat: return "Ruin Station"
    if "orbituary" in flat: return "Orbituary"
    return None


def hangar_place(suffix, zone):
    """Personal hangar: the hangar name says the city; rest stops need the zone it was in."""
    p = place(suffix) if suffix and not suffix.lower().startswith("rest") else None
    if p:
        return p
    z = place(zone)
    if z:
        return z
    zl = (zone or "").lower()
    for key, planet in PLANET_ZONE.items():
        if key in zl:
            return LEO[planet]          # a rest stop in a planet's own zone is its orbital station
    return None


KNOWN = sorted({*LAGRANGE.values(), *LEO.values(), *PYRO_L.values(), "Area18", "Lorville", "New Babbage", "Orison",
                "Levski", "Grim HEX"}, key=len, reverse=True)


def known_name(text):
    t = str(text).lower()
    for n in KNOWN:
        if n.lower() in t:
            for key, val in LAGRANGE.items():
                if val == n:
                    return f"{key} {n}"
            return n
    return None


def within(a, b, minutes):
    try:
        ta = datetime.fromisoformat(str(a).replace("Z", "+00:00"))
        tb = datetime.fromisoformat(str(b).replace("Z", "+00:00"))
    except ValueError:
        return False
    return abs((tb - ta).total_seconds()) <= minutes * 60


def ship_name(code):
    mfr, _, rest = (code or "").partition("_")
    return f"{MFR.get(mfr, mfr)} {rest.replace('_', ' ')}".strip() if code else None


TS_RE = re.compile(r"^<(\d{4}-\d\d-\d\dT[\d:.]+Z)>")
HANDLE_RE = re.compile(r"Handle\[([^\]]+)\]")
LOGIN_RE = re.compile(r"<Legacy login response>|AccountLoginCharacterStatus_Character")
QUIT_RE = re.compile(r"<SystemQuit>")
INVLOC_RE = re.compile(r"RequestLocationInventory.*?Location\[([^\]]+)\]")
MARKER_RE = re.compile(r"UnattendedVehicleMarker_(\d+) to unblock removal of parent id = \d+ name = "
                       r"StreamingSOC_hangar_[a-z]+_\d+_([A-Za-z0-9_-]+) into zone host id = \d+ name = ([A-Za-z0-9_.-]+)")
SPAWN_RE = re.compile(r"SetVehicleSpawningInformations - VehicleEntityId: \[(\d+)\]")
ROUTE_RE = re.compile(r"Projected Start Location is (.+?) for route")
CHAN_JOIN_RE = re.compile(r"Added notification \"You have joined channel '([^':]+?)(?: : ([^']+))?'")
RELEASE_RE = re.compile(r"releasing control token for '(\w+?)_(\d{9,})'")
NAV_RE = re.compile(r"\|\s*(\w+?)_(\d{9,})\[\d+\]\|CSCItemNavigation::")
BUY_RE = re.compile(r"Send(?:Shop|StandardItem)BuyRequest> .*?shopName\[([^\]]*)\].*?client_price\[([\d.]+)\].*?itemName\[([^\]]+)\] quantity\[(\d+)\]")
BOUGHT_RE = re.compile(r"RmShopFlowResponse> .*?result\[(\w+)\](?: type\[(\w+)\])?")
ATTACH_RE = re.compile(r"<AttachmentReceived> Player\[([^\]]+)\] Attachment\[[^,\]]*, ([^,\]]+), (\d+)\] Status\[persistent\] Port\[([^\]]+)\]")
MOVE_RE = re.compile(r"<Add Inventory Management Move> .*?Type\[(Store|Move)\] SourceInventory\[([^\]]*)\] TargetInventory\[([^\]]*)\] ItemClass\[((?:\[[^\]]*\] ?)+|[^\]]+)\] StoredEntity\[([^\]]*)\]")
STORE_RE = re.compile(r"<Inventory Mgmt Request Queued> .*?Type\[Store\] .*?Target Inventory\[([^\]]*)\].*? Item\[(\S+?)_(\d{9,})[\] ]")
SAVE_RE = re.compile(r"<Loadout Save Entries> The loadout save of entity (\d+) ")
PART_RE = re.compile(r"\s(Attach|Detach) EntityId\[(\d+)\], EntityClass\[([^\]]+)\], Parent\[\d+\], Port\[([^\]]+)\]")
HURT_RE = re.compile(r'Added notification "(Minor|Moderate|Severe) Injury Detected - (Head|Torso|Left arm|Right arm|Left leg|Right leg) - Tier (\d)', re.I)
BED_RE = re.compile(r'Added notification "Medical Bed: ')
ONE_EACH = {"Armor_Helmet", "Armor_Torso", "Armor_Arms", "Armor_Legs", "Armor_Undersuit", "backpack"}      # ports that hold one item
WORN_PORTS = {"Armor_Helmet", "helmethook_attach", "Armor_Torso", "Armor_Arms", "Armor_Legs", "Armor_Undersuit", "backpack", "wep_sidearm",
              "wep_stocked_2", "wep_stocked_3", "utility_attach_1", "utility_attach_2", "Eye_Accessories_ItemPort"}
LEARN_HINT = re.compile(r"hangar|Location\[|channel|control token|Spawn|ASOP|Inventory|Quantum", re.I)


class State:
    """Builds a picture of the player's own ships from Game.log.

    Ownership comes from ship voice channels ('<Ship> : <owner>'), so friends' ships, loaners
    you ride in and Arena Commander rides are ignored. Locations are only marked certain when
    the log says where the ship was left: the player's hangar unloading with the ship in it,
    an ASOP retrieval at a known location, or a known location seen after boarding."""

    def __init__(self):
        self.player = None
        self.online = False
        self.loc = None
        self.loc_seen = None
        self.ships = {}          # entity id -> record
        self.cur = None          # entity id of the own ship we're flying
        self.label = None        # its channel name, e.g. "Aegis Idris-P"
        self.own = False         # last channel joined was one of our ships
        self.board_ts = None
        self.spawned = None      # entity id just retrieved at ASOP, waiting for its name
        self.buys, self.buying = [], None
        self.fits, self.fit = [], None
        self.gear = {}           # item entity id -> where it is now
        self.hurt = {}           # body part -> injury; the game never says when one is healed, so it becomes a "maybe"
        self.left = None         # (entity id, time) of the ship we got out of last
        self.aboard = None       # name of the ship you're in right now, from telemetry
        self.live_until = 0.0    # while game telemetry is streaming, the current location is always fresh
        self.events, self.learn, self.scans = [], [], []
        self.ts = None
        self.dirty = False

    def ev(self, kind, text):
        self.events.append({"t": self.ts, "kind": kind, "text": text})
        del self.events[:-300]
        self.dirty = True

    def set_loc(self, name, why):
        if name:
            if name != self.loc:
                self.ev("location", f"At {name} ({why})")
            self.loc, self.loc_seen = name, self.ts

    def ship(self, eid, code=None, label=None):
        s = self.ships.setdefault(eid, {"eid": eid, "code": None, "label": None, "loc": None, "sure": False,
                                        "how": None, "seen": None})
        if code and not s["code"]:
            s["code"] = code
        if label:
            s["label"] = label
        s["seen"] = self.ts
        self.dirty = True
        return s

    def put(self, eid, loc, sure, how):
        s = self.ship(eid)
        if loc and (sure or not s["sure"] or (s["seen"] or "") <= (self.ts or "")):
            s["loc"], s["sure"], s["how"] = loc, bool(sure), how
            self.ev("park", f"{s['label'] or ship_name(s['code']) or 'Ship ' + eid}: {loc}{'' if sure else ' (not certain)'} - {how}")

    def apply(self, line, learn=False):
        m = TS_RE.match(line)
        if m:
            self.ts = m.group(1)
        hit = False
        if not self.player and (m := HANDLE_RE.search(line)):
            self.player = m.group(1)
            hit = True
        if LOGIN_RE.search(line) and not self.online:
            self.online = True
            self.ev("login", "Joined the game")
            hit = True
        if QUIT_RE.search(line):
            self.cur, self.online, self.own, self.label = None, False, False, None
            self.ev("quit", "Game closed")
            hit = True
        if m := INVLOC_RE.search(line):
            where = place(m.group(1))
            self.set_loc(where, "opened local inventory")
            if where and self.left and not self.cur and within(self.left[1], self.ts, 5):   # where we just parked
                seen = self.ships[self.left[0]]["seen"]
                self.put(self.left[0], where, True, "local inventory opened after parking")
                self.ships[self.left[0]]["seen"] = seen
                self.left = None
            hit = True
        if m := ROUTE_RE.search(line):
            if self.own:
                self.set_loc(place(m.group(1)) or known_name(m.group(1)), "route planning")
            hit = True
        if m := MARKER_RE.search(line):
            eid = str(int(m.group(1)) - 1)       # the marker's id is the vehicle's id + 1
            where = hangar_place(m.group(2), m.group(3))
            self.put(eid, where, where is not None, "in your hangar")
            hit = True
        if m := SPAWN_RE.search(line):
            eid = m.group(1)
            fresh = within(self.loc_seen, self.ts, 30)
            self.put(eid, self.loc, bool(fresh), "retrieved at ASOP")
            self.spawned = eid
            hit = True
        if m := CHAN_JOIN_RE.search(line):
            owner = (m.group(2) or "").strip()
            self.own = bool(owner) and (owner == self.player or not self.player)
            self.label = m.group(1).strip() if self.own else None
            if self.own:
                self.board_ts = self.ts
                if self.spawned:
                    self.ship(self.spawned, label=self.label)
                    self.spawned = None
            self.left = None
            hit = True
        if (m := NAV_RE.search(line)) and self.own and not self.cur:
            self.cur = m.group(2)                 # first ship id seen after boarding our ship
            self.ship(self.cur, m.group(1), self.label)
            hit = True
        if m := RELEASE_RE.search(line):
            if self.own or m.group(2) in self.ships:
                self.cur = m.group(2)
                self.ship(self.cur, m.group(1), self.label if self.own else None)
                self.leave("left pilot seat")
            hit = True
        if "Added notification" in line:
            if m := HURT_RE.search(line):
                self.hurt[m[2].lower()] = {"level": m[1].lower(), "tier": int(m[3]), "maybe": False, "t": self.ts or ""}
                self.dirty = hit = True
            elif BED_RE.search(line):
                self.maybe_healed()
                hit = True
        if "buyrequest>" in line.lower() or "RmShopFlowResponse>" in line:
            hit = self.shop(line) or hit
        elif "<AttachmentReceived>" in line or "Inventory Management Move>" in line or "Inventory Mgmt Request Queued>" in line:
            hit = self.wear(line) or hit
        elif "Loadout Save" in line or " EntityId[" in line:
            hit = self.refit(line) or hit
        if learn and not hit and LEARN_HINT.search(line) and len(self.learn) < 4000:
            self.learn.append(line)

    def maybe_healed(self):
        for h in self.hurt.values():
            h["maybe"] = True

    def shop(self, line):
        """Purchases: the request names the item, the answer after it says whether it went through."""
        if m := BUY_RE.search(line):
            self.buying = (self.ts, m[1], float(m[2]), m[3], int(m[4]))
            return True
        if (m := BOUGHT_RE.search(line)) and self.buying:
            t, shop, price, code, qty = self.buying
            self.buying = None
            if m[1] == "Success" and (m[2] or "Buying") == "Buying" and (items.is_gear(code) or items.is_part(code)):
                where = place(shop) or self.loc
                d = items.describe(code)
                title = re.sub(r"(SCShop|Entity|ITEM)(_|$)", "", shop)
                title = re.sub(r"_?(Area18|Lorville|NewBabbage|Orison|Levski|GrimHex)$", "", title, flags=re.I).replace("_", " ").strip()
                self.buys.append({**d, "id": f"buy-{t}-{code}", "t": t, "qty": qty, "price": round(price), "shop": title, "loc": where,
                                  "kind": "part" if items.is_part(code) else "gear"})
                self.ev("bought", f"{qty} x {d['name']} at {title}")
            return True
        return False

    def wear(self, line):
        """Your own armor, clothes and weapons: worn now, or put away and where."""
        if m := ATTACH_RE.search(line):
            _who, code, eid, port = m.groups()
            if int(eid) < 300_000_000_000:           # the stand-in character shown while loading, not yours
                return True
            if port == "Body_ItemPort":              # you just loaded in: what follows is everything you have on
                self.maybe_healed()
                for k, g in list(self.gear.items()):
                    if g["worn"]:
                        g.update(worn=False, loc=None, t=self.ts)
                    elif g["loc"] == "On person":        # was in a pocket or backpack last session: can't tell any more
                        del self.gear[k]
            elif port in WORN_PORTS and (items.is_gear(code) or port.startswith("Armor_") or port == "Eye_Accessories_ItemPort") and not items.SKIP.search(code):
                if port in ONE_EACH:             # it took the place of the one before
                    for g in self.gear.values():
                        if g["worn"] and g.get("port") == port and g["eid"] != eid:
                            g.update(worn=False, loc=None)
                self.keep(eid, code, "On person", True)
                self.gear[eid]["port"] = port
            return True
        if m := MOVE_RE.search(line):
            kind, src, dst, what, ent = m.groups()
            codes = re.findall(r"\[([^\[\]]+)\]", what) if what.startswith("[") else [what]      # several moved at once are listed together
            box = src if kind == "Store" else dst
            e = re.search(r"_(\d{9,})$", ent)
            loc = self.loc if ":Location:" in box else "On person" if ":Container:" in box else None
            if loc and (e or kind == "Move"):
                for code in dict.fromkeys(codes):
                    n, was = codes.count(code), self.gear.get("class-" + code)
                    if was and was.get("part") and was["loc"] == loc and (":Location:" in src) != (":Location:" in dst):
                        n += was["n"]                # the same part again, one at a time
                    self.stow(code, loc, e[1] if e and len(codes) == 1 else None, n)
            return True
        if m := STORE_RE.search(line):               # put away straight from your hands: this line has the real destination
            box, code, eid = m.groups()
            loc = self.loc if ":Location:" in box else "On person" if ":Container:" in box else None
            if loc:
                self.stow(code, loc, eid, 1)
            return True
        return False

    def stow(self, code, loc, eid, n):
        if items.is_gear(code) or items.is_loose_part(code):
            self.keep(eid or "class-" + code, code, loc, False)
            if items.is_loose_part(code):
                d = items.describe(code)
                self.gear[eid or "class-" + code].update(part=True, n=n, **{k: d[k] for k in ("slot", "size", "grade")})

    def keep(self, eid, code, loc, worn):
        d = items.describe(code)
        self.gear.pop(eid, None)
        self.gear[eid] = {"eid": eid, "code": code, "name": d["name"], "known": d["known"], "loc": loc, "worn": worn, "t": self.ts}
        self.dirty = True

    def refit(self, line):
        """Loadout saves: which ship, which parts came off and which went on."""
        if m := SAVE_RE.search(line):
            self.fit = {"id": f"fit-{self.ts}-{m[1]}", "t": self.ts, "eid": m[1], "loc": self.loc, "on": [], "off": []}
            self.fits.append(self.fit)
            self.dirty = True
            return True
        if "Loadout Save Port Occupancy" in line:
            self.fit = None
            return True
        if self.fit and (m := PART_RE.search(line)):
            d = items.describe(m[3], m[4])
            if m[1] == "Attach":                     # it's on a ship now, not loose
                for k in [k for k, g in self.gear.items() if g.get("part") and g["code"] == m[3]]:
                    del self.gear[k]
            self.fit["on" if m[1] == "Attach" else "off"].append({k: d[k] for k in ("code", "name", "slot", "size", "grade")})
            self.dirty = True
            return True
        return False

    def leave(self, why):
        fresh = self.loc and ((self.loc_seen or "") >= (self.board_ts or "") or time.time() < self.live_until)
        self.put(self.cur, self.loc if fresh else None, bool(fresh), why)
        self.left = (self.cur, self.ts)
        self.cur = None

    def snapshot(self):
        ships = []
        for eid, s in sorted(self.ships.items(), key=lambda kv: kv[1]["seen"] or "", reverse=True):
            name = s["label"] or ship_name(s["code"])
            if not s["loc"]:
                continue
            ships.append({"eid": eid, "code": s["code"] or name, "name": name, "label": s["label"], "loc": s["loc"],
                          "sure": s["sure"], "how": s["how"], "seen": s["seen"]})
        return {"v": VERSION, "kind": "hangar-ledger-companion", "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "player": self.player, "online": self.online, "location": self.loc,
                "ships": ships, "events": self.events[-150:], "scans": self.scans[-60:],
                "buys": self.buys[-100:], "gear": self.gear_now(),
                "fits": [{**f, "ship": self.ship_label(f["eid"])} for f in self.fits[-60:] if f["on"] or f["off"]]}

    def gear_now(self):
        """One entry per item: the one you're wearing if any, else wherever it was last put."""
        best = {}
        for g in self.gear.values():
            b = best.get(g["code"])
            rank = (g["worn"], g["loc"] is not None, g["t"] or "")
            if b is None or rank > (b["worn"], b["loc"] is not None, b["t"] or ""):
                best[g["code"]] = g
        return sorted(best.values(), key=lambda g: g["t"] or "")[-400:]

    def ship_label(self, eid):
        s = self.ships.get(eid)
        return (s["label"] or ship_name(s["code"])) if s else None


def current_build(gamelog):
    try:
        with open(gamelog, "rb") as f:
            head = f.read(4096).decode("utf-8", "replace")
    except OSError:
        return None
    m = re.search(r"Build\((\d+)\)", head)
    return m.group(1) if m else None


def read_lines(path):
    with open(path, "rb") as f:
        for raw in f:
            yield raw.decode("utf-8", "replace").rstrip("\r\n")


def write(st, out, learn):
    out.mkdir(parents=True, exist_ok=True)
    tmp = out / "companion.json.tmp"
    tmp.write_text(json.dumps(st.snapshot(), ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, out / "companion.json")
    if learn and st.learn:
        (out / "learn.txt").write_text("\n".join(st.learn[-4000:]), encoding="utf-8")
    st.dirty = False


LOCK = threading.Lock()


def ship_names(st):
    """Ship names the game itself has used, for matching scans."""
    with LOCK:
        return sorted({s.get("label") or "" for s in st.ships.values()} - {""}) if st is not None else []


def run_scan(st, out, kind, image=None, stamp=None):
    import scanner
    stamp = stamp or datetime.now().strftime("%Y%m%d-%H%M%S")
    try:
        sc = scanner.scan(kind, out / "scans", stamp, image, ship_names(st))
    except Exception as e:  # noqa: BLE001 - report and keep running
        log(f"  Scan failed: {e}")
        return None
    sc["t"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if image and stamp:                          # re-read screenshot: keep the time it was taken
        try:
            sc["t"] = datetime.strptime(stamp, "%Y%m%d-%H%M%S").astimezone(timezone.utc).isoformat(timespec="seconds")
        except ValueError:
            pass
    sc["id"] = stamp + "-" + kind
    r = sc["result"]
    if kind == "asop":
        here = None if image else (st.loc if st is not None else None)   # an old screenshot says nothing about where we are now
        if here:
            try:
                (out / "scans" / f"{stamp}-{kind}.at.txt").write_text(here, encoding="utf-8")
            except OSError:
                pass
        for e in r:                      # "<you>'s Medium Hangar": your hangar at the station you're at
            if e.get("hangar") and not e.get("loc"):
                e["loc"] = here
        log(f"  ASOP scan: {len(r)} ships read")
        for e in r:
            log(f"    {e['ship']:<40} {e['loc'] or '?':<34} {e['status'] or ''}")
    else:
        log(f"  Loadout scan: {r['ship'] or 'ship not recognised'}, {len(r['comps'])} components"
              + (f", livery {r['livery']}" if r.get("livery") else ""))
        for c in r["comps"]:
            log(f"    {c['slot']:<16} {c['item']}  {c['grade']}")
    if not (r if kind == "asop" else (r["comps"] or r.get("livery"))):
        log(f"  Nothing recognised. The screenshot and text were saved in {out / 'scans'}; include them in a problem report if you like.")
    if st is None:
        return sc
    with LOCK:
        st.scans.append(sc)
        st.dirty = True
        write(st, out, False)
    return sc


SCAN_BUSY = threading.Lock()
LAST_PRESS = [0.0]


def trigger(st, out, kind, how):
    """Run one scan in the background; ignore repeats while one is running."""
    now = time.time()
    if not OPTS["hotkeys"]:
        return
    if now - LAST_PRESS[0] < 1.5 or not SCAN_BUSY.acquire(blocking=False):
        return
    LAST_PRESS[0] = now
    log(f"Hotkey for {kind} scan received ({how}).")

    def work():
        try:
            beep(880, 80)
            sc = run_scan(st, out, kind)
            r = sc and sc["result"]
            read = r if kind == "asop" else r and (r["comps"] or r.get("livery"))
            beep(1320 if read else 330, 150)
        except Exception:  # noqa: BLE001
            log("Scan crashed:\n" + traceback.format_exc())
            beep(330, 300)
        finally:
            SCAN_BUSY.release()
    threading.Thread(target=work, daemon=True).start()


def beep(freq, ms):
    try:
        import winsound
        winsound.Beep(freq, ms)
    except Exception:  # noqa: BLE001 - sound is only a courtesy
        pass


OPTS = {"hotkeys": True}
KEYS = {1: ("asop", 0x78, "Ctrl+Alt+F9"), 2: ("loadout", 0x79, "Ctrl+Alt+F10")}


def hotkeys(owner, out):
    """Registered system hotkeys (the normal way)."""
    try:
        import ctypes, ctypes.wintypes as wt
        user32 = ctypes.windll.user32
        ok = 0
        for i, (kind, vk, label) in KEYS.items():
            if not OPTS["hotkeys"]:
                break
            if user32.RegisterHotKey(None, i, 0x0001 | 0x0002 | 0x4000, vk):
                ok += 1
                log(f"Hotkey {label} ready: scan {'ASOP Fleet Manager' if kind == 'asop' else 'Vehicle Loadout Manager tab'}")
            else:
                log(f"Could not register {label} (error {ctypes.GetLastError()}); the backup key watcher will still catch it.")
        if ok:
            beep(1000, 60); beep(1500, 60)
        msg = wt.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
            if msg.message == 0x0312 and msg.wParam in KEYS:
                trigger(owner.st, out, KEYS[msg.wParam][0], "system hotkey")
    except Exception:  # noqa: BLE001
        log("Hotkey listener stopped:\n" + traceback.format_exc())


def key_watch(owner, out):
    """Backup: look at the key state directly, in case the game swallows system hotkeys."""
    try:
        import ctypes
        down = ctypes.windll.user32.GetAsyncKeyState
        held = set()
        while True:
            time.sleep(0.05)
            mods = (down(0x11) & 0x8000) and (down(0x12) & 0x8000)
            for kind, vk, _label in KEYS.values():
                if mods and down(vk) & 0x8000:
                    if vk not in held:
                        held.add(vk)
                        trigger(owner.st, out, kind, "key watcher")
                else:
                    held.discard(vk)
    except Exception:  # noqa: BLE001
        log("Key watcher stopped:\n" + traceback.format_exc())


def retry_failed(st, out):
    """Screenshots whose scan failed (no .json next to them) are read again at start-up."""
    folder = out / "scans"
    if not folder.is_dir():
        return
    cutoff = time.time() - 2 * 86400            # only recent ones: older screenshots may predate a patch
    todo = [p for p in sorted(folder.glob("*-*.png"))
            if not p.stem.endswith("-boost") and not p.with_suffix(".json").exists() and p.stat().st_mtime > cutoff]
    if todo:
        log(f"Re-reading {len(todo)} screenshot(s) whose scan failed earlier...")
    for p in todo:
        stamp, _, kind = p.stem.rpartition("-")
        if kind in ("asop", "loadout"):
            with SCAN_BUSY:
                run_scan(st, out, kind, image=p, stamp=stamp)


def restore_scans(st, out):
    """Bring back recent scans after a restart, so none are lost before the ledger has synced them."""
    import scanner
    folder, n = out / "scans", 0
    cutoff = datetime.now().timestamp() - 2 * 86400
    have = {s.get("id") for s in st.scans}
    old, ready = [], {}                          # scans this version has already read don't need reading again
    try:                                         # weapons seen by telemetry are only kept in companion.json
        kept = json.loads((out / "companion.json").read_text(encoding="utf-8")).get("scans", [])
        old = [s for s in kept if str(s.get("id", "")).startswith("tel-")]
        ready = {s["id"]: s for s in kept if s.get("id") and s.get("v") == scanner.VERSION and s.get("t")}
    except (OSError, ValueError, AttributeError):
        pass
    for p in sorted(folder.glob("*-*.json")) if folder.is_dir() else []:
        stamp, _, kind = p.stem.rpartition("-")
        try:
            when = datetime.strptime(stamp, "%Y%m%d-%H%M%S").astimezone(timezone.utc)
            if kind not in ("asop", "loadout") or when.timestamp() < cutoff or p.stem in have:
                continue
            if p.stem in ready:
                old.append(ready[p.stem])
                n += 1
                continue
            sc = scanner.reparse(kind, folder, stamp, ship_names(st))
            at = folder / f"{p.stem}.at.txt"
            here = at.read_text(encoding="utf-8").strip() if at.exists() else None
            for e in sc["result"] if kind == "asop" else []:
                if e.get("hangar") and not e.get("loc"):
                    e["loc"] = here
            sc.update(id=p.stem, t=when.isoformat(timespec="seconds"))
            old.append(sc)
            n += 1
        except Exception as e:  # noqa: BLE001 - one bad file mustn't stop the rest
            log(f"  Could not restore {p.name}: {e}")
    with LOCK:
        st.scans = old + [s for s in st.scans if s.get("id") not in {o["id"] for o in old}]
        st.dirty = True
    if n:
        log(f"Restored {n} scan(s) from the last two days.")



LINES = []                       # the last log lines, for the Settings page and problem reports
LOG_FILE = [None]


def log(text):
    line = f"{datetime.now():%Y-%m-%d %H:%M:%S}  {text}"
    LINES.append(line)
    del LINES[:-400]
    if LOG_FILE[0]:
        try:
            if LOG_FILE[0].exists() and LOG_FILE[0].stat().st_size > 2_000_000:
                os.replace(LOG_FILE[0], LOG_FILE[0].with_suffix(".old.log"))
            with open(LOG_FILE[0], "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except OSError:
            pass


CHANNELS = ("LIVE", "HOTFIX", "PTU", "EPTU", "TECH-PREVIEW")


def installs():
    """Every Star Citizen folder we can find: the launcher's own log first, then the usual places."""
    found, seen = [], set()

    def add(folder):
        folder = Path(folder)
        key = str(folder).lower()
        if key in seen:
            return
        seen.add(key)
        try:
            if (folder / "Game.log").is_file() or (folder / "Data.p4k").is_file():
                log_file = folder / "Game.log"
                found.append({"path": str(folder), "channel": folder.name, "used": log_file.stat().st_mtime if log_file.is_file() else 0})
        except OSError:
            pass

    for lf in (Path(os.environ.get("APPDATA", "")) / "rsilauncher" / "logs").glob("log*.log"):
        try:
            text = lf.read_bytes()[-3_000_000:].decode("utf-8", "replace").replace("\\\\", "\\")
        except OSError:
            continue
        for m in re.finditer(r"[A-Za-z]:\\[^\"'<>|*?\r\n]{0,200}?StarCitizen\\(?:%s)\b" % "|".join(CHANNELS), text):
            add(m[0])
    drives = [d for d in string.ascii_uppercase[2:] if os.path.exists(f"{d}:\\")] if os.name == "nt" else []
    for d in drives:
        for base in (r"Program Files\Roberts Space Industries\StarCitizen", r"Roberts Space Industries\StarCitizen",
                     r"Games\Roberts Space Industries\StarCitizen", r"Games\StarCitizen", r"RSI\StarCitizen", r"StarCitizen"):
            for ch in CHANNELS:
                add(Path(f"{d}:\\") / base / ch)
    return sorted(found, key=lambda f: (f["channel"] != "LIVE", -f["used"]))


def game_folder(text):
    """Turn whatever was typed or picked (Game.log, LIVE, or the StarCitizen folder) into the folder that holds Game.log."""
    p = Path(str(text or "").strip().strip('"'))
    if not str(text or "").strip():
        return None
    if p.name.lower() == "game.log":
        p = p.parent
    for c in (p, *(p / ch for ch in CHANNELS), *(p / "StarCitizen" / ch for ch in CHANNELS)):
        try:
            if (c / "Game.log").is_file() or (c / "Data.p4k").is_file():
                return c
        except OSError:
            pass
    return None


def tidy_scans(out, days=14):
    """Screenshots are only kept for two weeks."""
    folder, cutoff = out / "scans", time.time() - days * 86400
    for p in folder.glob("*") if folder.is_dir() else []:
        try:
            if p.is_file() and p.stat().st_mtime < cutoff:
                p.unlink()
        except OSError:
            pass


class Tracker:
    """Runs everything in the background; the app starts, stops and restarts it when settings change."""

    def __init__(self, out, hub=None):
        self.out, self.st, self.hub = Path(out), State(), hub
        self.stop = threading.Event()
        self.thread = None
        self.status = {"log": "off", "build": None, "folder": None, "telemetry": "off", "names": 0}
        self.tel_stop = threading.Event()
        self.keys_on = False

    # settings -------------------------------------------------------------
    def start(self, folder):
        self.halt()
        self.stop = threading.Event()
        self.status.update(folder=str(folder) if folder else None, log="starting" if folder else "off", build=None)
        if folder:
            self.thread = threading.Thread(target=self._run, args=(Path(folder), self.stop), daemon=True)
            self.thread.start()

    def halt(self):
        self.stop.set()
        self.tel_stop.set()
        if self.thread and self.thread.is_alive():
            self.thread.join(20)
        self.thread = None

    def telemetry(self):
        """(Re)start the telemetry reader with the saved passphrase, or stop it if there is none."""
        import telemetry
        self.tel_stop.set()
        self.tel_stop = threading.Event()
        if not telemetry.available():
            self.status["telemetry"] = "missing"
            return
        pp = telemetry.load_passphrase(self.out)
        if not pp:
            self.status["telemetry"] = "off"
            return
        self.status["telemetry"] = "waiting"
        threading.Thread(target=telemetry.run, args=(self.st, pp, LOCK, log, place, known_name, self.tel_stop,
                                                     lambda s: self.status.__setitem__("telemetry", s), self.hub), daemon=True).start()

    # the work --------------------------------------------------------------
    def _run(self, folder, stop):
        try:
            self._follow(folder, stop)
        except Exception:  # noqa: BLE001
            self.status["log"] = "error"
            log("Tracking stopped:\n" + traceback.format_exc())

    def _follow(self, folder, stop):
        out, gamelog = self.out, folder / "Game.log"
        out.mkdir(parents=True, exist_ok=True)
        tidy_scans(out)
        while not gamelog.is_file():
            self.status["log"] = "missing"
            if stop.wait(5):
                return
        n = items.load(folder / "Data" / "Localization" / "english" / "global.ini")
        self.status["names"] = len(items.NAMES)
        log(f"Item names: {len(items.NAMES)} ({n} from the game folder).")
        while True:
            build = current_build(gamelog)
            self.status.update(build=build, log="reading")
            st = State()
            with LOCK:
                self.st = st
            if os.name == "nt" and not self.keys_on:
                self.keys_on = True
                threading.Thread(target=hotkeys, args=(self, out), daemon=True).start()
                threading.Thread(target=key_watch, args=(self, out), daemon=True).start()
            backups = sorted((folder / "logbackups").glob("*.log"), key=lambda p: p.stat().st_mtime)
            if build:                           # a patch can move or reset ships: only trust this game version's logs
                backups = [p for p in backups if f"Build({build})" in p.name]
            log(f"Game build {build or '?'}: reading {len(backups[-30:])} older log(s) from this version.")
            for b in backups[-30:]:
                st.player = None
                for ln in read_lines(b):
                    st.apply(ln)
                if st.cur:
                    st.leave("session ended")
                st.own, st.label, st.online = False, None, False
                if stop.is_set():
                    return
            st.player = None
            with open(gamelog, "rb") as f:
                data = f.read()
            pos, buf = data.rfind(b"\n") + 1, b""
            for raw in data[:pos].split(b"\n"):
                st.apply(raw.decode("utf-8", "replace").rstrip("\r"))
            del data
            restore_scans(st, out)
            if os.name == "nt":
                threading.Thread(target=retry_failed, args=(st, out), daemon=True).start()
            with LOCK:
                write(st, out, False)
            self.telemetry()                    # after the old logs, so live and old locations can't mix
            self.status["log"] = "watching"
            log(f"Ready: {len(st.ships)} ships seen, {len(st.buys)} purchases, {len(st.gear)} items. Watching for new events.")
            last_write = time.time()
            while not stop.wait(2):
                try:
                    size = gamelog.stat().st_size
                except OSError:
                    continue
                if size < pos:                  # new session: the game started a new log
                    pos, buf = 0, b""
                    st.player = None
                    log("New game session detected.")
                    now = None
                    for _ in range(15):             # the build number is written a moment after the log appears
                        now = current_build(gamelog)
                        if now or stop.wait(1):
                            break
                    if now and build and now != build:
                        log(f"The game was updated ({build} -> {now}). Starting fresh from the new version.")
                        break
                if size > pos:
                    with open(gamelog, "rb") as f:
                        f.seek(pos)
                        chunk = f.read()
                    pos += len(chunk)
                    *lines, buf = (buf + chunk).split(b"\n")
                    n = len(st.events)
                    with LOCK:
                        for raw in lines:
                            st.apply(raw.decode("utf-8", "replace").rstrip("\r"))
                    for e in st.events[n:]:
                        log("  " + e["text"])
                if st.dirty and time.time() - last_write > 3:
                    with LOCK:
                        write(st, out, False)
                    last_write = time.time()
            else:
                return
