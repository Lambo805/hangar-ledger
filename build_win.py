"""Puts together build/Hangar Ledger on Windows. The Python runtime and launcher come from an installed copy (they don't change between versions)."""
import os, re, shutil, struct, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
V = re.search(r'VERSION = "Hangar Ledger", "([\d.]+)"', (HERE / "src/main.py").read_text(encoding="utf-8"))[1]
OLD = Path(sys.argv[1]); OUT = HERE / "build/Hangar Ledger"
shutil.rmtree(HERE / "build", ignore_errors=True)
skip = shutil.ignore_patterns("__pycache__")
shutil.copytree(OLD / "runtime", OUT / "runtime", ignore=skip)
shutil.copytree(HERE / "src", OUT / "app", ignore=skip)
for f in (OLD / "app/licenses").iterdir():            # licences of the bundled runtime
    if not (OUT / "app/licenses" / f.name).exists():
        shutil.copy2(f, OUT / "app/licenses")
shutil.copy2(HERE / "icon.ico", OUT)
assert not [f for f in OUT.rglob("*") if f.suffix in (".ship", ".armor", ".glb")], "models of game artwork must never be shipped with the app"
b = (OLD / "Hangar Ledger.exe").read_bytes()           # same launcher, new version number
i = b.index(struct.pack("<I", 0xFEEF04BD)); a, m, p, q = [*map(int, V.split(".")), 0]
was = struct.unpack("<4H", b[i + 8:i + 16]); was = f"{was[1]}.{was[0]}.{was[3]}"
fixed = struct.pack("<4H", m, a, q, p)
b = b[:i + 8] + fixed + fixed + b[i + 24:]
x, y = was.encode("utf-16le"), V.ljust(len(was), "\0").encode("utf-16le")          # a shorter version is padded
assert len(x) == len(y) and b.count(x) == 2, (was, b.count(x))
(OUT / "Hangar Ledger.exe").write_bytes(b.replace(x, y))
print(V, "was", was, sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file()) // 2**20, "MB")
