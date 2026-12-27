"""Clicks X and _ on a real window of a test copy, with each setting. Usage: python test_buttons.py <app folder> <empty data folder>"""
import ctypes, json, os, pathlib, subprocess, sys, time, urllib.request
from ctypes import wintypes as wt
root, data = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve()
sys.path.insert(0, str(root / "app")); import main
data.mkdir(parents=True, exist_ok=True)
S = data / "settings.json"
S.write_text(json.dumps({"hotkeys": False, "updates": False, "setup": True}))
env = {**os.environ, "HANGAR_LEDGER_DATA": str(data)}
u = ctypes.WinDLL("user32"); prof = data / "window"; bad = 0; p = None
W = lambda: main.our_windows(prof)
vis = lambda h: bool(u.IsWindowVisible(wt.HWND(h)))
icon = lambda h: bool(u.IsIconic(wt.HWND(h)))
click = lambda h, c: u.PostMessageW(wt.HWND(h), 0x0112, c, 0)      # what the title bar buttons send
X, MIN, MAX = 0xF060, 0xF020, 0xF030
def until(f, s=15):
    t = time.time()
    while time.time() - t < s:
        if f(): return True
        time.sleep(.1)
    return False
def ok(name, v):
    global bad; bad += not v; print("ok  " if v else "FAIL", name)
def start(*a):
    global p
    p = subprocess.Popen([str(root / "runtime/pythonw.exe"), "-B", str(root / "app/main.py"), *a], env=env)
def api(act, d=None):
    r = json.loads((data / "running.json").read_text())
    q = urllib.request.Request(f"http://127.0.0.1:{r['port']}/api/{act}", None if d is None else json.dumps(d).encode(), {"X-Hangar-Key": r["key"]})
    return json.load(urllib.request.urlopen(q, timeout=5))
saved = lambda: json.loads(S.read_text())
try:
    start(); ok("opens", until(lambda: len(W()) == 1)); time.sleep(3)
    h = W()[0]
    click(h, MIN); time.sleep(1.5); ok("_ minimizes to the taskbar by default", vis(h) and icon(h))
    api("show", {}); time.sleep(1); ok("comes back", vis(h) and not icon(h))
    api("settings", {"minHides": True})
    click(h, MIN); ok("_ hides when chosen", until(lambda: not vis(h), 3)); time.sleep(1); ok("still counted as open", W() == [h])
    api("show", {}); time.sleep(1); ok("icon brings the same window back", W() == [h] and vis(h) and not icon(h))
    time.sleep(1); ok("stays shown", vis(h))
    click(h, MAX); time.sleep(1); click(h, MIN); until(lambda: not vis(h), 3); api("show", {}); time.sleep(1)
    ok("a maximized window comes back maximized", vis(h) and bool(u.IsZoomed(wt.HWND(h))))
    click(h, MIN); until(lambda: not vis(h), 3); q = subprocess.run([str(root / "runtime/pythonw.exe"), "-B", str(root / "app/main.py")], env=env)
    time.sleep(1); ok("starting the app again shows the hidden window", W() == [h] and vis(h))
    click(h, X); ok("X closes the window", until(lambda: not W(), 5)); ok("the note is shown once", until(lambda: saved().get("xTold"), 5))
    ok("app keeps running", p.poll() is None and api("status")["settings"]["xTold"])
    api("show", {}); until(lambda: W()); time.sleep(3); h = W()[0]
    click(h, MIN); until(lambda: not vis(h), 3); p.kill(); p.wait(); ok("window left hidden by a crash", W() == [h])
    start(); ok("a restart clears it and opens one new window", until(lambda: W() and W() != [h] and len(W()) == 1)); time.sleep(3)
    api("settings", {"xQuits": True, "minHides": False}); click(W()[0], X)
    ok("X quits when chosen", until(lambda: p.poll() is not None, 12)); ok("clean exit", p.poll() == 0 and not (data / "running.json").exists())
    start("--quiet"); until(lambda: (data / "running.json").exists()); time.sleep(4); ok("starting quietly with X set to quit keeps running", p.poll() is None)
    ok("choices are remembered", saved()["xQuits"] and not saved()["minHides"])
    api("quit", {}); ok("quits", until(lambda: p.poll() is not None, 10))
finally:
    if p and p.poll() is None: p.kill()
    main.close_windows(prof)
print("failed:", bad); sys.exit(bool(bad))
