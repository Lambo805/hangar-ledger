/* What the Current mission panel says. Usage: node test_mission.js */
const { missionView, countdown } = require("./src/web/mission.js");
let bad = 0; const is = (n, got, want) => { const ok = JSON.stringify(got) === JSON.stringify(want); bad += !ok; console.log(ok ? "ok  " : "FAIL", n, ok ? "" : JSON.stringify(got)); };
const frame = (details, clock = "1000000") => ({ header: { game_time_unix_ms: clock }, actor: { state: { tracked_contract: { revision: 1, details } } } });
const full = { contract_id: "id1", title: "Delivery", giver_name: "Covalex", current_objective: { text: "Deliver 3/5" }, objectives_completed: 1, objectives_total: 3, ends_at_unix_ms: "1090000" };
is("everything", missionView(frame(full), 0), { id: "id1", title: "Delivery", giver: "Covalex", objective: "Deliver 3/5", progress: "1 of 3", time: { text: "01:30", cls: "warn" } });
is("counts from the game's clock, not the PC's", missionView(frame(full), 5e12).time.text, "01:30");
is("the PC's clock when the game sends none", missionView(frame(full, "0"), 1060000).time.text, "00:30");
is("no time limit", missionView(frame({ ...full, ends_at_unix_ms: undefined }), 0).time, null);
is("no giver, no objective", (({ giver, objective, progress }) => [giver, objective, progress])(missionView(frame({ title: "X", giver_name: "", objectives_completed: 0, objectives_total: 0 }), 0)), ["", "None active right now", "No objectives shown"]);
is("nothing tracked", missionView({ actor: { state: {} } }, 0).empty.startsWith("No contract tracked"), true);
is("not in the game", missionView({}, 0).empty, "Shown once you're in the game");
is("details not here yet", missionView(frame(undefined), 0).empty.startsWith("Contract tracked"), true);
is("hours", countdown(3723000), { text: "1:02:03", cls: "" });
is("days", countdown(90061000).text, "1d 1:01:01");
is("last minute", countdown(60000), { text: "01:00", cls: "bad" });
is("over", countdown(-5), { text: "Time's up", cls: "bad" });
console.log("failed:", bad); process.exit(bad ? 1 : 0);
