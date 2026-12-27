"""Passes the game's telemetry on to the live dashboard (web/dash.html), which came from Sidecar.

There is one connection to the game, made by telemetry.py. It hands every message to the Hub; each open
dashboard follows the Hub at 10 frames a second. Nothing is converted while no dashboard is open."""
import functools, threading, time
from collections import deque

import person

RATE = 0.1
LINK = {"connected": ("LIVE", "Live telemetry from the game"),
        "waiting": ("UNAVAILABLE", "Start the game with Game Telemetry on"),
        "off": ("AUTH_ERROR", "Add the passphrase in Hangar Ledger's Settings"),
        "rejected": ("AUTH_ERROR", "The game rejected the passphrase. Paste the current one in Hangar Ledger's Settings"),
        "missing": ("UNAVAILABLE", "This copy of the app can't read telemetry")}


@functools.lru_cache(2000)
def gun(code):
    from telemetry import gun_name
    return gun_name(code)


def to_dict(message):
    """Enum values become their names, int64 become strings, and weapons get a readable label."""
    from google.protobuf.json_format import MessageToDict
    d = MessageToDict(message, preserving_proto_field_name=True, always_print_fields_with_no_presence=True)
    for w in (d.get("weapons") or {}).get("weapons") or []:
        w["label"] = gun(w["name"])
    return d


class Lights:
    """Writes down what the ship's lights and power switches really report while you pilot, whenever one changes.
    The game's documentation doesn't say, and the Components panel depends on it. Stays in the data folder."""
    KEYS = ("pwr", "shld", "cool", "thr", "qdrv", "radr", "wpn")

    def __init__(self, path, limit=500_000):
        self.path, self.limit, self.last = path, limit, None

    def see(self, message):
        from sc.game.telemetry.v1 import types_pb2 as T
        a, v = message.actor.state, message.vehicle.state
        if not message.HasField("vehicle") or a.crew_role != T.ACTOR_CREW_ROLE_PILOT:
            self.last = None
            return
        light = T.VehicleAnnunciator.AnnunciatorState.Name
        now = [v.class_name or v.name, T.VehicleMasterModeState.DESCRIPTOR.fields_by_name["mode"].enum_type.values_by_number[v.master_mode.mode].name.rsplit("_", 1)[-1],
               "landed" if v.flight.state.is_landed else "flying",
               " ".join(f"{k}={light(getattr(v.annunciators, k)).removeprefix('ANNUNCIATOR_STATE_')}" for k in self.KEYS),
               "switched on: " + " ".join(f.name for f in v.power.DESCRIPTOR.fields if getattr(v.power, f.name))]
        if now == self.last:
            return
        self.last = now
        try:
            if self.path.exists() and self.path.stat().st_size > self.limit:
                self.path.replace(self.path.with_suffix(".old.log"))
            with self.path.open("a", encoding="utf-8") as f:
                f.write(time.strftime("%Y-%m-%d %H:%M:%S  ") + " | ".join(now) + "\n")
        except OSError:
            pass


class Hub:
    def __init__(self, lights=None):
        self.lights = lights
        self.new, self.n, self.message = threading.Condition(), 0, None
        self.events = deque(maxlen=200)          # (message number, event): events in skipped messages still get shown

    def publish(self, message):
        with self.new:
            self.n += 1
            self.message = message
            if message.HasField("events"):
                self.events.extend((self.n, e.type) for e in message.events.events)
            self.new.notify_all()
        if self.lights:
            try:
                self.lights.see(message)
            except (AttributeError, KeyError, ValueError):       # a newer game build: the record isn't worth losing telemetry over
                self.lights = None

    def follow(self):
        """Endless frames for one dashboard. None when nothing came for a second."""
        from sc.game.telemetry.v1 import types_pb2
        name, seen = types_pb2.GameEvent.GameEventType.Name, self.n
        while True:
            with self.new:
                fresh = self.new.wait_for(lambda: self.n > seen, 1.0)
                message, events = self.message, [e for n, e in self.events if n > seen]
                seen = self.n
            if fresh:
                frame = to_dict(message)
                frame["events"] = {"events": [{"type": name(e)} for e in events if e in types_pb2.GameEvent.GameEventType.values()]}
                yield frame
                time.sleep(RATE)
            else:
                yield None


def simulated(start=0.0):
    """The built-in demo flight, made separately for each dashboard. It never reaches the tracker or the ledger."""
    from simulator import Simulator
    sim = Simulator()
    sim.loop_start -= start
    while True:
        yield {**to_dict(sim.message()), "me": person.DEMO}
        time.sleep(RATE)
