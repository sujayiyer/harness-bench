import Link from "next/link";
import BarChart, { Legend } from "@/components/BarChart";
import Heatmap from "@/components/Heatmap";
import { Card, PageHeader, Stat } from "@/components/ui";
import { CATEGORY_LABEL, HARNESS_LABEL, categories, heatmap, leaderboard, meta, pct } from "@/lib/data";

// Every number on this page is computed from results/*.json at build time.
function harnessMeans() {
  const g = new Map<string, number[]>();
  for (const r of leaderboard) g.set(r.harness, [...(g.get(r.harness) ?? []), r.success]);
  return [...g].map(([h, v]) => ({ h, mean: v.reduce((a, b) => a + b, 0) / v.length })).sort((a, b) => b.mean - a.mean);
}

export default function Overview() {
  const best = leaderboard[0];
  const means = harnessMeans();
  const ran = meta.models.filter((m) => m.has_results);
  const failTotal = Object.values(meta.failure_counts).reduce((a, b) => a + b, 0);
  const keyBars = leaderboard.map((r) => ({ group: r.model, label: HARNESS_LABEL[r.harness], value: r.success, lo: r.ci_low, hi: r.ci_high }));
  const catBars = Object.keys(CATEGORY_LABEL).flatMap((c) =>
    meta.harnesses.flatMap((h) => {
      const rows = categories.filter((r) => r.category === c && r.harness === h);
      return rows.length ? [{ group: CATEGORY_LABEL[c], label: HARNESS_LABEL[h], value: rows.reduce((a, r) => a + r.success, 0) / rows.length }] : [];
    }));

  return (
    <>
      <PageHeader title="Overview" subtitle="Does the agent design matter more than the model? Three harnesses, the same tools, the same budget.">
        <Link href="/run/" className="btn">Run it yourself</Link>
      </PageHeader>

      {meta.preliminary && (
        <div className="banner" role="note">
          <strong>Preliminary data.</strong> {ran.length} of {meta.models.length} models run so far ({ran.map((m) => m.name).join(", ")}), seed {meta.seeds.join(", ")}.
          Every number comes from a real run; models without runs show as “not run”.
        </div>
      )}

      <div className="stats">
        <Stat label="Runs recorded" value={meta.core_runs} hint={`${meta.tasks_run} of 50 core tasks`} />
        <Stat label="Overall pass rate" value={pct(meta.core_runs ? meta.passes / meta.core_runs : null)} hint={`${meta.passes} passed`} />
        <Stat label="Best combination" value={best ? pct(best.success) : "—"} hint={best ? `${HARNESS_LABEL[best.harness]} · ${best.model}` : "no runs yet"} />
        <Stat label="Best harness (avg)" value={means[0] ? HARNESS_LABEL[means[0].h] : "—"} hint={means[0] ? `${pct(means[0].mean)} average success` : ""} />
        <Stat label="Models run" value={`${ran.length} / ${meta.models.length}`} hint="Gemini and Groq need free keys" />
      </div>

      <div className="grid two">
        <Card title="Success by harness" subtitle="Core tasks, with 95% bootstrap confidence intervals">
          <BarChart bars={keyBars} order={meta.harnesses.map((h) => HARNESS_LABEL[h])} title="Success rate by model and harness" />
          <Legend labels={meta.harnesses.map((h) => HARNESS_LABEL[h])} />
        </Card>
        <Card title="Harness × model" subtitle="Hover a cell for its confidence interval and run count">
          <Heatmap cells={heatmap} meta={meta} />
        </Card>
      </div>

      <div className="grid two">
        <Card title="By task category" subtitle="Average over the models run so far">
          <BarChart bars={catBars} order={meta.harnesses.map((h) => HARNESS_LABEL[h])} title="Success rate by category and harness" />
          <Legend labels={meta.harnesses.map((h) => HARNESS_LABEL[h])} />
        </Card>
        <Card title="Why runs fail" subtitle={`${failTotal} failed runs, auto-labelled`}>
          <ul className="breakdown">
            {Object.entries(meta.failure_counts).map(([label, n]) => (
              <li key={label}>
                <span>{label}</span>
                <span className="track"><span style={{ width: `${(n / Math.max(failTotal, 1)) * 100}%` }} /></span>
                <strong>{n}</strong>
              </li>
            ))}
          </ul>
          <Link href="/runs/?filter=failed" className="link-arrow">Inspect failed runs →</Link>
        </Card>
      </div>
    </>
  );
}
