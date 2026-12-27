"""Passes the game's telemetry on to the live dashboard (web/dash.html), which came from Sidecar.

There is one connection to the game, made by telemetry.py. It hands every message to the Hub; each open
dashboard follows the Hub at 10 frames a second. Nothing is converted while no dashboard is open."""
import functools, threading, time
from collections import deque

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


class Hub:
    def __init__(self):
        self.new, self.n, self.message = threading.Condition(), 0, None
        self.events = deque(maxlen=200)          # (message number, event): events in skipped messages still get shown

    def publish(self, message):
        with self.new:
            self.n += 1
            self.message = message
            if message.HasField("events"):
                self.events.extend((self.n, e.type) for e in message.events.events)
            self.new.notify_all()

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
        yield to_dict(sim.message())
        time.sleep(RATE)
