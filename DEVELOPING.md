# Working on Hangar Ledger

Since 0.2.0 this includes the live dashboard and 3D ship view from Sidecar.

- `src/main.py` app, windows, tray icon. `src/server.py` local web server. `src/tracker.py` follows Game.log.
- `src/telemetry.py` the only connection to the game. It feeds the tracker and `src/live.py`, which feeds the dashboard (`/api/live`).
- `src/web/dash.*` the dashboard, shown in the Live tab (`/dash` in a frame). What counts as an alarm is in `src/web/parts.js`; `ship-lights.log` in the data folder records what the game really reports. `src/web/ship3d.js` the 3D view, also used for the pictures on the Fleet page.
- `src/web/mission.js` the Current mission panel. `Contract` in `src/live.py` keeps the details the game sends once per revision. Neither telemetry nor Game.log says how much reputation a contract gives.
- `src/simulator.py` the demo flight. `tools/fake_game.py` a stand-in for the game's telemetry server.
- `src/ships.py` finds a ship's 3D model. The models live in the folder chosen in Settings; the model builder makes a `ship_models` folder beside the project folder.

## Ship models

    python tools\build_ship_models.py            (new ships only; add --force after a game patch; close mobiDex first)

They are Cloud Imperium Games' artwork: never commit, upload or bundle them. `.gitignore` covers `.ship` and `.glb`.

`src/web/generic-ship.bin` is the exception: the app's own design, drawn by `tools/make_generic_ship.py` from plain numbers, with nothing from the game.

On foot: `src/person.py` (what you wear, injuries, stats) and `src/web/figure3d.js` (the figure). Injuries and armor come from Game.log, read in `src/tracker.py`; telemetry has neither.

    python tools\build_armor_models.py           (armor models into an armor_models folder beside ship_models; same rules as the ship models: never share them)
    python tools\get_armor_stats.py              (refreshes src/armor_stats.json from the Star Citizen Wiki's API after a patch)
    python tools\make_generic_figure.py          (the app's own figure and plain armor, src/web/generic-figure.bin)
    python test_person.py
It is the demo ship and stands in for any ship without a model.

## Build and test on Windows

    python build_win.py "%LOCALAPPDATA%\Programs\Hangar Ledger"      copies the Python runtime from an installed copy
    "build\Hangar Ledger\runtime\python.exe" -B test_live.py "build\Hangar Ledger" <empty folder>
    node test_parts.js
    node test_mission.js
    "build\Hangar Ledger\runtime\python.exe" -B test_contract.py

`build\Hangar Ledger\Hangar Ledger.exe` runs as it is. The other `test_*` files say how to run them at the top.
The installer needs NSIS: `makensis -DVERSION=0.2.1 installer.nsi`.

## Before publishing

`src/telemetry_proto` is generated from Cloud Imperium's files, under the Star Citizen Developer Terms (free, non-commercial).
Keep `src/licenses` with every copy.
