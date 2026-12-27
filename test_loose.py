"""Loose ship parts and bulk moves, checked with lines in the game's own format. Run: python test_loose.py [folder with old logs]"""
import sys, glob, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent / "src"))
import tracker as t, items
items.load("")
A = "[Team_CoreGameplayFeatures][Inventory]"
P, L, B = "1008123929419:Container:0", "204727358145:Location:2273540638", "960353386505:Container:0"
def mv(n, kind, src, dst, what, ent="NULL"): return f"<2026-12-24T20:0{n}:00.000Z> [Notice] <Add Inventory Management Move> New Request[{n}] Player[Me] Type[{kind}] SourceInventory[{src}] TargetInventory[{dst}] ItemClass[{what}] StoredEntity[{ent}] LocallyDetached[No] LocalAttached[NULL, ] PendingMoves[1, ] {A}"
def st(n, dst, item): return f"<2026-12-24T20:0{n}:00.000Z> [Notice] <Inventory Mgmt Request Queued> Queued Request[{n}] Type[Store] for 'Me' [204727358145] Source Inventory[INVALID] Target Inventory[{dst}]. Source[NULL] amount[0] rank[]. Target[NULL] amount[0] rank[a]. Item[{item}] action[None]. RequestInProgress[0] {A}"
def run(*lines):
    s = t.State(); s.loc = "Area18"
    for l in lines: s.apply(l)
    return {g["code"]: (g["loc"], g.get("n"), bool(g.get("part"))) for g in s.gear_now()}
bad = 0
def ok(name, got, want):
    global bad; bad += got != want; print("OK " if got == want else "BAD", name, "" if got == want else f"\n    got  {got}\n    want {want}")
R = "RADR_GRNP_S02_Epier"; H = "basl_combat_light_helmet_02_01_01"
ok("part from the backpack to storage", run(mv(1, "Move", P, L, R)), {R: ("Area18", 1, True)})
ok("part stored from your hands", run(st(1, P, "COOL_AEGS_S01_Bracer_SCItem_961672098199")), {"COOL_AEGS_S01_Bracer_SCItem": ("On person", 1, True)})
ok("helmet stored from your hands", run(st(1, P, H + "_961672098199")), {H: ("On person", None, False)})
ok("several at once", run(mv(1, "Move", L, P, f"[Turret_PDC_BEHR_A] [Turret_PDC_BEHR_A] [{H}] [{R}] [StripedFish] [Drink_bottle_cruz_01_a] ")),
   {"Turret_PDC_BEHR_A": ("On person", 2, True), H: ("On person", None, False), R: ("On person", 1, True)})
ok("five moved one at a time", run(mv(1, "Move", L, P, "[Turret_PDC_BEHR_A] " * 5), *[mv(i, "Move", P, L, "Turret_PDC_BEHR_A") for i in range(2, 7)]), {"Turret_PDC_BEHR_A": ("Area18", 5, True)})
ok("there and back is still one", run(mv(1, "Move", P, L, R), mv(2, "Move", L, P, R), mv(3, "Move", P, L, R)), {R: ("Area18", 1, True)})
ok("installing it clears the loose one", run(mv(1, "Move", P, L, R), "<2026-12-24T20:02:00.000Z> [Notice] <Loadout Save Entries> The loadout save of entity 123456789012 has",
   f"<2026-12-24T20:02:00.000Z>  Attach EntityId[961672098199], EntityClass[{R}], Parent[1], Port[hardpoint_radar]"), {})
ok("not parts", run(*[mv(i, "Move", P, L, c) for i, c in enumerate(["volt_rifle_energy_01_mag", "Drink_can_guc_01_a", "crlf_consumable_healing_01", "Mining_Gadget_SHIN_Sabir", "Carryable_1H_CU_Glowstick_Blue"])]), {})
ok("scope and barrel aren't ship parts", [c for c in ("behr_optics_tsco_x4_s2", "arma_barrel_supp_s2", "klwe_ubarrel_lasr_s1", "volt_rifle_energy_01", "gmni_sniper_ballistic_01") if items.is_loose_part(c)], [])
ok("these are", [c for c in (R, "KRON_LaserCannon_S3", "BMBRCK_CRUS_STARL_S03_Left", "Salvage_Modifier_Scraper_Large", "MISL_S01_CS_FSKI_Spark", "QDRV_RSI_S01_Atlas", "Turret_PDC_BEHR_A") if not items.is_loose_part(c)], [])
if len(sys.argv) > 1:
    s = t.State(); seen = {}
    for f in sorted(glob.glob(sys.argv[1] + "/*.log"), key=lambda p: pathlib.Path(p).stat().st_mtime):
        for l in t.read_lines(f):
            if "Inventory M" in l or "RequestLocationInventory" in l or "AttachmentReceived" in l:
                s.apply(l)
                for g in s.gear.values():
                    if g.get("part"): seen[g["code"]] = (g["name"], g["slot"], g["n"], g["loc"], g["t"])
    print("ship parts found in the old logs:"); [print("  ", k, v) for k, v in seen.items()]
    print("codes with a stray bracket:", [c for c in s.gear if "[" in c])
sys.exit(bad)
