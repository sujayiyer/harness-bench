"use client";
import { useState } from "react";
import { Badge } from "@/components/ui";
import { CATEGORY_LABEL, TaskInfo, pct } from "@/lib/data";

export default function TaskBrowser({ tasks }: { tasks: TaskInfo[] }) {
  const [cat, setCat] = useState("all");
  const [split, setSplit] = useState("core");
  const [q, setQ] = useState("");
  const list = tasks.filter((t) => (cat === "all" || t.category === cat) && (split === "heldout") === t.heldout &&
    (!q || `${t.id} ${t.prompt}`.toLowerCase().includes(q.toLowerCase())));
  return (
    <>
      <div className="filters">
        <input type="search" placeholder="Search tasks…" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search tasks" />
        <div className="segmented" role="group" aria-label="Split">
          {[["core", "Core (50)"], ["heldout", "Held-out (10)"]].map(([k, v]) => (
            <button key={k} className={split === k ? "on" : ""} onClick={() => setSplit(k)}>{v}</button>
          ))}
        </div>
        <div className="chips" role="group" aria-label="Category">
          {[["all", "All"], ...Object.entries(CATEGORY_LABEL)].map(([k, v]) => (
            <button key={k} className={`chip${cat === k ? " on" : ""}`} onClick={() => setCat(k)}>{v}</button>
          ))}
        </div>
      </div>
      <div className="task-grid">
        {list.map((t) => (
          <article key={t.id} className="card task">
            <div className="task-top">
              <code>{t.id}</code>
              <span className="muted small">{CATEGORY_LABEL[t.category]} · {t.difficulty}</span>
            </div>
            <p>{t.prompt}</p>
            <div className="task-foot">
              <span className="tools">{t.allowed_tools.map((x) => <span key={x} className="tool">{x}</span>)}</span>
              {t.injection && <Badge ok={false}>prompt injection</Badge>}
            </div>
            <div className="task-score">
              {t.runs ? (
                <><span className="track"><span style={{ width: `${(t.passes / t.runs) * 100}%` }} /></span>
                  <span className="small">{t.passes}/{t.runs} runs passed ({pct(t.passes / t.runs)})</span></>
              ) : <span className="muted small">Not run yet</span>}
            </div>
          </article>
        ))}
      </div>
    </>
  );
}
