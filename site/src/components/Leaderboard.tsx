"use client";
import { useMemo, useState } from "react";
import { CATEGORY_LABEL, CategoryRow, HARNESS_LABEL, Row, pct } from "@/lib/data";

type Key = "success" | "ci" | "steps" | "tokens" | "latency_s";
const COLS: { key: Key; label: string; asc: boolean }[] = [
  { key: "success", label: "Success", asc: false },
  { key: "ci", label: "95% CI", asc: false },
  { key: "steps", label: "Steps", asc: true },
  { key: "tokens", label: "Tokens", asc: true },
  { key: "latency_s", label: "Latency (s)", asc: true },
];

export default function Leaderboard({ rows, byCategory }: { rows: Row[]; byCategory: CategoryRow[] }) {
  const [sort, setSort] = useState<{ key: Key; asc: boolean }>({ key: "success", asc: false });
  const [cat, setCat] = useState("all");
  const data = useMemo(() => {
    const base = cat === "all" ? rows : byCategory.filter((r) => r.category === cat);
    const val = (r: Row) => (sort.key === "ci" ? r.ci_high - r.ci_low : r[sort.key]);
    return [...base].sort((a, b) => (sort.asc ? val(a) - val(b) : val(b) - val(a)));
  }, [rows, byCategory, cat, sort]);

  return (
    <div>
      <div className="controls">
        <label>
          Category{" "}
          <select value={cat} onChange={(e) => setCat(e.target.value)}>
            <option value="all">All categories</option>
            {Object.entries(CATEGORY_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </label>
      </div>
      <div className="table-wrap">
        <table>
          <caption className="sr-only">Leaderboard of harness and model combinations</caption>
          <thead>
            <tr>
              <th scope="col">#</th><th scope="col">Harness</th><th scope="col">Model</th>
              {COLS.map((c) => (
                <th key={c.key} scope="col" aria-sort={sort.key === c.key ? (sort.asc ? "ascending" : "descending") : "none"}>
                  <button className="sort" onClick={() => setSort({ key: c.key, asc: sort.key === c.key ? !sort.asc : c.asc })}>
                    {c.label}{sort.key === c.key ? (sort.asc ? " ▲" : " ▼") : ""}
                  </button>
                </th>
              ))}
              <th scope="col">Runs</th>
            </tr>
          </thead>
          <tbody>
            {data.map((r, i) => (
              <tr key={`${r.harness}-${r.model}`}>
                <td>{i + 1}</td>
                <td>{HARNESS_LABEL[r.harness] ?? r.harness}</td>
                <td><code>{r.model}</code></td>
                <td><span className="bar" style={{ width: `${r.success * 60}px` }} aria-hidden /> {pct(r.success)}</td>
                <td>{pct(r.ci_low)}–{pct(r.ci_high)}</td>
                <td>{r.steps.toFixed(1)}</td>
                <td>{Math.round(r.tokens).toLocaleString("en")}</td>
                <td>{r.latency_s.toFixed(1)}</td>
                <td>{r.runs}</td>
              </tr>
            ))}
            {!data.length && <tr><td colSpan={9} className="empty">No runs for this selection yet.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
