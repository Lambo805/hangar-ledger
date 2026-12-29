// Live dashboard page (from Sidecar). Receives frames from /api/live and paints the portrait layout.
"use strict";

const $ = (id) => document.getElementById(id);
const num = (v, d = 0) => (v === undefined || v === null || v === "" ? d : Number(v));
const strip = (v, prefix) => (v ? String(v).replace(prefix, "") : "");
const pct = (r) => `${Math.round(Math.max(0, Math.min(1, r)) * 100)}%`;
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

const Ship3D = createShip3D({ box: $("ship-view"), canvas: $("ship-canvas"), tagBox: $("ship-tags"), note: $("ship-note") });

const Figure3D = createFigure3D({ box: $("body-view"), canvas: $("body-canvas"), note: $("body-note") });
let me = { worn: [], also: [], hurt: [] };

let lastFrameAt = 0;
let lastSeq = null;

// ---------------------------------------------------------------- formatting
function fmtAlt(m) {
  if (m === undefined || m === null) return ["—", "m"];
  m = Number(m);
  if (Math.abs(m) >= 100000) return [(m / 1000).toFixed(0), "km"];
  if (Math.abs(m) >= 10000) return [(m / 1000).toFixed(1), "km"];
  return [Math.round(m).toLocaleString(), "m"];
}
function fmtDist(m) {
  if (m === undefined || m === null) return "—";
  m = Number(m);
  if (m >= 1e9) return `${(m / 1e9).toFixed(2)} Gm`;
  if (m >= 1e6) return `${(m / 1e6).toFixed(1)} Mm`;
  if (m >= 1e3) return `${(m / 1e3).toFixed(1)} km`;
  return `${Math.round(m)} m`;
}
function fmtEta(s) {
  if (s === undefined || s === null) return "--:--";
  s = Math.max(0, Math.round(Number(s)));
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), sec = s % 60;
  return h ? `${h}:${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}` : `${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}`;
}

function setBar(id, ratio, opts = {}) {
  const el = $(`b-${id}`), txt = $(`t-${id}`);
  if (ratio === undefined || ratio === null || Number.isNaN(ratio)) {
    el.style.width = "0"; if (txt) txt.textContent = "—"; return;
  }
  const r = Math.max(0, Math.min(1, ratio));
  el.style.width = `${r * 100}%`;
  el.className = "";
  if (opts.low !== undefined && r <= opts.low) el.className = "bad";
  else if (opts.warn !== undefined && r <= opts.warn) el.className = "warn";
  else if (opts.good) el.className = "good";
  if (txt) txt.textContent = opts.text ?? pct(r);
}
const gauge = (g) => (g && num(g.max) > 0 ? num(g.current) / num(g.max) : undefined);

function chip(text, cls = "") { return `<span class="chip ${cls}">${esc(text)}</span>`; }

// ---------------------------------------------------------------- heading tape
const PX_PER_DEG = 6;
(function buildTape() {
  const tape = $("tape");
  let html = "";
  const names = { 0: "N", 45: "NE", 90: "E", 135: "SE", 180: "S", 225: "SW", 270: "W", 315: "NW" };
  for (let d = -360; d <= 720; d += 5) {
    const x = d * PX_PER_DEG;
    const deg = ((d % 360) + 360) % 360;
    const major = deg % 45 === 0;
    html += `<i class="${major ? "major" : ""}" style="left:${x}px"></i>`;
    if (deg % 15 === 0) html += `<span class="${major ? "major" : ""}" style="left:${x}px">${names[deg] ?? String(deg).padStart(3, "0")}</span>`;
  }
  tape.innerHTML = html;
})();
function setHeading(h) {
  h = ((num(h) % 360) + 360) % 360;
  $("tape").style.transform = `translateX(${-h * PX_PER_DEG}px)`;
  $("hdg").textContent = `${String(Math.round(h) % 360).padStart(3, "0")}°`;
}

// ---------------------------------------------------------------- shields
function arc(cx, cy, r, a0, a1) {
  const p = (a) => [cx + r * Math.sin((a * Math.PI) / 180), cy - r * Math.cos((a * Math.PI) / 180)];
  const [x0, y0] = p(a0), [x1, y1] = p(a1);
  const large = a1 - a0 > 180 ? 1 : 0;
  return `M${x0.toFixed(1)},${y0.toFixed(1)} A${r},${r} 0 ${large} 1 ${x1.toFixed(1)},${y1.toFixed(1)}`;
}
function shieldColor(v) { return v > 0.6 ? "var(--accent)" : v > 0.3 ? "var(--warn)" : "var(--bad)"; }
function drawShields(sh) {
  const svg = $("shield-svg");
  const faces = (sh && sh.faces) || [];
  let segs = [];
  // face order from the game: Front, Back, Left, Right
  if (faces.length === 1) segs = [[0, 359.9, faces[0]]];
  else if (faces.length === 2) segs = [[-88, 88, faces[0]], [92, 268, faces[1]]];
  else if (faces.length >= 4) segs = [[-43, 43, faces[0]], [137, 223, faces[1]], [227, 313, faces[2]], [47, 133, faces[3]]];
  let html = `<path d="M100,62 L122,128 L100,116 L78,128 Z" fill="none" stroke="var(--muted)" stroke-width="2"/>`;
  for (const [a0, a1, v] of segs) {
    html += `<path d="${arc(100, 100, 80, a0, a1)}" stroke="#14273a" stroke-width="12" fill="none" stroke-linecap="round"/>`;
    const span = (a1 - a0) * Math.max(0, Math.min(1, v));
    const mid = (a0 + a1) / 2;
    if (span > 1) html += `<path d="${arc(100, 100, 80, mid - span / 2, mid + span / 2)}" stroke="${shieldColor(v)}" stroke-width="12" fill="none" stroke-linecap="round"/>`;
  }
  if (!segs.length) html += `<text x="100" y="180" text-anchor="middle" fill="var(--muted)" font-size="14">No shields</text>`;
  svg.innerHTML = html;
  $("sh-lvl").textContent = sh && sh.level !== undefined ? pct(num(sh.level)) : "—";
}

// ---------------------------------------------------------------- annunciators
const ANN = ["pwr", "wpn", "thr", "shld", "cool", "qdrv", "radr", "prox", "hit", "misl"];
function drawAnnunciators(a) {
  $("annun").innerHTML = ANN.map((k) => {
    const s = strip(a && a[k], "ANNUNCIATOR_STATE_");
    let cls = "ann";
    if (s === "NOMINAL") cls += " nominal";
    else if (s.startsWith("MINOR")) cls += " minor";
    else if (s.startsWith("MAJOR")) cls += " major";
    if (s.endsWith("FLASHING")) cls += " flash";
    return `<div class="${cls}">${k.toUpperCase()}</div>`;
  }).join("");
}

// ---------------------------------------------------------------- components, for the pilot
const compRow = (r) => `<div class="comp ${r.cls}"><i></i><span class="name">${esc(r.name)}</span><b>${esc(r.text)}</b></div>`;
const seenSys = new Map(), seenGun = new Map();
let alarms = "";
function drawComponents(veh, weapons) {
  const now = Date.now(), sys = steady(systemStates(veh), seenSys, now), guns = steady(gunStates(weapons), seenGun, now);
  $("comp-list").innerHTML = sys.map(compRow).join("");
  const rows = guns.sort((a, b) => (b.cls === "bad") - (a.cls === "bad"));
  const more = rows.length > 6 ? rows.splice(5, rows.length).length : 0;
  $("gun-list").innerHTML = rows.map(compRow).join("") + (more ? compRow({ name: `${more} more types`, text: "", cls: "" }) : "");
  $("gun-head").classList.toggle("hidden", !rows.length);
  showAlarms([...sys, ...rows].filter((r) => r.cls === "bad"));
}
function showAlarms(list) {
  const text = list.map((r) => `${r.name}: ${r.text}`).join("|");
  if (text === alarms) return;
  const before = alarms.split("|");
  for (const t of text.split("|")) if (t && !before.includes(t) && !t.endsWith("Warning")) log(t);
  alarms = text;
  $("alarm").innerHTML = list.map((r) => `<div><span>${esc(r.name)}</span><b>${esc(r.text)}</b></div>`).join("");
  $("alarm").classList.toggle("hidden", !list.length);
  fit();
}

// ---------------------------------------------------------------- the contract you track
let missionShown = "";
function drawMission(f) {
  const m = missionView(f, Date.now()), el = $("mission-time");
  el.textContent = m.time ? m.time.text : "";
  el.className = `mission-time mono ${m.time ? m.time.cls : "hidden"}`;
  const html = m.empty ? `<div class="muted">${esc(m.empty)}</div>` : `<div class="mission-title">${esc(m.title)}</div>
    ${m.giver ? `<div class="muted small">From ${esc(m.giver)}</div>` : ""}
    <div class="mission-goal"><span class="label">Objective</span> ${esc(m.objective)}</div>
    <div class="row mission-foot small"><span><span class="label">Completed</span> <b class="mono">${esc(m.progress)}</b></span><span class="grow"></span><span class="muted">Reputation: not available from the game</span></div>`;
  $("mission").title = m.id ? `Contract ${m.id}` : "";
  if (html === missionShown) return;
  missionShown = html;
  $("mission-body").innerHTML = html;
  fit();
}

// ---------------------------------------------------------------- event log
const EVENT_TEXT = {
  GAME_EVENT_TYPE_ACTOR_SPAWN: "Spawned", GAME_EVENT_TYPE_ACTOR_DEAD: "Died",
  GAME_EVENT_TYPE_ACTOR_ENTER_SEAT: "Entered seat", GAME_EVENT_TYPE_ACTOR_LEAVE_SEAT: "Left seat",
  GAME_EVENT_TYPE_ACTOR_RESPAWN: "Respawned", GAME_EVENT_TYPE_ACTOR_DOWNED: "Downed",
};
const logLines = [];
function log(text) {
  const t = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  logLines.unshift(`<li><span class="t mono">${t}</span>${esc(text)}</li>`);
  logLines.length = Math.min(logLines.length, 5);
  $("log").innerHTML = logLines.join("");
}

// ---------------------------------------------------------------- link status
function setLink(link) {
  if (!link) return;
  const dot = $("link-dot");
  dot.className = "dot " + ({ LIVE: "live", SIMULATOR: "sim", CONNECTING: "wait", AUTH_ERROR: "err", UNAVAILABLE: "err" }[link.status] || "");
  const label = { LIVE: "Live", SIMULATOR: "Demo flight, not your ship", CONNECTING: "Connecting", AUTH_ERROR: "Passphrase problem", UNAVAILABLE: "Game not reachable", DISCONNECTED: "Disconnected" }[link.status] || link.status;
  $("link-text").textContent = link.status === "LIVE" || link.status === "SIMULATOR" ? label : `${label}: ${link.detail}`;
  document.body.classList.toggle("demo", link.status === "SIMULATOR");
  $("link-text").title = link.detail || "";
}

// ---------------------------------------------------------------- on foot: injuries and armor
const RESIST = { physical: "Physical", energy: "Energy", distortion: "Distortion", thermal: "Thermal", biochemical: "Biochemical", stun: "Stun", impact: "Impact" };
function armorLines(s) {
  const r = s.resist || {}, main = ["physical", "energy", "distortion", "thermal", "biochemical"], same = main.every((k) => r[k] === r.physical);
  const out = same && r.physical !== undefined ? [["Damage", `−${r.physical}%`]] : main.filter((k) => r[k] !== undefined).map((k) => [RESIST[k], `−${r[k]}%`]);
  for (const k of ["stun", "impact"]) if (r[k]) out.push([RESIST[k], `−${r[k]}%`]);
  if (s.temp) out.push(["Temp", `${s.temp[0]} to ${s.temp[1]} °C`]);
  if (s.rad) out.push(["Radiation", `${s.rad.toLocaleString()} REM${s.scrub ? `, clears ${s.scrub}/s` : ""}`]);
  if (s.g) out.push(["G resist", String(s.g).replace("-", "−")]);
  if (s.store) out.push(["Storage", `${s.store.toLocaleString()} µSCU`]);
  const ports = Object.entries(s.ports || {}).map(([k, n]) => `${n} ${k}${n > 1 ? "s" : ""}`);
  if (ports.length) out.push(["Holds", ports.join(", ")]);
  return out;
}
function drawMe() {
  $("armor-list").innerHTML = me.worn.length ? me.worn.map((w) => {
    const lines = armorLines(w.stats || {});
    return `<div class="piece"><div class="row"><b>${esc(w.name)}</b><span class="grow"></span><span class="badge ${esc(w.weight)}">${esc((w.stats || {}).type || w.weight || w.slot)}</span></div>
      <div class="facts">${lines.map(([k, v]) => `<span><i>${esc(k)}</i> ${esc(v)}</span>`).join("") || "<span>No stats for this piece</span>"}</div></div>`;
  }).join("") : '<div class="muted">No armor seen on you yet. It shows after you load in or put some on.</div>';
  $("also").textContent = me.also.length ? `Carrying: ${me.also.join(", ")}` : "";
  $("hurt-list").innerHTML = me.hurt.length ? me.hurt.map((h) => `<div class="hurt ${esc(h.level)} ${h.maybe ? "maybe" : ""}"><b>${esc(h.part)}</b> ${esc(h.level)} · tier ${h.tier}${h.maybe ? " · may be treated" : ""}
    <button data-healed="${esc(h.part)}" title="It's been treated: remove it" aria-label="Remove the ${esc(h.part)} injury">✕</button></div>`).join("") : '<div class="hurt none">No injuries reported</div>';
  fit();
  if (document.body.classList.contains("unseated")) Figure3D.update(me);
}
$("hurt-list").addEventListener("click", (e) => {
  const part = e.target.dataset.healed;
  if (part && mode !== "sim") fetch("/api/healed", { method: "POST", headers: { "X-Hangar": "1", "Content-Type": "application/json" }, body: JSON.stringify({ part }) }).catch(() => {});
});

// ---------------------------------------------------------------- render
let prevQt = "";
function render(f) {
  const actor = f.actor || {};
  const st = actor.state || {};
  const vit = actor.vitals || {};
  const env = actor.environment || {};
  const veh = (f.vehicle && f.vehicle.state) || null;
  const dbg = (f.game && f.game.debug) || null;

  for (const e of (f.events && f.events.events) || []) if (EVENT_TEXT[e.type]) log(EVENT_TEXT[e.type]);

  // header
  const loco = strip(st.locomotion, "ACTOR_LOCOMOTION_STATE_");
  document.body.classList.toggle("unseated", !veh);
  if (!veh) Figure3D.update(me);
  const piloting = !!veh && loco === "SEATED" && st.crew_role === "ACTOR_CREW_ROLE_PILOT";
  if (piloting !== document.body.classList.contains("piloting")) { document.body.classList.toggle("piloting", piloting); fit(); }
  if (piloting) drawComponents(veh, f.weapons && f.weapons.weapons);
  else { seenSys.clear(); seenGun.clear(); showAlarms([]); }
  $("ship-name").textContent = veh ? veh.name || veh.class_name || "Vehicle" : (loco === "EVA" ? "EVA" : loco === "ON_FOOT" ? "On foot" : "No vehicle");
  $("ship-maker").textContent = veh ? [veh.manufacturer, st.seat_name].filter(Boolean).join(" · ") : (st.player_name || "");
  const mm = veh && veh.master_mode;
  const mmEl = $("master-mode");
  if (mm) {
    const m = strip(mm.mode, "VEHICLE_MASTER_MODE_");
    const label = { NAVIGATION: "NAV", SCM: "SCM", STEALTH: "STEALTH" }[m] || "—";
    mmEl.textContent = label;
    mmEl.className = `badge ${label.toLowerCase()} ${mm.spooled ? "" : "spooling"}`;
  } else { mmEl.textContent = "—"; mmEl.className = "badge"; }

  const loc = st.location || {};
  const hier = (loc.hierarchy || []).map((h) => esc(h.display_name || h.id));
  $("loc").innerHTML = hier.length ? hier.join('<span class="sep">›</span>') : '<span class="muted">Location unknown</span>';
  $("jur").textContent = loc.jurisdiction ? loc.jurisdiction.display_name : "No jurisdiction";
  $("armistice").classList.toggle("hidden", !loc.armistice_zone);
  $("armistice").className = `chip good ${loc.armistice_zone ? "" : "hidden"}`;
  const cs = num(st.crime_stat);
  $("crimestat").className = `chip bad ${cs > 0 ? "" : "hidden"}`;
  $("crimestat").textContent = `CrimeStat ${cs}`;
  $("uec").textContent = st.uec_balance !== undefined ? `${num(st.uec_balance).toLocaleString()} aUEC` : "— aUEC";

  drawMission(f);

  // vehicle panels
  if (veh) {
    const fl = veh.flight || {};
    const ins = fl.instruments || {};
    const fs = fl.state || {};
    const set = fl.settings || {};
    $("spd").textContent = Math.round(num(ins.speed)).toLocaleString();
    // radar altitude is always sent; in open space (no ASL altitude and 0 radar) show a dash
    const inSpace = ins.altitude === undefined && !num(ins.radar_altitude);
    const [ra, rau] = inSpace ? ["—", "m"] : fmtAlt(ins.radar_altitude); $("ralt").textContent = ra; $("ralt-u").textContent = rau;
    const [aa, aau] = fmtAlt(ins.altitude); $("alt").textContent = aa; $("alt-u").textContent = aau;
    const vs = num(ins.vertical_speed_indicator);
    const vsiEl = $("vsi");
    vsiEl.textContent = `${vs > 0.05 ? "▲" : vs < -0.05 ? "▼" : ""}${Math.abs(vs).toFixed(1)}`;
    const radar = num(ins.radar_altitude, 1e9);
    vsiEl.className = "value " + (vs < -15 && radar < 500 ? "bad" : vs < -8 && radar < 1000 ? "warn" : "");
    const g = ins.g_meter || {};
    const gv = num(g.current, 1);
    $("g").textContent = gv.toFixed(1);
    $("g").className = "value " + (gv >= 7 ? "bad" : gv >= 5 ? "warn" : "");
    $("gpeak").textContent = g.max !== undefined ? `peak ${num(g.max).toFixed(1)}` : "";
    setHeading(ins.heading);
    setBar("h2", num(ins.hydrogen_fuel), { warn: 0.3, low: 0.15 });
    setBar("qf", ins.quantum_fuel === undefined ? undefined : num(ins.quantum_fuel), { warn: 0.3, low: 0.15 });
    const boost = ins.boost || {};
    setBar("boost", num(boost.reserves), { warn: 0.3, low: 0.15 });

    const gear = strip(fs.gear, "VEHICLE_COMPONENT_DEPLOYMENT_STATE_");
    const fchips = [];
    if (fs.is_landed) fchips.push(chip("Landed", "good"));
    if (gear) fchips.push(chip(`Gear ${gear.toLowerCase()}`, gear === "DEPLOYED" ? "on" : gear.endsWith("ING") ? "warn" : ""));
    const vtol = strip(fs.vtol, "VEHICLE_COMPONENT_DEPLOYMENT_STATE_");
    if (vtol) fchips.push(chip(`VTOL ${vtol.toLowerCase()}`, vtol === "DEPLOYED" ? "on" : ""));
    if (boost.engaged) fchips.push(chip("Boost", "on"));
    if (boost.critical) fchips.push(chip("Boost critical", "bad"));
    fchips.push(chip("Lights", veh.lights_enabled ? "on" : ""));
    if (veh.doors) {
      const open = strip(veh.doors.open_state, "DOOR_OPEN_STATE_");
      const lock = strip(veh.doors.lock_state, "DOOR_LOCK_STATE_");
      fchips.push(chip(`Doors ${open.toLowerCase()}${lock ? ", " + lock.toLowerCase() : ""}`, open === "OPENED" ? "warn" : ""));
    }
    if (num(ins.atmospheric_density) > 0) fchips.push(chip(`Atmo ${num(ins.atmospheric_density).toFixed(2)} kg/m³`));
    $("flight-chips").innerHTML = fchips.join("");

    drawAnnunciators(veh.annunciators);
    drawShields(veh.shields);
    Ship3D.update(veh);
    setBar("hull", veh.health === undefined ? undefined : num(veh.health), { warn: 0.6, low: 0.3, good: true });

    const pw = veh.power || {};
    const PW = [["powerplants", "Power"], ["engines", "Engines"], ["coolers", "Coolers"], ["shield_generators", "Shields"],
      ["weapons", "Weapons"], ["sensors", "Sensors"], ["life_support", "Life sup."], ["gravity_generators", "Gravity"]];
    $("power-chips").innerHTML = veh.power ? PW.map(([k, n]) => chip(n, pw[k] ? "on" : "")).join("") : "";

    const IF = [["ifcs_coupled", "Coupled", "Decoupled"], ["ifcs_g_safe", "G-safe"], ["ifcs_esp", "ESP"],
      ["ifcs_cruise_mode", "Cruise"], ["ifcs_speed_limiter", "Limiter"], ["ifcs_proximity_assist", "Prox assist"],
      ["ifcs_gravity_compensation", "Grav comp"], ["ifcs_stability", "Stability"], ["ifcs_core", "IFCS core"]];
    $("ifcs-chips").innerHTML = IF.filter(([k]) => set[k] && set[k].enabled).map(([k, on, off]) => {
      const a = set[k].active;
      if (off) return chip(a ? on : off, a ? "on" : "warn");
      if (k === "ifcs_core" && !a) return chip("IFCS core offline", "bad");
      return chip(on, a ? "on" : "");
    }).join("");

    const w = f.weapons || {};
    const cms = (w.countermeasures || []).map((c) => {
      const t = strip(c.type, "COUNTERMEASURE_TYPE_");
      const n = num(c.amount);
      return chip(`${t === "DECOY" ? "Decoys" : t === "NOISE" ? "Noise" : t} ${n}`, n === 0 ? "bad" : n <= 2 ? "warn" : "on");
    });
    if (w.preset_name) {
      const ready = (w.weapons || []).filter((x) => x.ready_to_fire).length;
      cms.unshift(chip(`${w.preset_name}: ${ready}/${(w.weapons || []).length} ready`, ready ? "on" : ""));
    }
    $("cm-chips").innerHTML = cms.join("");

    // quantum
    const q = veh.quantum_travel;
    const qs = q ? strip(q.state, "QUANTUM_TRAVEL_STATE_") : "";
    const qEl = $("quantum");
    $("qt-state").textContent = qs || "No drive";
    qEl.classList.toggle("active", qs === "ALIGNING" || qs === "TRAVELING");
    qEl.classList.toggle("traveling", qs === "TRAVELING");
    if (q) {
      $("qt-dest").textContent = q.destination ? `→ ${q.destination.display_name || q.destination.id}` : "No destination";
      $("qt-eta").textContent = fmtEta(q.eta_seconds);
      $("qt-dist").textContent = fmtDist(q.remaining_distance_m);
      setBar("spool", num(q.spool_ratio));
      setBar("cal", num(q.calibration_ratio));
      if (qs !== prevQt) {
        if (qs === "TRAVELING") log(`Quantum to ${q.destination ? q.destination.display_name : "target"}`);
        if (prevQt === "TRAVELING" && qs !== "TRAVELING") log("Quantum arrival");
        prevQt = qs;
      }
    }
  }

  // vitals
  $("locomotion").textContent = { ON_FOOT: "On foot", EVA: "EVA", SEATED: "Seated" }[loco] || "—";
  setBar("hp", gauge(vit.health), { warn: 0.5, low: 0.25, good: true });
  setBar("o2", gauge(vit.oxygen), { warn: 0.5, low: 0.25, good: true });
  setBar("food", gauge(vit.hunger), { warn: 0.3, low: 0.15 });
  setBar("water", gauge(vit.thirst), { warn: 0.3, low: 0.15 });
  $("hr").textContent = vit.heart_rate !== undefined ? Math.round(num(vit.heart_rate)) : "—";
  const bt = vit.body_temperature;
  $("btemp").textContent = bt ? num(bt.current).toFixed(1) : "—";
  $("etemp").textContent = env.external_temperature !== undefined ? Math.round(num(env.external_temperature)) : "—";
  const et = num(env.external_temperature, 20);
  $("etemp").className = "value " + (et <= -20 || et >= 50 ? "bad" : et <= 0 || et >= 40 ? "warn" : "");
  $("grav").textContent = vit.gravity !== undefined ? num(vit.gravity).toFixed(2) : "—";
  $("press").textContent = vit.pressure !== undefined ? num(vit.pressure).toFixed(2) : "—";
  const rad = num(env.ambient_radiation_rate);
  $("rad").textContent = env.ambient_radiation_rate !== undefined ? rad.toFixed(2) : "—";
  $("rad").className = "value " + (rad > 0.5 ? "bad" : rad > 0 ? "warn" : "");
  const br = $("breath");
  if (env.breathable_atmosphere === undefined) { br.textContent = "—"; br.className = "chip"; }
  else { br.textContent = env.breathable_atmosphere ? "Breathable air" : "Not breathable"; br.className = `chip ${env.breathable_atmosphere ? "good" : "bad"}`; }
  const ix = num(vit.intoxication_level);
  $("intox").className = `chip ${ix >= 3 ? "bad" : "warn"} ${ix > 0 ? "" : "hidden"}`;
  $("intox").textContent = ["", "Mildly intoxicated", "Intoxicated", "Overdosed"][ix] || "";

  // footer
  if (dbg) {
    $("fps").textContent = dbg.fps !== undefined ? Math.round(num(dbg.fps)) : "—";
    const n = dbg.network;
    $("ping").textContent = n ? `${Math.round(num(n.ping_ms))} ms` : "—";
    $("loss").textContent = n ? `${num(n.packet_loss_percent).toFixed(1)}%` : "—";
    $("sfps").textContent = dbg.server ? Math.round(num(dbg.server.fps)) : "—";
    $("shard").textContent = dbg.shard_name || "";
  } else {
    for (const id of ["fps", "ping", "loss", "sfps"]) $(id).textContent = "—";
    $("shard").textContent = "Turn on debug display info for these";
  }
  const gs = strip(f.game && f.game.state, "GAME_STATE_");
  if (gs && gs !== "IN_GAME") $("shard").textContent = gs === "LOADING" ? "Loading…" : "Main menu";
}

// ---------------------------------------------------------------- fit to screen
// Shrinks the text size until every panel fits the window, so nothing is cut off on any portrait resolution.
function fit() {
  const dash = $("dash");
  const root = document.documentElement;
  const w = window.innerWidth, h = window.innerHeight, wide = w > h * 1.05;
  document.body.classList.toggle("wide", wide);
  const base = wide ? Math.min(w * 0.0125, h * 0.021) : Math.min(w, h * 0.5625) * 0.026;
  let fs = base;
  root.style.fontSize = `${fs}px`;
  const over = (el) => el.scrollHeight > el.clientHeight + 1;      // the armor list can overflow in its own row
  while ((over(dash) || over($("armor"))) && fs > base * 0.6) {
    fs *= 0.96;
    root.style.fontSize = `${fs}px`;
  }
}
window.addEventListener("resize", fit);
setInterval(fit, 1000);
fit();

// ---------------------------------------------------------------- clock + stale watchdog
setInterval(() => {
  $("clock").textContent = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  $("nosignal").classList.toggle("hidden", Date.now() - lastFrameAt < 2500);
}, 500);

// ---------------------------------------------------------------- live feed
const query = new URLSearchParams(location.search);
let mode = query.get("sim") === "1" ? "sim" : "live";
let feed = null;
function connect() {
  if (feed) feed.close();
  lastSeq = null;
  feed = new EventSource(mode === "sim" ? `/api/live?sim=1&start=${Number(query.get("start")) || 0}` : "/api/live");
  feed.onmessage = (ev) => {
    const msg = JSON.parse(ev.data);
    setLink(msg.link);
    if (msg.me) { me = msg.me; drawMe(); }
    if (!msg.frame) return;
    const seq = msg.frame.header && msg.frame.header.sequence;
    if (seq !== undefined && seq === lastSeq) return; // repeated frame
    lastSeq = seq;
    lastFrameAt = Date.now();
    try { render(msg.frame); } catch (e) { console.error(e); }
  };
  feed.onerror = () => {
    setLink({ status: "DISCONNECTED", detail: "Hangar Ledger isn't running" });
    if (feed.readyState === EventSource.CLOSED) setTimeout(connect, 3000);
  };
}
connect();

// ---------------------------------------------------------------- setup dialog
const dlg = $("setup");
$("btn-setup").addEventListener("click", () => { $("setup-form").mode.value = mode; dlg.showModal(); });
dlg.addEventListener("close", () => {
  if (dlg.returnValue !== "save") return;
  mode = $("setup-form").mode.value === "sim" ? "sim" : "live";
  logLines.length = 0; $("log").innerHTML = "";
  connect();
});
