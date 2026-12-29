# Hangar Ledger

A free Windows app that keeps track of your Star Citizen ships, loadouts and gear, and where you left them, while you play.

**This project is unofficial and independent. It is neither endorsed nor supported by Roberts Space Industries or Cloud Imperium Games.**

This is a test version. Expect some rough edges.

## Install

1. Download **HangarLedger-Setup** from the [latest release](https://github.com/Lambo805/hangar-ledger/releases/latest).
2. Run it. Windows may warn about an unknown app because the installer isn't signed. Click **More info**, then **Run anyway**.
3. Follow the setup steps, then open **Hangar Ledger** from the Start menu.

When there is a new version, the app shows an **Update now** button.

## What it does

- Reads the log Star Citizen writes, and the game's telemetry if you turn it on.
- Takes a screenshot only when you press a scan key: **Ctrl+Alt+F9** at an ASOP terminal for ship locations, or **Ctrl+Alt+F10** in the mobiGlas Vehicle Loadout Manager for parts.
- Never changes game files, reads the game's memory or sends commands to the game.

## New in 0.2.1

- The Live tab shows your current mission: the contract you track, who gave it, the objective, your progress and the time left. The game doesn't tell apps how much reputation a contract gives.
- Fixed: core, arm, leg and suit pieces from some armor makers were missing from the on-foot figure and the gear list.

## New in 0.2.0

These parts are new and have had little testing in the real game so far:

- A Live tab that fits wide and portrait monitors: flight, shields, quantum travel, components and vitals from the game's telemetry.
- Your ship and its shields in 3D. The app comes with one ship of its own design, which stands in for every ship; with your own models, it shows the ship you're in.
- On foot: a 3D figure with the armor you have on, your injuries in color, and each piece's type, resistances, temperature range, storage and slots. The app comes with a figure and plain armor of its own design; armor models you build yourself replace them. The game doesn't tell when an injury is healed, so after a medical bed it says "may be treated"; click ✕ to remove it. Armor stats are from the [Star Citizen Wiki](https://starcitizen.tools) (CC BY-SA 4.0).

**Models of the game's ships are not included.** They are Cloud Imperium Games' artwork and may not be shared. You would have to make your own, on your own PC, from your own game files, and choose that folder in Settings. Without them the app's own ship is shown instead. [DEVELOPING.md](DEVELOPING.md) has the details, and how to build the app.

## What it can't do

- See items already in storage until you wear, buy or move them.
- Tell a rental from a ship you own.
- Promise to keep working after a game patch. It has only been tested with the game in English.

## Your data

Your ledger, settings and scans stay on your PC until you delete them. They are never sent anywhere. Once a day the app asks GitHub whether there is a newer version, which you can turn off in Settings. Like any website, GitHub sees your internet address when it does.

## Help, problems and privacy questions

Open an [issue](https://github.com/Lambo805/hangar-ledger/issues). In the app, **Settings > Save a problem report** makes a file you can attach. It leaves out your player name and ledger. Read it before you share it, because issues are public.

## Credits

- Ship, gear and location reference data comes from the [Star Citizen Wiki](https://starcitizen.tools), CC BY-SA 4.0, shortened and reformatted.
- Telemetry uses the Star Citizen SDK under the Star Citizen Developer Terms.
- Licenses and notices, including the Star Citizen Developer Terms: [src/licenses](src/licenses).
- Star Citizen, Roberts Space Industries and Cloud Imperium are trademarks of their owners.

Free to use. No warranty. Use at your own risk.
