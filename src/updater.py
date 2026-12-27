"""Checks GitHub for a newer version and installs it when the person clicks Update now.

The check asks one address for the latest version number. No ledger, game or account data is sent.
Windows' own curl does the transfers, over https only.
"""
import hashlib, json, os, re, shutil, subprocess, threading, time
from pathlib import Path

REPO = "Lambo805/hangar-ledger"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
FILES = f"https://github.com/{REPO}/releases/download"
SECURE = "=https"
EVERY = 24 * 3600
MAX_SIZE = 200_000_000
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def number(v):
    m = re.fullmatch(r"v?(\d{1,4}(?:\.\d{1,4}){1,3})", str(v or "").strip())
    return tuple(int(x) for x in m[1].split(".")) if m else None


def curl(*args, timeout):
    exe = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/curl.exe"
    p = subprocess.run([str(exe), "-q", "-sS", "-L", "--proto", SECURE, "--proto-redir", SECURE, "--max-redirs", "5", "--connect-timeout", "10",
                        "--max-time", str(timeout), "-A", "HangarLedger", "-w", "%{http_code}", *args],
                       capture_output=True, timeout=timeout + 15, creationflags=NO_WINDOW)
    code = p.stdout[-3:].decode("ascii", "replace")
    if p.returncode:
        raise OSError((p.stderr.decode("utf-8", "replace").strip() or f"curl error {p.returncode}")[-200:])
    return code, p.stdout[:-3]


def latest():
    """{'version','url','sha','size','page'} for the newest release, or None when nothing has been published."""
    code, body = curl("-H", "Accept: application/vnd.github+json", API, timeout=20)
    if code == "404":
        return None
    if code != "200":
        raise OSError(f"the download page answered {code}")
    d = json.loads(body)
    n = number(d.get("tag_name"))
    if not n or d.get("draft") or d.get("prerelease"):
        return None
    v = ".".join(map(str, n))
    name = f"HangarLedger-Setup-{v}.exe"
    a = next((a for a in d.get("assets") or [] if a.get("name") == name), None)
    sha = re.fullmatch(r"sha256:([0-9a-f]{64})", str((a or {}).get("digest") or ""))
    if not sha or not 0 < int(a.get("size") or 0) < MAX_SIZE:
        return None                              # not fully published yet
    return {"version": v, "url": f"{FILES}/{d['tag_name']}/{name}", "sha": sha[1], "size": int(a["size"]),
            "page": f"https://github.com/{REPO}/releases"}


class Updater:
    def __init__(self, version, data, log, wanted):
        self.version, self.folder, self.log, self.wanted = version, Path(data) / "updates", log, wanted
        self.state, self.text, self.found = "idle", "", None
        self.lock, self.wake, self.stop = threading.Lock(), threading.Event(), False

    def status(self):
        f = self.found
        return {"state": self.state, "text": self.text, "version": f["version"] if f else "", "page": f["page"] if f else "",
                "mb": round(f["size"] / 1e6, 1) if f else 0}

    def begin(self):
        """Report on an update that just ran, tidy up, then check now and once a day."""
        note = self.folder / "started.json"
        try:
            to = number(json.loads(note.read_text(encoding="utf-8"))["version"])
            if to and to > number(self.version):
                self.state, self.text = "failed", "The update didn't finish, so this is still the old version. Try again."
                self.log(f"The update to {'.'.join(map(str, to))} didn't finish.")
            elif to:
                self.state, self.text = "updated", f"Updated to version {self.version}."
                self.log(f"Updated to {self.version}.")
        except (OSError, ValueError, KeyError, TypeError):
            pass
        shutil.rmtree(self.folder, ignore_errors=True)
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        while not self.stop:
            if self.wanted():
                self.check(quiet=True)
            self.wake.wait(EVERY)
            self.wake.clear()

    def halt(self):
        self.stop = True
        self.wake.set()

    def check(self, quiet=False):
        with self.lock:
            if self.state in ("downloading", "installing"):
                return
            if not quiet:
                self.state, self.text = "checking", ""
            try:
                f = latest()
            except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as e:
                self.log(f"Could not check for updates: {e}")
                if not quiet:
                    self.state, self.text = "failed", "Couldn't check for updates. Check your internet connection and try again."
                return
            if f and number(f["version"]) > number(self.version):
                if not self.found or self.found["version"] != f["version"]:
                    self.log(f"Version {f['version']} is available.")
                self.found = f
                if not (quiet and self.state == "failed"):
                    self.state, self.text = "available", ""
            else:
                self.found = None
                if not quiet:
                    self.state, self.text = "current", "You have the latest version."

    def install(self, save):
        """Download, check and start the installer. It closes this copy, updates it and opens the new one."""
        with self.lock:
            f = self.found
            if not f or self.state in ("downloading", "installing"):
                return
            self.state, self.text = "downloading", ""
        threading.Thread(target=self._install, args=(f, save), daemon=True).start()

    def _install(self, f, save):
        try:
            shutil.rmtree(self.folder, ignore_errors=True)
            self.folder.mkdir(parents=True, exist_ok=True)
            part = self.folder / "download.part"
            self.log(f"Downloading version {f['version']}...")
            code, _ = curl("--max-filesize", str(MAX_SIZE), "-o", str(part), f["url"], timeout=900)
            if code != "200":
                raise OSError(f"the download page answered {code}")
            with open(part, "rb") as h:
                sha = hashlib.file_digest(h, "sha256").hexdigest()
            if part.stat().st_size != f["size"] or sha != f["sha"]:
                raise ValueError("the file didn't match its published checksum, so it wasn't used")
            save()
            setup = self.folder / f"HangarLedger-Setup-{f['version']}.exe"
            os.replace(part, setup)
            (self.folder / "started.json").write_text(json.dumps({"version": f["version"]}), encoding="utf-8")
            self.state = "installing"
            self.log(f"Installing version {f['version']}...")
            flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
            p = subprocess.Popen([str(setup), "/S", "/UPDATE"], cwd=self.folder, creationflags=flags, close_fds=True)
            for _ in range(240):                 # it closes this copy long before then
                time.sleep(0.5)
                if p.poll() is not None:
                    raise OSError(f"the installer stopped (code {p.returncode})")
            raise OSError("the installer didn't start")
        except (OSError, ValueError, subprocess.SubprocessError) as e:
            self.log(f"Update failed: {e}")
            shutil.rmtree(self.folder, ignore_errors=True)
            self.state, self.text = "failed", "The update didn't work, and nothing was changed. " + ("The downloaded file wasn't right, so it wasn't used." if isinstance(e, ValueError) else "Try again in a while.")
