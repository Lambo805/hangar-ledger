"""The ledger's own storage: one JSON file on this PC, written safely, with daily backups."""
import json, os, re, threading, time
from datetime import datetime
from pathlib import Path

PATH_RE = re.compile(r"^(ships|gear|shipdata|meta)/[A-Za-z0-9_-]{1,80}$")
KIND = "hangar-ledger-backup"


class Store:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.file = self.folder / "ledger.json"
        self.previous = self.folder / "ledger-previous.json"   # the version before the last change
        self.backups = self.folder / "backups"
        self.lock = threading.RLock()
        self.rev = int(time.time() * 1000)
        self.docs, self.note = {}, ""
        self.folder.mkdir(parents=True, exist_ok=True)
        self._load()

    @staticmethod
    def read(path):
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        return Store.check(d)

    @staticmethod
    def check(d):
        """The documents in a backup, or ValueError if it isn't one of ours."""
        if not isinstance(d, dict) or d.get("kind") != KIND or not isinstance(d.get("docs"), dict):
            raise ValueError("not a Hangar Ledger backup")
        for k, v in d["docs"].items():
            if not PATH_RE.match(k) or not isinstance(v, dict):
                raise ValueError("unexpected entry in the backup")
        return d["docs"]

    def _load(self):
        if not self.file.exists():
            newest = self._newest()
            if newest:                      # the ledger file is gone but backups are there
                self.docs, self.note = self.read(newest), f"Your ledger file was missing, so the backup {newest.name} was loaded."
            return
        try:
            self.docs = self.read(self.file)
        except (OSError, ValueError):
            os.replace(self.file, self.folder / f"ledger-damaged-{datetime.now():%Y%m%d-%H%M%S}.json")
            newest = self._newest()
            if newest:
                self.docs = self.read(newest)
                self.note = f"Your ledger file was damaged, so the backup {newest.name} was loaded. The damaged file was kept."
            else:
                self.note = "Your ledger file was damaged and there was no backup to load. The damaged file was kept."

    def _newest(self):
        old = sorted(self.backups.glob("ledger-*.json"), key=lambda p: p.stat().st_mtime, reverse=True) if self.backups.is_dir() else []
        for p in [self.previous, *old]:
            try:
                self.read(p)
                return p
            except (OSError, ValueError):
                continue
        return None

    def export(self):
        with self.lock:
            return {"kind": KIND, "v": 1, "saved": datetime.now().isoformat(timespec="seconds"), "docs": dict(self.docs)}

    def _write(self, path, data):
        tmp = path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
            f.flush()
            os.fsync(f.fileno())
        for i in range(6):                  # antivirus and backup tools can hold the file for a moment
            try:
                os.replace(tmp, path)
                return
            except PermissionError:
                if i == 5:
                    raise
                time.sleep(0.2)

    def backup(self, tag=""):
        """Copy the ledger as it is now. One a day by itself, plus one before anything drastic."""
        if not self.docs:
            return None
        self.backups.mkdir(parents=True, exist_ok=True)
        p = self.backups / f"ledger-{datetime.now():%Y-%m-%d}{'-' + tag if tag else ''}.json"
        self._write(p, self.export())
        old = sorted(self.backups.glob("ledger-*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        for x in old[20:]:
            x.unlink(missing_ok=True)
        return p

    def _change(self, new):
        """Swap in the new documents only once they're safely on disk."""
        if self.docs and not (self.backups / f"ledger-{datetime.now():%Y-%m-%d}.json").exists():
            self.backup()
        old, self.docs = self.docs, new
        try:
            if self.file.exists():
                os.replace(self.file, self.previous)
            self._write(self.file, self.export())
        except OSError:
            if not self.file.exists() and self.previous.exists():
                os.replace(self.previous, self.file)
            self.docs = old
            raise
        self.rev += 1
        return self.rev

    def set(self, path, data):
        if not PATH_RE.match(path) or not isinstance(data, dict):
            raise ValueError("bad document")
        with self.lock:
            return self._change({**self.docs, path: data})

    def delete(self, path):
        with self.lock:
            return self._change({k: v for k, v in self.docs.items() if k != path}) if path in self.docs else self.rev

    def restore(self, data):
        docs = self.check(data)
        with self.lock:
            if self.docs:
                self.backup("before-restore-" + datetime.now().strftime("%H%M%S"))
            return self._change(dict(docs))

    def clear(self):
        with self.lock:
            self.backup("before-reset-" + datetime.now().strftime("%H%M%S"))
            return self._change({})
