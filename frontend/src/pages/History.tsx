import { useEffect, useState } from "react";
import Icon from "../components/Icon";
import { api } from "../lib/api";
import {
  filterHistory,
  journalSummary,
  outcome,
  serializeJournal,
} from "../lib/journal.mjs";
import type { Entry, Profile, Subject } from "../lib/types";

const supportLabel = {
  full: "Full support",
  light: "Light support",
  none: "Independent",
};
export default function History({
  history,
  clear,
  open,
  learnerId,
}: {
  history: Entry[];
  clear: () => void;
  open: (s: Subject) => void;
  learnerId: string;
}) {
  const [query, setQuery] = useState("");
  const [topic, setTopic] = useState("");
  const [status, setStatus] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const visible: Entry[] = filterHistory(history, {
    query,
    topic,
    status,
    from,
    to,
  });
  const summary = journalSummary(visible);
  function resetFilters() {
    setQuery("");
    setTopic("");
    setStatus("");
    setFrom("");
    setTo("");
  }
  const [profile, setProfile] = useState<Profile | null>(null);
  const [profileError, setProfileError] = useState("");
  useEffect(() => {
    const c = new AbortController();
    setProfile(null);
    setProfileError("");
    api<Profile>(`/learners/${learnerId}`, undefined, c.signal)
      .then((p) => !c.signal.aborted && setProfile(p))
      .catch((e) => !c.signal.aborted && setProfileError((e as Error).message));
    return () => c.abort();
  }, [learnerId]);
  function saveDownload(blob: Blob, filename: string) {
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = filename;
    anchor.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  async function downloadRecord(
    kind: "student.md" | "progress.csv" = "student.md",
  ) {
    setProfileError("");
    try {
      const base = import.meta.env.VITE_API_BASE || "/api";
      const response = await fetch(
        base + "/learners/" + encodeURIComponent(learnerId) + "/" + kind,
      );
      if (!response.ok)
        throw new Error(
          "Learner record is unavailable. Refresh and try again.",
        );
      saveDownload(
        await response.blob(),
        kind === "student.md"
          ? "STUDENT-" + learnerId + ".md"
          : "progress-" + learnerId + ".csv",
      );
    } catch (error) {
      setProfileError(
        error instanceof Error ? error.message : "Download failed. Try again.",
      );
    }
  }
  function download(format: "json" | "csv") {
    const file = serializeJournal(visible, format);
    saveDownload(new Blob([file.content], { type: file.mime }), file.filename);
  }
  return (
    <>
      <div className="title-row">
        <div>
          <span className="eyebrow">A RECORD OF YOUR EFFORT</span>
          <h1>Every attempt counts.</h1>
          <p>Your recent checks, saved on this browser.</p>
        </div>
        {history.length > 0 && (
          <div className="journal-downloads">
            <button
              className="secondary"
              onClick={() => download("json")}
              disabled={!visible.length}
            >
              <Icon name="Download" size={17} /> Export filtered JSON
            </button>
            <button
              className="secondary"
              onClick={() => download("csv")}
              disabled={!visible.length}
            >
              <Icon name="Download" size={17} /> Export filtered CSV
            </button>
          </div>
        )}
      </div>
      <section className="panel learner-record" aria-labelledby="record-title">
        <div className="history-heading">
          <h2 id="record-title">
            Learner record <span>{learnerId}</span>
          </h2>
          {profile?.exists && (
            <div className="journal-downloads">
              <button
                className="text-button"
                onClick={() => void downloadRecord()}
              >
                <Icon name="Download" size={15} /> STUDENT.md
              </button>
              <button
                className="text-button"
                onClick={() => void downloadRecord("progress.csv")}
              >
                <Icon name="Download" size={15} /> Progress CSV
              </button>
            </div>
          )}
        </div>
        {profileError && <p className="fine-print">{profileError}</p>}
        {profile && !profile.exists && (
          <p className="record-empty">
            Nothing recorded yet. Verified checks in the math studio build this
            record; hints, misses and unaided successes all shape your next
            step.
          </p>
        )}
        {profile?.exists && (
          <>
            <table className="record-table">
              <thead>
                <tr>
                  <th scope="col">Topic</th>
                  <th scope="col">Unaided ✓</th>
                  <th scope="col">Assisted ✓</th>
                  <th scope="col">Attempts</th>
                  <th scope="col">Support</th>
                </tr>
              </thead>
              <tbody>
                {profile.topics.map((row) => (
                  <tr key={row.topic}>
                    <th scope="row">{row.label}</th>
                    <td>{row.independent_correct}</td>
                    <td>{row.assisted_correct}</td>
                    <td>{row.attempts}</td>
                    <td>
                      <span className={`support-chip support-${row.support}`}>
                        {supportLabel[row.support]}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="record-calibration">
              <Icon name="Compass" size={16} /> {profile.calibration.summary}
            </p>
          </>
        )}
      </section>
      {history.length ? (
        <section className="panel history-panel">
          <div className="history-heading">
            <h2>
              Practice journal <span>{history.length}</span>
            </h2>
            <button className="text-button" onClick={clear}>
              Clear browser history
            </button>
          </div>
          <div
            className="journal-filters"
            role="search"
            aria-label="Filter practice journal"
          >
            <label>
              Search problems or answers
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search your checks"
              />
            </label>
            <label>
              Subject
              <select value={topic} onChange={(e) => setTopic(e.target.value)}>
                <option value="">All subjects</option>
                <option value="algebra">Algebra</option>
                <option value="inequalities">Inequalities</option>
                <option value="statistics">Statistics</option>
                <option value="geometry">Geometry</option>
              </select>
            </label>
            <label>
              Outcome
              <select
                value={status}
                onChange={(e) => setStatus(e.target.value)}
              >
                <option value="">All outcomes</option>
                <option value="correct">Verified</option>
                <option value="incorrect">Try again</option>
                <option value="ungraded">Not graded</option>
              </select>
            </label>
            <label>
              From
              <input
                type="date"
                value={from}
                onChange={(e) => setFrom(e.target.value)}
              />
            </label>
            <label>
              Through
              <input
                type="date"
                value={to}
                min={from || undefined}
                onChange={(e) => setTo(e.target.value)}
              />
            </label>
            <button className="text-button" onClick={resetFilters}>
              Reset filters
            </button>
          </div>
          <p className="fine-print" role="status" aria-live="polite">
            Showing {visible.length} of {history.length} checks:{" "}
            {summary.correct} verified, {summary.incorrect} to retry,{" "}
            {summary.ungraded} not graded.
          </p>
          {from && to && from > to && (
            <p role="alert">Choose an end date on or after the start date.</p>
          )}
          {!visible.length && (
            <p className="record-empty">
              No checks match these filters. Try another search or reset the
              filters.
            </p>
          )}
          {visible.map((entry) => (
            <div className="history-row" key={entry.id}>
              <span className={`history-status ${entry.status}`}>
                <Icon
                  name={entry.status === "correct" ? "Check" : "RotateCcw"}
                  size={18}
                />
              </span>
              <div>
                <span className="history-topic">{entry.topic}</span>
                <h3>{entry.problem}</h3>
                <p>Your answer: {entry.answer}</p>
              </div>
              <div className="history-date">
                <span>{outcome(entry.status)}</span>
                <time dateTime={entry.date}>
                  {new Date(entry.date).toLocaleString(undefined, {
                    month: "short",
                    day: "numeric",
                    hour: "numeric",
                    minute: "2-digit",
                  })}
                </time>
              </div>
            </div>
          ))}
        </section>
      ) : (
        <section className="panel empty-state">
          <span className="empty-icon">
            <Icon name="NotebookPen" size={38} />
          </span>
          <h2>Your journal starts with a try.</h2>
          <p>
            Check an answer in the math studio.
            <br />
            Your attempts will appear here as you go.
          </p>
          <button className="primary" onClick={() => open("inequalities")}>
            Find your first problem <Icon name="ArrowRight" size={17} />
          </button>
        </section>
      )}
      <p className="fine-print history-disclaimer">
        The journal below the learner record keeps up to 100 checks in this
        browser. The learner record is stored on the server as STUDENT.md and
        changes only from verified checks. Neither is a measure of mastery.
      </p>
    </>
  );
}
