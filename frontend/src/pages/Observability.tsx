import { useEffect, useState } from "react";
import { api } from "../lib/api";
import type { RequestRecord } from "../lib/types";
import Icon from "../components/Icon";

type Timing = Record<string, string | number | null>;
type RequestSummary = {
  request_id: string;
  query: string;
  status: string;
  activity: string;
  task_count: number;
  active_tasks: number;
  waiting_tasks: number;
  completed_tasks: number;
  failed_tasks: number;
  timing: Timing;
};
type Task = {
  task_id: string;
  description: string | null;
  status: string;
  skills: string[];
  current_tool: string | null;
  queue_seconds: number | null;
  execution_seconds: number | null;
  worker: Record<string, unknown>;
};
type Projection = RequestSummary & {
  supervisor: Record<string, unknown>;
  tasks: Task[];
  metrics: {
    llm_calls: number;
    tool_calls: number;
    tool_failures: number;
    llm_failures: number;
  };
  errors: Record<string, unknown>[];
};
type Event = {
  timestamp: string;
  component: string;
  event: string;
  task_id: string | null;
  [key: string]: unknown;
};
const duration = (value: string | number | null | undefined) =>
  typeof value === "number" ? `${value.toFixed(2)}s` : "—";
const json = (value: unknown) => JSON.stringify(value, null, 2);

export default function Observability({
  initialId = "",
}: {
  initialId?: string;
}) {
  const [requests, setRequests] = useState<RequestSummary[]>([]);
  const [selected, setSelected] = useState(initialId);
  const [detail, setDetail] = useState<Projection | null>(null);
  const [record, setRecord] = useState<RequestRecord | null>(null);
  const [events, setEvents] = useState<Event[]>([]);
  const [live, setLive] = useState(true);
  const [refresh, setRefresh] = useState(0);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState("");
  const [updated, setUpdated] = useState("");
  const [task, setTask] = useState("");
  const [component, setComponent] = useState("");
  const [search, setSearch] = useState("");
  useEffect(() => {
    const c = new AbortController();
    let timer: number | undefined;
    let failures = 0;
    async function load() {
      try {
        const rows = await api<RequestSummary[]>(
          "/dashboard/requests",
          undefined,
          c.signal,
        );
        if (c.signal.aborted) return;
        setRequests(rows);
        if (!selected && rows.length) setSelected(rows[0].request_id);
        if (selected) {
          const id = encodeURIComponent(selected);
          const [projection, trace, request] = await Promise.all([
            api<Projection>(`/dashboard/requests/${id}`, undefined, c.signal),
            api<Event[]>(
              `/dashboard/requests/${id}/events`,
              undefined,
              c.signal,
            ),
            api<RequestRecord>(`/requests/${id}`, undefined, c.signal),
          ]);
          if (c.signal.aborted) return;
          setRecord(request);
          setDetail(projection);
          setEvents(trace);
        }
        failures = 0;
        setError("");
        setUpdated(new Date().toLocaleTimeString());
      } catch (e) {
        if (!c.signal.aborted) {
          failures++;
          setError((e as Error).message);
        }
      } finally {
        if (!c.signal.aborted) {
          setLoaded(true);
          if (live)
            timer = window.setTimeout(
              load,
              Math.min(30000, 2500 * 2 ** failures),
            );
        }
      }
    }
    void load();
    return () => {
      c.abort();
      window.clearTimeout(timer);
    };
  }, [selected, live, refresh]);
  function choose(id: string) {
    setSelected(id);
    setRecord(null);
    setDetail(null);
    setEvents([]);
    setTask("");
    setComponent("");
    setSearch("");
  }
  function taskTrace(taskId: string) {
    const trace = events.filter((event) => event.task_id === taskId);
    const delegated = trace.find((event) => event.event === "task_delegated");
    return {
      domains: Array.isArray(delegated?.domains)
        ? delegated.domains
            .filter((value): value is string => typeof value === "string")
            .join(", ")
        : "—",
      skills:
        Array.from(
          new Set(
            trace
              .filter(
                (event) =>
                  event.event === "skill_loaded" &&
                  typeof event.skill_id === "string",
              )
              .map((event) => String(event.skill_id)),
          ),
        ).join(", ") || "—",
    };
  }
  function download() {
    const url = URL.createObjectURL(
      new Blob([json({ request: record, projection: detail, events })], {
        type: "application/json",
      }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = `kernel-trace-${selected}.json`;
    a.click();
    URL.revokeObjectURL(url);
  }
  const current = requests.find((r) => r.request_id === selected);
  const visible = events.filter(
    (e) =>
      (!task || e.task_id === task) &&
      (!component || e.component === component) &&
      (!search || json(e).toLowerCase().includes(search.toLowerCase())),
  );
  const shown = visible.slice(-300).reverse();
  return (
    <>
      <div className="title-row">
        <div>
          <div className="eyebrow">SEE HOW THE WORK HAPPENS</div>
          <h1>Observability.</h1>
          <p>
            Follow each request from planning to tools to the final response.
          </p>
        </div>
        <span className="verification-badge">
          <Icon name="ChartColumn" size={16} /> Runtime traces
        </span>
      </div>
      <section
        className="panel obs-controls"
        aria-label="Observability controls"
      >
        <label>
          Request
          <select
            value={selected}
            onChange={(e) => choose(e.target.value)}
            disabled={!requests.length}
          >
            <option value="">
              {requests.length
                ? "Select a request"
                : error
                  ? "Requests unavailable"
                  : loaded
                    ? "No requests yet"
                    : "Loading requests…"}
            </option>
            {requests.map((r) => (
              <option key={r.request_id} value={r.request_id}>
                {r.query.slice(0, 100)} ·{" "}
                {r.request_id === selected && record ? record.status : r.status}{" "}
                · {r.request_id.slice(0, 8)}
              </option>
            ))}
          </select>
        </label>
        <button className="text-button" onClick={() => setLive(!live)}>
          {live ? "Pause live updates" : "Resume live updates"}
        </button>
        <button
          className="text-button"
          onClick={() => setRefresh((n) => n + 1)}
        >
          <Icon name="RotateCcw" size={16} />
          Refresh
        </button>
        <span className="quiet" role="status">
          {error
            ? updated
              ? `Last updated ${updated} · connection unavailable`
              : "Connection unavailable"
            : updated
              ? `Updated ${updated}${live ? " · live" : " · paused"}`
              : "Loading requests…"}
        </span>
      </section>
      {error && (
        <div className="error-box" role="alert">
          {error}{" "}
          {updated
            ? "Last successful data remains visible; refresh to retry."
            : "No snapshot has been loaded; refresh to retry."}
        </div>
      )}
      {loaded && !error && !requests.length && (
        <section className="panel obs-empty">
          <Icon name="Compass" size={36} />
          <h2>Your next request starts the story.</h2>
          <p>
            Run a question in Chat, then return here to inspect its execution.
          </p>
          <a className="primary" href="#/chat">
            Open Chat <Icon name="ArrowRight" size={16} />
          </a>
        </section>
      )}
      <p className="fine-print">
        Shows requests retained by the current API process. Restarting the API
        clears this live request list. Historical execution traces remain
        available to offline learning through the existing backend.
      </p>
      {current && (
        <section className="panel obs-request">
          <div className="panel-label">
            <span>SELECTED REQUEST</span>
            <span>{record?.status || current.status}</span>
          </div>
          <h2>{current.query}</h2>
          <p>
            {record && record.status !== detail?.status
              ? `API state: ${record.status}. Last trace state: ${detail?.status || current.status}.`
              : current.activity}
          </p>
          {record?.error && (
            <div className="error-box" role="alert">
              {record.error}
            </div>
          )}
          <code>{selected}</code>
        </section>
      )}
      {selected && !detail && !error && (
        <p role="status">Loading request details…</p>
      )}
      {detail && (
        <>
          <div className="obs-metrics">
            {[
              ["Tasks", detail.task_count],
              ["Running", detail.active_tasks],
              ["Waiting", detail.waiting_tasks],
              ["Completed", detail.completed_tasks],
              ["Failed", detail.failed_tasks],
              ["LLM calls", detail.metrics.llm_calls],
              ["Tool calls", detail.metrics.tool_calls],
              ["Tool failures", detail.metrics.tool_failures],
              ["LLM failures", detail.metrics.llm_failures],
              ["Queue", duration(detail.timing.queue_seconds)],
              ["Execution", duration(detail.timing.execution_seconds)],
              ["Total", duration(detail.timing.total_seconds)],
            ].map(([label, value]) => (
              <div className="panel obs-metric" key={label}>
                <span>{label}</span>
                <strong>{value}</strong>
              </div>
            ))}
          </div>
          <section className="panel obs-section">
            <div className="section-heading">
              <h2>Supervisor</h2>
              <span className="quiet">{String(detail.supervisor.status)}</span>
            </div>
            <p>
              Duration:{" "}
              {duration(detail.supervisor.duration_seconds as number | null)}
            </p>
            <details>
              <summary>Lifecycle details</summary>
              <pre>
                {json({ supervisor: detail.supervisor, timing: detail.timing })}
              </pre>
            </details>
          </section>
          <section className="panel obs-section">
            <div className="section-heading">
              <h2>Tasks & workers</h2>
              <span>{detail.tasks.length} tasks</span>
            </div>
            {!detail.tasks.length && (
              <p>
                No delegated tasks yet. The Supervisor may still be planning.
              </p>
            )}
            {detail.tasks.map((t) => (
              <article className="obs-task" key={t.task_id}>
                <div className="panel-label">
                  <code>{t.task_id}</code>
                  <strong>{t.status}</strong>
                </div>
                <h3>{t.description || "Task"}</h3>
                <p>
                  Initially assigned domains: {taskTrace(t.task_id).domains}
                </p>
                <p>
                  Loaded methodologies (retained trace):{" "}
                  {taskTrace(t.task_id).skills}
                </p>
                <p>
                  Worker: {String(t.worker.status || "—")} · LLM calls:{" "}
                  {String(t.worker.llm_calls ?? "—")} · Tool calls:{" "}
                  {String(t.worker.tool_calls ?? "—")}
                </p>
                <p>Current tool: {t.current_tool || "—"}</p>
                <p className="quiet">
                  Queue: {duration(t.queue_seconds)} · Execution:{" "}
                  {duration(t.execution_seconds)}
                </p>
                <button
                  className="text-button"
                  onClick={() => {
                    setTask(t.task_id);
                    document
                      .getElementById("runtime-timeline")
                      ?.scrollIntoView({ behavior: "smooth" });
                  }}
                >
                  Inspect task events <Icon name="ArrowRight" size={15} />
                </button>
                <details>
                  <summary>Worker details</summary>
                  <pre>{json(t.worker)}</pre>
                </details>
              </article>
            ))}
          </section>
          <section className="panel obs-section">
            <h2>Errors & failures</h2>
            {!detail.errors.length ? (
              <p>No errors recorded for this request.</p>
            ) : (
              detail.errors.map((e, i) => (
                <details key={i}>
                  <summary>
                    {String(e.component)} · {String(e.event)}
                  </summary>
                  <pre>{json(e)}</pre>
                </details>
              ))
            )}
          </section>
          <section className="panel obs-section" id="runtime-timeline">
            <div className="section-heading">
              <h2>Event timeline</h2>
              <button className="text-button" onClick={download}>
                <Icon name="Download" size={16} /> Export trace JSON
              </button>
            </div>
            <div className="obs-filters">
              <label>
                Task
                <select value={task} onChange={(e) => setTask(e.target.value)}>
                  <option value="">All tasks</option>
                  {detail.tasks.map((t) => (
                    <option key={t.task_id} value={t.task_id}>
                      {t.task_id}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Component
                <select
                  value={component}
                  onChange={(e) => setComponent(e.target.value)}
                >
                  <option value="">All components</option>
                  {Array.from(new Set(events.map((e) => e.component)))
                    .sort()
                    .map((c) => (
                      <option key={c}>{c}</option>
                    ))}
                </select>
              </label>
              <label>
                Search events
                <input
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Tool name, event or payload"
                />
              </label>
            </div>
            <p className="fine-print">
              {visible.length} matching / {events.length} retained events.
              Newest first; displaying up to 300. Export includes the full
              retained request trace.
            </p>
            {!shown.length && <p>No matching events.</p>}
            {shown.map((e, i) => (
              <details
                className="obs-event"
                key={`${e.timestamp}-${e.event}-${i}`}
              >
                <summary>
                  <time>{new Date(e.timestamp).toLocaleTimeString()}</time>
                  <strong>{e.event}</strong>
                  <span>{e.component}</span>
                  {e.task_id && <code>{e.task_id}</code>}
                </summary>
                <pre>{json(e)}</pre>
              </details>
            ))}
          </section>
        </>
      )}
    </>
  );
}
