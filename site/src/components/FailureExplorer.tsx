"use client";
import { useMemo, useState } from "react";
import { CATEGORY_LABEL, Failure, HARNESS_LABEL } from "@/lib/data";

export default function FailureExplorer({ failures }: { failures: Failure[] }) {
  const labels = useMemo(() => [...new Set(failures.map((f) => f.label))].sort(), [failures]);
  const [label, setLabel] = useState("all");
  const list = failures.filter((f) => label === "all" || f.label === label);
  const [id, setId] = useState(list[0]?.id ?? "");
  const run = failures.find((f) => f.id === id) ?? list[0];

  if (!failures.length) return <p className="empty">No failed runs yet.</p>;
  return (
    <div className="explorer">
      <div className="controls">
        <label>Failure type{" "}
          <select value={label} onChange={(e) => { setLabel(e.target.value); setId(""); }}>
            <option value="all">All ({failures.length})</option>
            {labels.map((l) => <option key={l} value={l}>{l} ({failures.filter((f) => f.label === l).length})</option>)}
          </select>
        </label>
        <label>Run{" "}
          <select value={run?.id} onChange={(e) => setId(e.target.value)}>
            {list.map((f) => (
              <option key={f.id} value={f.id}>{f.task_id} · {HARNESS_LABEL[f.harness]} · {f.model} · seed {f.seed}</option>
            ))}
          </select>
        </label>
      </div>
      {run && (
        <article className="run">
          <p className="meta-line">
            <span className="tag">{run.label}</span> {CATEGORY_LABEL[run.category]} · status <code>{run.status}</code> · grader: {run.grader_reason}
          </p>
          <p><strong>Task.</strong> {run.prompt}</p>
          <ol className="traj">
            {run.trajectory.map((s, i) => (
              <li key={i} className={s.kind}>
                <span className="node">{s.node}</span>
                {s.kind === "tool" ? (
                  <>
                    <code className="call">{s.tool}({JSON.stringify(s.args)})</code>
                    <pre>{s.output}</pre>
                  </>
                ) : (
                  <p className="thought">{s.content || <em>(called a tool)</em>}</p>
                )}
              </li>
            ))}
          </ol>
          <p><strong>Final answer.</strong> {run.answer || <em>(empty)</em>}</p>
        </article>
      )}
    </div>
  );
}
