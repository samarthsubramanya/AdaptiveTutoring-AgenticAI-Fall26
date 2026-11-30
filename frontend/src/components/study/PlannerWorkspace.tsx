import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import {
  quizzesForTask,
  downloadStudyResource,
  saveJsonFile,
  shiftWeek,
  studyPath,
  weekMonday,
  WEEKDAYS,
} from "../../lib/study.mjs";
import type {
  Collection,
  QuizSummary,
  StudyPlan,
  StudyTask,
  TaskInput,
} from "../../lib/studyTypes";
import PlanTaskEditor from "./PlanTaskEditor";

export default function PlannerWorkspace({
  learnerId,
  openQuiz,
}: {
  learnerId: string;
  openQuiz: (id: string) => void;
}) {
  const base = studyPath(learnerId, "/plans");
  const [week, setWeek] = useState(() => weekMonday());
  const [plan, setPlan] = useState<StudyPlan | null>(null);
  const [previous, setPrevious] = useState<StudyPlan[]>([]);
  const [collections, setCollections] = useState<Collection[]>([]);
  const [quizzes, setQuizzes] = useState<QuizSummary[]>([]);
  const [title, setTitle] = useState("My study week");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [version, setVersion] = useState(0);
  const [editor, setEditor] = useState<{
    task?: StudyTask;
    day: number;
  } | null>(null);
  const [removeId, setRemoveId] = useState("");
  const [links, setLinks] = useState<Record<string, string>>({});
  const [copyTo, setCopyTo] = useState(() => shiftWeek(weekMonday(), 1));
  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError("");
    setEditor(null);
    setPlan(null);
    setRemoveId("");
    setLinks({});
    Promise.all([
      api<StudyPlan | null>(
        base + "/week/" + week,
        undefined,
        controller.signal,
      ),
      api<Collection[]>(
        studyPath(learnerId, "/collections"),
        undefined,
        controller.signal,
      ),
      api<QuizSummary[]>(
        studyPath(learnerId, "/quizzes?limit=100"),
        undefined,
        controller.signal,
      ),
      api<StudyPlan[]>(base, undefined, controller.signal),
    ])
      .then(([current, sets, sessions, weeks]) => {
        if (!controller.signal.aborted) {
          setPlan(current);
          setTitle(current?.title || "My study week");
          setCollections(sets);
          setQuizzes(sessions);
          setPrevious(weeks);
          setCopyTo(shiftWeek(week, 1));
        }
      })
      .catch((reason) => {
        if (!controller.signal.aborted) setError(reason.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [base, learnerId, week, version]);
  async function run<T>(operation: () => Promise<T>): Promise<T | null> {
    if (busy || loading) return null;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      return await operation();
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "The plan could not be saved.",
      );
      return null;
    } finally {
      setBusy(false);
    }
  }
  async function create() {
    const result = await run(() =>
      api<StudyPlan>(base, { week_start: week, title }),
    );
    if (result) {
      setPlan(result);
      setNotice("Your week is ready. Add a session to begin.");
      setPrevious((rows) => [result, ...rows]);
    }
  }
  async function rename() {
    if (!plan) return;
    const result = await run(() =>
      api<StudyPlan>(base + "/" + plan.id + "/title", {
        revision: plan.revision,
        title,
      }),
    );
    if (result) {
      setPlan(result);
      setNotice("Plan title saved.");
    }
  }
  async function saveTask(value: TaskInput) {
    if (!plan || !editor) return;
    const suffix = editor.task ? "/" + editor.task.id : "";
    const result = await run(() =>
      api<StudyPlan>(base + "/" + plan.id + "/tasks" + suffix, {
        ...value,
        revision: plan.revision,
      }),
    );
    if (result) {
      setPlan(result);
      setEditor(null);
      setNotice("Study session saved.");
    }
  }
  async function complete(task: StudyTask) {
    if (!plan) return;
    const result = await run(() =>
      api<StudyPlan>(
        base + "/" + plan.id + "/tasks/" + task.id + "/completion",
        {
          revision: plan.revision,
          completed: !task.completed,
          quiz_id: !task.completed && links[task.id] ? links[task.id] : null,
        },
      ),
    );
    if (result) {
      setPlan(result);
      setNotice(
        task.completed
          ? "Session marked incomplete."
          : "Session completed. This updates your plan, not your learner grade.",
      );
    }
  }
  async function remove(task: StudyTask) {
    if (!plan) return;
    const result = await run(() =>
      api<StudyPlan>(base + "/" + plan.id + "/tasks/" + task.id + "/remove", {
        revision: plan.revision,
      }),
    );
    if (result) {
      setPlan(result);
      setRemoveId("");
      setNotice("Session removed from this schedule.");
    }
  }
  async function copy() {
    if (!plan) return;
    const result = await run(() =>
      api<StudyPlan>(base + "/" + plan.id + "/copy", { week_start: copyTo }),
    );
    if (result) {
      setWeek(result.week_start);
      setNotice("Schedule copied. Completion and quiz links start fresh.");
    }
  }
  return (
    <>
      <div className="title-row">
        <div>
          <span className="eyebrow">A SMALL PLAN, ROOM TO GROW</span>
          <h1>Plan your study week.</h1>
          <p>
            Make a realistic schedule, then keep track of the sessions you
            finish.
          </p>
        </div>
      </div>
      <div className="study-week-picker">
        <button
          className="secondary"
          disabled={busy}
          onClick={() => setWeek(shiftWeek(week, -1))}
        >
          ← Previous
        </button>
        <label>
          Week beginning Monday
          <input
            type="date"
            value={week}
            disabled={busy}
            onChange={(event) => {
              const value = weekMonday(event.target.value);
              if (value) setWeek(value);
            }}
          />
        </label>
        <button
          className="secondary"
          disabled={busy}
          onClick={() => setWeek(shiftWeek(week, 1))}
        >
          Next →
        </button>
        <button
          className="text-button"
          disabled={busy}
          onClick={() => setWeek(weekMonday())}
        >
          This week
        </button>
      </div>
      {error && (
        <div className="error-box" role="alert">
          <span>{error}</span>
          <button
            className="text-button"
            onClick={() => setVersion((value) => value + 1)}
          >
            Refresh saved plan
          </button>
        </div>
      )}
      {notice && (
        <p className="study-notice" role="status">
          {notice}
        </p>
      )}
      {loading && (
        <p className="study-notice" role="status">
          Opening your study week…
        </p>
      )}
      {!loading && !plan && (
        <section className="panel study-editor">
          <h2>A fresh week, a manageable start.</h2>
          <p className="study-notice">
            Choose a title, then add a few short sessions using your saved
            collections.
          </p>
          <form
            onSubmit={(event) => {
              event.preventDefault();
              void create();
            }}
            className="study-plan-title"
          >
            <label>
              Plan title
              <input
                value={title}
                required
                maxLength={100}
                onChange={(event) => setTitle(event.target.value)}
              />
            </label>
            <button className="primary" disabled={busy || !title.trim()}>
              Create this week's plan
            </button>
          </form>
        </section>
      )}
      {plan && (
        <>
          <section className="panel study-editor">
            <form
              onSubmit={(event) => {
                event.preventDefault();
                void rename();
              }}
              className="study-plan-title"
            >
              <label>
                Plan title
                <input
                  value={title}
                  maxLength={100}
                  required
                  disabled={busy}
                  onChange={(event) => setTitle(event.target.value)}
                />
              </label>
              <button
                className="text-button"
                disabled={busy || title.trim() === plan.title || !title.trim()}
              >
                Save title
              </button>
            </form>
            <div className="study-stat-grid">
              <div>
                <strong>
                  {plan.summary.completed}/{plan.summary.tasks}
                </strong>
                <span>sessions completed</span>
              </div>
              <div>
                <strong>{plan.summary.planned_minutes}</strong>
                <span>minutes planned</span>
              </div>
              <div>
                <strong>{plan.summary.remaining_planned_minutes}</strong>
                <span>target minutes remaining</span>
              </div>
              <div>
                <strong>{plan.summary.active_days}</strong>
                <span>days with a plan</span>
              </div>
            </div>
            <progress
              className="study-progress"
              value={plan.summary.completed}
              max={plan.summary.tasks || 1}
              aria-label="Weekly session completion"
            />
            <p className="fine-print">{plan.scope}</p>
            <div className="study-toolbar">
              <button
                className="primary"
                disabled={
                  busy || plan.tasks.length >= 28 || !collections.length
                }
                onClick={() => setEditor({ day: 0 })}
              >
                Add study session
              </button>
              <button
                className="text-button"
                onClick={() =>
                  saveJsonFile(plan, "study-plan-" + week + ".json")
                }
              >
                Export plan JSON
              </button>
              <button
                className="text-button"
                disabled={busy}
                onClick={() =>
                  void run(() =>
                    downloadStudyResource(
                      base + "/" + plan.id + "/schedule.csv",
                      "study-schedule.csv",
                    ),
                  )
                }
              >
                Export schedule CSV
              </button>
              <button
                className="text-button"
                disabled={busy}
                onClick={() =>
                  void run(() =>
                    downloadStudyResource(
                      base + "/" + plan.id + "/calendar.ics",
                      "study-calendar.ics",
                    ),
                  )
                }
              >
                Add to calendar (.ics)
              </button>
            </div>
            {!collections.length && (
              <p className="fine-print">
                Create or restore a collection to add a session.
              </p>
            )}
          </section>
          {editor && (
            <PlanTaskEditor
              key={editor.task?.id || "new-" + editor.day}
              task={editor.task}
              collections={collections}
              defaultDay={editor.day}
              busy={busy}
              close={() => setEditor(null)}
              save={(value) => void saveTask(value)}
            />
          )}
          <div className="study-week-grid">
            {plan.days.map((day) => (
              <section
                className="study-day"
                key={day.day}
                aria-label={WEEKDAYS[day.day]}
              >
                <header>
                  <div>
                    <h2>{WEEKDAYS[day.day]}</h2>
                    <small>
                      {new Date(day.date + "T12:00:00").toLocaleDateString(
                        undefined,
                        { month: "short", day: "numeric" },
                      )}
                    </small>
                  </div>
                  <span>
                    {day.completed}/{day.tasks}
                  </span>
                </header>
                {plan.tasks
                  .filter((task) => task.day === day.day)
                  .map((task) => (
                    <article
                      className={"study-task " + (task.completed ? "done" : "")}
                      key={task.id}
                    >
                      <div className="study-heading">
                        <h3>{task.collection_title}</h3>
                        <span>{task.minutes} min target</span>
                      </div>
                      {task.note && <p>{task.note}</p>}
                      {task.collection_archived && (
                        <p className="fine-print">
                          Collection archived. Restore it in Collections before
                          starting a quiz.
                        </p>
                      )}
                      {task.completed ? (
                        <p className="study-completed-label">
                          ✓ Completed{" "}
                          {task.completion_source === "quiz"
                            ? "with a submitted quiz"
                            : "by your own report"}
                        </p>
                      ) : (
                        <>
                          <button
                            className="text-button"
                            disabled={busy || task.collection_archived}
                            onClick={() => openQuiz(task.collection_id)}
                          >
                            Start a self-check →
                          </button>
                          <label className="study-completion-choice">
                            Completion record
                            <select
                              value={links[task.id] || ""}
                              disabled={busy}
                              onChange={(event) =>
                                setLinks((current) => ({
                                  ...current,
                                  [task.id]: event.target.value,
                                }))
                              }
                            >
                              <option value="">My own report</option>
                              {(
                                quizzesForTask(quizzes, task) as QuizSummary[]
                              ).map((quiz) => (
                                <option key={quiz.id} value={quiz.id}>
                                  Quiz ·{" "}
                                  {new Date(
                                    quiz.ended || quiz.created,
                                  ).toLocaleDateString()}{" "}
                                  · {quiz.score?.correct}/{quiz.total}
                                </option>
                              ))}
                            </select>
                          </label>
                        </>
                      )}
                      <div className="study-inline-actions">
                        <button
                          className="text-button"
                          disabled={busy}
                          onClick={() => void complete(task)}
                        >
                          {task.completed
                            ? "Mark incomplete"
                            : "Mark completed"}
                        </button>
                        {!task.completed && (
                          <button
                            className="text-button"
                            disabled={busy || task.collection_archived}
                            onClick={() => setEditor({ task, day: task.day })}
                          >
                            Edit
                          </button>
                        )}
                        <button
                          className="text-button"
                          disabled={busy}
                          onClick={() => setRemoveId(task.id)}
                        >
                          Remove
                        </button>
                      </div>
                      {removeId === task.id && (
                        <div className="study-confirm">
                          <p>
                            Remove this scheduled session? Your collection and
                            quiz history stay saved.
                          </p>
                          <button
                            className="text-button"
                            disabled={busy}
                            onClick={() => void remove(task)}
                          >
                            Remove session
                          </button>
                          <button
                            className="text-button"
                            onClick={() => setRemoveId("")}
                          >
                            Keep it
                          </button>
                        </div>
                      )}
                    </article>
                  ))}
                {!day.tasks && <p className="study-day-empty">An open day.</p>}
                <button
                  className="text-button"
                  disabled={
                    busy || !collections.length || plan.tasks.length >= 28
                  }
                  onClick={() => setEditor({ day: day.day })}
                >
                  + Add session
                </button>
              </section>
            ))}
          </div>
          <section className="panel study-editor">
            <h2>Use this routine again</h2>
            <p className="fine-print study-notice">
              Copy the schedule to an empty week. Every session starts
              incomplete, without old quiz links.
            </p>
            <form
              className="study-plan-title"
              onSubmit={(event) => {
                event.preventDefault();
                void copy();
              }}
            >
              <label>
                Destination Monday
                <input
                  type="date"
                  value={copyTo}
                  onChange={(event) =>
                    setCopyTo(weekMonday(event.target.value))
                  }
                  required
                />
              </label>
              <button
                className="secondary"
                disabled={busy || !copyTo || copyTo === week}
              >
                Copy schedule
              </button>
            </form>
          </section>
        </>
      )}
      {!!previous.length && (
        <section className="panel study-editor">
          <h2>Your saved weeks</h2>
          <div className="study-saved-weeks">
            {previous.map((row) => (
              <button
                className={row.week_start === week ? "active" : ""}
                key={row.id}
                disabled={busy}
                onClick={() => setWeek(row.week_start)}
              >
                <strong>{row.title}</strong>
                <span>
                  {row.week_start} · {row.summary.completed}/{row.summary.tasks}{" "}
                  sessions
                </span>
              </button>
            ))}
          </div>
        </section>
      )}
      <p className="fine-print study-footer">
        Sessions are personal planning records. A quiz link records that you
        submitted a self-check from the collection; it does not imply a passing
        grade or measured time on task.
      </p>
    </>
  );
}
