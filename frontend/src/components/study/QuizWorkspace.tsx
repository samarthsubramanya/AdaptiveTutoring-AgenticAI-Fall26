import { useEffect, useRef, useState } from "react";
import { api } from "../../lib/api";
import {
  clockLabel,
  downloadStudyResource,
  quizSeconds,
  saveJsonFile,
  studyPath,
  unsavedQuizAnswers,
} from "../../lib/study.mjs";
import type { Collection, QuizSummary, StudyQuiz } from "../../lib/studyTypes";

export default function QuizWorkspace({
  learnerId,
  initialCollectionId = "",
}: {
  learnerId: string;
  initialCollectionId?: string;
}) {
  const base = studyPath(learnerId, "/quizzes");
  const [collections, setCollections] = useState<Collection[]>([]);
  const [history, setHistory] = useState<QuizSummary[]>([]);
  const [quiz, setQuiz] = useState<StudyQuiz | null>(null);
  const [collectionId, setCollectionId] = useState(initialCollectionId);
  const [minutes, setMinutes] = useState("15");
  const [shuffle, setShuffle] = useState(true);
  const [index, setIndex] = useState(0);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [version, setVersion] = useState(0);
  const [confirm, setConfirm] = useState<"finish" | "abandon" | null>(null);
  const [, setTick] = useState(0);
  const syncedAt = useRef(Date.now());
  const expiryRequested = useRef("");
  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    Promise.all([
      api<Collection[]>(
        studyPath(learnerId, "/collections"),
        undefined,
        controller.signal,
      ),
      api<QuizSummary[]>(base, undefined, controller.signal),
    ])
      .then(([rows, sessions]) => {
        if (!controller.signal.aborted) {
          setCollections(rows);
          setHistory(sessions);
          setCollectionId((current) =>
            rows.some((row) => row.id === current)
              ? current
              : rows[0]?.id || "",
          );
        }
      })
      .catch((reason) => {
        if (!controller.signal.aborted) setError(reason.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [base, learnerId, version]);
  function install(state: StudyQuiz) {
    syncedAt.current = Date.now();
    if (
      state.status === "active" &&
      (state.remaining_seconds === null || state.remaining_seconds > 0)
    )
      expiryRequested.current = "";
    setQuiz(state);
  }
  async function run<T>(operation: () => Promise<T>): Promise<T | null> {
    if (busy) return null;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      return await operation();
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "Quiz action failed. Refresh and try again.",
      );
      return null;
    } finally {
      setBusy(false);
    }
  }
  const remaining = quiz
    ? quizSeconds(quiz.deadline, quiz.server_time, syncedAt.current)
    : null;
  useEffect(() => {
    if (quiz?.status !== "active") return;
    const timer = window.setInterval(() => setTick((value) => value + 1), 1000);
    return () => window.clearInterval(timer);
  }, [quiz?.status]);
  useEffect(() => {
    if (
      !quiz ||
      quiz.status !== "active" ||
      remaining !== 0 ||
      expiryRequested.current === quiz.id
    )
      return;
    expiryRequested.current = quiz.id;
    const controller = new AbortController();
    api<StudyQuiz>(base + "/" + quiz.id, undefined, controller.signal)
      .then((state) => {
        if (!controller.signal.aborted) install(state);
      })
      .catch((reason) => {
        if (!controller.signal.aborted) setError(reason.message);
      });
    return () => controller.abort();
  }, [base, quiz?.id, quiz?.status, remaining]);
  async function open(id: string) {
    const state = await run(() => api<StudyQuiz>(base + "/" + id));
    if (state) {
      install(state);
      setIndex(0);
      setDrafts({});
      setConfirm(null);
    }
  }
  async function start() {
    const state = await run(() =>
      api<StudyQuiz>(base, {
        collection_id: collectionId,
        minutes: minutes === "none" ? null : Number(minutes),
        shuffle,
      }),
    );
    if (state) {
      install(state);
      setIndex(0);
      setDrafts({});
      setConfirm(null);
      setVersion((value) => value + 1);
    }
  }
  async function saveAnswer() {
    if (!quiz) return;
    const item = quiz.items[index];
    const answer = drafts[item.id] ?? item.answer;
    const state = await run(() =>
      api<StudyQuiz>(base + "/" + quiz.id + "/answers", {
        revision: quiz.revision,
        item_id: item.id,
        answer,
      }),
    );
    if (state) {
      install(state);
      setDrafts((current) => {
        const next = { ...current };
        delete next[item.id];
        return next;
      });
      setNotice("Answer saved. Feedback appears when you submit the quiz.");
    }
  }
  async function finish() {
    if (!quiz || !confirm) return;
    const state = await run(() =>
      api<StudyQuiz>(base + "/" + quiz.id + "/" + confirm, {
        revision: quiz.revision,
      }),
    );
    if (state) {
      install(state);
      setDrafts({});
      setConfirm(null);
      setVersion((value) => value + 1);
    }
  }
  const item = quiz?.items[index];
  const dirty: string[] = quiz ? unsavedQuizAnswers(quiz.items, drafts) : [];
  return (
    <>
      <div className="title-row">
        <div>
          <span className="eyebrow">TRY FIRST, REVIEW AFTER</span>
          <h1>Self-check quizzes.</h1>
          <p>
            Choose a saved collection and check what you can answer without
            hints.
          </p>
        </div>
      </div>
      {error && (
        <div className="error-box" role="alert">
          <span>{error}</span>
          {quiz && (
            <button className="text-button" onClick={() => void open(quiz.id)}>
              Reload saved quiz
            </button>
          )}
        </div>
      )}
      {notice && (
        <p role="status" className="study-notice">
          {notice}
        </p>
      )}
      {!quiz && (
        <section className="panel study-editor">
          <h2>Build your next self-check</h2>
          {!collections.length && !loading ? (
            <p className="study-notice">
              Create a collection in the Collections tab first.
            </p>
          ) : (
            <form
              onSubmit={(event) => {
                event.preventDefault();
                void start();
              }}
            >
              <fieldset className="study-fields" disabled={busy || loading}>
                <div className="study-filter-row">
                  <label>
                    Practice collection
                    <select
                      required
                      value={collectionId}
                      onChange={(event) => setCollectionId(event.target.value)}
                    >
                      {collections.map((row) => (
                        <option key={row.id} value={row.id}>
                          {row.title} · {row.item_ids.length} problems
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Time limit
                    <select
                      value={minutes}
                      onChange={(event) => setMinutes(event.target.value)}
                    >
                      <option value="none">No time limit</option>
                      {[5, 10, 15, 20, 30, 45, 60].map((value) => (
                        <option key={value} value={value}>
                          {value} minutes
                        </option>
                      ))}
                    </select>
                  </label>
                </div>
                <label className="study-check">
                  <input
                    type="checkbox"
                    checked={shuffle}
                    onChange={(event) => setShuffle(event.target.checked)}
                  />
                  Shuffle problem order
                </label>
                <p className="fine-print">
                  Answers are saved one at a time. You can revise saved answers
                  until you submit. Timed quizzes end at the server deadline
                  even if you close this page.
                </p>
                <div>
                  <button className="primary" disabled={!collectionId}>
                    {busy ? "Starting…" : "Start self-check"}
                  </button>
                </div>
              </fieldset>
            </form>
          )}
        </section>
      )}
      {quiz && quiz.status === "active" && item && (
        <section className="panel study-quiz">
          <div className="study-heading">
            <div>
              <span className="eyebrow">{quiz.title}</span>
              <h2>
                Question {index + 1} of {quiz.total}
              </h2>
            </div>
            <div
              className={
                "study-clock " +
                (remaining !== null && remaining < 60 ? "urgent" : "")
              }
              aria-label="Estimated time remaining"
            >
              {clockLabel(remaining)}
            </div>
          </div>
          <progress
            className="study-progress"
            value={quiz.answered}
            max={quiz.total}
            aria-label="Saved answers"
          />
          <p className="fine-print">
            {quiz.answered}/{quiz.total} answers saved · Progress is stored on
            the server.
          </p>
          <nav className="study-question-nav" aria-label="Quiz questions">
            {quiz.items.map((row, position) => (
              <button
                key={row.id}
                className={index === position ? "active" : ""}
                aria-current={index === position ? "step" : undefined}
                onClick={() => {
                  setIndex(position);
                  setConfirm(null);
                }}
              >
                {position + 1}
                {row.answered ? " ✓" : ""}
                {dirty.includes(row.id) ? " *" : ""}
              </button>
            ))}
          </nav>
          <div className="study-question">
            <span className="eyebrow">{item.topic_label}</span>
            <h3>{item.prompt}</h3>
            <p>{item.answer_format}</p>
          </div>
          <form
            onSubmit={(event) => {
              event.preventDefault();
              void saveAnswer();
            }}
          >
            <label className="study-answer-label">
              Your answer
              <input
                value={drafts[item.id] ?? item.answer}
                onChange={(event) =>
                  setDrafts((current) => ({
                    ...current,
                    [item.id]: event.target.value,
                  }))
                }
                maxLength={300}
                disabled={busy || remaining === 0}
                autoComplete="off"
              />
            </label>
            <div className="study-toolbar">
              <button
                className="primary"
                disabled={
                  busy ||
                  remaining === 0 ||
                  !(drafts[item.id] ?? item.answer).trim()
                }
              >
                {busy
                  ? "Saving…"
                  : item.answered
                    ? "Update saved answer"
                    : "Save answer"}
              </button>
              <button
                type="button"
                className="text-button"
                disabled={index === quiz.total - 1}
                onClick={() => setIndex((value) => value + 1)}
              >
                Next question →
              </button>
            </div>
          </form>
          {!!dirty.length && (
            <p className="fine-print">
              {dirty.length} unsaved answer(s). Save each answer before
              submitting; navigating between questions keeps drafts only in this
              tab.
            </p>
          )}
          <div className="study-inline-actions">
            <button
              className="secondary"
              disabled={busy || !!dirty.length}
              onClick={() => setConfirm("finish")}
            >
              Submit quiz
            </button>
            <button
              className="text-button"
              disabled={busy}
              onClick={() => setConfirm("abandon")}
            >
              End without finishing
            </button>
          </div>
          {confirm && (
            <section
              className="study-confirm"
              role="region"
              aria-label="Confirm quiz completion"
            >
              <h3>
                {confirm === "finish"
                  ? "Submit your self-check?"
                  : "End this self-check?"}
              </h3>
              <p>
                {quiz.total - quiz.answered} question(s) have no saved answer.
                Saved answers will be marked; unsaved drafts will be discarded.
                This cannot be undone.
              </p>
              <div className="study-toolbar">
                <button
                  className="primary"
                  disabled={busy}
                  onClick={() => void finish()}
                >
                  {confirm === "finish" ? "Submit now" : "End quiz"}
                </button>
                <button
                  className="text-button"
                  disabled={busy}
                  onClick={() => setConfirm(null)}
                >
                  Keep working
                </button>
              </div>
            </section>
          )}
        </section>
      )}
      {quiz && quiz.status !== "active" && (
        <section className="panel study-quiz">
          <div className="study-heading">
            <div>
              <span className="eyebrow">{quiz.status}</span>
              <h2>{quiz.title}: your review</h2>
            </div>
            <button
              className="secondary"
              onClick={() => saveJsonFile(quiz, "self-check-results.json")}
            >
              Export results
            </button>
            <button
              className="text-button"
              disabled={busy}
              onClick={() =>
                void run(() =>
                  downloadStudyResource(
                    base + "/" + quiz.id + "/results.csv",
                    "self-check-results.csv",
                  ),
                )
              }
            >
              Export CSV
            </button>
          </div>
          <div className="study-stat-grid">
            <div>
              <strong>
                {quiz.score?.correct}/{quiz.total}
              </strong>
              <span>verified correct</span>
            </div>
            <div>
              <strong>{quiz.score?.incorrect}</strong>
              <span>to revisit</span>
            </div>
            <div>
              <strong>{quiz.score?.unanswered}</strong>
              <span>unanswered</span>
            </div>
            <div>
              <strong>{quiz.score?.percent}%</strong>
              <span>of all questions</span>
            </div>
          </div>
          <p className="fine-print">{quiz.scope}</p>
          {quiz.items.map((row, position) => (
            <details
              className="study-review-item"
              key={row.id}
              open={row.verification?.status !== "correct"}
            >
              <summary>
                {position + 1}. {row.prompt}
                <span>
                  {!row.answered
                    ? "Unanswered"
                    : row.verification?.status === "correct"
                      ? "Verified"
                      : "Revisit"}
                </span>
              </summary>
              <div>
                <p>
                  Your saved answer:{" "}
                  <strong>{row.answer || "No answer saved"}</strong>
                </p>
                {row.verification?.message && <p>{row.verification.message}</p>}
                {row.verification?.feedback && (
                  <p>{row.verification.feedback}</p>
                )}
                {row.verification?.solution && (
                  <p>Solution: {row.verification.solution}</p>
                )}
                <small>{row.topic_label}</small>
              </div>
            </details>
          ))}
          <button
            className="primary"
            onClick={() => {
              setQuiz(null);
              setDrafts({});
            }}
          >
            Choose another self-check
          </button>
        </section>
      )}
      {!quiz && (
        <section className="panel study-editor">
          <div className="study-heading">
            <h2>Saved self-checks</h2>
            <button
              className="text-button"
              disabled={busy}
              onClick={() => setVersion((value) => value + 1)}
            >
              Refresh
            </button>
          </div>
          {loading && <p role="status">Loading self-checks…</p>}
          {!loading && !history.length && (
            <p className="fine-print">
              Your self-checks will appear here. Active quizzes can be resumed
              after a page reload.
            </p>
          )}
          <div className="study-quiz-history">
            {history.map((row) => (
              <article key={row.id}>
                <div>
                  <strong>{row.title}</strong>
                  <small>
                    {new Date(row.created).toLocaleString()} · {row.status}
                  </small>
                </div>
                <span>
                  {row.score
                    ? row.score.correct + "/" + row.total
                    : row.answered + "/" + row.total + " saved"}
                </span>
                <button
                  className="text-button"
                  disabled={busy}
                  onClick={() => void open(row.id)}
                >
                  {row.status === "active" ? "Resume" : "Review"}
                </button>
              </article>
            ))}
          </div>
        </section>
      )}
      {quiz && (
        <button
          className="text-button"
          disabled={busy}
          onClick={() => {
            setQuiz(null);
            setDrafts({});
            setConfirm(null);
            setVersion((value) => value + 1);
          }}
        >
          Back to saved self-checks
        </button>
      )}
      <p className="fine-print study-footer">
        This is a practice workspace, not a secure exam. Self-check scores do
        not update adaptive learner evidence. The timer shown here is
        approximate; the server decides whether time remains.
      </p>
    </>
  );
}
