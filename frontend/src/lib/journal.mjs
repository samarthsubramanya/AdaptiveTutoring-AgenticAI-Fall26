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
