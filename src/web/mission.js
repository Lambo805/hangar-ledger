// What the Current mission panel says about the contract you track (ActorState.tracked_contract in the telemetry).
// live.py puts the last details it received into every frame. The telemetry has no reputation or reward, and Game.log
// doesn't write them either.
"use strict";

function countdown(ms) {
  if (ms <= 0) return { text: "Time's up", cls: "bad" };
  const s = Math.ceil(ms / 1000), d = Math.floor(s / 86400), h = Math.floor((s % 86400) / 3600), two = (n) => String(n).padStart(2, "0");
  const clock = `${two(Math.floor((s % 3600) / 60))}:${two(s % 60)}`;
  return { text: d ? `${d}d ${h}:${clock}` : h ? `${h}:${clock}` : clock, cls: s <= 60 ? "bad" : s <= 300 ? "warn" : "" };
}

function missionView(frame, pcTime) {
  const state = frame.actor && frame.actor.state;
  if (!state) return { empty: "Shown once you're in the game" };
  const t = state.tracked_contract;
  if (!t) return { empty: "No contract tracked. Track one in the mobiGlas to see it here." };
  const c = t.details;
  if (!c) return { empty: "Contract tracked. Waiting for its details from the game." };
  const total = Number(c.objectives_total || 0);
  // the end time is on the game's clock, so count from that clock and not this PC's
  const now = Number((frame.header && frame.header.game_time_unix_ms) || 0) || pcTime;
  return { id: c.contract_id || "", title: c.title || "Untitled contract", giver: c.giver_name || "",
    objective: (c.current_objective && c.current_objective.text) || "None active right now",
    progress: total ? `${Number(c.objectives_completed || 0)} of ${total}` : "No objectives shown",
    time: c.ends_at_unix_ms === undefined ? null : countdown(Number(c.ends_at_unix_ms) - now) };
}

if (typeof module !== "undefined") module.exports = { missionView, countdown };
