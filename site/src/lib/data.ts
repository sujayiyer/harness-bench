// Typed access to results/*.json (copied into src/data at build). No other data source exists.
import leaderboardJson from "@/data/leaderboard.json";
import heatmapJson from "@/data/heatmap.json";
import categoriesJson from "@/data/categories.json";
import runsJson from "@/data/runs.json";
import tasksJson from "@/data/tasks.json";
import metaJson from "@/data/meta.json";

export type Summary = {
  runs: number; tasks: number; success: number; ci_low: number; ci_high: number;
  steps: number; tokens: number; latency_s: number; cost_per_1k_runs_usd: number;
};
export type Row = Summary & { harness: string; model: string; provider?: string };
export type HeatCell = Partial<Summary> & { harness: string; model: string; success: number | null };
export type CategoryRow = Summary & { harness: string; model: string; category: string };
export type TrajStep = {
  kind: "llm" | "tool"; node: string; content?: string | null; tool?: string | null;
  args?: Record<string, unknown> | null; output?: string | null;
};
export type Run = {
  id: string; harness: string; model: string; task_id: string; seed: number; category: string;
  prompt: string; answer: string; passed: boolean; grader_reason: string; label: string | null; status: string;
  steps: number; tool_calls: number; tokens: number; latency_s: number; trajectory: TrajStep[];
};
export type TaskInfo = {
  id: string; category: string; prompt: string; difficulty: string; allowed_tools: string[]; max_steps: number;
  injection: boolean; heldout: boolean; checker: string; runs: number; passes: number;
};
export type Meta = {
  generated_at: string; preliminary: boolean; total_runs: number; core_runs: number;
  harnesses: string[]; models: { name: string; provider: string; model_id: string; has_results: boolean }[];
  seeds: number[]; tasks_run: number; failure_counts: Record<string, number>; passes: number;
};

export const leaderboard = leaderboardJson as Row[];
export const heatmap = heatmapJson as HeatCell[];
export const categories = categoriesJson as CategoryRow[];
export const runs = runsJson as Run[];
export const tasks = tasksJson as TaskInfo[];
export const meta = metaJson as Meta;

export const HARNESS_LABEL: Record<string, string> = {
  react: "ReAct", plan_execute: "Plan-and-Execute", reflection: "Reflection",
};
export const CATEGORY_LABEL: Record<string, string> = {
  tool_math: "Tool math", multi_hop: "Multi-hop lookup", data_wrangling: "Data wrangling",
  planning: "Planning", restraint: "Restraint",
};
export const pct = (x: number | null | undefined) => (x == null ? "—" : `${Math.round(x * 100)}%`);
