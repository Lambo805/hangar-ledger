"""Checks the on-foot figure's data: injuries and worn armor from log lines, stats, model lookup. Run: python test_person.py"""
import gzip, json, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
import person, tracker

bad = 0


def check(name, ok):
    global bad
    bad += not ok
    print("ok  " if ok else "FAIL", name)


def hurt(t, text):
    return f'<{t}> [Notice] <SHUDEvent_OnNotification> Added notification "{text}" [2] to queue. New queue size: 1'


def put(t, code, eid, port):
    return f"<{t}> [Notice] <AttachmentReceived> Player[Tester] Attachment[{code}_{eid}, {code}, {eid}] Status[persistent] Port[{port}] Elapsed[1.0] [Team_CoreGameplayFeatures][Inventory]"


T = "2099-01-01T00:00:{:02d}.000Z"
st = tracker.State()
st.apply(put(T.format(1), "body_01_noMagicPocket", 989441189406, "Body_ItemPort"))
st.apply(put(T.format(2), "rsi_explorer_armor_light_core_01_01_concierge", 989441189407, "Armor_Torso"))
st.apply(put(T.format(2), "vgl_armor_medium_helmet_01_01_03", 989441189408, "Armor_Helmet"))
me = person.now(st, {})
check("worn pieces with their slots", [w["slot"] for w in me["worn"]] == ["helmet", "torso"])
check("stats and weight", me["worn"][1]["weight"] == "light" and me["worn"][1]["stats"]["resist"]["physical"] == 20)
st.apply(put(T.format(3), "cds_armor_heavy_core_01_01_01", 989441189409, "Armor_Torso"))
check("a new chest replaces the old one", [w["code"] for w in person.now(st, {})["worn"] if w["slot"] == "torso"] == ["cds_armor_heavy_core_01_01_01"])
for n, (code, port) in enumerate((("kap_combat_heavy_core_01_02_01", "Armor_Torso"), ("kap_combat_heavy_arms_01_02_01", "Armor_Arms"), ("some_new_name_01", "Armor_Legs"))):
    st.apply(put(T.format(3), code, 989441189420 + n, port))
check("pieces without 'armor' in their code", [w["code"] for w in person.now(st, {})["worn"] if w["slot"] != "helmet"] == ["kap_combat_heavy_core_01_02_01", "kap_combat_heavy_arms_01_02_01", "some_new_name_01"])
st.apply(put(T.format(4), "vgl_armor_medium_helmet_01_01_03", 989441189408, "helmethook_attach"))
check("a helmet on the belt isn't on the head", not [w for w in person.now(st, {})["worn"] if w["slot"] == "helmet"])

st.apply(hurt(T.format(5), "Minor Injury Detected - Left arm - Tier 3 Treatment Required : "))
st.apply(hurt(T.format(6), "Severe Injury Detected - Left arm - Tier 1 Treatment Required : "))
st.apply(hurt(T.format(7), "Moderate Injury Detected - Head - Tier 2 Treatment Required : "))
got = {h["part"]: h for h in person.now(st, {})["hurt"]}
check("newest injury per part", got == {"left arm": {"part": "left arm", "level": "severe", "tier": 1, "maybe": False}, "head": {"part": "head", "level": "moderate", "tier": 2, "maybe": False}})
check("marked as treated", [h["part"] for h in person.now(st, {"head": T.format(8)})["hurt"]] == ["left arm"])
st.apply(hurt(T.format(9), "Medical Bed: The bed has restored your health and reset your BDL."))
check("may be treated after a medical bed", all(h["maybe"] for h in person.now(st, {})["hurt"]))
st.apply(hurt(T.format(10), "Severe Injury Detected - Head - Tier 1 Treatment Required : "))
check("a new injury is certain again", {h["part"]: h["maybe"] for h in person.now(st, {})["hurt"]} == {"left arm": True, "head": False})

with tempfile.TemporaryDirectory() as d:
    (Path(d) / "armor").mkdir(); (Path(d) / "armor" / "test_piece_01.armor").write_bytes(b"x")
    check("model found, any case", person.model("Test_Piece_01", d, d) is not None)
    check("no odd paths", person.model("../test_piece_01", d, d) is None and person.model("", d, d) is None)
f = gzip.decompress((Path(__file__).parent / "src" / "web" / "generic-figure.bin").read_bytes())
n = int.from_bytes(f[4:8], "little"); head = json.loads(f[8:8 + n])
check("own figure is complete", f[:4] == b"ARM1" and len(f) == 8 + n + head["verts"] * 32 + head["tris"] * 12
      and all(f"{s}-{w}" in head["parts"] for s in ("helmet", "torso", "arms", "legs", "backpack") for w in ("light", "medium", "heavy")))
print(bad, "failed"); sys.exit(bool(bad))
