import { useEffect, useMemo, useRef, useState } from "react";
import type { FormEvent, ReactNode } from "react";
import type { Subject } from "../lib/types";
import {
  SUBJECTS,
  SUBJECT_LABELS,
  WEEKDAYS,
  addDays,
  buildSchedule,
  calendarExport,
  completedMinutes,
  emptyPlanner,
  formatDay,
  importPlanner,
  recordSession,
  saveGoal,
  serializePlanner,
  storageKey,
  todayKey,
  undoSession,
  updateGoal,
} from "../lib/planner";
import type {
  GoalProgress,
  PlannedSession,
  PlannerState,
  StudyGoal,
} from "../lib/planner";
import "../styles/planner.css";

function message(error: unknown) {
  return error instanceof Error
    ? error.message
    : "That change could not be saved.";
}

function load(learner: string) {
  try {
    const raw = localStorage.getItem(storageKey(learner));
    return { plan: raw ? importPlanner(raw) : emptyPlanner(), error: "" };
  } catch (error) {
    return { plan: emptyPlanner(), error: message(error) };
  }
}

function download(content: string, filename: string, type: string) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function Action({
  children,
  onClick,
  disabled = false,
}: {
  children: ReactNode;
  onClick: () => void;
  disabled?: boolean;
}) {
  return (
    <button
      type="button"
      className="secondary"
      disabled={disabled}
      onClick={onClick}
    >
      {children}
    </button>
  );
}

function GoalEditor({
  goal,
  today,
  save,
  cancel,
  disabled,
}: {
  goal: StudyGoal | null;
  today: string;
  save: (goal: StudyGoal) => boolean;
  cancel: () => void;
  disabled: boolean;
}) {
  const fields = [
    {
      name: "title",
      label: "Goal title",
      type: "text",
      value: goal?.title || "",
      maxLength: 120,
    },
    {
      name: "deadline",
      label: "Finish by",
      type: "date",
      value: goal?.deadline || addDays(today, 7),
    },
    {
      name: "minutes",
      label: "Total minutes",
      type: "number",
      value: goal?.minutes || 120,
      min: 5,
      max: 10080,
    },
    {
      name: "sessionMinutes",
      label: "Session minutes",
      type: "number",
      value: goal?.sessionMinutes || 25,
      min: 5,
      max: 120,
    },
  ];
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    save({
      id: goal?.id || crypto.randomUUID(),
      title: String(data.get("title")),
      subject: String(data.get("subject")) as Subject,
      deadline: String(data.get("deadline")),
      minutes: Number(data.get("minutes")),
      sessionMinutes: Number(data.get("sessionMinutes")),
      priority: String(data.get("priority")) as StudyGoal["priority"],
      notBefore: goal?.notBefore || today,
      archived: goal?.archived || false,
    });
  }
  return (
    <section className="panel">
      <h2>{goal ? "Edit goal" : "Add a study goal"}</h2>
      <form onSubmit={submit}>
        <fieldset disabled={disabled} className="planner-fields">
          {fields.map(({ name, label, value, ...input }) => (
            <label key={name}>
              {label}
              <input name={name} defaultValue={value} required {...input} />
            </label>
          ))}
          <label>
            Subject
            <select name="subject" defaultValue={goal?.subject || "algebra"}>
              {SUBJECTS.map((s) => (
                <option key={s} value={s}>
                  {SUBJECT_LABELS[s]}
                </option>
              ))}
            </select>
          </label>
          <label>
            Priority
            <select name="priority" defaultValue={goal?.priority || "normal"}>
              <option value="high">High</option>
              <option value="normal">Normal</option>
              <option value="low">Low</option>
            </select>
          </label>
          <button className="primary" type="submit">
            Save goal
          </button>
          {goal && <Action onClick={cancel}>Cancel edit</Action>}
        </fieldset>
      </form>
    </section>
  );
}

function GoalCard({
  item,
  today,
  edit,
  change,
  open,
}: {
  item: GoalProgress;
  today: string;
  edit: (goal: StudyGoal) => void;
  change: (
    id: string,
    changes: Partial<Pick<StudyGoal, "archived" | "notBefore">>,
  ) => void;
  open: (subject: Subject) => void;
}) {
  const { goal, remaining, completed, unallocated, overdue } = item;
  const paused = goal.notBefore > today;
  return (
    <article className="planner-card">
      <span className="eyebrow">
        {SUBJECT_LABELS[goal.subject]} · {goal.priority} priority
      </span>
      <h3>{goal.title}</h3>
      <p>
        Due {formatDay(goal.deadline)} · {completed} / {goal.minutes} minutes
        completed
      </p>
      <progress
        aria-label={goal.title + " progress"}
        max={goal.minutes}
        value={Math.min(completed, goal.minutes)}
      />
      {overdue && (
        <p>Deadline passed. Edit this goal to plan the remaining time.</p>
      )}
      {!overdue && unallocated > 0 && (
        <p>{unallocated} minutes remain outside this 14-day schedule.</p>
      )}
      {paused && <p>Paused until {formatDay(goal.notBefore)}.</p>}
      <div className="planner-actions">
        <Action onClick={() => open(goal.subject)}>Practise</Action>
        <Action onClick={() => edit(goal)}>Edit</Action>
        {remaining > 0 && (
          <Action
            onClick={() =>
              change(goal.id, { notBefore: paused ? today : addDays(today, 1) })
            }
          >
            {paused ? "Resume" : "Pause one day"}
          </Action>
        )}
        <Action onClick={() => change(goal.id, { archived: true })}>
          Archive
        </Action>
      </div>
    </article>
  );
}

export default function Planner({
  learnerId,
  open,
}: {
  learnerId: string;
  open: (subject: Subject) => void;
}) {
  const [initial] = useState(() => load(learnerId));
  const [state, setState] = useState(initial.plan);
  const [blocked, setBlocked] = useState(Boolean(initial.error));
  const [error, setError] = useState(initial.error);
  const [notice, setNotice] = useState("");
  const [today, setToday] = useState(todayKey);
  const [editing, setEditing] = useState<StudyGoal | null>(null);
  const [editorVersion, setEditorVersion] = useState(0);
  const [selected, setSelected] = useState<PlannedSession | null>(null);
  const [note, setNote] = useState("");
  const [budget, setBudget] = useState(String(state.dailyMinutes));
  const [weekdays, setWeekdays] = useState(state.weekdays);
  const input = useRef<HTMLInputElement>(null);
  const schedule = useMemo(() => buildSchedule(state, today), [state, today]);
  const archived = state.goals.filter((goal) => goal.archived);
  const recent = [...state.logs]
    .sort((a, b) => b.day.localeCompare(a.day))
    .slice(0, 20);
  const minutes = state.logs.reduce((sum, log) => sum + log.minutes, 0);
  const complete = state.goals.filter(
    (goal) => completedMinutes(state, goal.id) >= goal.minutes,
  ).length;

  useEffect(() => {
    const timer = window.setInterval(() => setToday(todayKey()), 60_000);
    return () => window.clearInterval(timer);
  }, []);
  useEffect(() => {
    if (blocked) return;
    try {
      localStorage.setItem(storageKey(learnerId), serializePlanner(state));
    } catch {
      setError(
        "Browser storage is unavailable. Export a backup before leaving.",
      );
    }
  }, [state, blocked, learnerId]);

  function change(
    action: (value: PlannerState) => PlannerState,
    success = "Plan updated.",
  ) {
    if (blocked) return false;
    try {
      setState(action(state));
      setError("");
      setNotice(success);
      return true;
    } catch (error) {
      setError(message(error));
      return false;
    }
  }
  function changeGoal(
    id: string,
    changes: Partial<Pick<StudyGoal, "archived" | "notBefore">>,
  ) {
    change((plan) => updateGoal(plan, id, changes));
  }
  function save(goal: StudyGoal) {
    const saved = change((plan) => saveGoal(plan, goal), "Goal saved.");
    if (saved) {
      setEditing(null);
      setEditorVersion((version) => version + 1);
    }
    return saved;
  }
  function preferences(event: FormEvent) {
    event.preventDefault();
    const dailyMinutes = Number(budget);
    if (
      !Number.isInteger(dailyMinutes) ||
      dailyMinutes < 5 ||
      dailyMinutes > 240 ||
      !weekdays.length
    ) {
      setError("Choose 5–240 daily minutes and at least one study day.");
      return;
    }
    change((plan) => ({ ...plan, dailyMinutes, weekdays }));
  }
  async function restore(file?: File) {
    if (!file) return;
    try {
      if (file.size > 2_000_000)
        throw new Error("Backups must be smaller than 2 MB.");
      const next = importPlanner(await file.text());
      if (!window.confirm("Replace this learner's plan with this backup?"))
        return;
      setState(next);
      setBudget(String(next.dailyMinutes));
      setWeekdays(next.weekdays);
      setEditing(null);
      setSelected(null);
      setEditorVersion((version) => version + 1);
      setBlocked(false);
      setError("");
      setNotice("Backup imported.");
    } catch (error) {
      setError(message(error));
    } finally {
      if (input.current) input.current.value = "";
    }
  }
  function log(event: FormEvent) {
    event.preventDefault();
    if (!selected) return;
    if (
      change(
        (plan) =>
          recordSession(plan, selected, note, today, crypto.randomUUID()),
        "Session logged.",
      )
    )
      setSelected(null);
  }
  function startEmpty() {
    if (!window.confirm("Discard the unreadable saved plan and start empty?"))
      return;
    const next = emptyPlanner();
    setState(next);
    setBudget(String(next.dailyMinutes));
    setWeekdays(next.weekdays);
    setBlocked(false);
    setError("");
  }

  return (
    <div className="planner">
      <header className="page-intro">
        <div>
          <div className="eyebrow">MAKE TIME FOR UNDERSTANDING</div>
          <h1>Your study planner.</h1>
          <p>
            {minutes} study minutes logged · {complete} goals completed
          </p>
          <p className="quiet">
            Saved in this browser for {learnerId}. Study time is self-reported.
          </p>
        </div>
      </header>
      {error && (
        <p className="planner-alert" role="alert">
          {error}
        </p>
      )}
      {notice && <p role="status">{notice}</p>}
      {blocked && <Action onClick={startEmpty}>Start an empty plan</Action>}
      <section className="panel">
        <h2>Your available time</h2>
        <form onSubmit={preferences}>
          <fieldset disabled={blocked} className="planner-fields">
            <label>
              Daily minutes
              <input
                type="number"
                min={5}
                max={240}
                step={1}
                required
                value={budget}
                onChange={(e) => setBudget(e.target.value)}
              />
            </label>
            <fieldset className="planner-weekdays">
              <legend>Study days</legend>
              {WEEKDAYS.map((day, index) => (
                <label key={day}>
                  <input
                    type="checkbox"
                    checked={weekdays.includes(index)}
                    onChange={(e) =>
                      setWeekdays(
                        e.target.checked
                          ? [...weekdays, index]
                          : weekdays.filter((d) => d !== index),
                      )
                    }
                  />
                  {day.slice(0, 3)}
                </label>
              ))}
            </fieldset>
            <button type="submit" className="primary">
              Save availability
            </button>
          </fieldset>
        </form>
      </section>
      <GoalEditor
        key={editing?.id || editorVersion}
        goal={editing}
        today={today}
        save={save}
        cancel={() => setEditing(null)}
        disabled={blocked}
      />
      <section aria-label="Study goals">
        <h2>Your goals</h2>
        {!schedule.progress.length && (
          <p>Add a goal above to build your schedule.</p>
        )}
        <div className="planner-grid">
          {schedule.progress.map((item) => (
            <GoalCard
              key={item.goal.id}
              item={item}
              today={today}
              edit={setEditing}
              change={changeGoal}
              open={open}
            />
          ))}
        </div>
      </section>
      <section aria-label="Study schedule">
        <div className="planner-actions">
          <h2>The next 14 days</h2>
          <Action
            onClick={() =>
              download(
                calendarExport(schedule),
                "kernel-study-plan.ics",
                "text/calendar",
              )
            }
          >
            Export calendar
          </Action>
        </div>
        <p className="quiet">
          Earlier deadlines first; priority breaks ties. The daily budget
          includes time already logged.
        </p>
        <div className="planner-grid">
          {schedule.days.map((day) => (
            <article key={day.day} className="planner-card">
              <h3>{day.day === today ? "Today" : formatDay(day.day)}</h3>
              {day.completedMinutes > 0 && (
                <p>{day.completedMinutes} minutes completed</p>
              )}
              {!day.sessions.length && (
                <p>{day.available ? "No sessions planned." : "A day off."}</p>
              )}
              {day.sessions.map((session) => (
                <div className="planner-session" key={session.id}>
                  <strong>{session.title}</strong>
                  <span>
                    {SUBJECT_LABELS[session.subject]} · {session.minutes} min
                  </span>
                  <div className="planner-actions">
                    <Action onClick={() => open(session.subject)}>
                      Practise
                    </Action>
                    <Action
                      disabled={blocked || day.day !== today}
                      onClick={() => {
                        setSelected(session);
                        setNote("");
                      }}
                    >
                      Log time
                    </Action>
                  </div>
                </div>
              ))}
            </article>
          ))}
        </div>
      </section>
      {selected && (
        <section className="panel">
          <h2>
            Log {selected.minutes} minutes: {selected.title}
          </h2>
          <p>
            Only log time you actually spent studying. This does not grade your
            answers.
          </p>
          <form onSubmit={log}>
            <label>
              Optional reflection
              <textarea
                maxLength={500}
                value={note}
                onChange={(e) => setNote(e.target.value)}
              />
            </label>
            <div className="planner-actions">
              <button type="submit" className="primary">
                Save session
              </button>
              <Action onClick={() => setSelected(null)}>Cancel</Action>
            </div>
          </form>
        </section>
      )}
      <section className="panel">
        <h2>Recent completed sessions</h2>
        {!recent.length && <p>Your completed study time will appear here.</p>}
        {recent.map((session) => (
          <div key={session.id} className="planner-session">
            <strong>
              {state.goals.find((goal) => goal.id === session.goalId)?.title}
            </strong>
            <span>
              {formatDay(session.day)} · {session.minutes} minutes
            </span>
            {session.note && <p className="planner-note">{session.note}</p>}
            <Action
              disabled={blocked}
              onClick={() => change((plan) => undoSession(plan, session.id))}
            >
              Undo session
            </Action>
          </div>
        ))}
      </section>
      {archived.length > 0 && (
        <details className="panel">
          <summary>Archived goals ({archived.length})</summary>
          {archived.map((goal) => (
            <div className="planner-actions" key={goal.id}>
              <span>{goal.title}</span>
              <Action
                disabled={blocked}
                onClick={() => changeGoal(goal.id, { archived: false })}
              >
                Restore
              </Action>
            </div>
          ))}
        </details>
      )}
      <section className="panel">
        <h2>Keep a copy</h2>
        <p>
          Export before clearing browser data. Importing replaces this learner's
          plan.
        </p>
        <div className="planner-actions">
          <Action
            disabled={blocked}
            onClick={() =>
              download(
                serializePlanner(state),
                "kernel-study-planner.json",
                "application/json",
              )
            }
          >
            Export backup
          </Action>
          <label>
            Import backup
            <input
              ref={input}
              type="file"
              accept=".json,application/json"
              onChange={(e) => {
                void restore(e.target.files?.[0]);
              }}
            />
          </label>
        </div>
      </section>
    </div>
  );
}
