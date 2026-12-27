"""Built-in simulator (from Sidecar): loops a short sortie so the dashboard can be tried and tested without the game.

Frames are real protobuf messages from CIG's schema, converted exactly like live frames,
so anything that renders here renders the same way in game.
"""

from __future__ import annotations

import math
import random
import time

import telemetry

telemetry.available()                      # puts the telemetry bindings on the path
from sc.game.telemetry.v1 import api_pb2, types_pb2 as T  # noqa: E402

HZ = 20
LOOP_S = 300.0

# (start second, phase name)
PHASES = [
    (0, "on_foot"),
    (20, "preflight"),
    (32, "climb"),
    (75, "qt_align"),
    (92, "qt_travel"),
    (152, "qt_cooldown"),
    (162, "combat"),
    (222, "descent"),
    (270, "landed"),
    (285, "egress"),
]

AN = T.VehicleAnnunciator


def _phase(t: float) -> tuple[str, float, float]:
    """Return (phase, seconds into phase, phase length)."""
    for i, (start, name) in enumerate(PHASES):
        end = PHASES[i + 1][0] if i + 1 < len(PHASES) else LOOP_S
        if start <= t < end:
            return name, t - start, end - start
    return PHASES[0][1], 0.0, PHASES[1][0]


def _loc(msg, names: list[tuple[str, str]], jurisdiction: str | None, armistice: bool) -> None:
    for rid, display in names:
        h = msg.hierarchy.add()
        h.id, h.display_name = rid, display
    if jurisdiction:
        msg.jurisdiction.id = jurisdiction.lower().replace(" ", "_")
        msg.jurisdiction.display_name = jurisdiction
    msg.armistice_zone = armistice


class Simulator:
    DEMO = ("Demo ship", "HL_Demo", "Not a real ship")   # no such class in the game, so it gets the app's own model

    def __init__(self, ship=DEMO) -> None:
        self.ship = ship                                 # name, class name, maker
        self.seq = 0
        self.t0 = time.time()
        self.loop_start = self.t0
        self.uec = 184_250
        self.peak_g = 1.0
        self.contract_rev = 1
        self.contract_sent_rev = 0
        self.prev_phase = ""
        self.decoys = 12
        self.noise = 8
        self.hull = 1.0

    def message(self):
        """Build the next frame as a real TelemetryStreamResponse."""
        now = time.time()
        t = (now - self.loop_start)
        if t >= LOOP_S:
            self.loop_start = now
            t = 0.0
            self.peak_g, self.decoys, self.noise, self.hull = 1.0, 12, 8, 1.0
        phase, p, plen = _phase(t)
        r = p / plen if plen else 0.0
        self.seq += 1
        w = lambda a=1.0: (random.random() - 0.5) * a  # noqa: E731

        resp = api_pb2.TelemetryStreamResponse()
        resp.header.sequence = self.seq
        resp.header.game_time_unix_ms = int(now * 1000)

        g = resp.game
        g.state = T.GAME_STATE_IN_GAME
        g.game_mode = "SC_Default"
        d = g.debug
        d.fps = 58 + w(6) - (12 if phase == "combat" else 0)
        d.frame_time_ms = 1000 / max(d.fps, 1)
        d.main_thread_ms = d.frame_time_ms * 0.8
        d.render_thread_ms = d.frame_time_ms * 0.6
        d.gpu_ms = d.frame_time_ms * 0.7
        d.vram.used_mb, d.vram.budget_mb = 9800, 12000
        d.network.ping_ms = 38 + w(8)
        d.network.packet_loss_percent = max(0.0, w(0.4))
        d.network.bits_per_second_in = 820_000
        d.network.bits_per_second_out = 95_000
        d.server.fps = 22 + w(4)
        d.universe_time_unix_ms = int(now * 1000)
        d.shard_id = "use1b-sim-042"
        d.shard_name = "SIM US East 042"

        events = []
        if phase != self.prev_phase:
            if phase == "preflight":
                events.append(T.GameEvent.GAME_EVENT_TYPE_ACTOR_ENTER_SEAT)
            if phase == "egress":
                events.append(T.GameEvent.GAME_EVENT_TYPE_ACTOR_LEAVE_SEAT)
            if phase == "on_foot" and self.prev_phase:
                events.append(T.GameEvent.GAME_EVENT_TYPE_ACTOR_SPAWN)
            self.prev_phase = phase
        for e in events:
            resp.events.events.add().type = e

        seated = phase not in ("on_foot", "egress")
        self._actor(resp.actor, phase, p, seated, w)
        if seated:
            self._vehicle(resp.vehicle.state, phase, p, r, w)
            self._weapons(resp.weapons, phase, p)
        return resp

    # ------------------------------------------------------------------ actor
    def _actor(self, a, phase: str, p: float, seated: bool, w) -> None:
        v = a.vitals
        v.health.current, v.health.max = 100 if phase != "combat" else 100 - min(p, 30), 100
        v.oxygen.current, v.oxygen.max = (100 if phase != "egress" else max(70, 100 - p * 2)), 100
        v.hunger.current, v.hunger.max = 74, 100
        v.thirst.current, v.thirst.max = 58, 100
        v.body_temperature.current, v.body_temperature.max = 37.0 + w(0.1), 42
        v.heart_rate = 72 + (38 if phase == "combat" else 0) + w(3)
        v.gravity = 1.0 if phase in ("on_foot", "preflight", "landed", "egress") else (0.0 if phase.startswith("qt") or phase == "combat" else 0.9)
        v.pressure = 1.0 if seated or phase == "on_foot" else 0.02

        e = a.environment
        if phase == "egress":
            e.external_temperature, e.ambient_radiation_rate, e.breathable_atmosphere = -38.0, 0.12, False
        else:
            e.external_temperature, e.ambient_radiation_rate, e.breathable_atmosphere = 21.0, 0.0, True

        s = a.state
        s.player_name = "SimPilot"
        s.uec_balance = self.uec
        s.crime_stat = 0
        if seated:
            s.locomotion = T.ACTOR_LOCOMOTION_STATE_SEATED
            s.crew_role = T.ACTOR_CREW_ROLE_PILOT
            s.seat_name = "Pilot seat"
            s.operator_mode = T.ACTOR_OPERATOR_MODE_COMBAT if phase == "combat" else (
                T.ACTOR_OPERATOR_MODE_QUANTUM_NAVIGATION if phase == "qt_align" else T.ACTOR_OPERATOR_MODE_FLIGHT)
        else:
            s.locomotion = T.ACTOR_LOCOMOTION_STATE_EVA if phase == "egress" else T.ACTOR_LOCOMOTION_STATE_ON_FOOT

        if phase in ("on_foot", "preflight"):
            _loc(s.location, [("stanton", "Stanton"), ("arccorp", "ArcCorp"), ("area18", "Area18")], "ArcCorp", phase == "on_foot")
        elif phase == "climb":
            _loc(s.location, [("stanton", "Stanton"), ("arccorp", "ArcCorp")], "ArcCorp", False)
        elif phase in ("qt_align", "qt_travel"):
            _loc(s.location, [("stanton", "Stanton")], "UEE", False)
        else:
            _loc(s.location, [("stanton", "Stanton"), ("crusader", "Crusader"), ("daymar", "Daymar")], "Crusader Industries", False)

        tc = s.tracked_contract
        tc.revision = self.contract_rev
        if self.contract_sent_rev != self.contract_rev or int(p * HZ) % 200 == 0:
            self.contract_sent_rev = self.contract_rev
            c = tc.details
            c.contract_id = "sim_delivery_01"
            c.title = "Priority Delivery: Medical Supplies"
            c.giver_name = "Covalex Shipping"
            c.current_objective.text = "Deliver 3/5 boxes to Daymar outpost"
            c.objectives_completed, c.objectives_total = 1, 3
            c.ends_at_unix_ms = int((self.t0 + 3600) * 1000)

    # ---------------------------------------------------------------- vehicle
    def _vehicle(self, vs, phase: str, p: float, r: float, w) -> None:
        vs.name, vs.class_name, vs.manufacturer = self.ship
        vs.type = T.VEHICLE_TYPE_SPACESHIP
        vs.lights_enabled = phase in ("descent", "landed", "preflight")
        vs.doors.open_state = T.VehicleDoorState.DOOR_OPEN_STATE_OPENED if phase in ("preflight",) and p < 4 else T.VehicleDoorState.DOOR_OPEN_STATE_CLOSED
        vs.doors.lock_state = T.VehicleDoorState.DOOR_LOCK_STATE_LOCKED if phase not in ("preflight", "landed") else T.VehicleDoorState.DOOR_LOCK_STATE_UNLOCKED

        f = vs.flight
        ins, st, se = f.instruments, f.state, f.settings
        for name in ("ifcs_coupled", "ifcs_esp", "ifcs_gravity_compensation", "ifcs_g_safe", "ifcs_proximity_assist",
                     "ifcs_proximity_assist_landing", "ifcs_stability", "ifcs_core", "ifcs_wind_compensation",
                     "ifcs_cruise_mode", "ifcs_speed_limiter", "ifcs_command_behaviour"):
            getattr(se, name).enabled = True
        for name in ("ifcs_coupled", "ifcs_esp", "ifcs_gravity_compensation", "ifcs_g_safe", "ifcs_stability",
                     "ifcs_core", "ifcs_wind_compensation", "ifcs_proximity_assist_landing"):
            getattr(se, name).active = True
        se.ifcs_speed_limiter.active = phase in ("descent", "climb")
        se.ifcs_cruise_mode.active = phase == "qt_cooldown"
        se.ifcs_proximity_assist.active = phase in ("descent", "landed", "preflight")

        powered = phase != "preflight" or p > 3
        pw = vs.power
        for name in ("powerplants", "engines", "coolers", "life_support", "gravity_generators", "sensors",
                     "shield_generators", "shield_emitters"):
            setattr(pw, name, powered)
        pw.weapons = phase in ("combat",)

        # flight profile
        speed = alt = radar = vsi = 0.0
        heading = 112.0
        gload = 1.0
        landed = False
        if phase == "preflight":
            landed, radar, alt = True, 0.4, 312.0
        elif phase == "climb":
            radar = 5 + (p ** 2) * 4.2
            alt = 312 + radar
            speed = min(30 + p * 22, 900)
            vsi = p * 8.4
            heading = 112 + math.sin(p / 6) * 8
            gload = 1.3 + w(0.2)
        elif phase.startswith("qt") or phase == "combat":
            speed = {"qt_align": 40, "qt_cooldown": 220}.get(phase, 0)
            if phase == "combat":
                speed = 140 + 80 * math.sin(p / 3) + w(10)
                heading = (112 + p * 9) % 360
                gload = 3.5 + 3.5 * abs(math.sin(p / 2.3)) + w(0.4)
        elif phase == "descent":
            radar = max(0.5, 5200 * (1 - r) ** 2)
            alt = 1600 + radar * 0.3
            speed = max(2, 260 * (1 - r))
            vsi = -max(0.8, 120 * (1 - r) ** 1.5) + w(0.5)
            heading = 204 + math.sin(p / 5) * 4
            gload = 1.1 + w(0.1)
        elif phase == "landed":
            landed, radar, alt, heading = True, 0.3, 1600.0, 204.0
        self.peak_g = max(self.peak_g, gload)

        ins.speed = max(0.0, speed)
        if alt:
            ins.altitude = alt
        ins.radar_altitude = radar
        ins.vertical_speed_indicator = vsi
        ins.heading = heading % 360
        ins.atmospheric_density = 1.1 if phase in ("preflight", "climb", "descent", "landed") and radar < 9000 else 0.0
        burn = {"climb": 0.04, "combat": 0.06, "descent": 0.03}.get(phase, 0.0)
        ins.hydrogen_fuel = max(0.05, 0.92 - burn * (p / 10))
        qfuel = 0.88 if PHASES_ORDER[phase] < PHASES_ORDER["qt_travel"] else 0.61
        if phase == "qt_travel":
            qfuel = 0.88 - 0.27 * r
        ins.quantum_fuel = qfuel
        ins.g_meter.current, ins.g_meter.max = gload, self.peak_g
        ins.boost.engaged = phase == "combat" and (int(p) % 9) < 2
        ins.boost.output = 1.0 if ins.boost.engaged else 0.0
        ins.boost.reserves = max(0.1, 1.0 - (0.5 * abs(math.sin(p / 7)) if phase == "combat" else 0))
        ins.boost.critical = ins.boost.reserves < 0.15

        st.is_landed = landed
        if phase in ("preflight", "landed") or (phase == "climb" and p < 8) or (phase == "descent" and r > 0.8):
            st.gear = T.VEHICLE_COMPONENT_DEPLOYMENT_STATE_DEPLOYED
        elif phase == "climb" and p < 10:
            st.gear = T.VEHICLE_COMPONENT_DEPLOYMENT_STATE_RETRACTING
        elif phase == "descent" and r > 0.75:
            st.gear = T.VEHICLE_COMPONENT_DEPLOYMENT_STATE_DEPLOYING
        else:
            st.gear = T.VEHICLE_COMPONENT_DEPLOYMENT_STATE_RETRACTED

        # master mode
        mm = vs.master_mode
        mm.mode = T.VEHICLE_MASTER_MODE_SCM if phase in ("combat", "descent", "landed", "preflight", "climb") else T.VEHICLE_MASTER_MODE_NAVIGATION
        mm.spooled = not (phase == "combat" and p < 3)

        # shields and damage
        sh = vs.shields
        faces = [1.0, 1.0, 1.0, 1.0]
        if phase == "combat":
            hitwave = max(0.0, math.sin(p / 4))
            faces = [max(0.05, 1 - 0.85 * hitwave), max(0.2, 1 - 0.3 * hitwave), max(0.1, 1 - 0.6 * abs(math.sin(p / 6))), 0.9]
            if p > 25:
                self.hull = max(0.62, self.hull - 0.0009)
        sh.faces.extend(faces if powered else [0, 0, 0, 0])
        sh.level = sum(faces) / 4 if powered else 0.0
        vs.health = self.hull

        an = vs.annunciators
        nominal = AN.ANNUNCIATOR_STATE_NOMINAL if powered else AN.ANNUNCIATOR_STATE_OFF
        for name in ("pwr", "thr", "shld", "cool", "qdrv", "radr", "prox", "hit", "misl"):
            setattr(an, name, nominal)
        an.wpn = AN.ANNUNCIATOR_STATE_NOMINAL if pw.weapons else AN.ANNUNCIATOR_STATE_OFF
        if phase == "combat":
            if 20 < p < 30 or 44 < p < 50:
                an.misl = AN.ANNUNCIATOR_STATE_MAJOR_FLASHING
            if min(faces) < 0.3:
                an.shld = AN.ANNUNCIATOR_STATE_MAJOR_ON
            elif min(faces) < 0.6:
                an.shld = AN.ANNUNCIATOR_STATE_MINOR_ON
            if math.sin(p / 4) > 0.7:
                an.hit = AN.ANNUNCIATOR_STATE_MINOR_FLASHING
            if 32 < p < 42:  # a cooler in trouble
                an.cool = AN.ANNUNCIATOR_STATE_MAJOR_ON
            elif self.hull < 0.8:
                an.cool = AN.ANNUNCIATOR_STATE_MINOR_ON
        if phase == "descent" and r > 0.7 and radar < 300:
            an.prox = AN.ANNUNCIATOR_STATE_MINOR_FLASHING

        # quantum drive
        q = vs.quantum_travel
        if phase == "qt_align":
            q.state = T.QUANTUM_TRAVEL_STATE_ALIGNING
            q.spool_ratio = min(1.0, p / 8)
            q.calibration_ratio = min(1.0, max(0.0, (p - 4) / 10))
            q.destination.id, q.destination.display_name = "daymar", "Daymar"
        elif phase == "qt_travel":
            q.state = T.QUANTUM_TRAVEL_STATE_TRAVELING
            q.spool_ratio = q.calibration_ratio = 1.0
            q.destination.id, q.destination.display_name = "daymar", "Daymar"
            q.eta_seconds = max(0.0, 60 - p)
            q.remaining_distance_m = 41.3e9 * max(0.0, 1 - r) ** 1.3
        elif phase == "qt_cooldown":
            q.state = T.QUANTUM_TRAVEL_STATE_COOLDOWN
        else:
            q.state = T.QUANTUM_TRAVEL_STATE_IDLE if powered else T.QUANTUM_TRAVEL_STATE_OFF

    # ---------------------------------------------------------------- weapons
    def _weapons(self, wf, phase: str, p: float) -> None:
        armed = phase == "combat"
        wf.preset_index = 0
        wf.preset_name = "All Weapons"
        for name in ("CF-337 Panther Repeater", "CF-337 Panther Repeater", "M5A Laser Cannon", "M5A Laser Cannon"):
            wpn = wf.weapons.add()
            wpn.name, wpn.is_powered, wpn.ready_to_fire, wpn.contained_in_preset = name, armed, armed, True
        if armed and int(p * HZ) % 120 == 0 and p > 20:
            self.decoys = max(0, self.decoys - 2)
            self.noise = max(0, self.noise - 1)
        for kind, amount in ((T.Countermeasures.COUNTERMEASURE_TYPE_DECOY, self.decoys),
                             (T.Countermeasures.COUNTERMEASURE_TYPE_NOISE, self.noise)):
            cm = wf.countermeasures.add()
            cm.type, cm.amount = kind, amount


PHASES_ORDER = {name: i for i, (_, name) in enumerate(PHASES)}
