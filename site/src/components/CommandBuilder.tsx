"use client";
import { useState } from "react";
import CopyBlock from "@/components/CopyBlock";
import { HARNESS_LABEL, Meta } from "@/lib/data";

export default function CommandBuilder({ models, harnesses }: { models: Meta["models"]; harnesses: string[] }) {
  const [picked, setPicked] = useState<string[]>(models.filter((m) => m.provider === "ollama").map((m) => m.name));
  const [hs, setHs] = useState<string[]>(harnesses);
  const [limit, setLimit] = useState(10);
  const [seeds, setSeeds] = useState(1);
  const toggle = (list: string[], set: (v: string[]) => void, v: string) => set(list.includes(v) ? list.filter((x) => x !== v) : [...list, v]);
  const ollama = models.filter((m) => m.provider === "ollama" && picked.includes(m.name));
  const runs = picked.length * hs.length * limit * seeds;

  const code = [
    "git clone https://github.com/sujayiyer/harness-bench.git && cd harness-bench",
    "uv sync",
    ...ollama.map((m) => `ollama pull ${m.model_id}`),
    "# put the downloaded .env in the repo root",
    `uv run python -m bench.runner --models ${picked.join(" ") || "<pick a model>"} --harnesses ${hs.join(" ") || "<pick a harness>"} --seeds ${[...Array(seeds).keys()].join(" ")} --limit ${limit}`,
    "uv run python -m analysis.aggregate",
    "cd site && npm install && npm run dev",
  ].join("\n");

  return (
    <div className="builder">
      <fieldset>
        <legend>Models</legend>
        {models.map((m) => (
          <label key={m.name} className="check">
            <input type="checkbox" checked={picked.includes(m.name)} onChange={() => toggle(picked, setPicked, m.name)} />
            <span><code>{m.name}</code> <span className="muted small">{m.provider === "ollama" ? "local, no key" : `${m.provider} free tier, needs key`}</span></span>
          </label>
        ))}
      </fieldset>
      <fieldset>
        <legend>Harnesses</legend>
        {harnesses.map((h) => (
          <label key={h} className="check">
            <input type="checkbox" checked={hs.includes(h)} onChange={() => toggle(hs, setHs, h)} />
            <span>{HARNESS_LABEL[h]}</span>
          </label>
        ))}
      </fieldset>
      <div className="row">
        <label>Tasks <input type="number" min={1} max={50} value={limit} onChange={(e) => setLimit(Math.max(1, Math.min(50, +e.target.value || 1)))} /></label>
        <label>Seeds <input type="number" min={1} max={3} value={seeds} onChange={(e) => setSeeds(Math.max(1, Math.min(3, +e.target.value || 1)))} /></label>
        <span className="muted small">{runs} runs · cached, so reruns are free</span>
      </div>
      <CopyBlock code={code} />
    </div>
  );
}
