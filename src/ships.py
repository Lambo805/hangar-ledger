"""Finds the 3D model for a ship. The models are made on this PC by tools/build_ship_models.py and are never part of the app:
they come from game artwork, which may not be shared. The app's own ship (web/generic-ship.bin) stands in for the rest."""
import json, re, unicodedata
from pathlib import Path

DEFAULT = Path(r"D:\mobiDex\ship_models")       # where the model builder puts them
PLAIN = {"edition", "frigate", "starlifter"}    # words the game and the ledger don't both use
_cache = {}


def folder(chosen, data):
    if chosen:
        return Path(chosen)
    return next((p for p in (Path(data) / "ships", DEFAULT) if p.is_dir()), DEFAULT)


def models(where):
    """{class name: (file, display name, words of the name)}"""
    try:
        stamp = (str(where), where.stat().st_mtime_ns, (where / "index.json").stat().st_mtime_ns)
    except OSError:
        stamp = (str(where), 0, 0)
    if _cache.get("stamp") != stamp:
        try:
            names = json.loads((where / "index.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            names = {}
        _cache.update(found={p.stem: (p, names.get(p.stem, p.stem.replace("_", " ")), words(names.get(p.stem, p.stem)))
                             for p in sorted(where.glob("*.ship"))} if where.is_dir() else {}, stamp=stamp)
    return _cache["found"]


def words(name):
    flat = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode().lower()
    return set(re.findall(r"[a-z0-9]+", flat.replace("consolidated outland", "c o").replace("_", " ")))


def by_name(where, name):
    """(class name, is it this exact ship) for a name as the ledger writes it, else None."""
    want, best = words(name), None
    for cls, (_, _, have) in models(where).items():
        if not (want <= have or have <= want) or len(want & have) < 2:
            continue
        odd = (want ^ have) - PLAIN
        score = (-len(odd), -len(want ^ have), -len(cls), cls)      # the plainest version wins
        if best is None or score > best[0]:
            best = (score, cls, not odd)
    return best[1:] if best else None


def find(where, cls, name=""):
    """(file, display name, is it this exact ship) for a class name and name from the game, else None."""
    all_, low = models(where), str(cls).strip().lower()
    hit = next((c for c in all_ if c.lower() == low), None) if low else None
    exact = hit is not None
    if not hit and name:
        same = by_name(where, name)
        if same and same[1]:
            hit, exact = same
    if not hit:             # RSI_Aurora_MR -> RSI_Aurora_GS_MR, DRAK_Cutlass_Black_Mission_X -> DRAK_Cutlass_Black
        want, best = low.split("_"), None
        for c in all_ if len(want) > 1 else ():
            have = c.lower().split("_")
            if have[:2] == want[:2]:
                score = (len(set(want) & set(have)), -len(set(have) - set(want)), -len(c))
                if best is None or score > best[0]:
                    best = (score, c)
        hit = best and best[1]
    return (*all_[hit][:2], exact) if hit else None
