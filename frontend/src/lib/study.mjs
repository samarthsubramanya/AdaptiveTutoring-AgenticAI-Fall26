/** Pure browser helpers shared by the study workspace pages. */
export function studyPath(learner, suffix = "") {
  return "/study/" + encodeURIComponent(learner) + suffix;
}

export function moveItem(ids, index, direction) {
  const target = index + direction;
  if (
    !Number.isInteger(index) ||
    ![-1, 1].includes(direction) ||
    index < 0 ||
    index >= ids.length ||
    target < 0 ||
    target >= ids.length
  )
    return [...ids];
  const result = [...ids];
  [result[index], result[target]] = [result[target], result[index]];
  return result;
}

export function filterCollections(rows, query = "", tag = "") {
  const terms = query.toLocaleLowerCase().trim().split(/\s+/).filter(Boolean);
  return rows.filter(
    (row) =>
      (!tag || row.tags.includes(tag)) &&
      terms.every((term) =>
        [row.title, row.description, ...row.tags]
          .join(" ")
          .toLocaleLowerCase()
          .includes(term),
      ),
  );
}

export async function readCollectionFile(file) {
  if (!file || file.size > 128 * 1024)
    throw new Error("Choose a collection JSON file smaller than 128 KB.");
  let value;
  try {
    value = JSON.parse(await file.text());
  } catch {
    throw new Error("This file is not valid JSON.");
  }
  if (
    !value ||
    value.kind !== "kernel.collection" ||
    value.format_version !== 1
  )
    throw new Error("Choose a KernelAI collection export (version 1).");
  return value;
}

export function saveJsonFile(value, filename) {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(value, null, 2)], { type: "application/json" }),
  );
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** Countdown is an estimate from the latest server time, not the grading authority. */
export function quizSeconds(
  deadline,
  serverTime,
  synchronizedAt,
  now = Date.now(),
) {
  if (!deadline) return null;
  if (!Number.isFinite(synchronizedAt) || !Number.isFinite(now)) return 0;
  const end = Date.parse(deadline);
  const server = Date.parse(serverTime);
  if (!Number.isFinite(end) || !Number.isFinite(server)) return 0;
  return Math.max(
    0,
    Math.ceil((end - server - Math.max(0, now - synchronizedAt)) / 1000),
  );
}

export function clockLabel(seconds) {
  if (seconds === null) return "Untimed";
  const safe = Number.isFinite(seconds) ? Math.max(0, Math.floor(seconds)) : 0;
  return (
    String(Math.floor(safe / 60)).padStart(2, "0") +
    ":" +
    String(safe % 60).padStart(2, "0")
  );
}

export function unsavedQuizAnswers(items, drafts) {
  return items
    .filter(
      (item) =>
        Object.hasOwn(drafts, item.id) &&
        drafts[item.id].trim() !== item.answer.trim(),
    )
    .map((item) => item.id);
}

export const WEEKDAYS = [
  "Monday",
  "Tuesday",
  "Wednesday",
  "Thursday",
  "Friday",
  "Saturday",
  "Sunday",
];
function calendarDate(value) {
  const suppliedDate = value instanceof Date;
  if (
    !suppliedDate &&
    (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value))
  )
    return null;
  const date = suppliedDate ? new Date(value) : new Date(value + "T12:00:00");
  if (
    !Number.isFinite(date.getTime()) ||
    date.getFullYear() < 1 ||
    date.getFullYear() > 9999
  )
    return null;
  return suppliedDate || dateText(date) === value ? date : null;
}
function dateText(date) {
  return [
    String(date.getFullYear()).padStart(4, "0"),
    String(date.getMonth() + 1).padStart(2, "0"),
    String(date.getDate()).padStart(2, "0"),
  ].join("-");
}
/** @param {string | Date} [value] */
export function weekMonday(value = new Date()) {
  const date = calendarDate(value);
  if (!date) return "";
  date.setDate(date.getDate() - ((date.getDay() + 6) % 7));
  return dateText(date);
}
export function shiftWeek(value, weeks) {
  const date = calendarDate(value);
  if (!date || !Number.isInteger(weeks)) return "";
  date.setDate(date.getDate() + weeks * 7);
  return calendarDate(date) ? dateText(date) : "";
}
export function quizzesForTask(history, task) {
  return history.filter(
    (quiz) =>
      quiz.status === "completed" && quiz.collection_id === task.collection_id,
  );
}

export async function downloadStudyResource(path, filename) {
  const base = import.meta.env?.VITE_API_BASE || "/api";
  const response = await fetch(base + path);
  if (!response.ok) {
    let message = "The study export is unavailable. Refresh and try again.";
    try {
      const data = await response.json();
      if (typeof data.detail === "string") message = data.detail;
    } catch {
      /* Preserve the actionable fallback. */
    }
    throw new Error(message);
  }
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
