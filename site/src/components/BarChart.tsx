// Grouped horizontal bar chart with CI whiskers, in plain SVG (no chart library needed).
import { pct } from "@/lib/data";

export type Bar = { group: string; label: string; value: number; lo?: number; hi?: number };

export default function BarChart({ bars, title, order }: { bars: Bar[]; title: string; order?: string[] }) {
  const groups = [...new Set(bars.map((b) => b.group))];
  // Series order is fixed (and must match <Legend>), never derived from data order.
  const labels = order ?? [...new Set(bars.map((b) => b.label))];
  const rowH = 18, gap = 14, left = 150, width = 640, plotW = width - left - 60;
  const height = groups.length * (labels.length * rowH + gap) + 30;
  const tones = ["var(--accent)", "#8aa3bb", "#c9d5e1"];
  let y = 10;
  return (
    <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label={title} className="chart">
      {[0, 0.25, 0.5, 0.75, 1].map((t) => (
        <g key={t}>
          <line x1={left + t * plotW} x2={left + t * plotW} y1={4} y2={height - 22} stroke="var(--rule)" />
          <text x={left + t * plotW} y={height - 6} textAnchor="middle" className="tick">{pct(t)}</text>
        </g>
      ))}
      {groups.map((g) => {
        const top = y;
        y += labels.length * rowH + gap;
        return (
          <g key={g}>
            <text x={left - 10} y={top + (labels.length * rowH) / 2 + 4} textAnchor="end" className="glabel">{g}</text>
            {labels.map((l, i) => {
              const b = bars.find((x) => x.group === g && x.label === l);
              const by = top + i * rowH;
              if (!b) return null;
              return (
                <g key={l}>
                  <rect x={left} y={by + 2} width={b.value * plotW} height={rowH - 5} fill={tones[i % tones.length]}>
                    <title>{`${g} · ${l}: ${pct(b.value)}${b.lo != null ? ` (CI ${pct(b.lo)}–${pct(b.hi)})` : ""}`}</title>
                  </rect>
                  {b.lo != null && b.hi != null && (
                    <line x1={left + b.lo * plotW} x2={left + b.hi * plotW} y1={by + rowH / 2} y2={by + rowH / 2} stroke="var(--ink)" strokeWidth={1.2} />
                  )}
                  <text x={left + b.value * plotW + 6} y={by + rowH - 5} className="val">{pct(b.value)}</text>
                </g>
              );
            })}
          </g>
        );
      })}
    </svg>
  );
}

export function Legend({ labels }: { labels: string[] }) {
  const tones = ["var(--accent)", "#8aa3bb", "#c9d5e1"];
  return (
    <ul className="legend">
      {labels.map((l, i) => <li key={l}><span style={{ background: tones[i % tones.length] }} aria-hidden />{l}</li>)}
    </ul>
  );
}
