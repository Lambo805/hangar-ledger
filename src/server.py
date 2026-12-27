"""Serves the ledger page to this PC only (127.0.0.1), and lets it save data and change settings.

Every request needs the key made at start-up, so other programs' web pages can't read or change the ledger."""
import itertools, json, mimetypes, os, re, secrets, subprocess, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

import live
import person
import ships
import telemetry
import tracker

WEB = Path(__file__).resolve().parent / "web"
LICENSES = Path(__file__).resolve().parent / "licenses"
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".woff2": "font/woff2", ".svg": "image/svg+xml", ".png": "image/png", ".ico": "image/x-icon", ".txt": "text/plain; charset=utf-8",
         ".json": "application/json"}
CSP = ("default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self'; "
       "connect-src 'self'; frame-src 'self'; form-action 'none'; base-uri 'none'; frame-ancestors 'self'")
MAX_BODY = 200_000_000


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def __init__(self, app, ports=(47631, 47632, 47633, 0)):
        for port in ports:                    # the same address each time, so the page remembers filters and sorting
            try:
                super().__init__(("127.0.0.1", port), Handler)
                break
            except OSError:
                if not port:
                    raise
        self.app, self.key = app, secrets.token_urlsafe(24)
        self.port = self.server_address[1]

    @property
    def url(self):
        return f"http://127.0.0.1:{self.port}/?k={self.key}"

    def handle_error(self, request, client_address):
        pass                                  # a window closed mid-request


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version, sys_version = "HangarLedger", ""

    def log_message(self, *a):
        pass

    def send(self, code, body=b"", ctype="application/json", extra=()):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", CSP)
        for k, v in extra:
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def allowed(self, change=False):
        s = self.server
        if self.headers.get("Host") != f"127.0.0.1:{s.port}":
            return False
        if self.headers.get("Origin") not in (None, f"http://127.0.0.1:{s.port}"):
            return False
        cookie = re.search(r"(?:^|;\s*)hl=([\w-]+)", self.headers.get("Cookie") or "")
        key = self.headers.get("X-Hangar-Key") or (cookie[1] if cookie and (not change or self.headers.get("X-Hangar") == "1") else "")
        return secrets.compare_digest(key, s.key)

    def do_GET(self):
        u, s, app = urlsplit(self.path), self.server, self.server.app
        q = parse_qs(u.query)
        if u.path in ("/", "/dash") and self.headers.get("Host") == f"127.0.0.1:{s.port}" and secrets.compare_digest(q.get("k", [""])[0], s.key):
            return self.send(302, extra=[("Set-Cookie", f"hl={s.key}; Path=/; HttpOnly; SameSite=Strict"), ("Location", u.path)])
        if not self.allowed():
            return self.send(403, "Open Hangar Ledger from its icon.".encode(), "text/plain; charset=utf-8")
        if u.path == "/api/docs":
            with app.store.lock:
                return self.send(200, {"rev": app.store.rev, "docs": app.store.docs})
        if u.path == "/api/status":
            return self.send(200, app.status())
        if u.path == "/api/live" and self.command == "GET":
            return self.live(q)
        if u.path == "/api/ship-model":
            hit = ships.find(app.models(), q.get("cls", [""])[0], q.get("name", [""])[0])
            if not hit:                      # the app's own ship stands in, and is the demo ship
                return self.send(200, (WEB / "generic-ship.bin").read_bytes(), "application/octet-stream",
                                 [("Content-Encoding", "gzip"), ("X-Ship-Generic", "1")])
            return self.send(200, hit[0].read_bytes(), "application/octet-stream",
                             [("Content-Encoding", "gzip"), ("X-Ship-Name", quote(hit[1])), ("X-Ship-Exact", "1" if hit[2] else "0")])
        if u.path == "/api/armor-model":
            p = person.model(q.get("code", [""])[0], app.models(), app.data)
            if not p:
                return self.send(404, {"error": "no model of this piece"})
            return self.send(200, p.read_bytes(), "application/octet-stream", [("Content-Encoding", "gzip")])
        if u.path == "/generic-figure.bin":
            return self.send(200, (WEB / "generic-figure.bin").read_bytes(), "application/octet-stream", [("Content-Encoding", "gzip")])
        if u.path == "/api/companion":
            try:
                return self.send(200, (app.data / "companion.json").read_bytes())
            except OSError:
                return self.send(404, {"error": "nothing yet"})
        if u.path == "/api/installs":
            return self.send(200, tracker.installs())
        if u.path == "/api/backup":
            name = f"hangar-ledger-backup-{time.strftime('%Y-%m-%d')}.json"
            return self.send(200, app.store.export(), extra=[("Content-Disposition", f'attachment; filename="{name}"')])
        if u.path == "/api/report":
            return self.send(200, app.report().encode("utf-8"), "text/plain; charset=utf-8",
                             [("Content-Disposition", 'attachment; filename="hangar-ledger-report.txt"')])
        return self.static(u.path)

    do_HEAD = do_GET

    def live(self, q):
        """An endless stream of telemetry frames for the dashboard, or of the built-in demo with ?sim=1."""
        app, sim = self.server.app, q.get("sim", [""])[0] == "1"
        self.close_connection = True
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        if not telemetry.available():
            source = iter(lambda: time.sleep(1), 0)              # only the status
        elif sim:
            try:
                start = min(300.0, max(0.0, float(q.get("start", ["0"])[0])))
            except ValueError:
                start = 0.0
            source = live.simulated(start)
        else:
            source = app.hub.follow()
        told = None
        first = [None]                                           # say how things stand at once, then wait for frames
        try:
            for frame in itertools.chain(first, source):
                if app.done.is_set():
                    return
                status, detail = ("SIMULATOR", "Built-in demo flight") if sim else live.LINK.get(app.tracker.status["telemetry"], live.LINK["waiting"])
                me = frame.pop("me", None) if sim and frame else app.me()
                body = {"link": {"status": status, "detail": detail}, "frame": frame}
                if me and me != told:                        # only when it changed
                    body["me"] = told = me
                self.wfile.write(b"data: " + json.dumps(body, separators=(",", ":")).encode() + b"\n\n")
        except OSError:
            pass                                                 # the dashboard was closed

    def static(self, path):
        rel = {"/": "index.html", "/dash": "dash.html"}.get(path) or path.lstrip("/")
        root = LICENSES if rel.startswith("licenses/") else WEB
        p = (root / rel.removeprefix("licenses/")).resolve()
        if not p.is_file() or root.resolve() not in p.parents:
            return self.send(404, {"error": "not found"})
        self.send(200, p.read_bytes(), TYPES.get(p.suffix, mimetypes.guess_type(p.name)[0] or "application/octet-stream"))

    def do_POST(self):
        app = self.server.app
        n = int(self.headers.get("Content-Length") or 0)
        if not self.allowed(True) or n > MAX_BODY:
            self.close_connection = True
            return self.send(403, {"error": "not allowed"})
        try:
            d = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(d, dict):
                raise ValueError("expected an object")
        except ValueError:
            return self.send(400, {"error": "That file isn't readable JSON."})
        act = urlsplit(self.path).path
        try:
            if act == "/api/set":
                return self.send(200, {"rev": app.store.set(str(d["path"]), d["data"])})
            if act == "/api/delete":
                return self.send(200, {"rev": app.store.delete(str(d["path"]))})
            if act == "/api/restore":
                return self.send(200, {"rev": app.store.restore(d)})
            if act == "/api/reset":
                return self.send(200, {"rev": app.store.clear()})
            if act == "/api/settings":
                return self.send(200, app.change(d))
            if act == "/api/telemetry":
                return self.send(200, app.passphrase(str(d.get("passphrase") or "")))
            if act == "/api/browse":
                return self.send(200, {"path": app.browse(str(d.get("title") or "")[:100])})
            if act == "/api/healed":
                app.heal(str(d.get("part") or ""))
                return self.send(200, {"ok": True})
            if act == "/api/open":
                return self.send(200, {"ok": app.open_folder(str(d.get("what")))})
            if act == "/api/ship-models":
                names = [str(n) for n in d.get("names") or []][:2000]
                found = {n: ships.by_name(app.models(), n) for n in names}
                known = ships.models(app.models())
                return self.send(200, {n: {"cls": f[0], "name": known[f[0]][1], "made": int(known[f[0]][0].stat().st_mtime)} if f and f[0] in known else None for n, f in found.items()})
            if act == "/api/show":
                app.show()
                return self.send(200, {"ok": True})
            if act == "/api/update":
                if d.get("install"):
                    app.updater.install(lambda: app.store.backup("before-update"))
                else:
                    app.updater.check()
                return self.send(200, app.status())
            if act == "/api/quit":
                self.send(200, {"ok": True})
                threading.Timer(0.3, app.quit).start()
                return None
        except (KeyError, ValueError) as e:
            return self.send(400, {"error": str(e)})
        except OSError as e:
            return self.send(500, {"error": f"Windows wouldn't save it: {e.strerror or e}"})
        return self.send(404, {"error": "not found"})
