// What the pilot's Components panel says about each ship system. Works from the only two things the game sends:
// the system's warning light and its power switch. There is no health, heat or wear for single components.
"use strict";
const SYSTEMS = [["Power plant", "pwr", "powerplants"], ["Shield generators", "shld", "shield_generators"], ["Coolers", "cool", "coolers"],
  ["Thrusters", "thr", "engines"], ["Quantum drive", "qdrv", null], ["Radar", "radr", "sensors"], ["Weapon systems", "wpn", "weapons"],
  ["Life support", null, "life_support"], ["Gravity", null, "gravity_generators"]];

function systemStates(veh) {
  const lights = veh.annunciators || {}, power = veh.power || {};
  const light = (k) => String((k && lights[k]) || "").replace("ANNUNCIATOR_STATE_", "");
  const landed = !!((veh.flight || {}).state || {}).is_landed, nav = /NAV/.test((veh.master_mode || {}).mode || "");
  const dead = power.powerplants === false || light("pwr") === "OFF";
  return SYSTEMS.map(([name, key, sw]) => {
    const s = light(key), on = sw ? power[sw] : undefined, is = (text, cls) => ({ name, text, cls });
    if (s.startsWith("MAJOR")) return is("Warning", "bad");
    if (s.startsWith("MINOR")) return is("Caution", "warn");
    if (key === "pwr" && dead) return on !== false || !landed ? is("Offline", "bad") : is("Off", "");
    if (dead && (s === "OFF" || !s)) return is("No power", "");
    // weapons and shields rest in NAV mode; the quantum drive has no switch, so its dark light proves nothing
    const resting = nav && (key === "wpn" || key === "shld");
    if (on && s === "OFF" && !resting) return is("Offline", "bad");
    if (on === false || s === "OFF") return is("Off", on === false && !landed && !resting && key !== "wpn" && sw !== "gravity_generators" ? "warn" : "");
    return s === "NOMINAL" ? is("OK", "good") : on ? is("On", "good") : is("—", "");
  });
}

function gunStates(weapons) {
  const guns = new Map();
  for (const w of weapons || []) {
    const g = guns.get(w.label) || { n: 0, on: 0, ready: 0 };
    g.n++; g.on += w.is_powered ? 1 : 0; g.ready += w.ready_to_fire ? 1 : 0;
    guns.set(w.label, g);
  }
  return [...guns].map(([label, g]) => {
    const name = g.n > 1 ? `${g.n}× ${label}` : label;
    if (!g.on) return { name, text: "Off", cls: "" };
    if (g.on < g.n) return { name, text: `${g.n - g.on} of ${g.n} offline`, cls: "bad" };
    return g.ready === g.n ? { name, text: "Ready", cls: "good" } : { name, text: g.n > 1 ? `${g.ready} of ${g.n} ready` : "Not ready", cls: "warn" };
  });
}

// A dark light or a switch must stay that way for 2 seconds before it counts, so starting the ship isn't an alarm.
function steady(rows, seen, now) {
  return rows.map((r) => {
    if (!r.cls || r.cls === "good" || r.text === "Warning" || r.text === "Caution") { seen.delete(r.name); return r; }
    if (!seen.has(r.name)) seen.set(r.name, now);
    return now - seen.get(r.name) >= 2000 ? r : { ...r, cls: "" };
  });
}
if (typeof module !== "undefined") module.exports = { systemStates, gunStates, steady };
