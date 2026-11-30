import assert from "node:assert/strict";
import test from "node:test";
import {
  addDays,
  buildSchedule,
  calendarExport,
  emptyPlanner,
  importPlanner,
  recordSession,
  saveGoal,
  serializePlanner,
  storageKey,
  undoSession,
  updateGoal,
  validatePlanner,
} from "../src/lib/planner.ts";

const start = "2026-11-30";
function goal(changes = {}) {
  return {
    id: "goal-1",
    title: "Solve equations",
    subject: "algebra",
    deadline: "2026-12-04",
    minutes: 90,
    sessionMinutes: 25,
    priority: "normal",
    notBefore: start,
    archived: false,
    ...changes,
  };
}
function state(changes = {}) {
  return saveGoal({ ...emptyPlanner(), ...changes }, goal());
}

test("calendar arithmetic crosses leap days and year boundaries", () => {
  assert.equal(addDays("2028-02-28", 1), "2028-02-29");
  assert.equal(addDays("2026-12-31", 1), "2027-01-01");
  assert.throws(() => addDays("2026-02-29", 1));
  assert.throws(() => addDays("2026-01-01", 0.5));
});

test("the plan respects daily capacity, session size, and goal minutes", () => {
  const schedule = buildSchedule(state(), start);
  assert.equal(schedule.progress[0].scheduled, 90);
  assert.equal(schedule.progress[0].unallocated, 0);
  for (const day of schedule.days) {
    assert.ok(day.sessions.reduce((sum, item) => sum + item.minutes, 0) <= 45);
    assert.ok(
      day.sessions.every((item) => item.minutes > 0 && item.minutes <= 25),
    );
  }
});

test("weekends and deadlines do not silently create extra capacity", () => {
  const input = saveGoal(emptyPlanner(), goal({ deadline: "2026-11-29" }));
  const schedule = buildSchedule(input, "2026-11-28");
  assert.equal(schedule.progress[0].scheduled, 0);
  assert.equal(schedule.progress[0].unallocated, 90);
  assert.equal(buildSchedule(input, start).progress[0].overdue, true);
});

test("earlier deadlines take precedence over high priority on later goals", () => {
  let input = saveGoal(
    emptyPlanner(),
    goal({ priority: "low", deadline: start }),
  );
  input = saveGoal(input, goal({ id: "goal-2", priority: "high" }));
  const schedule = buildSchedule(input, start);
  assert.equal(schedule.days[0].sessions[0].goalId, "goal-1");
});

test("completed minutes reduce remaining effort and today's budget", () => {
  const input = state();
  const session = buildSchedule(input, start).days[0].sessions[0];
  const completed = recordSession(input, session, "Practised", start, "log-1");
  const next = buildSchedule(completed, start);
  assert.equal(next.progress[0].remaining, 65);
  assert.equal(next.days[0].completedMinutes, 25);
  assert.equal(
    next.days[0].sessions.reduce((sum, item) => sum + item.minutes, 0),
    20,
  );
  assert.equal(undoSession(completed, "log-1").logs.length, 0);
  assert.throws(() =>
    recordSession(input, { ...session, day: "2026-12-01" }, "", start, "log-2"),
  );
});

test("archiving preserves logs and pausing moves planned sessions", () => {
  const input = state();
  const paused = updateGoal(input, "goal-1", { notBefore: "2026-12-02" });
  assert.equal(buildSchedule(paused, start).days[0].sessions.length, 0);
  assert.equal(buildSchedule(paused, start).days[2].sessions.length, 2);
  const archived = updateGoal(input, "goal-1", { archived: true });
  assert.equal(buildSchedule(archived, start).progress.length, 0);
});

test("backups round trip and reject malformed or disconnected data", () => {
  const input = state();
  assert.deepEqual(importPlanner(serializePlanner(input)), input);
  assert.throws(() => importPlanner("{"));
  assert.throws(() => validatePlanner({ ...input, weekdays: [] }));
  assert.throws(() => validatePlanner({ ...input, goals: [goal(), goal()] }));
  assert.throws(() =>
    validatePlanner({
      ...input,
      logs: [
        { id: "log", goalId: "unknown", day: start, minutes: 5, note: "" },
      ],
    }),
  );
  assert.throws(() => validatePlanner({ ...input, dailyMinutes: 0 }));
  assert.notEqual(storageKey("learner-a"), storageKey("learner-b"));
});

test("calendar export escapes content, folds UTF-8 lines, and uses exclusive ends", () => {
  const input = saveGoal(
    emptyPlanner(),
    goal({ title: "Equations, sets; and " + "π".repeat(48) }),
  );
  const calendar = calendarExport(buildSchedule(input, start));
  assert.ok(calendar.includes("BEGIN:VCALENDAR\r\n"));
  assert.ok(calendar.includes("DTSTART;VALUE=DATE:20261130"));
  assert.ok(calendar.includes("DTEND;VALUE=DATE:20261201"));
  assert.ok(calendar.includes("Equations\\, sets\\;"));
  assert.ok(
    calendar
      .split("\r\n")
      .every((line) => Buffer.byteLength(line, "utf8") <= 75),
  );
});

test("completed work cannot be removed by reducing a goal's target", () => {
  const input = state();
  const session = buildSchedule(input, start).days[0].sessions[0];
  const completed = recordSession(input, session, "", start, "log-1");
  assert.throws(() => saveGoal(completed, goal({ minutes: 10 })));
  assert.throws(() => recordSession(completed, session, "", start, "log-1"));
});
