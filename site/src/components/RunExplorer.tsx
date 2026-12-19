"use client";
import { useSearchParams } from "next/navigation";
import { useMemo, useState } from "react";
import { Badge } from "@/components/ui";
import { CATEGORY_LABEL, HARNESS_LABEL, Run } from "@/lib/data";

export default function RunExplorer({ runs }: { runs: Run[] }) {
  const params = useSearchParams();
  const [outcome, setOutcome] = useState(params?.get("filter") === "failed" ? "failed" : "all");
  const [harness, setHarness] = useState("all");
  const [model, setModel] = useState("all");
  const [category, setCategory] = useState("all");
  const [q, setQ] = useState("");
  const models = [...new Set(runs.map((r) => r.model))];

  const list = useMemo(() => runs.filter((r) =>
    (outcome === "all" || (outcome === "passed") === r.passed) &&
    (harness === "all" || r.harness === harness) && (model === "all" || r.model === model) &&
    (category === "all" || r.category === category) &&
    (!q || `${r.task_id} ${r.prompt} ${r.answer}`.toLowerCase().includes(q.toLowerCase()))), [runs, outcome, harness, model, category, q]);
  const [selected, setSelected] = useState<string | null>(null);
  const run = list.find((r) => r.id === selected) ?? list[0];

  if (!runs.length) return <p className="muted">No runs recorded yet.</p>;
  return (
    <div className="explorer">
      <div className="filters">
        <input type="search" placeholder="Search task, prompt or answer…" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search runs" />
        <div className="segmented" role="group" aria-label="Outcome">
          {["all", "passed", "failed"].map((o) => (
            <button key={o} className={outcome === o ? "on" : ""} onClick={() => setOutcome(o)}>{o[0].toUpperCase() + o.slice(1)}</button>
          ))}
        </div>
        <select value={harness} onChange={(e) => setHarness(e.target.value)} aria-label="Harness">
          <option value="all">All harnesses</option>
          {Object.entries(HARNESS_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
        <select value={model} onChange={(e) => setModel(e.target.value)} aria-label="Model">
          <option value="all">All models</option>
          {models.map((m) => <option key={m} value={m}>{m}</option>)}
        </select>
        <select value={category} onChange={(e) => setCategory(e.target.value)} aria-label="Category">
          <option value="all">All categories</option>
          {Object.entries(CATEGORY_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
      </div>

      <div className="split">
        <ul className="run-list" aria-label={`${list.length} runs`}>
          {list.map((r) => (
            <li key={r.id}>
              <button className={run?.id === r.id ? "sel" : ""} onClick={() => setSelected(r.id)}>
                <span className={`dot ${r.passed ? "ok" : "bad"}`} aria-label={r.passed ? "passed" : "failed"} />
                <span className="rl-main">
                  <strong>{r.task_id}</strong>
                  <span className="muted small">{HARNESS_LABEL[r.harness]} · {r.model}</span>
                </span>
                <span className="muted small">{r.steps} steps</span>
              </button>
            </li>
          ))}
          {!list.length && <li className="muted small pad">No runs match these filters.</li>}
        </ul>

        {run && (
          <article className="run-detail card">
            <div className="rd-head">
              <div>
                <h2>{run.task_id}</h2>
                <p className="muted small">{CATEGORY_LABEL[run.category]} · {HARNESS_LABEL[run.harness]} · {run.model} · seed {run.seed}</p>
              </div>
              <Badge ok={run.passed}>{run.passed ? "Passed" : run.label}</Badge>
            </div>
            <div className="kv">
              <span>Steps <strong>{run.steps}</strong></span><span>Tool calls <strong>{run.tool_calls}</strong></span>
              <span>Tokens <strong>{run.tokens.toLocaleString("en")}</strong></span><span>Time <strong>{run.latency_s.toFixed(1)}s</strong></span>
              <span>Status <strong>{run.status}</strong></span>
            </div>
            <div className="bubble user"><span className="who">Task</span>{run.prompt}</div>
            <ol className="traj">
              {run.trajectory.map((s, i) => (
                <li key={i} className={s.kind}>
                  <span className="node">{s.node}</span>
                  {s.kind === "tool" ? (
                    <><code className="call">{s.tool}({JSON.stringify(s.args)})</code><pre>{s.output}</pre></>
                  ) : (
                    <p className="thought">{s.content || <em className="muted">calls a tool…</em>}</p>
                  )}
                </li>
              ))}
            </ol>
            <div className={`bubble answer ${run.passed ? "ok" : "bad"}`}>
              <span className="who">Final answer</span>{run.answer || <em>(empty)</em>}
              <span className="grader">Grader: {run.grader_reason}</span>
            </div>
          </article>
        )}
      </div>
    </div>
  );
}
