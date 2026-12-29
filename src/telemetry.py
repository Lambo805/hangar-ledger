"""Star Citizen Game Telemetry for Hangar Ledger.

Reads the game's official telemetry stream (gRPC on 127.0.0.1:2942, Star Citizen SDK 5.0.x).
Read-only: it never sends game actions. Data stays on this PC.

What it adds to the log reader:
  - your exact current location, so a ship you climb out of gets an exact, certain spot;
  - "somewhere in space" when you're not at a named place, so an old location can't stick;
  - the weapons fitted to a ship you pilot, sent to Hangar Ledger as a loadout scan;
  - the ship you're in right now, and everything the live dashboard shows (see live.py).

Turn it on in game: Options > Comms, FOIP, VR & Head Tracking > Game Telemetry = Yes.
The passphrase from "Game Telemetry Passphrase" is pasted into Settings once and kept encrypted with
Windows DPAPI (only your Windows account can read it), never in clear text.
The telemetry bindings in telemetry_proto/ are generated from the Star Citizen SDK proto files,
used under the Star Citizen Developer Terms (free, non-commercial).
"""
import ctypes, hashlib, os, re, sys, time
from datetime import datetime, timezone
from pathlib import Path

import items

HERE = Path(__file__).resolve().parent
ADDR = os.environ.get("HANGAR_LEDGER_TELEMETRY") or "127.0.0.1:2942"       # the variable is for tests


# --- passphrase, encrypted with Windows DPAPI --------------------------------
class _Blob(ctypes.Structure):
    _fields_ = [("cbData", ctypes.c_uint32), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _dpapi(data, protect):
    crypt32, kernel32 = ctypes.windll.crypt32, ctypes.windll.kernel32
    buf = ctypes.create_string_buffer(data, len(data))
    blob_in, blob_out = _Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), _Blob()
    fn = crypt32.CryptProtectData if protect else crypt32.CryptUnprotectData
    if not fn(ctypes.byref(blob_in), None, None, None, None, 0x01, ctypes.byref(blob_out)):
        raise OSError("Windows could not " + ("encrypt" if protect else "decrypt") + " the passphrase")
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        kernel32.LocalFree(blob_out.pbData)


def key_file(out):
    return Path(out) / "telemetry.key"


def load_passphrase(out):
    try:
        return _dpapi(key_file(out).read_bytes(), False).decode("utf-8")
    except (OSError, ValueError, AttributeError):
        return None


def save_passphrase(out, text):
    key_file(out).write_bytes(_dpapi(text.encode("utf-8"), True))


# --- stream -------------------------------------------------------------------
def available():
    try:
        sys.path.insert(0, str(HERE / "telemetry_proto"))
        import grpc  # noqa: F401
        from sc.game.telemetry.v1 import api_pb2, api_pb2_grpc  # noqa: F401
        return True
    except Exception:  # noqa: BLE001
        return False


GUNS = {"KLWE_LaserRepeater": ["CF-117 Bulldog", "CF-227 Badger", "CF-337 Panther", "CF-447 Rhino", "CF-557 Galdereen", "CF-667 Mammoth"],
        "BEHR_LaserCannon": ["M3A", "M4A", "M5A", "M6A", "M7A", "M8A", "M9A"],
        "GATS_BallisticCannon": ["Tarantula GT-870 Mark 1", "Tarantula GT-870 Mark 2", "Tarantula GT-870 Mark 3"],
        "GATS_BallisticGatling": ["YellowJacket GT-210", "Scorpion GT-215", "Mantis GT-220"],
        "AMRS_LaserCannon": ["Omnisky III", "Omnisky VI", "Omnisky IX", "Omnisky XII", "Omnisky XV", "Omnisky XVIII"],
        "KBAR_BallisticCannon": ["9-Series Longsword", "10-Series Greatsword", "11-Series Broadsword"]}


def gun_name(code):
    """'KLWE_LaserRepeater_S3_1010025039095' -> 'CF-337 Panther Repeater'."""
    c = re.sub(r"_\d{6,}$", "", str(code))
    if items.lookup(c):
        return items.describe(c)["name"]
    m = re.match(r"([A-Z]+_([A-Za-z]+))_S(\d+)(?:_|$)", c)
    if m and m[1] in GUNS and 1 <= int(m[3]) <= len(GUNS[m[1]]):
        return GUNS[m[1]][int(m[3]) - 1] + " " + re.sub(r".*(?=Repeater|Cannon|Gatling)", "", m[2])
    return c.replace("_", " ")


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def run(st, passphrase, lock, log, place, known_name, stop, status, hub=None):
    """Background thread: keeps the tracker's state in step with the game's telemetry until stop is set."""
    sys.path.insert(0, str(HERE / "telemetry_proto"))
    import grpc
    from sc.game.telemetry.v1 import api_pb2, api_pb2_grpc, types_pb2

    PILOT = types_pb2.ACTOR_CREW_ROLE_PILOT
    LEAVE = types_pb2.GameEvent.GAME_EVENT_TYPE_ACTOR_LEAVE_SEAT
    meta = [("authorization", f"Bearer {passphrase}")]
    waiting_logged = False
    weapons, piloting, vehicle_name = [], False, None
    last_names = None

    def resolve(names):
        for n in reversed(names):                    # most specific first
            hit = place(n) or known_name(n)
            if hit:
                return hit
        return None

    def flush_weapons():
        """Weapons seen while piloting one of your ships -> a loadout 'scan' for Hangar Ledger."""
        if not weapons or not vehicle_name:
            return
        with lock:
            label = st.label or vehicle_name
            if not st.own:
                return
            items = sorted(gun_name(w) for w in weapons)
            sig = hashlib.sha1((label + "|" + "|".join(items)).encode()).hexdigest()[:10]
            last = [s for s in st.scans if s.get("variant") == "telemetry" and s["result"]["ship"] == label]
            if last and last[-1]["id"].endswith(sig):
                return
            st.scans.append({"kind": "loadout", "id": f"tel-{int(time.time())}-{sig}", "t": now_iso(), "file": None, "variant": "telemetry",
                             "result": {"ship": label, "livery": None,
                                        "comps": [{"slot": "Weapon", "item": w, "grade": ""} for w in items]}})
            st.dirty = True
        log(f"  Telemetry: weapons on {label}: {', '.join(items)}")

    while not stop.is_set():
        channel = None
        try:
            channel = grpc.insecure_channel(ADDR)
            stub = api_pb2_grpc.GameTelemetryServiceStub(channel)
            if hub:
                hub.connected()
            for frame in stub.TelemetryStream(api_pb2.TelemetryStreamRequest(), metadata=meta):
                if stop.is_set():
                    return
                if waiting_logged is not None:
                    log("Telemetry connected: locations now come straight from the game.")
                    waiting_logged = None
                    status("connected")
                if hub:
                    hub.publish(frame)
                ts = now_iso()
                v = frame.vehicle.state if frame.HasField("vehicle") else None
                with lock:
                    st.live_until = time.time() + 5
                    st.aboard = v.name or v.class_name or None if v else None
                if frame.HasField("actor") and frame.actor.HasField("state"):
                    a = frame.actor.state
                    with lock:
                        if a.player_name and not st.player:
                            st.player = a.player_name
                    piloting = a.locomotion == types_pb2.ACTOR_LOCOMOTION_STATE_SEATED and a.crew_role == PILOT
                    if a.HasField("location"):
                        names = [h.display_name or h.id for h in a.location.hierarchy]
                        if names != last_names:
                            last_names = names
                            where = resolve(names)
                            with lock:
                                st.ts = ts
                                if where:
                                    st.set_loc(where, "telemetry")
                                else:            # in space or somewhere unnamed: don't keep an old place
                                    st.loc, st.loc_seen = None, ts
                if frame.HasField("vehicle") and frame.vehicle.state.name:
                    vehicle_name = frame.vehicle.state.name   # kept until the weapons are sent
                if frame.HasField("weapons") and piloting:
                    weapons = [w.name for w in frame.weapons.weapons if w.name]
                if frame.HasField("events"):
                    for ev in frame.events.events:
                        if ev.type == LEAVE:
                            flush_weapons()
                            weapons, vehicle_name = [], None
            status("waiting")
            stop.wait(2)                                  # stream ended (game closed): try again shortly
        except grpc.RpcError as e:
            code = e.code()
            if code == grpc.StatusCode.UNAUTHENTICATED:
                status("rejected")
                log("Telemetry passphrase was rejected (it may have been regenerated). Paste the new one in Settings.")
                return
            if code == grpc.StatusCode.RESOURCE_EXHAUSTED:
                stop.wait(2)
                continue
            status("waiting")
            if waiting_logged is False:
                log("Telemetry: waiting for Star Citizen (Game Telemetry must be On in Options > Comms)...")
                waiting_logged = True
            elif waiting_logged is None:
                log("Telemetry disconnected; will reconnect when the game is back.")
                waiting_logged = True
            stop.wait(10)
        except Exception as e:  # noqa: BLE001
            log(f"Telemetry error: {e}")
            stop.wait(10)
        finally:
            st.aboard = None
            if channel:
                channel.close()
