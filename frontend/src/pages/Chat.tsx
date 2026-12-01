import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import Icon from "../components/Icon";
import { api } from "../lib/api";
import { answerText } from "../lib/content.mjs";
import { useSnapshot } from "../hooks/useSnapshot";
import type { Activity, RequestRecord } from "../lib/types";
const terminal = new Set(["completed", "failed", "cancelled"]);
function resultText(result: RequestRecord["result"]) {
  if (!result) return "The request completed without a response payload.";
  for (const field of ["content", "answer", "response", "message", "output"])
    if (typeof result[field] === "string") return result[field] as string;
  return JSON.stringify(result, null, 2);
}
export default function Chat({
  requestId,
  onSubmitted,
}: {
  requestId: string;
  onSubmitted: (id: string) => void;
}) {
  const [query, setQuery] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [paused, setPaused] = useState(false);
  const [raw, setRaw] = useState(false);
  const [done, setDone] = useState(false);
  const latch = useRef(false);
  const submitController = useRef<AbortController | null>(null);
  const path = requestId ? `/requests/${encodeURIComponent(requestId)}` : null;
  const record = useSnapshot<RequestRecord>(path, paused || done ? 0 : 1800);
  const activity = useSnapshot<Activity>(
    requestId && !done ? `${path}/activity` : null,
    paused ? 0 : 1800,
  );
  useEffect(() => {
    setDone(false);
    setPaused(false);
    setRaw(false);
    setError("");
  }, [requestId]);
  useEffect(() => {
    if (record.data) setDone(terminal.has(record.data.status));
  }, [record.data]);
  useEffect(() => {
    if (!requestId || done || paused) return;
    const timeout = window.setTimeout(() => setPaused(true), 15 * 60_000);
    return () => window.clearTimeout(timeout);
  }, [requestId, done, paused]);
  useEffect(() => () => submitController.current?.abort(), []);
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (latch.current || !query.trim()) return;
    latch.current = true;
    setSubmitting(true);
    setError("");
    const c = new AbortController();
    submitController.current = c;
    try {
      const next = await api<RequestRecord>(
        "/requests",
        { query: query.trim() },
        c.signal,
      );
      if (!c.signal.aborted) {
        setQuery("");
        onSubmitted(next.request_id);
      }
    } catch (e) {
      if (!c.signal.aborted)
        setError(
          `${(e as Error).message} If submission was interrupted, check Recent requests before retrying.`,
        );
    } finally {
      latch.current = false;
      if (!c.signal.aborted) setSubmitting(false);
    }
  }
  return (
    <>
      <div className="title-row">
        <div>
          <div className="eyebrow">A PLACE FOR GOOD QUESTIONS</div>
          <h1>Your agent workspace.</h1>
          <p>Ask, explore, and follow the work as it unfolds.</p>
        </div>
        <span className="verification-badge">
          <Icon name="Compass" size={16} /> Supervisor & specialist workers
        </span>
      </div>
      {!requestId && (
        <section className="research-hero">
          <div className="research-orbit" aria-hidden="true">
            <Icon name="Compass" size={92} />
          </div>
          <span className="eyebrow">WHAT WOULD YOU LIKE TO UNDERSTAND?</span>
          <h2>
            Good questions
            <br />
            <em>open new doors.</em>
          </h2>
          <p>
            Your request is planned, delegated, and brought together by
            KernelAI.
          </p>
          <div className="chat-suggestions">
            {[
              "Search the web for the official Python documentation and summarize what it covers.",
              "Explain conditional probability with a simple everyday example.",
            ].map((p) => (
              <button
                key={p}
                className="suggestion-card"
                onClick={() => {
                  setQuery(p);
                  document.getElementById("chat-question")?.focus();
                }}
              >
                {p}
                <Icon name="ArrowUpRight" size={17} />
              </button>
            ))}
          </div>
        </section>
      )}
      {requestId && (
        <>
          <section className="panel chat-request">
            <div className="panel-label">
              <span>YOUR REQUEST</span>
              <span>{record.data?.status || "Loading"}</span>
            </div>
            <h2>{record.data?.query || "Loading request…"}</h2>
            <code>{requestId}</code>
            <a
              className="text-button"
              href={`#/observability/${encodeURIComponent(requestId)}`}
            >
              Inspect execution <Icon name="ArrowUpRight" size={16} />
            </a>
          </section>
          {(record.error || activity.error) && (
            <div className="error-box" role="alert">
              {record.error || activity.error}
              <button
                className="text-button"
                onClick={() => {
                  record.refresh();
                  activity.refresh();
                }}
              >
                Retry connection
              </button>
            </div>
          )}
          {record.data && (
            <section
              className="panel chat-response"
              aria-label="Agent response"
            >
              {!terminal.has(record.data.status) && (
                <>
                  <div className="chat-progress">
                    <Icon
                      name="LoaderCircle"
                      size={20}
                      className={paused ? "" : "spin"}
                    />
                    <h2>
                      {paused
                        ? "Updates paused"
                        : activity.data?.activity || "Working on your request…"}
                    </h2>
                  </div>
                  <p>
                    {activity.data?.completed_tasks || 0} completed ·{" "}
                    {activity.data?.active_tasks || 0} running ·{" "}
                    {activity.data?.waiting_tasks || 0} waiting ·{" "}
                    {activity.data?.failed_tasks || 0} failed
                  </p>
                  <button
                    className="text-button"
                    onClick={() => setPaused(!paused)}
                  >
                    {paused ? "Resume updates" : "Pause updates"}
                  </button>
                  <p className="fine-print">
                    Pausing updates does not stop execution. You can start
                    another request while this one runs.
                  </p>
                </>
              )}
              {record.data.status === "failed" && (
                <div className="error-box" role="alert">
                  {record.data.error || "Request failed."}
                </div>
              )}
              {record.data.status === "cancelled" && (
                <p role="status">This request was cancelled.</p>
              )}
              {record.data.status === "completed" && (
                <>
                  <div className="panel-label">
                    <span>THE RESPONSE</span>
                    <Icon name="CheckCheck" size={18} />
                  </div>
                  <div className="markdown-answer">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                      {answerText(resultText(record.data.result)) ||
                        "The response contains no displayable text. Inspect the raw result below."}
                    </ReactMarkdown>
                  </div>
                  <button className="text-button" onClick={() => setRaw(!raw)}>
                    {raw ? "Hide" : "Show"} raw result
                  </button>
                  {raw && (
                    <pre className="raw-result">
                      {JSON.stringify(record.data.result, null, 2)}
                    </pre>
                  )}
                </>
              )}
              {!!activity.data?.tasks.length && (
                <details open={!done}>
                  <summary>Tasks · {activity.data.tasks.length}</summary>
                  <div className="chat-task-list">
                    {activity.data.tasks.map((t) => (
                      <article key={t.task_id}>
                        <strong>{t.description || t.task_id}</strong>
                        <span>{t.status}</span>
                        <p>
                          {t.skills?.join(", ")}
                          {t.current_tool ? ` · ${t.current_tool}` : ""}
                        </p>
                      </article>
                    ))}
                  </div>
                </details>
              )}
            </section>
          )}
        </>
      )}
      <section className="panel chat-compose">
        <form onSubmit={submit}>
          <label htmlFor="chat-question">
            {requestId ? "Start another request" : "Your question"}
          </label>
          <textarea
            id="chat-question"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="What would you like to explore?"
            rows={3}
            maxLength={10000}
            disabled={submitting}
          />
          <div className="research-compose-footer">
            <span className="quiet">
              Independent requests · credentials stay on the server
            </span>
            <button className="primary" disabled={submitting || !query.trim()}>
              {submitting ? "Submitting…" : "Send request"}
              <Icon name="ArrowRight" size={16} />
            </button>
          </div>
        </form>
        {error && (
          <div className="error-box" role="alert">
            {error}
          </div>
        )}
      </section>
    </>
  );
}
