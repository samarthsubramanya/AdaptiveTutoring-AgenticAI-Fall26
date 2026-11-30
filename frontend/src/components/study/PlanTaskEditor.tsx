import { useState } from "react";
import { WEEKDAYS } from "../../lib/study.mjs";
import type { Collection, StudyTask, TaskInput } from "../../lib/studyTypes";

export default function PlanTaskEditor({
  task,
  collections,
  defaultDay,
  busy,
  save,
  close,
}: {
  task?: StudyTask;
  collections: Collection[];
  defaultDay: number;
  busy: boolean;
  save: (value: TaskInput) => void;
  close: () => void;
}) {
  const [collectionId, setCollectionId] = useState(
    task?.collection_id || collections[0]?.id || "",
  );
  const [day, setDay] = useState(task?.day ?? defaultDay);
  const [minutes, setMinutes] = useState(task?.minutes || 20);
  const [note, setNote] = useState(task?.note || "");
  return (
    <section className="panel study-editor" aria-labelledby="task-editor-title">
      <div className="study-heading">
        <h2 id="task-editor-title">
          {task ? "Reschedule a session" : "Add a study session"}
        </h2>
        <button className="text-button" disabled={busy} onClick={close}>
          Close
        </button>
      </div>
      {!collections.length ? (
        <p>Create or restore a collection before adding sessions.</p>
      ) : (
        <form
          onSubmit={(event) => {
            event.preventDefault();
            save({
              collection_id: collectionId,
              day,
              minutes,
              note: note.trim(),
            });
          }}
        >
          <fieldset className="study-fields" disabled={busy}>
            <div className="study-filter-row">
              <label>
                Collection
                <select
                  value={collectionId}
                  required
                  onChange={(event) => setCollectionId(event.target.value)}
                >
                  {collections.map((row) => (
                    <option key={row.id} value={row.id}>
                      {row.title}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Day
                <select
                  value={day}
                  onChange={(event) => setDay(Number(event.target.value))}
                >
                  {WEEKDAYS.map((label, value) => (
                    <option key={label} value={value}>
                      {label}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Target minutes
                <input
                  type="number"
                  min={5}
                  max={120}
                  step={5}
                  value={minutes}
                  required
                  onChange={(event) => setMinutes(Number(event.target.value))}
                />
              </label>
            </div>
            <label>
              Session note
              <textarea
                rows={2}
                maxLength={300}
                placeholder="What would you like to focus on?"
                value={note}
                onChange={(event) => setNote(event.target.value)}
              />
            </label>
            <p className="fine-print">
              Minutes are a planning target, not measured time. Completing a
              session does not award a grade.
            </p>
            <div>
              <button
                className="primary"
                disabled={!collectionId || minutes < 5 || minutes > 120}
              >
                {busy
                  ? "Saving…"
                  : task
                    ? "Save schedule change"
                    : "Add session"}
              </button>
            </div>
          </fieldset>
        </form>
      )}
    </section>
  );
}
