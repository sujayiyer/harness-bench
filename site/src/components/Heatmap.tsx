import { HARNESS_LABEL, HeatCell, Meta, pct } from "@/lib/data";

// Muted single-hue scale: white -> accent. Null = not run yet (hatched).
const shade = (x: number) => `color-mix(in srgb, var(--accent) ${Math.round(12 + x * 78)}%, white)`;

export default function Heatmap({ cells, meta }: { cells: HeatCell[]; meta: Meta }) {
  const models = meta.models.map((m) => m.name);
  return (
    <div className="table-wrap">
      <table className="heatmap">
        <caption className="sr-only">Success rate by harness (rows) and model (columns)</caption>
        <thead>
          <tr><th scope="col">Harness \ Model</th>{models.map((m) => <th key={m} scope="col"><code>{m}</code></th>)}</tr>
        </thead>
        <tbody>
          {meta.harnesses.map((h) => (
            <tr key={h}>
              <th scope="row">{HARNESS_LABEL[h]}</th>
              {models.map((m) => {
                const c = cells.find((x) => x.harness === h && x.model === m);
                if (!c || c.success == null) return <td key={m} className="cell-na" title="Not run yet">not run</td>;
                const tip = `${HARNESS_LABEL[h]} × ${m}: ${pct(c.success)} (95% CI ${pct(c.ci_low)}–${pct(c.ci_high)}, ${c.runs} runs)`;
                return (
                  <td key={m} title={tip} aria-label={tip} style={{ background: shade(c.success), color: c.success > 0.55 ? "white" : "var(--ink)" }}>
                    <strong>{pct(c.success)}</strong>
                    <span className="ci">{pct(c.ci_low)}–{pct(c.ci_high)}</span>
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
