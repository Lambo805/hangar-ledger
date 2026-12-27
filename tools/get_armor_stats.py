"""Collects armor stats from the Star Citizen Wiki's public data service into src/armor_stats.json. Run it after a game patch:

    python tools/get_armor_stats.py

Source: api.star-citizen.wiki, Star Citizen Wiki, CC BY-SA 4.0, shortened. Only public pages are asked for, one a second.
"""
import collections, json, re, time, urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "src" / "armor_stats.json"
RESIST = ("physical", "energy", "distortion", "thermal", "biochemical", "stun", "impact")
PORTS = (("wep_stocked", "long weapon"), ("wep_sidearm", "sidearm"), ("magazine", "magazine"), ("grenade", "throwable"), ("gadget", "gadget"),
         ("medpen", "MedPen"), ("oxypen", "OxyPen"), ("utility", "utility item"), ("backpack", "backpack"))


def tidy(d):
    suit = d.get("suit_armor") or d.get("clothing") or {}
    said = {x["name"]: x["value"] for x in d.get("description_data") or []}
    change = suit.get("damage_resistance_map") or {}
    rad = suit.get("radiation_resistance") or {}
    ports = collections.Counter(label for p in d.get("ports") or [] for start, label in PORTS if str(p.get("name", "")).lower().startswith(start))
    row = {"name": d["name"], "type": said.get("Item Type") or d.get("sub_type_label") or "", "slot": d.get("classification_label") or "",
           "maker": (d.get("manufacturer") or {}).get("name") or "",
           "resist": {k: round(-100 * change[k + "_change"]) for k in RESIST if change.get(k) is not None},
           "temp": [suit.get("temp_resistance_min"), suit.get("temp_resistance_max")],
           "rad": rad.get("maximum_radiation_capacity"), "scrub": rad.get("radiation_dissipation_rate"), "g": suit.get("gforce_resistance"),
           "store": round(((d.get("inventory") or {}).get("scu") or 0) * 1e6), "mass": d.get("mass"), "ports": dict(ports)}
    if row["temp"][0] is None:
        row["temp"] = None
    return {k: v for k, v in row.items() if v not in (None, "", {}, 0)}


def main():
    items, page, last, version = {}, 1, 1, ""
    while page <= last:
        ask = urllib.request.Request(f"https://api.star-citizen.wiki/api/armor?limit=100&page={page}",
                                     headers={"User-Agent": "hangar-ledger", "Accept": "application/json"})
        got = json.load(urllib.request.urlopen(ask, timeout=60))
        last = got["meta"]["last_page"]
        for d in got["data"]:
            items[d["class_name"].lower()] = tidy(d)
            version = max(version, str(d.get("version") or ""))
        page += 1
        time.sleep(1)
    if len(items) < 1000:
        raise SystemExit(f"Only {len(items)} pieces came back, so the old file is kept.")
    OUT.write_text(json.dumps({"source": "Star Citizen Wiki (starcitizen.tools), CC BY-SA 4.0, shortened", "game": re.sub(r"-.*", "", version),
                               "items": dict(sorted(items.items()))}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(items)} pieces, {OUT.stat().st_size // 1024} KB, game {version}")


if __name__ == "__main__":
    main()
