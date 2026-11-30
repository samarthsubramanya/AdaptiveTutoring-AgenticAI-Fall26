import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { downloadStudyResource, studyPath } from "../../lib/study.mjs";
import type { StudyOverview } from "../../lib/studyTypes";

export default function StudySummary({
  learnerId,
  section,
}: {
  learnerId: string;
  section: string;
}) {
  const [summary, setSummary] = useState<StudyOverview | null>(null);
  const [error, setError] = useState("");
  const [version, setVersion] = useState(0);
  const [exporting, setExporting] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    setError("");
    api<StudyOverview>(
      studyPath(learnerId, "/overview"),
      undefined,
      controller.signal,
    )
      .then((value) => {
        if (!controller.signal.aborted) setSummary(value);
      })
      .catch((reason) => {
        if (!controller.signal.aborted) setError(reason.message);
      });
    return () => controller.abort();
  }, [learnerId, section, version]);
  async function exportReport() {
    setExporting(true);
    setError("");
    try {
      await downloadStudyResource(
        studyPath(learnerId, "/export"),
        "study-report.json",
      );
    } catch (reason) {
      setError(
        reason instanceof Error ? reason.message : "Report download failed.",
      );
    } finally {
      setExporting(false);
    }
  }
  return (
    <details className="panel study-overview">
      <summary>
        Your workspace at a glance
        {summary && (
          <span>
            {summary.collections.active} collections · {summary.quizzes.active}{" "}
            active self-checks
          </span>
        )}
      </summary>
      <div>
        {error && (
          <p className="study-error" role="alert">
            {error}
          </p>
        )}
        {summary && (
          <>
            <div className="study-stat-grid">
              <div>
                <strong>{summary.collections.active}</strong>
                <span>active collections</span>
              </div>
              <div>
                <strong>{summary.quizzes.completed}</strong>
                <span>submitted self-checks</span>
              </div>
              <div>
                <strong>
                  {summary.planning.completed_sessions}/
                  {summary.planning.sessions}
                </strong>
                <span>planned sessions completed</span>
              </div>
              <div>
                <strong>
                  {summary.performance.percent === null
                    ? "—"
                    : summary.performance.percent + "%"}
                </strong>
                <span>questions correct in the recent self-check window</span>
              </div>
            </div>
            {!!summary.performance.topics.length && (
              <div className="study-table-scroll">
                <table className="record-table">
                  <caption>Recent self-check practice by topic</caption>
                  <thead>
                    <tr>
                      <th scope="col">Topic</th>
                      <th scope="col">Correct</th>
                      <th scope="col">Questions</th>
                      <th scope="col">Unanswered</th>
                    </tr>
                  </thead>
                  <tbody>
                    {summary.performance.topics.map((row) => (
                      <tr key={row.topic}>
                        <th scope="row">
                          {row.topic
                            .replaceAll("_", " ")
                            .replaceAll(".", " · ")}
                        </th>
                        <td>{row.correct}</td>
                        <td>{row.total}</td>
                        <td>{row.unanswered}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            {!!summary.trend.length && (
              <div
                className="study-trend"
                role="list"
                aria-label="Recent self-check scores"
              >
                {summary.trend.map((row) => (
                  <div key={row.id} role="listitem">
                    <span>{row.title}</span>
                    <progress
                      max={100}
                      value={row.percent}
                      aria-label={row.title + ": " + row.percent + "% correct"}
                    />
                    <strong>{row.percent}%</strong>
                  </div>
                ))}
              </div>
            )}
            <p className="fine-print">{summary.scope}</p>
          </>
        )}
        <div className="study-toolbar">
          <button
            className="text-button"
            onClick={() => setVersion((value) => value + 1)}
          >
            Refresh overview
          </button>
          <button
            className="text-button"
            disabled={exporting}
            onClick={() => void exportReport()}
          >
            {exporting ? "Preparing…" : "Download study report"}
          </button>
        </div>
        <p className="fine-print">
          The report contains your saved answers and notes, up to 100
          self-checks and 52 weekly plans. It is a portable report, not a full
          database backup.
        </p>
      </div>
    </details>
  );
}
