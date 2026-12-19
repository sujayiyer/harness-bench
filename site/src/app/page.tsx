// Placeholder paper. Every number shown here will come from results/*.json
// (SPEC §0: never invent numbers) — until M4 there are none, so sections say so.
const sections = [
  "Key finding",
  "Leaderboard",
  "Harness × Model heatmap",
  "Category breakdown",
  "Failure explorer",
  "Judge calibration",
  "Methodology",
  "Limitations",
  "Reproduce",
];

export default function Home() {
  return (
    <main className="paper">
      <h1>HarnessBench: Does the Agent Design Matter More Than the Model?</h1>
      <p className="authors">An open benchmark · 3 harnesses × 4 free models × 50 tasks</p>

      <section className="abstract" aria-label="Abstract">
        <p>
          <strong>Abstract</strong>
          We compare three LangGraph agent harnesses — ReAct, Plan-and-Execute and
          Reflection — across four freely available language models on fifty
          self-written tasks with deterministic answers. Runs are scored by exact
          graders, a trajectory grader and a human-calibrated LLM judge.<sup><a href="#fn1" id="r1">1</a></sup>
        </p>
      </section>

      {sections.map((title) => (
        <section key={title} aria-labelledby={slug(title)}>
          <h2 id={slug(title)}>{title}</h2>
          <p className="empty">Results pending — this section fills in from results/*.json after the full run.</p>
        </section>
      ))}

      <ol className="footnotes">
        <li id="fn1">
          Judge scores are reported alongside their agreement with human labels (accuracy and Cohen&apos;s κ). <a href="#r1">↩</a>
        </li>
      </ol>
    </main>
  );
}

function slug(s: string) {
  return s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/(^-|-$)/g, "");
}
