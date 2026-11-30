import type { Subject } from "./types";

export type Priority = "high" | "normal" | "low";

export interface StudyGoal {
  id: string;
  title: string;
  subject: Subject;
  deadline: string;
  minutes: number;
  sessionMinutes: number;
  priority: Priority;
  notBefore: string;
  archived: boolean;
}

export interface StudyLog {
  id: string;
  goalId: string;
  day: string;
  minutes: number;
  note: string;
}

export interface PlannerState {
  version: 1;
  dailyMinutes: number;
  weekdays: number[];
  goals: StudyGoal[];
  logs: StudyLog[];
}

export interface PlannedSession {
  id: string;
  goalId: string;
  title: string;
  subject: Subject;
  day: string;
  minutes: number;
  deadline: string;
}

export interface ScheduleDay {
  day: string;
  available: boolean;
  completedMinutes: number;
  sessions: PlannedSession[];
}

export interface GoalProgress {
  goal: StudyGoal;
  completed: number;
  remaining: number;
  scheduled: number;
  unallocated: number;
  overdue: boolean;
}

export interface StudySchedule {
  days: ScheduleDay[];
  progress: GoalProgress[];
}

export const SUBJECTS: Subject[] = [
  "algebra",
  "inequalities",
  "statistics",
  "geometry",
];

export const SUBJECT_LABELS: Record<Subject, string> = {
  algebra: "Algebra",
  inequalities: "Inequalities",
  statistics: "Statistics",
  geometry: "Geometry",
};

export const WEEKDAYS = [
  "Sunday",
  "Monday",
  "Tuesday",
  "Wednesday",
  "Thursday",
  "Friday",
  "Saturday",
];

const DAY_MS = 86_400_000;
const MAX_GOALS = 100;
const MAX_LOGS = 5000;

export function emptyPlanner(): PlannerState {
  return {
    version: 1,
    dailyMinutes: 45,
    weekdays: [1, 2, 3, 4, 5],
    goals: [],
    logs: [],
  };
}

export function todayKey(now = new Date()): string {
  return [
    now.getFullYear(),
    String(now.getMonth() + 1).padStart(2, "0"),
    String(now.getDate()).padStart(2, "0"),
  ].join("-");
}

export function parseDay(day: string): number {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(day)) {
    throw new Error("Use a calendar date in YYYY-MM-DD format.");
  }
  const timestamp = Date.parse(day + "T12:00:00Z");
  if (!Number.isFinite(timestamp)) {
    throw new Error("Choose a valid calendar date.");
  }
  if (new Date(timestamp).toISOString().slice(0, 10) !== day) {
    throw new Error("That calendar date does not exist.");
  }
  return timestamp;
}

export function addDays(day: string, offset: number): string {
  if (!Number.isInteger(offset)) {
    throw new Error("The day offset must be a whole number.");
  }
  return new Date(parseDay(day) + offset * DAY_MS).toISOString().slice(0, 10);
}

export function formatDay(day: string, short = false): string {
  return new Intl.DateTimeFormat(undefined, {
    timeZone: "UTC",
    weekday: "short",
    month: short ? undefined : "short",
    day: "numeric",
  }).format(parseDay(day));
}

function integer(
  value: unknown,
  min: number,
  max: number,
  label: string,
): number {
  if (typeof value !== "number" || !Number.isInteger(value)) {
    throw new Error(label + " must be a whole number.");
  }
  if (value < min || value > max) {
    throw new Error(label + " must be between " + min + " and " + max + ".");
  }
  return value;
}

function text(value: unknown, max: number, label: string): string {
  if (typeof value !== "string" || value.trim().length > max) {
    throw new Error(label + " must be text of at most " + max + " characters.");
  }
  return value.trim();
}

function object(value: unknown): Record<string, unknown> {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new Error("Choose a valid study planner backup.");
  }
  return value as Record<string, unknown>;
}

function identifier(value: unknown): string {
  const id = text(value, 100, "Identifier");
  if (!/^[a-zA-Z0-9_-]+$/.test(id)) {
    throw new Error("A saved identifier is invalid.");
  }
  return id;
}

function dateValue(value: unknown): string {
  if (typeof value !== "string") {
    throw new Error("A saved calendar date is missing.");
  }
  parseDay(value);
  return value;
}

export function validateGoal(value: unknown): StudyGoal {
  const input = object(value);
  const title = text(input.title, 120, "Goal title");
  if (!title) throw new Error("Give your goal a title.");
  if (!SUBJECTS.includes(input.subject as Subject)) {
    throw new Error("Choose one of the four study subjects.");
  }
  if (!["high", "normal", "low"].includes(String(input.priority))) {
    throw new Error("Choose a valid goal priority.");
  }
  if (typeof input.archived !== "boolean") {
    throw new Error("A saved goal has an invalid archive state.");
  }
  return {
    id: identifier(input.id),
    title,
    subject: input.subject as Subject,
    deadline: dateValue(input.deadline),
    minutes: integer(input.minutes, 5, 10080, "Goal minutes"),
    sessionMinutes: integer(input.sessionMinutes, 5, 120, "Session minutes"),
    priority: input.priority as Priority,
    notBefore: dateValue(input.notBefore),
    archived: input.archived,
  };
}

export function validatePlanner(value: unknown): PlannerState {
  const input = object(value);
  if (input.version !== 1) {
    throw new Error("This planner backup version is not supported.");
  }
  if (!Array.isArray(input.weekdays) || !input.weekdays.length) {
    throw new Error("Choose at least one study day.");
  }
  const weekdays = [
    ...new Set(input.weekdays.map((day) => integer(day, 0, 6, "Study day"))),
  ].sort();
  if (!Array.isArray(input.goals) || input.goals.length > MAX_GOALS) {
    throw new Error("A plan can contain at most 100 goals.");
  }
  if (!Array.isArray(input.logs) || input.logs.length > MAX_LOGS) {
    throw new Error("A plan can contain at most 5,000 completed sessions.");
  }
  const goals = input.goals.map(validateGoal);
  const ids = new Set(goals.map((goal) => goal.id));
  if (ids.size !== goals.length) throw new Error("Goal IDs must be unique.");
  const logs = input.logs.map((value): StudyLog => {
    const log = object(value);
    const goalId = identifier(log.goalId);
    if (!ids.has(goalId))
      throw new Error("A completed session has no matching goal.");
    return {
      id: identifier(log.id),
      goalId,
      day: dateValue(log.day),
      minutes: integer(log.minutes, 1, 120, "Completed minutes"),
      note: text(log.note, 500, "Session note"),
    };
  });
  if (new Set(logs.map((log) => log.id)).size !== logs.length) {
    throw new Error("Completed session IDs must be unique.");
  }
  return {
    version: 1,
    dailyMinutes: integer(input.dailyMinutes, 5, 240, "Daily budget"),
    weekdays,
    goals,
    logs,
  };
}

export function completedMinutes(state: PlannerState, goalId: string): number {
  return state.logs
    .filter((log) => log.goalId === goalId)
    .reduce((total, log) => total + log.minutes, 0);
}

export function buildSchedule(
  state: PlannerState,
  start: string,
  horizon = 14,
): StudySchedule {
  parseDay(start);
  integer(horizon, 1, 90, "Schedule length");
  const priority = { high: 0, normal: 1, low: 2 };
  const progress: GoalProgress[] = state.goals
    .filter((goal) => !goal.archived)
    .map((goal) => {
      const completed = completedMinutes(state, goal.id);
      const remaining = Math.max(0, goal.minutes - completed);
      return {
        goal,
        completed,
        remaining,
        scheduled: 0,
        unallocated: remaining,
        overdue: goal.deadline < start && remaining > 0,
      };
    })
    .sort(
      (a, b) =>
        a.goal.deadline.localeCompare(b.goal.deadline) ||
        priority[a.goal.priority] - priority[b.goal.priority] ||
        a.goal.id.localeCompare(b.goal.id),
    );
  const days: ScheduleDay[] = [];
  for (let offset = 0; offset < horizon; offset++) {
    const day = addDays(start, offset);
    const available = state.weekdays.includes(
      new Date(parseDay(day)).getUTCDay(),
    );
    const completed = state.logs
      .filter((log) => log.day === day)
      .reduce((sum, log) => sum + log.minutes, 0);
    let capacity = available ? Math.max(0, state.dailyMinutes - completed) : 0;
    const sessions: PlannedSession[] = [];
    while (capacity > 0) {
      let assigned = false;
      for (const item of progress) {
        if (!capacity) break;
        if (!item.unallocated || item.goal.deadline < day) continue;
        if (item.goal.notBefore > day) continue;
        const minutes = Math.min(
          capacity,
          item.unallocated,
          item.goal.sessionMinutes,
        );
        sessions.push({
          id: item.goal.id + "-" + day + "-" + sessions.length,
          goalId: item.goal.id,
          title: item.goal.title,
          subject: item.goal.subject,
          day,
          minutes,
          deadline: item.goal.deadline,
        });
        item.scheduled += minutes;
        item.unallocated -= minutes;
        capacity -= minutes;
        assigned = true;
      }
      if (!assigned) break;
    }
    days.push({ day, available, completedMinutes: completed, sessions });
  }
  return { days, progress };
}

export function saveGoal(state: PlannerState, value: unknown): PlannerState {
  const goal = validateGoal(value);
  const exists = state.goals.some((item) => item.id === goal.id);
  if (!exists && state.goals.length >= MAX_GOALS) {
    throw new Error(
      "Archive or reuse an existing goal; the limit is 100 goals.",
    );
  }
  if (goal.minutes < completedMinutes(state, goal.id)) {
    throw new Error(
      "Goal minutes cannot be less than minutes already completed.",
    );
  }
  return {
    ...state,
    goals: exists
      ? state.goals.map((item) => (item.id === goal.id ? goal : item))
      : [...state.goals, goal],
  };
}

export function recordSession(
  state: PlannerState,
  session: PlannedSession,
  note: string,
  today: string,
  logId: string,
): PlannerState {
  if (session.day > today)
    throw new Error("Future sessions cannot be completed yet.");
  parseDay(session.day);
  const goal = state.goals.find((item) => item.id === session.goalId);
  if (!goal || goal.archived) throw new Error("That goal is no longer active.");
  const remaining = goal.minutes - completedMinutes(state, goal.id);
  if (session.minutes > remaining)
    throw new Error("This session is out of date. Refresh the plan.");
  integer(session.minutes, 1, 120, "Session minutes");
  return validatePlanner({
    ...state,
    logs: [
      ...state.logs,
      {
        id: logId,
        goalId: goal.id,
        day: session.day,
        minutes: session.minutes,
        note,
      },
    ],
  });
}

export function undoSession(state: PlannerState, id: string): PlannerState {
  return { ...state, logs: state.logs.filter((log) => log.id !== id) };
}

export function updateGoal(
  state: PlannerState,
  id: string,
  changes: Partial<Pick<StudyGoal, "archived" | "notBefore">>,
): PlannerState {
  const goal = state.goals.find((item) => item.id === id);
  if (!goal) throw new Error("That goal could not be found.");
  return saveGoal(state, { ...goal, ...changes });
}

export function storageKey(learnerId: string): string {
  return "kernel.study-planner.v1." + encodeURIComponent(learnerId);
}

export function serializePlanner(state: PlannerState): string {
  return JSON.stringify(validatePlanner(state), null, 2);
}

export function importPlanner(raw: string): PlannerState {
  if (raw.length > 2_000_000)
    throw new Error("Choose a backup smaller than 2 MB.");
  try {
    return validatePlanner(JSON.parse(raw));
  } catch (error) {
    if (error instanceof SyntaxError)
      throw new Error("This file is not valid JSON.");
    throw error;
  }
}

function calendarText(value: string): string {
  return value
    .replaceAll("\\", "\\\\")
    .replaceAll("\r\n", "\n")
    .replaceAll("\n", "\\n")
    .replaceAll(";", "\\;")
    .replaceAll(",", "\\,");
}

export function calendarExport(schedule: StudySchedule): string {
  const lines = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//Kernel Learning Studio//Study Planner//EN",
    "CALSCALE:GREGORIAN",
    "METHOD:PUBLISH",
  ];
  for (const day of schedule.days) {
    for (const session of day.sessions) {
      lines.push(
        "BEGIN:VEVENT",
        "UID:" + session.id + "@kernel-study-planner",
        "DTSTAMP:" + day.day.replaceAll("-", "") + "T000000Z",
        "DTSTART;VALUE=DATE:" + day.day.replaceAll("-", ""),
        "DTEND;VALUE=DATE:" + addDays(day.day, 1).replaceAll("-", ""),
        "SUMMARY:" + calendarText(session.title),
        "DESCRIPTION:" +
          calendarText(
            SUBJECT_LABELS[session.subject] +
              ": " +
              session.minutes +
              " minutes. Goal deadline: " +
              session.deadline,
          ),
        "TRANSP:TRANSPARENT",
        "END:VEVENT",
      );
    }
  }
  lines.push("END:VCALENDAR");
  const encoder = new TextEncoder();
  return (
    lines
      .map((line) => {
        let result = "";
        let width = 0;
        for (const character of line) {
          const bytes = encoder.encode(character).length;
          if (width + bytes > 75) {
            result += "\r\n ";
            width = 1;
          }
          result += character;
          width += bytes;
        }
        return result;
      })
      .join("\r\n") + "\r\n"
  );
}
