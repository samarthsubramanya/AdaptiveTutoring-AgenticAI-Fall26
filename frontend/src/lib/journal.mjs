/** Interpret check outcomes without treating invalid input as an incorrect grade. */
export function outcome(status) {
  if (status === "correct") return "Verified";
  if (status === "incorrect") return "Try again";
  return "Not graded";
}

function localDay(date) {
  const value = new Date(date);
  if (!Number.isFinite(value.getTime())) return "";
  return [
    value.getFullYear(),
    String(value.getMonth() + 1).padStart(2, "0"),
    String(value.getDate()).padStart(2, "0"),
  ].join("-");
}

/** Inclusive date bounds use the learner's local calendar, like the visible journal. */
export function filterHistory(entries, filters = {}) {
  const words = String(filters.query || "")
    .toLocaleLowerCase()
    .trim()
    .split(/\s+/)
    .filter(Boolean);
  return entries.filter((entry) => {
    if (filters.topic && filters.topic !== entry.topic) return false;
    if (filters.status === "ungraded") {
      if (["correct", "incorrect"].includes(entry.status)) return false;
    } else if (filters.status && filters.status !== entry.status) return false;
    const day = localDay(entry.date);
    if ((filters.from || filters.to) && !day) return false;
    if (filters.from && day < filters.from) return false;
    if (filters.to && day > filters.to) return false;
    const text = [entry.topic, entry.problem, entry.answer]
      .join(" ")
      .toLocaleLowerCase();
    return words.every((word) => text.includes(word));
  });
}

export function journalSummary(entries) {
  const correct = entries.filter((entry) => entry.status === "correct").length;
  const incorrect = entries.filter(
    (entry) => entry.status === "incorrect",
  ).length;
  return {
    total: entries.length,
    correct,
    incorrect,
    ungraded: entries.length - correct - incorrect,
    accuracy: correct + incorrect ? correct / (correct + incorrect) : null,
  };
}

/** RFC-style CSV quoting plus protection against spreadsheet formula execution. */
export function journalCsv(entries) {
  const columns = ["date", "topic", "problem", "answer", "status"];
  const cell = (raw) => {
    let value = String(raw ?? "");
    if (/^[\s]*[=+@-]/.test(value) || /^[\t\r]/.test(value))
      value = "'" + value;
    return '"' + value.replaceAll('"', '""') + '"';
  };
  return (
    [columns, ...entries.map((entry) => columns.map((key) => entry[key]))]
      .map((row) => row.map(cell).join(","))
      .join("\r\n") + "\r\n"
  );
}

export function serializeJournal(entries, format) {
  if (format === "json")
    return {
      content: JSON.stringify(entries, null, 2),
      mime: "application/json;charset=utf-8",
      filename: "kernel-practice.json",
    };
  if (format === "csv")
    return {
      content: journalCsv(entries),
      mime: "text/csv;charset=utf-8",
      filename: "kernel-practice.csv",
    };
  throw new Error("Choose JSON or CSV for export.");
}
