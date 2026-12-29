"""The live dashboard's feed, 3D model lookup and window, against a stand-in for the game.
Usage: "<app folder>/runtime/python.exe" -B test_live.py <app folder> <empty data folder> [port]"""
import gzip, json, os, pathlib, subprocess, sys, time, urllib.error, urllib.request
root, data, here = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve(), pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(root / "app")); import main, ships
port = sys.argv[3] if len(sys.argv) > 3 else "29421"
game, models = data / "LIVE", data / "ships"; bad = 0
for p in (game / "logbackups", models): p.mkdir(parents=True, exist_ok=True)
(game / "Game.log").write_text("<2026-12-27T09:00:00.000Z> Build(1)\n<2026-12-27T09:00:01.000Z> <Legacy login response> Handle[SimPilot]\n")
names = {"DRAK_Cutlass_Black": "Drake Cutlass Black", "RSI_Aurora_GS_MR": "RSI Aurora Mk I MR", "AEGS_Idris_P": "Aegis Idris-P",
         "AEGS_Idris_P_Collector_Military": "Aegis Idris-P Wikelo War Special", "CRUS_Starlifter_A2": "Crusader A2 Hercules Starlifter", "GAMA_Hyun": "Gatac Hyun"}
for c in names: (models / f"{c}.ship").write_bytes(gzip.compress(b"SHP1"))
(models / "index.json").write_text(json.dumps(names))
(data / "settings.json").write_text(json.dumps({"folder": str(game), "hotkeys": False, "updates": False, "setup": True}))
env = {**os.environ, "HANGAR_LEDGER_DATA": str(data), "HANGAR_LEDGER_TELEMETRY": f"127.0.0.1:{port}"}
def ok(name, v):
    global bad; bad += not v; print("ok  " if v else "FAIL", name, flush=True)
def until(f, s=15):
    t = time.time()
    while time.time() - t < s:
        if f(): return True
        time.sleep(.1)
    return False
def go(path, d=None, key=True):
    r = json.loads((data / "running.json").read_text())
    q = urllib.request.Request(f"http://127.0.0.1:{r['port']}{path}", None if d is None else json.dumps(d).encode(), {"X-Hangar-Key": r["key"]} if key else {})
    return urllib.request.urlopen(q, timeout=8)
def code(*a, **k):
    try: return go(*a, **k).status
    except urllib.error.HTTPError as e: return e.code
api = lambda *a: json.load(go(*a))
def frames(path, n):
    out, t = [], time.time()
    with go(path) as f:
        while len(out) < n and time.time() - t < 12:
            line = f.readline()
            if line.startswith(b"data: "): out.append(json.loads(line[6:]))
    return out
W = lambda p: main.our_windows(data / p)
app = fake = None
try:
    app = subprocess.Popen([str(root / "runtime/pythonw.exe"), "-B", str(root / "app/main.py"), "--quiet", "--no-tray"], env=env)
    ok("starts", until(lambda: (data / "running.json").exists() and api("/api/status")["tracker"]["log"] == "watching"))
    ok("nothing without the key", [code(p, key=False) for p in ("/api/live", "/api/ship-model?cls=DRAK_Cutlass_Black", "/dash")] == [403] * 3)
    demo = frames("/api/live?sim=1&start=165", 8)
    ok("demo flight", demo[0]["link"]["status"] == "SIMULATOR" and demo[-1]["frame"]["vehicle"]["state"]["class_name"] == "HL_Demo")
    ok("weapons have readable names", demo[-1]["frame"]["weapons"]["weapons"][0]["label"] == "CF-337 Panther Repeater")
    ok("the demo never reaches the tracker", api("/api/status")["location"] is None)
    ok("no passphrase is explained", "passphrase" in frames("/api/live", 1)[0]["link"]["detail"])
    fake = subprocess.Popen([str(root / "runtime/python.exe"), "-B", str(here / "tools/fake_game.py"), "--port", port], stdout=subprocess.DEVNULL)
    time.sleep(1.5); api("/api/telemetry", {"passphrase": "test123"})
    ok("connects to the game", until(lambda: api("/api/status")["tracker"]["telemetry"] == "connected"))
    live = frames("/api/live", 20)
    ok("live frames", live[-1]["link"]["status"] == "LIVE" and live[-1]["frame"]["actor"]["state"]["player_name"] == "SimPilot")
    ok("the tracked contract is in every frame", all(f["frame"]["actor"]["state"]["tracked_contract"]["details"]["title"].startswith("Priority Delivery") for f in live + demo if f["frame"]))
    ok("the tracker gets them too", api("/api/status")["location"] == "Area18")
    with open(game / "Game.log", "a") as f: f.write("<2026-12-27T09:02:00.000Z> Added notification \"You have joined channel 'Drake Cutlass Black : SimPilot'\n")
    m = go("/api/ship-model?cls=RSI_Aurora_MR"); ok("closest variant", m.headers["X-Ship-Exact"] == "0" and gzip.decompress(m.read()) == b"SHP1")
    ok("exact ship", go("/api/ship-model?cls=drak_cutlass_black").headers["X-Ship-Exact"] == "1")
    own = [go("/api/ship-model?" + q) for q in ("cls=HL_Demo&name=Demo%20ship", "cls=XXXX_Nothing", "cls=", "cls=../../settings")]
    ok("the app's own ship for the demo and any ship without a model", all(r.headers["X-Ship-Generic"] == "1" and len(gzip.decompress(r.read())) > 10000 for r in own) and not go("/api/ship-model?cls=drak_cutlass_black").headers["X-Ship-Generic"])
    want = {"Drake Cutlass Black": "DRAK_Cutlass_Black", "Aegis Idris-P Frigate": "AEGS_Idris_P", "Crusader A2 Hercules": "CRUS_Starlifter_A2", "Gatac Hy\u016bn": "GAMA_Hyun", "Vanduul Scythe": None}
    got = api("/api/ship-models", {"names": list(want)}); ok("ledger names find their models", {k: v and v["cls"] for k, v in got.items()} == want)
    api("/api/show", {}); ok("the window opens", until(lambda: len(W("window")) == 1))
    api("/api/show", {}); time.sleep(2); ok("asking again keeps one", len(W("window")) == 1)
    page = go("/dash"); ok("the dashboard may only be shown inside the app", "frame-ancestors 'self'" in page.headers["Content-Security-Policy"])
    ok("the ship you're in", until(lambda: api("/api/status")["aboard"] == "Drake Cutlass Black", 30))
    fake.kill(); fake.wait(); ok("the game closing is noticed", until(lambda: (s := api("/api/status"))["tracker"]["telemetry"] == "waiting" and s["aboard"] is None))
    ok("and shown on the dashboard", frames("/api/live", 1)[0]["link"]["status"] == "UNAVAILABLE")
    api("/api/quit", {}); ok("quitting closes the window", until(lambda: app.poll() is not None and not W("window")))
    lights = (data / "ship-lights.log").read_text(encoding="utf-8"); print("     ", lights.splitlines()[0][:230]); ok("the ship's lights are written down", lights.count("DRAK_Cutlass_Black") > 0 and "cool=" in lights and "switched on:" in lights)
finally:
    for p in (app, fake):
        if p and p.poll() is None: p.kill()
    main.close_windows(data / "window")
print("failed:", bad); sys.exit(bool(bad))
