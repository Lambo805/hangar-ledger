"""Build the 3D ship models from your own Star Citizen install, using mobiDex and Blender. Needs Python 3.10 or newer, no packages.

    python tools\\build_ship_models.py                 every flyable ship and vehicle not built yet
    python tools\\build_ship_models.py DRAK_Cutlass_Black ANVL_Asgard
    python tools\\build_ship_models.py --force         rebuild everything (after a game patch)

Models go to a ship_models folder beside the project folder (--out to change). Choose that folder in the app's Settings. Add --glb FOLDER for standard .glb copies.
They are made from game artwork, which is not licensed for sharing: keep them on this PC and never put them in git, a release or an installer.
"""

from __future__ import annotations

import argparse
import csv
import ctypes
import ctypes.wintypes as wt
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "ship_models"       # beside the project folder
CONVERT = Path(__file__).resolve().parent / "ship_convert.py"
TO_GLB = Path(__file__).resolve().parent / "ship_glb.py"
SETTINGS = Path(os.environ["LOCALAPPDATA"]) / "mobiDex" / "settings.json"
# computer-flown, mission, display and test copies: the app falls back to the ordinary ship for these
SKIP = re.compile(r"_(AI(?=_|$)|Unmanned|Boarded|Display|TEMP|Hijacked|Tutorial|Drug|NoInterior|CitizenCon|Prison|PIR_Package|Teach|BTALA|Shattered)", re.I)


def catalog(mobidex: Path, p4k: str, work: Path) -> list[dict]:
    dump = work / "catalog.tsv"
    subprocess.run([mobidex, "--p4k", p4k, "--dump-catalog", dump], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
    with dump.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    return [r for r in rows if r["category"] in ("Ships", "GroundVehicles")]


def playable(r: dict) -> bool:
    # "npc" isn't used: it also marks ships players own, such as the Blade and the Scythe
    return not SKIP.search(r["record"]) and not any(r[k] == "true" for k in ("internal", "archive", "old_model"))


class Process(ctypes.Structure):       # PROCESSENTRY32W
    _fields_ = [("size", wt.DWORD), ("usage", wt.DWORD), ("pid", wt.DWORD), ("heap", ctypes.c_size_t), ("module", wt.DWORD),
                ("threads", wt.DWORD), ("parent", wt.DWORD), ("priority", wt.LONG), ("flags", wt.DWORD), ("exe", wt.WCHAR * 260)]


def has_blender_child(pid: int) -> bool:
    """Asked straight from Windows: small vehicles are finished and tidied away within about a second."""
    k = ctypes.WinDLL("kernel32")
    k.CreateToolhelp32Snapshot.restype = wt.HANDLE
    k.Process32FirstW.argtypes = k.Process32NextW.argtypes = [wt.HANDLE, ctypes.POINTER(Process)]
    k.CloseHandle.argtypes = [wt.HANDLE]
    snap, e = k.CreateToolhelp32Snapshot(2, 0), Process(size=ctypes.sizeof(Process))
    try:
        more = k.Process32FirstW(snap, ctypes.byref(e))
        while more:
            if e.parent == pid and "blender" in e.exe.lower():
                return True
            more = k.Process32NextW(snap, ctypes.byref(e))
        return False
    finally:
        k.CloseHandle(snap)


def export_package(mobidex: Path, p4k: str, record: str, work: Path) -> Path:
    """Have mobiDex gather the ship. Its own .blend step is stopped: the package it reads is all we need."""
    p = subprocess.Popen([mobidex, "--p4k", p4k, "--select", record, "--export-blend", work / "x.blend", "--lod", "1"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + 240
    try:
        while time.time() < end:
            done = p.poll() is not None
            d = next(iter(work.glob("mobidex-blender-*")), None)
            if d and (d / "convert.py").exists() and (d / "manifest.json").exists() and has_blender_child(p.pid):
                return d / "package"
            if done:
                raise RuntimeError("mobiDex could not export it (see its log)")
            time.sleep(0.05)
        raise RuntimeError("mobiDex took too long")
    finally:
        if p.poll() is None:
            subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)


def build(args, p4k: str, row: dict) -> str:
    rec = row["record"]
    with tempfile.TemporaryDirectory(prefix="ship-model-", ignore_cleanup_errors=True) as tmp:
        work = Path(tmp)
        package = export_package(args.mobidex, p4k, rec, work)
        r = subprocess.run([args.blender, "-b", "--factory-startup", "--python-exit-code", "1", "--python", CONVERT,
                            "--", package, OUT / f"{rec}.ship", rec], capture_output=True, text=True, errors="replace", timeout=600)
        line = next((x for x in r.stdout.splitlines() if x.startswith("SHIP_DONE")), None)
        if not line:
            raise RuntimeError("conversion failed: " + " | ".join((r.stdout + r.stderr).strip().splitlines()[-6:]))
        return line[10:]


def write_index(rows: list[dict]) -> None:
    names = {r["record"]: r["name"] for r in rows}
    built = sorted(p.stem for p in OUT.glob("*.ship"))
    (OUT / "catalog.json").write_text(json.dumps({r["record"]: {"name": r["name"], "manufacturer": r["manufacturer"], "role": r["role"],
        "kind": "ship" if r["category"] == "Ships" else "ground"} for r in rows}, indent=1), encoding="utf-8")
    (OUT / "index.json").write_text(json.dumps({k: names.get(k, k) for k in built}, indent=1), encoding="utf-8")


def patch_settings(changes: dict) -> dict:
    """Set mobiDex settings; returns the previous values."""
    data = json.loads(SETTINGS.read_text(encoding="utf-8"))
    old = {"blender_path": data.get("blender_path", ""), "exp_landing": data.get("exp_landing", False),
           "animations": data["export"].get("animations", False)}
    data["blender_path"], data["exp_landing"] = changes["blender_path"], changes["exp_landing"]
    data["export"]["animations"] = changes["animations"]
    SETTINGS.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return old


def main() -> None:
    ap = argparse.ArgumentParser(description="Build 3D ship models from your own game files.")
    ap.add_argument("ships", nargs="*", help="class names, e.g. DRAK_Cutlass_Black (default: all)")
    ap.add_argument("--force", action="store_true", help="rebuild models that already exist")
    ap.add_argument("--mobidex", type=Path, default=Path(r"D:\mobiDex\mobidex.exe"))
    ap.add_argument("--blender", type=Path, default=Path(r"D:\blender.exe"))
    ap.add_argument("--p4k", help="Data.p4k (default: the one mobiDex last opened)")
    ap.add_argument("--out", type=Path, default=OUT, help="where the models go")
    ap.add_argument("--glb", type=Path, help="also write .glb copies to this folder")
    ap.add_argument("--jobs", type=int, default=3)
    args = ap.parse_args()
    globals()["OUT"] = args.out
    for exe in (args.mobidex, args.blender):
        if not exe.exists():
            raise SystemExit(f"Not found: {exe}")
    p4k = args.p4k or json.loads(SETTINGS.read_text(encoding="utf-8"))["last_p4k"]
    if "mobidex.exe" in subprocess.run(["tasklist", "/FI", "IMAGENAME eq mobidex.exe"], capture_output=True, text=True).stdout.lower():
        raise SystemExit("mobiDex is open. Close it first: it saves its settings on exit and would clash with this.")
    OUT.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="ship-model-") as tmp:
        rows = catalog(args.mobidex, p4k, Path(tmp))
    wanted = {s.lower() for s in args.ships}
    todo = [r for r in rows if (r["record"].lower() in wanted if wanted else playable(r))]
    for missing in wanted - {r["record"].lower() for r in todo}:
        print(f"Unknown ship: {missing}")
    if not args.force:
        todo = [r for r in todo if not (OUT / f"{r['record']}.ship").exists()]
    print(f"{len(todo)} to build", flush=True)

    # mobiDex needs to know where Blender is, and gear animations are off by default; both go back afterwards
    old = patch_settings({"blender_path": str(args.blender), "exp_landing": False, "animations": True})
    failed, t0 = [], time.time()
    try:
        with ThreadPoolExecutor(args.jobs) as pool:
            jobs = {pool.submit(build, args, p4k, r): r["record"] for r in todo}
            for i, job in enumerate(as_completed(jobs), 1):
                try:
                    print(f"[{i}/{len(todo)} {time.time() - t0:.0f}s] {job.result()}", flush=True)
                except Exception as e:  # noqa: BLE001 - one bad ship shouldn't stop the rest
                    failed.append(jobs[job])
                    print(f"[{i}/{len(todo)}] FAILED {jobs[job]}: {e}", flush=True)
                write_index(rows)
    finally:
        patch_settings(old)
        write_index(rows)
    if args.glb:
        r = subprocess.run([args.blender, "-b", "--factory-startup", "--python-exit-code", "1", "--python", TO_GLB, "--", OUT, args.glb],
                           capture_output=True, text=True, errors="replace")
        print(next((x for x in r.stdout.splitlines() if x.startswith("GLB_DONE")), "GLB step failed: " + r.stderr[-800:]), flush=True)
    print(f"Done in {time.time() - t0:.0f}s. {len(failed)} failed{': ' + ', '.join(failed) if failed else ''}")


if __name__ == "__main__":
    main()
