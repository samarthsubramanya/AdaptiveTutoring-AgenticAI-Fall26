import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import {
  filterCollections,
  readCollectionFile,
  saveJsonFile,
  studyPath,
} from "../../lib/study.mjs";
import type {
  Collection,
  CollectionInput,
  StudyCatalog,
} from "../../lib/studyTypes";
import CollectionEditor from "./CollectionEditor";

export default function CollectionsWorkspace({
  learnerId,
  openQuiz,
}: {
  learnerId: string;
  openQuiz: (id: string) => void;
}) {
  const [catalog, setCatalog] = useState<StudyCatalog | null>(null);
  const [collections, setCollections] = useState<Collection[]>([]);
  const [archived, setArchived] = useState(false);
  const [version, setVersion] = useState(0);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [editor, setEditor] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [tag, setTag] = useState("");
  const base = studyPath(learnerId, "/collections");
  const selected = collections.find((row) => row.id === editor);
  const visible: Collection[] = filterCollections(collections, query, tag);
  const tags = [...new Set(collections.flatMap((row) => row.tags))].sort();
  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError("");
    Promise.all([
      api<StudyCatalog>("/study/catalog", undefined, controller.signal),
      api<Collection[]>(
        base + "?archived=" + archived,
        undefined,
        controller.signal,
      ),
    ])
      .then(([bank, rows]) => {
        if (!controller.signal.aborted) {
          setCatalog(bank);
          setCollections(rows);
        }
      })
      .catch((reason) => {
        if (!controller.signal.aborted) setError(reason.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [base, archived, version]);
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
          : "The study action failed. Try again.",
      );
      return null;
    } finally {
      setBusy(false);
    }
  }
  async function save(body: CollectionInput) {
    const row = await run(() =>
      api<Collection>(
        base + (selected ? "/" + selected.id : ""),
        selected ? { ...body, revision: selected.revision } : body,
      ),
    );
    if (row) {
      setEditor(null);
      setNotice("Collection saved.");
      setVersion((value) => value + 1);
    }
  }
  async function archive(row: Collection) {
    const result = await run(() =>
      api<Collection>(base + "/" + row.id + "/archive", {
        revision: row.revision,
        archived: !row.archived,
      }),
    );
    if (result) {
      setEditor(null);
      setNotice(
        row.archived
          ? "Collection restored."
          : "Collection archived. You can restore it from Archived collections.",
      );
      setVersion((value) => value + 1);
    }
  }
  async function clone(row: Collection) {
    const result = await run(() =>
      api<Collection>(base + "/" + row.id + "/clone", {
        title: (row.title + " (copy)").slice(0, 100),
      }),
    );
    if (result) {
      setNotice("Independent copy created.");
      setVersion((value) => value + 1);
    }
  }
  async function exportRow(row: Collection) {
    const result = await run(() =>
      api<object>(base + "/" + row.id + "/export"),
    );
    if (result) saveJsonFile(result, "practice-collection.json");
  }
  async function importFile(file?: File) {
    if (!file) return;
    const row = await run(async () =>
      api<Collection>(base + "/import", await readCollectionFile(file)),
    );
    if (row) {
      setArchived(false);
      setNotice("Collection imported from the current problem bank.");
      setVersion((value) => value + 1);
    }
  }
  return (
    <>
      <div className="title-row">
        <div>
          <span className="eyebrow">MAKE ROOM FOR PRACTICE</span>
          <h1>Your study workspace.</h1>
          <p>Organize problems into collections you can revisit.</p>
        </div>
      </div>
      {error && (
        <div className="error-box" role="alert">
          <span>{error}</span>
          <button
            className="text-button"
            onClick={() => setVersion((value) => value + 1)}
          >
            Refresh
          </button>
        </div>
      )}
      {notice && (
        <p role="status" className="study-notice">
          {notice}
        </p>
      )}
      <div className="study-toolbar">
        <button
          className="primary"
          disabled={busy || !catalog}
          onClick={() => {
            setArchived(false);
            setEditor("new");
          }}
        >
          New collection
        </button>
        <label className="secondary study-file-button">
          Import collection
          <input
            type="file"
            accept="application/json,.json"
            disabled={busy}
            onChange={(event) => {
              void importFile(event.target.files?.[0]);
              event.target.value = "";
            }}
          />
        </label>
        <label className="study-archive-toggle">
          <input
            type="checkbox"
            checked={archived}
            onChange={(event) => {
              setArchived(event.target.checked);
              setEditor(null);
            }}
          />
          Archived collections
        </label>
      </div>
      {editor && catalog && !archived && (
        <CollectionEditor
          key={selected ? selected.id + "/" + selected.revision : "new"}
          collection={selected}
          catalog={catalog}
          busy={busy}
          close={() => setEditor(null)}
          save={(body) => void save(body)}
        />
      )}
      <div className="study-filter-row">
        <label>
          Find a collection
          <input
            type="search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        </label>
        <label>
          Tag
          <select value={tag} onChange={(event) => setTag(event.target.value)}>
            <option value="">All tags</option>
            {tags.map((value) => (
              <option key={value}>{value}</option>
            ))}
          </select>
        </label>
      </div>
      {loading && (
        <p role="status" className="study-notice">
          Loading your collections…
        </p>
      )}
      {!loading && !visible.length && (
        <section className="panel study-empty">
          <h2>
            {collections.length
              ? "No collections match."
              : archived
                ? "No archived collections."
                : "Start with a small set."}
          </h2>
          <p>
            Select a few problems from the bank, save them together, and make
            practice easier to return to.
          </p>
        </section>
      )}
      <div className="study-card-grid">
        {visible.map((row) => (
          <article className="panel study-collection" key={row.id}>
            <div className="study-heading">
              <h2>{row.title}</h2>
              <span className="support-chip">
                {row.item_ids.length} problems
              </span>
            </div>
            {row.description && <p>{row.description}</p>}
            <div className="study-tags">
              {row.tags.map((value) => (
                <span key={value}>{value}</span>
              ))}
            </div>
            <details>
              <summary>Preview problems</summary>
              <ol>
                {row.items.map((item) => (
                  <li key={item.id}>{item.prompt}</li>
                ))}
              </ol>
            </details>
            <div className="study-inline-actions">
              {!row.archived && (
                <button
                  className="text-button"
                  disabled={busy}
                  onClick={() => openQuiz(row.id)}
                >
                  Start self-check
                </button>
              )}
              {!row.archived && (
                <button
                  className="text-button"
                  disabled={busy}
                  onClick={() => setEditor(row.id)}
                >
                  Edit
                </button>
              )}
              <button
                className="text-button"
                disabled={busy}
                onClick={() => void clone(row)}
              >
                Duplicate
              </button>
              <button
                className="text-button"
                disabled={busy}
                onClick={() => void exportRow(row)}
              >
                Export JSON
              </button>
              <button
                className="text-button"
                disabled={busy}
                onClick={() => void archive(row)}
              >
                {row.archived ? "Restore" : "Archive"}
              </button>
            </div>
          </article>
        ))}
      </div>
      <p className="fine-print study-footer">
        Collections are saved on this server under your learner ID. The local
        workspace has no account authentication. Collection imports contain
        problem references, not learner grades.
      </p>
    </>
  );
}
