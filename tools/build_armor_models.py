"""Build the armor models for the on-foot figure from your own Star Citizen install, using mobiDex and Blender. No packages needed.

    python tools\\build_armor_models.py                 every piece not built yet, what you own first
    python tools\\build_armor_models.py rsi_explorer_armor_light_core_01_01_concierge
    python tools\\build_armor_models.py --force         rebuild everything (after a game patch)

Models go to an armor_models folder beside the project folder (--out to change). The app looks for it next to the ship models folder chosen in Settings. It waits while the game is running.
They are made from game artwork, which is not licensed for sharing: keep them on this PC and never put them in git, a release or an installer.
"""
import argparse, json, os, subprocess, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from build_ship_models import SETTINGS, export_package, patch_settings

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "armor_models"       # beside the project folder, next to ship_models


def running(exe):
    return exe.lower() in subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {exe}"], capture_output=True, text=True, errors="replace").stdout.lower()


def owned(folder):
    """Item codes the app has seen on you or in your storage."""
    try:
        return [g["code"].lower() for g in json.loads((folder / "companion.json").read_text(encoding="utf-8")).get("gear", [])]
    except (OSError, ValueError, KeyError):
        return []


def main():
    ap = argparse.ArgumentParser(description="Build armor models from your own game files.")
    ap.add_argument("items", nargs="*", help="item codes (default: all armor)")
    ap.add_argument("--force", action="store_true", help="rebuild models that already exist")
    ap.add_argument("--mobidex", type=Path, default=Path(r"D:\mobiDex\mobidex.exe"))
    ap.add_argument("--blender", type=Path, default=Path(r"D:\blender.exe"))
    ap.add_argument("--p4k", help="Data.p4k (default: the one mobiDex last opened)")
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--data", type=Path, default=Path(os.environ["LOCALAPPDATA"]) / "HangarLedger", help="the app's data folder, to start with what you own")
    ap.add_argument("--jobs", type=int, default=3)
    args = ap.parse_args()
    p4k = args.p4k or json.loads(SETTINGS.read_text(encoding="utf-8"))["last_p4k"]
    if running("mobidex.exe"):
        raise SystemExit("mobiDex is open. Close it first: it saves its settings on exit and would clash with this.")
    args.out.mkdir(parents=True, exist_ok=True)
    stats = json.loads((HERE.parent / "src" / "armor_stats.json").read_text(encoding="utf-8"))["items"]
    with tempfile.TemporaryDirectory(prefix="armor-model-") as tmp:
        lib = Path(tmp) / "library.json"
        subprocess.run([args.mobidex, "--p4k", p4k, "--library-index", lib], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
        items = json.loads(lib.read_text(encoding="utf-8"))["items"]
    mine, wanted = owned(args.data), {x.lower() for x in args.items}
    todo = {}
    for i in items:
        low = i["record"].lower()
        if (low in wanted) if wanted else (low in stats or i["category"] == "Armour" and not i["internal"] and not i["old"]):
            if args.force or not (args.out / f"{low}.armor").exists():
                todo[low] = i["record"]
    for x in wanted - {i["record"].lower() for i in items}:
        print("Unknown item:", x)
    todo = sorted(todo.items(), key=lambda x: (x[0] not in mine, x[0]))
    print(f"{len(todo)} to build", flush=True)

    old = patch_settings({"blender_path": str(args.blender), "exp_landing": False, "animations": False})
    failed, done, t0, size = [], 0, time.time(), 24
    try:
        for start in range(0, len(todo), size):
            while running("StarCitizen.exe"):
                time.sleep(60)
            with tempfile.TemporaryDirectory(prefix="armor-model-", ignore_cleanup_errors=True) as tmp:
                def export(x):
                    work = Path(tmp) / x[0]
                    work.mkdir()
                    try:
                        return [str(export_package(args.mobidex, p4k, x[1], work)), str(args.out / f"{x[0]}.armor"), x[0]]
                    except Exception as e:  # noqa: BLE001 - one bad piece shouldn't stop the rest
                        print(f"FAILED {x[0]}: {e}", flush=True)
                with ThreadPoolExecutor(args.jobs) as pool:
                    jobs = [j for j in pool.map(export, todo[start:start + size]) if j]
                (Path(tmp) / "jobs.json").write_text(json.dumps(jobs), encoding="utf-8")
                r = subprocess.run([args.blender, "-b", "--factory-startup", "--python", HERE / "armor_convert.py", "--", Path(tmp) / "jobs.json"],
                                   capture_output=True, text=True, errors="replace", timeout=1800)
                for line in r.stdout.splitlines():
                    if line.startswith("ARMOR_FAILED"):
                        print(line, flush=True)
            good = [x[0] for x in todo[start:start + size] if (args.out / f"{x[0]}.armor").exists()]
            failed += [x[0] for x in todo[start:start + size] if x[0] not in good]
            done += len(good)
            print(f"[{min(start + size, len(todo))}/{len(todo)} {time.time() - t0:.0f}s] {done} built, {len(failed)} failed", flush=True)
    finally:
        patch_settings(old)
    print(f"Done in {time.time() - t0:.0f}s. Failed: {', '.join(failed) or 'none'}")


if __name__ == "__main__":
    main()
