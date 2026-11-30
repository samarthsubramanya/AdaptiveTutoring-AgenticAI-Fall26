import { useState } from "react";
import { moveItem } from "../../lib/study.mjs";
import type {
  Collection,
  CollectionInput,
  StudyCatalog,
} from "../../lib/studyTypes";

export default function CollectionEditor({
  collection,
  catalog,
  busy,
  save,
  close,
}: {
  collection?: Collection;
  catalog: StudyCatalog;
  busy: boolean;
  save: (body: CollectionInput) => void;
  close: () => void;
}) {
  const [title, setTitle] = useState(collection?.title || "");
  const [description, setDescription] = useState(collection?.description || "");
  const [tags, setTags] = useState(collection?.tags.join(", ") || "");
  const [ids, setIds] = useState<string[]>(collection?.item_ids || []);
  const [query, setQuery] = useState("");
  const [skill, setSkill] = useState("");
  const [topic, setTopic] = useState("");
  const [validation, setValidation] = useState("");
  const choices = catalog.items.filter(
    (item) =>
      (!skill || item.skill === skill) &&
      (!topic || item.topic === topic) &&
      (item.prompt + " " + item.topic_label)
        .toLowerCase()
        .includes(query.trim().toLowerCase()),
  );
  const byId = new Map(catalog.items.map((item) => [item.id, item]));
  function toggle(id: string) {
    setValidation("");
    setIds((current) =>
      current.includes(id)
        ? current.filter((value) => value !== id)
        : current.length < 30
          ? [...current, id]
          : current,
    );
  }
  return (
    <section className="panel study-editor" aria-labelledby="collection-title">
      <div className="study-heading">
        <h2 id="collection-title">
          {collection ? "Edit collection" : "Build a practice collection"}
        </h2>
        <button className="text-button" onClick={close} disabled={busy}>
          Close editor
        </button>
      </div>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          if (!ids.length) return setValidation("Choose at least one problem.");
          const parsed = [
            ...new Set(
              tags
                .split(",")
                .map((tag) => tag.trim().toLowerCase())
                .filter(Boolean),
            ),
          ];
          if (parsed.length > 8 || parsed.some((tag) => tag.length > 24))
            return setValidation(
              "Use up to eight tags, at most 24 characters each.",
            );
          save({
            title: title.trim(),
            description: description.trim(),
            tags: parsed,
            item_ids: ids,
          });
        }}
      >
        <fieldset disabled={busy} className="study-fields">
          <label>
            Collection title
            <input
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              maxLength={100}
              required
            />
          </label>
          <label>
            Description
            <textarea
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              maxLength={1000}
              rows={2}
            />
          </label>
          <label>
            Tags, separated by commas
            <input
              value={tags}
              onChange={(event) => setTags(event.target.value)}
              placeholder="algebra, review"
              maxLength={210}
            />
          </label>
          <div className="study-filter-row">
            <label>
              Search problems
              <input
                type="search"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
              />
            </label>
            <label>
              Subject
              <select
                value={skill}
                onChange={(event) => {
                  setSkill(event.target.value);
                  setTopic("");
                }}
              >
                <option value="">All subjects</option>
                {catalog.skills.map((value) => (
                  <option key={value} value={value}>
                    {value.replaceAll("_", " ")}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Topic
              <select
                value={topic}
                onChange={(event) => setTopic(event.target.value)}
              >
                <option value="">All topics</option>
                {catalog.topics
                  .filter((row) => !skill || row.skill === skill)
                  .map((row) => (
                    <option key={row.id} value={row.id}>
                      {row.label}
                    </option>
                  ))}
              </select>
            </label>
          </div>
          <div className="study-selection">
            <section aria-label="Available practice problems">
              <h3>
                Problem bank <span>{choices.length}</span>
              </h3>
              <div className="study-bank">
                {choices.map((item) => (
                  <label className="study-choice" key={item.id}>
                    <input
                      type="checkbox"
                      checked={ids.includes(item.id)}
                      disabled={ids.length >= 30 && !ids.includes(item.id)}
                      onChange={() => toggle(item.id)}
                    />
                    <span>
                      <strong>{item.prompt}</strong>
                      <small>{item.topic_label}</small>
                    </span>
                  </label>
                ))}
                {!choices.length && <p>No problems match these filters.</p>}
              </div>
            </section>
            <section aria-label="Selected problems in order">
              <h3>
                Selected <span>{ids.length}/30</span>
              </h3>
              <ol className="study-selected">
                {ids.map((id, index) => (
                  <li key={id}>
                    <span>{byId.get(id)?.prompt || id}</span>
                    <div className="study-inline-actions">
                      <button
                        type="button"
                        className="text-button"
                        disabled={index === 0}
                        aria-label={"Move problem " + (index + 1) + " up"}
                        onClick={() => setIds(moveItem(ids, index, -1))}
                      >
                        ↑
                      </button>
                      <button
                        type="button"
                        className="text-button"
                        disabled={index === ids.length - 1}
                        aria-label={"Move problem " + (index + 1) + " down"}
                        onClick={() => setIds(moveItem(ids, index, 1))}
                      >
                        ↓
                      </button>
                      <button
                        type="button"
                        className="text-button"
                        onClick={() => toggle(id)}
                        aria-label={"Remove problem " + (index + 1)}
                      >
                        Remove
                      </button>
                    </div>
                  </li>
                ))}
              </ol>
              {!ids.length && (
                <p className="fine-print">
                  Select problems from the bank. You can change their order
                  before saving.
                </p>
              )}
            </section>
          </div>
          {validation && (
            <p role="alert" className="study-error">
              {validation}
            </p>
          )}
          <div className="study-inline-actions">
            <button className="primary" disabled={!title.trim() || !ids.length}>
              {busy ? "Saving…" : "Save collection"}
            </button>
            <span className="fine-print">
              Collections use the existing verified problem bank.
            </span>
          </div>
        </fieldset>
      </form>
    </section>
  );
}
