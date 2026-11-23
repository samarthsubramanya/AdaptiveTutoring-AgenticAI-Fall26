import { useEffect, useState } from "react";
import Icon from "../components/Icon";
import { api } from "../lib/api";
import {
  capabilityQuery,
  libraryRange,
  methodHealthLabel,
} from "../lib/capabilities.mjs";
import { downloadStudyResource } from "../lib/study.mjs";
import type {
  LibraryPage,
  MethodInspection,
  MethodRole,
} from "../lib/capabilityTypes";
import "../styles/capabilities.css";

const SIZE = 12;
type Selection = { id: string; role: MethodRole };

export default function Capabilities() {
  const [query, setQuery] = useState("");
  const [role, setRole] = useState("");
  const [domain, setDomain] = useState("");
  const [status, setStatus] = useState("");
  const [offset, setOffset] = useState(0);
  const [version, setVersion] = useState(0);
  const [page, setPage] = useState<LibraryPage | null>(null);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState<Selection | null>(null);
  const [inspection, setInspection] = useState<MethodInspection | null>(null);
  const [detailError, setDetailError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    setBusy(true);
    setError("");
    const timer = window.setTimeout(() => {
      const parameters = capabilityQuery({
        query,
        role,
        domain,
        status,
        offset,
        limit: SIZE,
      });
      api<LibraryPage>(
        `/capabilities/library?${parameters}`,
        undefined,
        controller.signal,
      )
        .then((value) => {
          if (!controller.signal.aborted) setPage(value);
        })
        .catch((reason) => {
          if (!controller.signal.aborted)
            setError(
              reason instanceof Error
                ? reason.message
                : "The library could not be loaded.",
            );
        })
        .finally(() => {
          if (!controller.signal.aborted) setBusy(false);
        });
    }, 200);
    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [query, role, domain, status, offset, version]);

  useEffect(() => {
    setInspection(null);
    setDetailError("");
    if (!selected) return;
    const controller = new AbortController();
    const parameters = new URLSearchParams({
      identifier: selected.id,
      role: selected.role,
    });
    api<MethodInspection>(
      `/capabilities/inspect?${parameters}`,
      undefined,
      controller.signal,
    )
      .then((value) => {
        if (!controller.signal.aborted) setInspection(value);
      })
      .catch((reason) => {
        if (!controller.signal.aborted)
          setDetailError(
            reason instanceof Error
              ? reason.message
              : "The method could not be checked.",
          );
      });
    return () => controller.abort();
  }, [selected, version]);

  const range = libraryRange(page?.total ?? 0, offset, SIZE);
  const method = inspection?.method;
  async function download() {
    try {
      await downloadStudyResource(
        "/capabilities/audit.csv",
        "skill-library-audit.csv",
      );
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "The report could not be downloaded.",
      );
    }
  }

  return (
    <div className="cap-library">
      <div className="title-row">
        <div>
          <div className="eyebrow">METHODS BEHIND THE WORK</div>
          <h1>The skill library.</h1>
          <p>
            Explore task methods and planning guides. Library checks do not
            measure learner mastery.
          </p>
        </div>
        <button
          className="secondary"
          onClick={() => setVersion((v) => v + 1)}
          disabled={busy}
        >
          Refresh checks
        </button>
      </div>
      <div className="cap-stats" aria-label="Library summary">
        <div>
          <strong>{page?.audit.checked ?? "—"}</strong>
          <span>Methods checked</span>
        </div>
        <div>
          <strong>{page?.audit.valid ?? "—"}</strong>
          <span>Valid documents</span>
        </div>
        <div>
          <strong>
            {page ? page.audit.errors + page.audit.warnings : "—"}
          </strong>
          <span>Issues to review</span>
        </div>
      </div>
      <div className="cap-controls">
        <label>
          Find a method
          <input
            value={query}
            maxLength={200}
            onChange={(e) => {
              setQuery(e.target.value);
              setOffset(0);
            }}
            placeholder="Search names and descriptions"
          />
        </label>
        <label>
          Purpose
          <select
            value={role}
            onChange={(e) => {
              setRole(e.target.value);
              setOffset(0);
            }}
          >
            <option value="">All purposes</option>
            <option value="worker">Task methods</option>
            <option value="supervisor">Planning guides</option>
          </select>
        </label>
        <label>
          Subject
          <select
            value={domain}
            onChange={(e) => {
              setDomain(e.target.value);
              setOffset(0);
            }}
          >
            <option value="">All subjects</option>
            {page?.domains.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Checks
          <select
            value={status}
            onChange={(e) => {
              setStatus(e.target.value);
              setOffset(0);
            }}
          >
            <option value="">All results</option>
            <option value="ok">Checks passed</option>
            <option value="warning">Review</option>
            <option value="error">Needs attention</option>
          </select>
        </label>
      </div>
      {error && (
        <p className="cap-notice" role="alert">
          {error}
        </p>
      )}
      {page && !page.audit.complete && (
        <p className="cap-notice">
          The check reached its limit. Some methods have not been checked.
        </p>
      )}
      <div aria-live="polite" className="quiet">
        {busy
          ? "Checking the library…"
          : `${range.first}–${range.last} of ${page?.total ?? 0} matching methods`}
      </div>
      <div className="cap-grid" aria-busy={busy}>
        {page?.items.map((item) => (
          <button
            className="cap-method"
            key={`${item.role}:${item.id}`}
            onClick={() => setSelected({ id: item.id, role: item.role })}
          >
            <span className={`cap-health cap-${item.status}`}>
              {methodHealthLabel(item.status)}
            </span>
            <h2>{item.name.replaceAll("-", " ")}</h2>
            <p>
              {item.description || "This method needs a readable description."}
            </p>
            <span className="quiet">
              {item.domain} ·{" "}
              {item.role === "worker" ? "Task method" : "Planning guide"}
            </span>
          </button>
        ))}
      </div>
      {!busy && page?.total === 0 && (
        <p>No methods match these filters. Try a broader search.</p>
      )}
      <div className="cap-pagination">
        <button
          className="secondary"
          disabled={busy || !range.previous}
          onClick={() => setOffset(Math.max(0, offset - SIZE))}
        >
          Previous
        </button>
        <button
          className="secondary"
          disabled={busy || !range.next}
          onClick={() => setOffset(offset + SIZE)}
        >
          Next
        </button>
        <button className="secondary" onClick={() => void download()}>
          <Icon name="Download" size={15} /> Download check report
        </button>
      </div>
      {selected && (
        <section className="cap-inspection" aria-label="Selected method">
          <button className="secondary" onClick={() => setSelected(null)}>
            Close details
          </button>
          <h2>{method?.name.replaceAll("-", " ") || selected.id}</h2>
          {detailError && <p role="alert">{detailError}</p>}
          {!inspection && !detailError && (
            <p role="status">Checking this method…</p>
          )}
          {inspection && !inspection.found && (
            <p>
              This method is no longer in the checked library. Refresh to update
              the list.
            </p>
          )}
          {method && (
            <>
              <p>{method.description}</p>
              <code>{method.id}</code>
              <p>
                {method.instruction_characters.toLocaleString()} instruction
                characters · {methodHealthLabel(method.status)}
              </p>
              {method.issues.map((issue, i) => (
                <p className="cap-notice" key={`${issue.code}:${i}`}>
                  {issue.message}
                </p>
              ))}
              <h3>Related methods</h3>
              {inspection?.related.length ? (
                <ul>
                  {inspection.related.map((item) => (
                    <li key={item.id}>
                      {item.name.replaceAll("-", " ")} —{" "}
                      {item.available ? "Available" : "Unavailable"}
                    </li>
                  ))}
                </ul>
              ) : (
                <p>No related methods are declared.</p>
              )}
              <h3>Referenced by</h3>
              <p>
                {inspection?.referenced_by.join(", ") ||
                  "No other checked methods."}
              </p>
              <p className="quiet">
                Browsing a method does not run it or change task permissions.
              </p>
            </>
          )}
        </section>
      )}
    </div>
  );
}
