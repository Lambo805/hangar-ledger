"""The tracked contract's details are kept between revisions. Usage: "build/Hangar Ledger/runtime/python.exe" -B test_contract.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
import telemetry

assert telemetry.available()
import live
from sc.game.telemetry.v1 import api_pb2

bad = 0


def check(name, ok):
    global bad
    bad += not ok
    print("ok  " if ok else "FAIL", name)


def msg(revision=None, title=None, actor=True):
    m = api_pb2.TelemetryStreamResponse()
    if actor:
        m.actor.state.player_name = "Tester"
    if revision is not None:
        m.actor.state.tracked_contract.revision = revision
        if title:
            m.actor.state.tracked_contract.details.title = title
    return m


hub = live.Hub()


def shown(*a, **k):
    """The contract a dashboard would get right after this message."""
    m = msg(*a, **k)
    hub.publish(m)
    d = live.with_contract(live.to_dict(m), hub.contract.now)
    t = d.get("actor", {}).get("state", {}).get("tracked_contract")
    return t and t.get("details", {}).get("title", "waiting")


check("nothing tracked", shown() is None)
check("tracked, details not here yet", shown(1) == "waiting")
check("details arrive", shown(1, "A") == "A")
check("kept while they're left out", [shown(1) for _ in range(3)] == ["A"] * 3)
check("a new revision keeps the last details until its own come", (shown(2), shown(2, "B"), shown(2)) == ("A", "B", "B"))
check("untracked", shown() is None)
check("tracked again with the same revision", shown(2) == "B")
check("a loading screen without a player", (shown(actor=False), shown(2)) == (None, "B"))
shown()
check("another contract never shows the old one's details", (shown(3), shown(3)) == ("waiting", "waiting"))
check("until its own come", (shown(3, "C"), shown(3)) == ("C", "C"))
hub.connected()
check("a new connection starts afresh", shown(3) == "waiting")

# a dashboard opened later, on a stream whose details went by long ago
hub.publish(msg(4, "D"))
follow = hub.follow()
import threading
threading.Timer(.3, lambda: hub.publish(msg(4))).start()
check("a dashboard opened later gets them", next(f for f in follow if f)["actor"]["state"]["tracked_contract"]["details"]["title"] == "D")
print("failed:", bad)
sys.exit(bool(bad))
