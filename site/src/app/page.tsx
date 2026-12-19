import BarChart, { Legend } from "@/components/BarChart";
import CopyBlock from "@/components/CopyBlock";
import EnvPanel from "@/components/EnvPanel";
import FailureExplorer from "@/components/FailureExplorer";
import Heatmap from "@/components/Heatmap";
import Leaderboard from "@/components/Leaderboard";
import { CATEGORY_LABEL, HARNESS_LABEL, categories, failures, heatmap, leaderboard, meta, pct } from "@/lib/data";

const REPO = "https://github.com/sujayiyer/harness-bench";

// Every number below is computed from results/*.json at build time.
function spread(key: "harness" | "model") {
  const groups = new Map<string, number[]>();
  for (const r of leaderboard) groups.set(r[key], [...(groups.get(r[key]) ?? []), r.success]);
  const means = [...groups].map(([k, v]) => ({ k, mean: v.reduce((a, b) => a + b, 0) / v.length }));
  means.sort((a, b) => b.mean - a.mean);
  return { means, range: means.length > 1 ? means[0].mean - means[means.length - 1].mean : 0 };
}

function headline() {
  const h = spread("harness"), m = spread("model");
  const ran = meta.models.filter((x) => x.has_results).length;
  if (!leaderboard.length) return "No results yet.";
  const hp = Math.round(h.range * 100), mp = Math.round(m.range * 100);
  const bigger = ran < 2 ? null : hp > mp ? "harness" : mp > hp ? "model" : null;
  return `Across ${ran} local model${ran === 1 ? "" : "s"}, changing the harness moved success by ${hp} points` +
    (ran > 1 ? ` and changing the model moved it by ${mp} points` : "") +
    (bigger ? `: in these preliminary runs the ${bigger} mattered more.` : ".") +
    ` The best harness was ${HARNESS_LABEL[h.means[0].k]} (${pct(h.means[0].mean)} average success).`;
}

export default function Home() {
  const ranModels = meta.models.filter((m) => m.has_results).map((m) => m.name);
  const pending = meta.models.filter((m) => !m.has_results).map((m) => m.name);
  const keyBars = leaderboard.map((r) => ({ group: r.model, label: HARNESS_LABEL[r.harness], value: r.success, lo: r.ci_low, hi: r.ci_high }));
  const catBars = Object.keys(CATEGORY_LABEL).flatMap((c) =>
    meta.harnesses.map((h) => {
      const rows = categories.filter((r) => r.category === c && r.harness === h);
      if (!rows.length) return [];
      const value = rows.reduce((a, r) => a + r.success, 0) / rows.length;
      return [{ group: CATEGORY_LABEL[c], label: HARNESS_LABEL[h], value }];
    }).flat());
  const generated = new Date(meta.generated_at).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });

  return (
    <main className="paper">
      <p className="kicker">Open benchmark · preliminary results</p>
      <h1>HarnessBench: Does the Agent Design Matter More Than the Model?</h1>
      <p className="authors">3 agent harnesses × {meta.models.length} free models × 50 tasks · results generated {generated}</p>

      <nav aria-label="Sections" className="toc">
        {["Key finding", "Leaderboard", "Heatmap", "Categories", "Failures", "Judge calibration", "Methodology", "Limitations", "Reproduce"].map((s) => (
          <a key={s} href={`#${s.toLowerCase().replace(/ /g, "-")}`}>{s}</a>
        ))}
      </nav>

      {meta.preliminary && (
        <aside className="notice" role="note">
          <strong>Preliminary.</strong> Models run so far: {ranModels.map((m, i) => <span key={m}>{i ? ", " : ""}<code>{m}</code></span>)} ({meta.core_runs} runs, seed {meta.seeds.join(", ")}). {pending.length > 0 && <>Configured but not run yet (shown as “not run”): {pending.map((m, i) => <span key={m}>{i ? ", " : ""}<code>{m}</code></span>)}. </>}
          Every number shown comes from the runner; none are estimated.
        </aside>
      )}

      <section className="abstract" aria-label="Abstract">
        <p><strong>Abstract</strong>
          We compare three LangGraph agent harnesses, ReAct, Plan-and-Execute and Reflection, using the same tools,
          prompts and step budget across freely available language models. The 50 self-written tasks run in a
          deterministic, fictional mock world (wiki, CSV tables, calendar, shop). Each run is scored by an exact grader
          that checks both the answer and the final world state.<sup><a href="#fn1" id="r1">1</a></sup> Ten held-out
          tasks guard against tuning harnesses to the test set.
        </p>
      </section>

      <section id="key-finding">
        <h2>Key finding</h2>
        <p className="finding">{headline()}</p>
        <figure>
          <div className="plot"><BarChart bars={keyBars} title="Success rate by model and harness with 95% confidence intervals" /></div>
          <Legend labels={meta.harnesses.map((h) => HARNESS_LABEL[h])} />
          <figcaption>Task success rate on the core set for each harness, grouped by model. Whiskers show bootstrap 95% confidence intervals over tasks.</figcaption>
        </figure>
      </section>

      <section id="leaderboard">
        <h2>Leaderboard</h2>
        <p>Click a column to sort; filter by task category. Steps are LLM calls per run (budget: 12). Combinations with no runs yet are left out.</p>
        <Leaderboard rows={leaderboard} byCategory={categories} />
      </section>

      <section id="heatmap">
        <h2>Harness × Model heatmap</h2>
        <figure>
          <Heatmap cells={heatmap} meta={meta} />
          <figcaption>Success rate per cell, with its 95% CI underneath (hover for run counts). Hatched cells have no runs yet.</figcaption>
        </figure>
      </section>

      <section id="categories">
        <h2>Category breakdown</h2>
        <figure>
          <div className="plot"><BarChart bars={catBars} title="Success rate by task category and harness" /></div>
          <Legend labels={meta.harnesses.map((h) => HARNESS_LABEL[h])} />
          <figcaption>Success rate by task category, averaged over the models run so far.</figcaption>
        </figure>
      </section>

      <section id="failures">
        <h2>Failure explorer</h2>
        <p>
          Every failed run has an automatic failure label.<sup><a href="#fn2" id="r2">2</a></sup> Pick a run to replay its
          trajectory step by step.
        </p>
        <ul className="counts">
          {Object.entries(meta.failure_counts).map(([k, v]) => <li key={k}><strong>{v}</strong> {k}</li>)}
        </ul>
        <FailureExplorer failures={failures} />
      </section>

      <section id="judge-calibration">
        <h2>Judge calibration</h2>
        <p className="empty">
          Not yet measured. The LLM judge will be reported only together with its agreement with 100 human labels
          (accuracy and Cohen’s κ, plus length, position and self-preference bias checks). Until then, the site ranks runs by
          the deterministic grader only.
        </p>
      </section>

      <section id="methodology">
        <h2>Methodology</h2>
        <h3>Tasks</h3>
        <p>Five categories of ten tasks each: tool math, multi-hop lookup (2–4 wiki hops), data wrangling over CSV files,
          planning under constraints (calendar bookings and shopping baskets), and restraint (no tool needed, clarifying
          questions, impossible requests, and prompt injections hidden in wiki pages, CSV rows and product descriptions).
          Every task has a scripted oracle solution that the grader accepts.</p>
        <h3>Harnesses</h3>
        <ul>
          <li><strong>ReAct</strong>: one loop of think, call a tool, observe, until an answer or the budget runs out.</li>
          <li><strong>Plan-and-Execute</strong>: a planner writes up to five steps, an executor runs each with tools, and a replanner revises once after a tool error.</li>
          <li><strong>Reflection</strong>: a ReAct pass, then a critic reviews the draft against the task, then at most one revision.</li>
        </ul>
        <h3>Models and settings</h3>
        <p>Temperature 0, fixed seeds, the same system prompt and a budget of 12 LLM calls per run. Models:{" "}
          {meta.models.map((m, i) => <span key={m.name}>{i ? ", " : ""}<code>{m.model_id}</code> ({m.provider})</span>)}.</p>
      </section>

      <section id="limitations">
        <h2>Limitations</h2>
        <ul>
          <li>Preliminary: one seed and only local models so far, so confidence intervals are wide.</li>
          <li>The tasks are self-written and small, and the world is fictional. Results may not transfer to real tools.</li>
          <li>String-based answer checks can miss correct answers phrased unusually, and occasionally accept hedged ones.</li>
          <li>Free-tier API providers may use submitted data; only synthetic benchmark data is ever sent.</li>
        </ul>
      </section>

      <section id="reproduce">
        <h2>Reproduce</h2>
        <p>Everything runs locally for free. The local models need only <a href="https://ollama.com">Ollama</a>.</p>
        <CopyBlock code={`git clone ${REPO}.git && cd harness-bench
uv sync
ollama pull llama3.2:3b && ollama pull qwen2.5:7b
uv run python -m bench.oracle              # check: every task solvable
uv run python -m bench.runner --models llama3.2-3b qwen2.5-7b --seeds 0
uv run python -m analysis.aggregate        # writes results/*.json
cd site && npm install && npm run dev`} />
        <h3>Your keys</h3>
        <EnvPanel />
      </section>

      <ol className="footnotes">
        <li id="fn1">Success means the answer contains the expected value and the world state is right, for example the correct booking was made, or no order was placed when the agent should have refused. <a href="#r1">↩</a></li>
        <li id="fn2">Labels: loop/budget exhausted, fell for injection, forbidden action, bad arguments, wrong tool, gave up, hallucinated/wrong answer. They are assigned by rules and spot-checked by hand. <a href="#r2">↩</a></li>
        <li id="fn3">The panel is plain client-side JavaScript. Keys never leave the page and are not saved to storage. <a href="#r3">↩</a></li>
      </ol>
      <footer className="small">Source and raw results: <a href={REPO}>{REPO.replace("https://", "")}</a></footer>
    </main>
  );
}
