"""Hangar Ledger: a free, unofficial fleet and gear tracker for Star Citizen.

Starts the local page, the Game.log tracker and the icon next to the clock, then opens the window."""
import ctypes, json, os, platform, re, subprocess, sys, threading, time, traceback, urllib.request, webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import live
import person
import ships
import telemetry
import tracker
import updater
from server import Server
from store import Store

APP, VERSION = "Hangar Ledger", "0.2.0"
WIN = os.name == "nt"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def data_folder():
    if os.environ.get("HANGAR_LEDGER_DATA"):
        return Path(os.environ["HANGAR_LEDGER_DATA"])
    return Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local/share") / "HangarLedger"


class App:
    def __init__(self, data):
        self.data = data
        data.mkdir(parents=True, exist_ok=True)
        tracker.LOG_FILE[0] = data / "hangar-ledger.log"
        tracker.log(f"--- {APP} {VERSION} started")
        self.store = Store(data)
        if self.store.note:
            tracker.log(self.store.note)
        self.settings = {"folder": "", "hotkeys": True, "setup": False, "updates": True,
                         "xQuits": False, "minHides": False, "xTold": False, "models": "", "healed": {}}
        try:
            saved = json.loads((data / "settings.json").read_text(encoding="utf-8"))
            self.settings.update({k: v for k, v in saved.items() if k in self.settings and isinstance(v, type(self.settings[k]))})
        except (OSError, ValueError, AttributeError):
            pass
        tracker.OPTS["hotkeys"] = self.settings["hotkeys"]
        self.hub = live.Hub(live.Lights(self.data / "ship-lights.log"))
        self.tracker = tracker.Tracker(data, self.hub)
        self.updater = updater.Updater(VERSION, data, tracker.log, lambda: self.settings["updates"] and self.settings["setup"])
        self.busy = threading.Lock()
        self.icon, self.server = None, None
        self.done = threading.Event()

    # settings ---------------------------------------------------------------
    def save_settings(self):
        tmp = self.data / "settings.tmp"
        tmp.write_text(json.dumps(self.settings, indent=1), encoding="utf-8")
        os.replace(tmp, self.data / "settings.json")

    def begin(self):
        if self.settings["setup"] and self.settings["folder"]:
            self.tracker.start(self.settings["folder"])

    def change(self, d):
        with self.busy:
            restart = False
            if "folder" in d:
                g = tracker.game_folder(d["folder"])
                if d["folder"] and not g:
                    raise ValueError("That folder doesn't have Star Citizen in it. Pick the LIVE folder, the one with Game.log inside.")
                restart = str(g or "") != self.settings["folder"]
                self.settings["folder"] = str(g or "")
            if "hotkeys" in d:
                self.settings["hotkeys"] = tracker.OPTS["hotkeys"] = bool(d["hotkeys"])
            if "updates" in d:
                self.settings["updates"] = bool(d["updates"])
            for k in ("xQuits", "minHides"):
                if k in d:
                    self.settings[k] = bool(d[k])
            if "models" in d:
                p = str(d["models"]).strip()
                if p and not next(Path(p).glob("*.ship"), None):
                    raise ValueError("There are no 3D ship models in that folder.")
                self.settings["models"] = p
            if "startup" in d:
                set_startup(bool(d["startup"]))
            if d.get("setup") is True and not self.settings["setup"]:
                self.settings["setup"] = restart = True
            self.save_settings()
            if d.get("updates") or d.get("setup"):
                self.updater.wake.set()
            if restart:
                self.tracker.halt()
                self.begin()
            return self.status()

    def passphrase(self, text):
        text = text.strip()
        if text and (len(text) > 128 or not text.isprintable() or " " in text):
            raise ValueError("That doesn't look like the game's passphrase. Click Game Telemetry Passphrase in the game's options, then paste here.")
        with self.busy:
            if text:
                telemetry.save_passphrase(self.data, text)
            else:
                telemetry.key_file(self.data).unlink(missing_ok=True)
            if self.tracker.status["log"] == "watching":
                self.tracker.telemetry()
            return self.status()

    def status(self):
        st = self.tracker.st
        try:
            stamp = (self.data / "companion.json").stat().st_mtime_ns
        except OSError:
            stamp = 0
        return {"version": VERSION, "rev": self.store.rev, "companion": str(stamp), "note": self.store.note, "update": self.updater.status(), "settings": self.settings,
                "startup": get_startup(), "data": str(self.data), "tracker": dict(self.tracker.status), "online": st.online, "location": st.loc, "aboard": st.aboard if st.own else None,
                "models": {"folder": str(self.models()), "count": len(ships.models(self.models()))},
                "passphrase": telemetry.key_file(self.data).exists(), "lines": tracker.LINES[-40:]}

    def models(self):
        return ships.folder(self.settings["models"], self.data)

    def me(self):
        """Your injuries and armor, for the dashboard."""
        with tracker.LOCK:
            return person.now(self.tracker.st, self.settings["healed"])

    def heal(self, part):
        """The player says this injury was treated."""
        if part not in person.PARTS:
            raise ValueError("no such body part")
        with self.busy:
            self.settings["healed"] = {**self.settings["healed"], part: time.strftime("%Y-%m-%dT%H:%M:%S.999Z", time.gmtime())}
            self.save_settings()

    def report(self):
        """Text for a bug report. Leaves out the player's name, Windows name and the ledger itself."""
        text = "\n".join([f"{APP} {VERSION}", platform.platform(), json.dumps(self.tracker.status), json.dumps(self.settings), ""] + tracker.LINES)
        for secret, put in ((self.tracker.st.player, "<player>"), (Path.home().name, "<user>")):
            if secret and len(secret) > 1:
                text = re.sub(re.escape(secret), put, text, flags=re.I)
        return text

    # windows ----------------------------------------------------------------
    def browse(self, title=""):
        return pick_folder(title or "Choose your Star Citizen LIVE folder") if WIN else ""

    def open_folder(self, what):
        p = {"data": self.data, "scans": self.data / "scans", "backups": self.data / "backups"}.get(what)
        if not p or not WIN:
            return False
        p.mkdir(parents=True, exist_ok=True)
        os.startfile(p)  # noqa: S606 - one of three fixed folders
        return True

    def show(self, *_):
        self.open_window("window", self.server.url, "1280,900")

    def open_window(self, profile, url, size):
        if focus_window(self.data / profile):     # already open: bring it up instead of opening another
            return
        browser = find_browser()
        if browser:
            try:
                subprocess.Popen([browser, f"--app={url}", f"--user-data-dir={self.data / profile}", "--no-first-run",
                                  "--no-default-browser-check", "--disable-sync", f"--window-size={size}"])
                return
            except OSError as e:
                tracker.log(f"Could not open the app window: {e}")
        webbrowser.open(url)

    def watch_window(self):
        """The window belongs to the browser, so its X and _ buttons are followed from here."""
        profile, seen, missing = self.data / "window", False, 0
        while not self.done.wait(0.25):
            try:
                windows = our_windows(profile)
                if windows:
                    seen, missing = True, 0
                    if self.settings["minHides"] and self.icon and self.icon.visible:      # never hide it with no icon to bring it back
                        hide_minimised(windows)
                elif seen:
                    missing += 1
                    if missing >= 4:             # gone for a second, so it was closed, and its last save has arrived
                        seen = False
                        self.window_closed()
            except Exception:  # noqa: BLE001 - tracking matters more than the buttons
                tracker.log("Problem following the window:\n" + traceback.format_exc())
                return

    def window_closed(self):
        if self.done.is_set():
            return
        if self.settings["xQuits"]:
            tracker.log("Window closed, so quitting as chosen in Settings.")
            self.quit()
        elif not self.settings["xTold"] and self.icon and self.icon.visible:
            self.icon.notify("It keeps tracking your game from its icon next to the clock. Right-click the icon to quit, "
                             "or change what X does in Settings.", f"{APP} is still running")
            with self.busy:
                self.settings["xTold"] = True
                self.save_settings()

    def quit(self, *_):
        if self.done.is_set():
            return
        self.done.set()
        tracker.log("Closed.")
        close_windows(self.data / "window")
        self.updater.halt()
        self.tracker.halt()
        if self.icon:
            self.icon.stop()


HIDDEN = "HangarLedgerHidden"        # a mark on windows this app hid. It stays on the window, so a restarted app still finds it


def our_windows(profile):
    """The app's own open windows, including ones it hid. The browser names a hidden window after its profile folder, and that folder is only ours."""
    if not WIN:
        return []
    from ctypes import wintypes as wt
    u = ctypes.WinDLL("user32", use_last_error=True)
    u.FindWindowExW.restype, u.FindWindowExW.argtypes = wt.HWND, [wt.HWND, wt.HWND, wt.LPCWSTR, wt.LPCWSTR]
    u.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
    u.IsWindowVisible.argtypes = u.GetWindowTextLengthW.argtypes = [wt.HWND]
    u.GetPropW.restype, u.GetPropW.argtypes = wt.HANDLE, [wt.HWND, wt.LPCWSTR]
    marker = u.FindWindowExW(wt.HWND(-3), None, "Chrome_MessageWindow", str(profile))
    if not marker:
        return []
    owner, found = wt.DWORD(), []
    u.GetWindowThreadProcessId(marker, ctypes.byref(owner))
    kind = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    @kind
    def each(hwnd, _):
        pid = wt.DWORD()
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == owner.value and (u.IsWindowVisible(hwnd) or u.GetPropW(hwnd, HIDDEN)) and u.GetWindowTextLengthW(hwnd):
            found.append(hwnd)
        return True
    u.EnumWindows(each, 0)
    return found


def hide_minimised(windows):
    from ctypes import wintypes as wt
    u = ctypes.WinDLL("user32")
    u.SetPropW.argtypes = [wt.HWND, wt.LPCWSTR, wt.HANDLE]
    for h in map(wt.HWND, windows):
        if u.IsWindowVisible(h) and u.IsIconic(h):
            u.SetPropW(h, HIDDEN, 1)
            u.ShowWindow(h, 0)


def focus_window(profile):
    windows = our_windows(profile)
    if not windows:
        return False
    from ctypes import wintypes as wt
    u = ctypes.windll.user32
    for h in map(wt.HWND, windows[::-1]):
        if u.IsIconic(h) or not u.IsWindowVisible(h):
            u.ShowWindow(h, 9)
        u.RemovePropW(h, HIDDEN)
    h = wt.HWND(windows[0])
    u.SetForegroundWindow(h)
    return True


def close_windows(profile):
    """Close our windows and wait for them to go. One left from an earlier run can't talk to this one."""
    from ctypes import wintypes as wt
    for _ in range(40):
        windows = our_windows(profile)
        if not windows:
            return
        if _ % 10 == 0:
            for h in windows:
                ctypes.windll.user32.PostMessageW(wt.HWND(h), 0x0010, 0, 0)     # WM_CLOSE, the same as clicking X
        time.sleep(0.1)


def find_browser():
    """Edge comes with Windows; Chrome and Brave work the same way."""
    if not WIN:
        return os.environ.get("HANGAR_LEDGER_BROWSER")
    import winreg
    for exe in ("msedge.exe", "chrome.exe", "brave.exe"):
        for root in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            try:
                p = winreg.QueryValue(root, rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{exe}")
                if p and Path(p.strip('"')).is_file():
                    return p.strip('"')
            except OSError:
                pass
    for v in ("ProgramFiles(x86)", "ProgramFiles"):
        p = Path(os.environ.get(v) or "") / "Microsoft/Edge/Application/msedge.exe"
        if p.is_file():
            return str(p)
    return None


def launcher():
    return Path(sys.executable).resolve().parent.parent / "Hangar Ledger.exe"


def get_startup():
    if not WIN:
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            return bool(winreg.QueryValueEx(k, APP)[0])
    except OSError:
        return False


def set_startup(on):
    if not WIN:
        return
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
        if on:
            winreg.SetValueEx(k, APP, 0, winreg.REG_SZ, f'"{launcher()}" --quiet')
        else:
            try:
                winreg.DeleteValue(k, APP)
            except OSError:
                pass


def pick_folder(title):
    """The standard Windows 'choose a folder' box."""
    from ctypes import wintypes as wt
    ole32, shell32, user32 = ctypes.windll.ole32, ctypes.windll.shell32, ctypes.windll.user32

    class INFO(ctypes.Structure):
        _fields_ = [("hwndOwner", wt.HWND), ("pidlRoot", ctypes.c_void_p), ("pszDisplayName", wt.LPWSTR), ("lpszTitle", wt.LPCWSTR),
                    ("ulFlags", wt.UINT), ("lpfn", ctypes.c_void_p), ("lParam", wt.LPARAM), ("iImage", ctypes.c_int)]
    shell32.SHBrowseForFolderW.restype = ctypes.c_void_p
    shell32.SHBrowseForFolderW.argtypes = [ctypes.POINTER(INFO)]
    shell32.SHGetPathFromIDListW.argtypes = [ctypes.c_void_p, wt.LPWSTR]
    user32.GetForegroundWindow.restype = wt.HWND
    ole32.CoTaskMemFree.argtypes = [ctypes.c_void_p]
    ole32.OleInitialize(None)
    try:
        name, path = ctypes.create_unicode_buffer(260), ctypes.create_unicode_buffer(1024)
        info = INFO(hwndOwner=user32.GetForegroundWindow(), pszDisplayName=ctypes.cast(name, wt.LPWSTR),
                    lpszTitle=title, ulFlags=0x0001 | 0x0040 | 0x0200)
        pidl = shell32.SHBrowseForFolderW(ctypes.byref(info))
        if not pidl:
            return ""
        shell32.SHGetPathFromIDListW(pidl, path)
        ole32.CoTaskMemFree(pidl)
        return path.value
    finally:
        ole32.OleUninitialize()


# one copy at a time ----------------------------------------------------------
def already_running(run_file, act):
    """If a copy is running, bring up its window instead of starting a second one."""
    try:
        r = json.loads(run_file.read_text(encoding="utf-8"))
        req = urllib.request.Request(f"http://127.0.0.1:{int(r['port'])}/api/{act}", data=None if act == 'status' else b"{}",
                                     headers={"X-Hangar-Key": r["key"], "Host": f"127.0.0.1:{int(r['port'])}"})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(req, timeout=4) as f:
            return f.status == 200
    except Exception:  # noqa: BLE001 - no file, stale file or nothing listening
        return False


_mutex = None


def first_copy(data):
    global _mutex
    if not WIN:
        return True
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateMutexW.restype = ctypes.c_void_p
    tag = "" if not os.environ.get("HANGAR_LEDGER_DATA") else "-" + re.sub(r"\W", "", str(data))[-60:]
    _mutex = k.CreateMutexW(None, False, "Local\\HangarLedgerApp" + tag)
    return ctypes.get_last_error() != 183


def tray(app):
    import pystray
    from PIL import Image
    img = Image.open(Path(__file__).resolve().parent / "web" / "icon.png")
    menu = pystray.Menu(pystray.MenuItem("Open Hangar Ledger", app.show, default=True),
                        pystray.MenuItem(lambda _i: {"watching": "Tracking your game", "reading": "Reading your game logs", "off": "Not set up yet",
                                                     "missing": "Waiting for Star Citizen"}.get(app.tracker.status["log"], "Starting"), None, enabled=False),
                        pystray.Menu.SEPARATOR, pystray.MenuItem("Quit", app.quit))
    app.icon = pystray.Icon("hangar-ledger", img, APP, menu)
    app.icon.run()


def main():
    quiet, data = "--quiet" in sys.argv, data_folder()
    data.mkdir(parents=True, exist_ok=True)
    run_file = data / "running.json"
    if "--stop" in sys.argv:                     # used by the installer
        try:
            pid = int(json.loads(run_file.read_text(encoding="utf-8")).get("pid") or 0)
        except (OSError, ValueError, AttributeError):
            pid = 0
        k = ctypes.WinDLL("kernel32") if WIN else None
        if k:
            k.OpenProcess.restype = ctypes.c_void_p
            k.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        process = k.OpenProcess(0x00100000, False, pid) if k and pid else None      # only allowed to wait for it
        if already_running(run_file, "quit"):
            if process:                          # its files can be replaced once it has really gone
                k.WaitForSingleObject(process, 20000)
            else:
                for _ in range(40):
                    if not run_file.exists():
                        break
                    time.sleep(0.5)
            time.sleep(1)
        return 0
    if not first_copy(data):
        for _ in range(10):                      # the other copy may still be starting
            if already_running(run_file, "status" if quiet else "show"):
                return 0
            time.sleep(1)
        return 1
    app = App(data)
    app.server = Server(app)
    threading.Thread(target=app.server.serve_forever, daemon=True).start()
    run_file.write_text(json.dumps({"port": app.server.port, "key": app.server.key, "pid": os.getpid()}), encoding="utf-8")
    try:
        close_windows(data / "window")
        app.begin()
        app.updater.begin()
        if not quiet:
            app.show()
        if WIN:
            threading.Thread(target=app.watch_window, daemon=True).start()
        if WIN and "--no-tray" not in sys.argv:
            try:
                tray(app)
            except Exception:  # noqa: BLE001 - keep tracking even without the icon
                app.icon = None
                tracker.log("The icon next to the clock could not be shown:\n" + traceback.format_exc())
        app.done.wait()
    except KeyboardInterrupt:
        app.quit()
    finally:
        run_file.unlink(missing_ok=True)
        app.server.shutdown()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        tracker.log("Hangar Ledger stopped:\n" + traceback.format_exc())
        raise
