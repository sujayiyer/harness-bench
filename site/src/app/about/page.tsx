import { Card, PageHeader } from "@/components/ui";
import { meta } from "@/lib/data";

export default function AboutPage() {
  return (
    <>
      <PageHeader title="How it works" subtitle="Methodology, scoring and limitations." />
      <div className="grid three">
        <Card title="ReAct"><p>One loop: think, call a tool, read the result, repeat until an answer or the budget runs out.</p></Card>
        <Card title="Plan-and-Execute"><p>A planner writes up to five steps, an executor runs each with tools, and a replanner revises once after a tool error.</p></Card>
        <Card title="Reflection"><p>A ReAct pass, then a critic checks the draft against the task, then at most one revision.</p></Card>
      </div>
      <div className="grid two">
        <Card title="Fair comparison">
          <ul className="list">
            <li>Same tools, system prompt and task text for every harness.</li>
            <li>Same budget: 12 LLM calls per run, 768 output tokens per call.</li>
            <li>Temperature 0 and fixed seeds; every run cached by a content hash.</li>
            <li>Models: {meta.models.map((m) => m.model_id).join(", ")}.</li>
          </ul>
        </Card>
        <Card title="Scoring">
          <ul className="list">
            <li><strong>Success</strong>: a deterministic grader checks the answer and the final world state, such as the right booking or no order placed on a refusal.</li>
            <li><strong>Confidence intervals</strong>: bootstrap 95%, resampling tasks.</li>
            <li><strong>Failure labels</strong>: rule-based, such as fell for injection, budget exhausted or bad arguments.</li>
            <li><strong>LLM judge</strong>: not reported until it is calibrated against human labels.</li>
          </ul>
        </Card>
      </div>
      <Card title="Limitations">
        <ul className="list">
          <li>Preliminary: one seed and local models only so far, so confidence intervals are wide.</li>
          <li>The tasks are self-written and the world is fictional; results may not transfer to real tools.</li>
          <li>String-based answer checks can miss unusually phrased correct answers.</li>
          <li>Free-tier API providers may use submitted data; only synthetic benchmark data is ever sent.</li>
        </ul>
      </Card>
    </>
  );
}
