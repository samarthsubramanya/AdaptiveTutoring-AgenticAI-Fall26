import { useRef, useState } from "react";
import Icon from "../components/Icon";
import { useSnapshot } from "../hooks/useSnapshot";
type Metric = {
  name: string;
  mean: number | null;
  median: number | null;
  minimum: number | null;
  maximum: number | null;
  sample_count: number | null;
};
type Evaluation = {
  evaluation_id: string;
  plane: string | null;
  execution_count: number | null;
  policy_name: string | null;
  version_id: string | null;
  aggregate_metrics: Metric[];
};
type Policy = {
  policy_name: string;
  learning_mode: string;
  current: { source: string; version_id: string | null };
  version_count: number;
  candidate_count: number;
  latest_version_id: string | null;
  latest_candidate_id: string | null;
  latest_release_id: string | null;
};
type Dashboard = {
  enabled: boolean;
  production_execution_count: number;
  summary: {
    evaluation_count: number;
    policy_count: number;
    candidate_count: number;
    release_count: number;
  };
  policies: Policy[];
  latest_evaluation: Evaluation | null;
  evaluation_history: Evaluation[];
};
const human = (s: string) =>
  s.replaceAll("_", " ").replace(/\b\w/g, (c) => c.toUpperCase());
const number = (v: unknown) =>
  typeof v === "number" && Number.isFinite(v)
    ? new Intl.NumberFormat(undefined, { maximumFractionDigits: 3 }).format(v)
    : "—";
const higher = new Set([
  "completion",
  "task_fulfillment",
  "requirement_coverage",
  "supported_claim_rate",
  "sufficiency_stopping",
  "policy_compliance",
]);
const lower = new Set([
  "contradicted_claim_rate",
  "unverifiable_claim_rate",
  "scope_overreach",
  "tool_calls",
  "llm_calls",
  "latency_seconds",
  "exact_duplicate_calls",
  "unchanged_retries",
  "policy_violations",
]);
const direction = (s: string) =>
  higher.has(s)
    ? "Higher is generally better."
    : lower.has(s)
      ? "Lower is generally better."
      : "Direction depends on the metric.";
function download(name: string, text: string, type = "application/json") {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function MetricTable({ metrics }: { metrics: Metric[] }) {
  return (
    <div className="table-scroll">
      <table className="learning-table">
        <thead>
          <tr>
            {[
              "Metric",
              "Mean",
              "Median",
              "Min",
              "Max",
              "Samples",
              "Direction",
            ].map((h) => (
              <th key={h}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {metrics.map((m) => (
            <tr key={m.name}>
              <th scope="row">{human(m.name)}</th>
              <td>{number(m.mean)}</td>
              <td>{number(m.median)}</td>
              <td>{number(m.minimum)}</td>
              <td>{number(m.maximum)}</td>
              <td>{number(m.sample_count)}</td>
              <td>{direction(m.name)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
function HistoryChart({
  points,
  metric,
}: {
  points: { evaluation: Evaluation; metric: Metric }[];
  metric: string;
}) {
  const svg = useRef<SVGSVGElement>(null);
  const [error, setError] = useState("");
  const means = points.map((p) => p.metric.mean as number),
    low = Math.min(0, ...means),
    max = Math.max(...means, low + 1e-6),
    high = max + (max - low) * 0.12;
  const x = (i: number) =>
      points.length === 1 ? 500 : 70 + (i * 860) / (points.length - 1),
    y = (v: number) => 210 - ((v - low) / (high - low)) * 180;
  async function png() {
    if (!svg.current) return;
    setError("");
    const url = URL.createObjectURL(
      new Blob([new XMLSerializer().serializeToString(svg.current)], {
        type: "image/svg+xml",
      }),
    );
    try {
      const image = new Image();
      image.src = url;
      await image.decode();
      const canvas = document.createElement("canvas");
      canvas.width = 2000;
      canvas.height = 560;
      const ctx = canvas.getContext("2d");
      if (!ctx) throw Error("Chart export unavailable.");
      ctx.fillStyle = "#fff";
      ctx.fillRect(0, 0, 2000, 560);
      ctx.drawImage(image, 0, 0, 2000, 560);
      const a = document.createElement("a");
      a.href = canvas.toDataURL("image/png");
      a.download = `kernel-${metric}-history.png`;
      a.click();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      URL.revokeObjectURL(url);
    }
  }
  return (
    <>
      <div className="learning-chart">
        <svg
          ref={svg}
          xmlns="http://www.w3.org/2000/svg"
          viewBox="0 0 1000 280"
          role="img"
          aria-label={`${human(metric)} means over ${points.length} evaluations`}
        >
          <rect width="1000" height="280" fill="#fff" />
          {Array.from({ length: 5 }, (_, i) => {
            const value = low + ((high - low) * i) / 4;
            return (
              <g key={i}>
                <line
                  x1="70"
                  x2="930"
                  y1={y(value)}
                  y2={y(value)}
                  stroke="#e5eae3"
                />
                <text
                  x="58"
                  y={y(value) + 4}
                  fontSize="12"
                  textAnchor="end"
                  fill="#66756a"
                >
                  {number(value)}
                </text>
              </g>
            );
          })}
          <polyline
            points={points
              .map((p, i) => `${x(i)},${y(p.metric.mean as number)}`)
              .join(" ")}
            fill="none"
            stroke="#2c6c4d"
            strokeWidth="3"
          />
          {points.map((p, i) => (
            <g key={p.evaluation.evaluation_id}>
              <circle
                cx={x(i)}
                cy={y(p.metric.mean as number)}
                r="5"
                fill="#2c6c4d"
              >
                <title>
                  {p.evaluation.version_id || p.evaluation.evaluation_id}:{" "}
                  {number(p.metric.mean)}
                </title>
              </circle>
              {(points.length <= 8 || i === 0 || i === points.length - 1) && (
                <text
                  x={x(i)}
                  y="238"
                  textAnchor="middle"
                  fill="#66756a"
                  fontSize="11"
                >
                  Run {i + 1}
                </text>
              )}
            </g>
          ))}
          <text
            x="500"
            y="266"
            textAnchor="middle"
            fontSize="12"
            fill="#66756a"
          >
            Evaluation run (oldest → newest)
          </text>
        </svg>
      </div>
      <div className="learning-chart-actions">
        <button className="text-button" onClick={() => void png()}>
          <Icon name="Download" size={15} />
          Download chart PNG
        </button>
        <button
          className="text-button"
          onClick={() =>
            download(
              `${metric}-history.csv`,
              [
                "evaluation,version,mean",
                ...points.map((p) =>
                  [
                    p.evaluation.evaluation_id,
                    p.evaluation.version_id || "",
                    p.metric.mean,
                  ]
                    .map((v) => JSON.stringify(v))
                    .join(","),
                ),
              ].join("\n"),
              "text/csv",
            )
          }
        >
          Download chart data
        </button>
      </div>
      {error && <p role="alert">{error}</p>}
      <details>
        <summary>Show chart data and evaluation labels</summary>
        <div className="table-scroll">
          <table className="learning-table">
            <thead>
              <tr>
                <th>Run</th>
                <th>Evaluation</th>
                <th>Version</th>
                <th>Mean</th>
              </tr>
            </thead>
            <tbody>
              {points.map((p, i) => (
                <tr key={p.evaluation.evaluation_id}>
                  <td>{i + 1}</td>
                  <td>{p.evaluation.evaluation_id}</td>
                  <td>{p.evaluation.version_id || "—"}</td>
                  <td>{number(p.metric.mean)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </>
  );
}
export default function Learning() {
  const snapshot = useSnapshot<Dashboard>("/dashboard/learning"),
    data = snapshot.data;
  const [policy, setPolicy] = useState("all"),
    [metric, setMetric] = useState("task_fulfillment");
  const history =
    data?.evaluation_history.filter(
      (e) => policy === "all" || e.policy_name === policy,
    ) || [];
  const policies = Array.from(
    new Set(
      data?.evaluation_history
        .map((e) => e.policy_name)
        .filter((p): p is string => !!p) || [],
    ),
  ).sort();
  const metrics = Array.from(
      new Set(history.flatMap((e) => e.aggregate_metrics.map((m) => m.name))),
    ),
    active = metrics.includes(metric) ? metric : metrics[0] || "";
  const points = history.flatMap((e) => {
    const m = e.aggregate_metrics.find((m) => m.name === active);
    return m && typeof m.mean === "number" && Number.isFinite(m.mean)
      ? [{ evaluation: e, metric: m }]
      : [];
  });
  const latest = points.at(-1)?.metric;
  return (
    <>
      <div className="title-row">
        <div>
          <div className="eyebrow">LEARN FROM THE WORK</div>
          <h1>Offline Learning.</h1>
          <p>
            Historical evaluations, policy versions, and the evidence behind
            them.
          </p>
        </div>
        <span className="verification-badge">
          <Icon name="ShieldCheck" size={16} />
          Read-only dashboard
        </span>
      </div>
      <div className="learning-toolbar">
        <p className="quiet">
          {snapshot.error
            ? snapshot.updated
              ? `Last snapshot ${snapshot.updated} · connection unavailable`
              : "Learning state unavailable"
            : snapshot.updated
              ? `Snapshot updated ${snapshot.updated}`
              : "Loading persisted learning state…"}
        </p>
        <button className="text-button" onClick={snapshot.refresh}>
          <Icon name="RotateCcw" size={16} />
          Refresh snapshot
        </button>
        {data && (
          <button
            className="text-button"
            onClick={() =>
              download(
                "kernel-learning-snapshot.json",
                JSON.stringify(data, null, 2),
              )
            }
          >
            <Icon name="Download" size={16} />
            Export snapshot
          </button>
        )}
      </div>
      {snapshot.error && (
        <div className="error-box" role="alert">
          {snapshot.error} Refresh to retry.
        </div>
      )}
      {data && (
        <>
          <div className="obs-metrics learning-summary">
            {[
              ["Status", data.enabled ? "Enabled" : "Disabled"],
              ["Production executions", data.production_execution_count],
              ["Evaluations", data.summary.evaluation_count],
              ["Candidates", data.summary.candidate_count],
              ["Releases", data.summary.release_count],
            ].map(([label, value]) => (
              <div className="panel obs-metric" key={label}>
                <span>{label}</span>
                <strong>{value}</strong>
              </div>
            ))}
          </div>
          <section className="panel obs-section">
            <div className="section-heading">
              <h2>Policy State</h2>
              <span>{data.summary.policy_count} policies</span>
            </div>
            <div className="policy-grid">
              {data.policies.map((p) => (
                <article className="policy-card" key={p.policy_name}>
                  <div className="panel-label">
                    <span>{human(p.policy_name)}</span>
                    <span className={`policy-mode ${p.learning_mode}`}>
                      {human(p.learning_mode)}
                    </span>
                  </div>
                  <h3>{p.current.version_id || "Unversioned production"}</h3>
                  <p>
                    {p.version_count} versions · {p.candidate_count} candidates
                  </p>
                  <dl>
                    <dt>Latest version</dt>
                    <dd>{p.latest_version_id || "—"}</dd>
                    <dt>Latest candidate</dt>
                    <dd>{p.latest_candidate_id || "—"}</dd>
                    <dt>Latest release</dt>
                    <dd>{p.latest_release_id || "—"}</dd>
                  </dl>
                </article>
              ))}
            </div>
            {!data.policies.length && <p>No policies configured.</p>}
            <p className="fine-print">
              Viewing this page does not evaluate traces, create candidates, or
              release policies.
            </p>
          </section>
          <section className="panel obs-section">
            <h2>Latest Evaluation</h2>
            {data.latest_evaluation ? (
              <dl className="evaluation-meta">
                {Object.entries({
                  Evaluation: data.latest_evaluation.evaluation_id,
                  Executions: data.latest_evaluation.execution_count,
                  Plane: data.latest_evaluation.plane,
                  Policy: data.latest_evaluation.policy_name,
                  Version: data.latest_evaluation.version_id,
                }).map(([key, value]) => (
                  <div key={key}>
                    <dt>{key}</dt>
                    <dd>{value ?? "—"}</dd>
                  </div>
                ))}
              </dl>
            ) : (
              <p>
                No offline evaluation has been recorded yet.
                {data.production_execution_count > 0
                  ? " Production traces are available."
                  : ""}
              </p>
            )}
          </section>
          <section className="panel obs-section">
            <h2>Performance History</h2>
            {!data.evaluation_history.length ? (
              <p>No persisted metric history is available yet.</p>
            ) : (
              <>
                <div className="obs-filters">
                  {!!policies.length && (
                    <label>
                      Policy
                      <select
                        value={policy}
                        onChange={(e) => setPolicy(e.target.value)}
                      >
                        <option value="all">All policies</option>
                        {policies.map((p) => (
                          <option key={p} value={p}>
                            {human(p)}
                          </option>
                        ))}
                      </select>
                    </label>
                  )}
                  <label>
                    Metric
                    <select
                      value={active}
                      onChange={(e) => setMetric(e.target.value)}
                      disabled={!metrics.length}
                    >
                      {metrics.map((m) => (
                        <option key={m} value={m}>
                          {human(m)}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>
                {points.length ? (
                  <>
                    <p className="fine-print">
                      {points.every((p) => !p.evaluation.version_id)
                        ? "Version association unavailable for these historical evaluations; points are labeled by evaluation run."
                        : "Only explicitly recorded version associations are shown."}
                    </p>
                    <HistoryChart points={points} metric={active} />
                    <p className="fine-print">{direction(active)}</p>
                    {latest && (
                      <>
                        <h3>Latest {human(active)}</h3>
                        <MetricTable metrics={[latest]} />
                      </>
                    )}
                  </>
                ) : (
                  <p>No persisted values exist for this selection.</p>
                )}
              </>
            )}
          </section>
          <section className="panel obs-section">
            <h2>Latest Metric Snapshot</h2>
            {data.latest_evaluation?.aggregate_metrics.length ? (
              <MetricTable metrics={data.latest_evaluation.aggregate_metrics} />
            ) : (
              <p>
                No aggregate metrics are available for the latest evaluation.
              </p>
            )}
          </section>
          <section className="panel obs-section">
            <h2>Evaluation Runs</h2>
            {!data.evaluation_history.length ? (
              <p>No evaluations recorded.</p>
            ) : (
              <div className="table-scroll">
                <table className="learning-table">
                  <thead>
                    <tr>
                      {[
                        "Evaluation",
                        "Plane",
                        "Executions",
                        "Policy",
                        "Version",
                        "Metrics",
                      ].map((h) => (
                        <th key={h}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {data.evaluation_history.map((e) => (
                      <tr key={e.evaluation_id}>
                        <th scope="row">{e.evaluation_id}</th>
                        <td>{e.plane || "—"}</td>
                        <td>{e.execution_count ?? "—"}</td>
                        <td>{e.policy_name || "—"}</td>
                        <td>{e.version_id || "—"}</td>
                        <td>{e.aggregate_metrics.length}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </>
  );
}
