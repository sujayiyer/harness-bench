"use client";
import { useState } from "react";

// Builds a .env file in the visitor's browser. Nothing is sent anywhere: this site has no backend.
const FIELDS = [
  { key: "GEMINI_API_KEY", hint: "Free key from Google AI Studio", secret: true, value: "" },
  { key: "GROQ_API_KEY", hint: "Free key from console.groq.com", secret: true, value: "" },
  { key: "OLLAMA_BASE_URL", hint: "Local Ollama server", secret: false, value: "http://localhost:11434" },
  { key: "LANGFUSE_HOST", hint: "Self-hosted Langfuse (docker compose)", secret: false, value: "http://localhost:3100" },
  { key: "LANGFUSE_PUBLIC_KEY", hint: "From your Langfuse project settings", secret: true, value: "" },
  { key: "LANGFUSE_SECRET_KEY", hint: "From your Langfuse project settings", secret: true, value: "" },
];

export default function EnvPanel() {
  const [vals, setVals] = useState<Record<string, string>>(Object.fromEntries(FIELDS.map((f) => [f.key, f.value])));
  const [copied, setCopied] = useState(false);
  const env = FIELDS.map((f) => `${f.key}=${vals[f.key] ?? ""}`).join("\n") + "\n";

  const download = () => {
    const url = URL.createObjectURL(new Blob([env], { type: "text/plain" }));
    const a = Object.assign(document.createElement("a"), { href: url, download: ".env" });
    a.click();
    URL.revokeObjectURL(url);
  };
  const copy = async () => {
    await navigator.clipboard.writeText(env);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <div className="envpanel">
      <p className="small">
        Enter your own keys to make a <code>.env</code> file for running the benchmark on your machine.
        Everything stays in this browser tab: nothing is stored or sent.<sup><a href="#fn3" id="r3">3</a></sup> Local
        Ollama models need no keys at all.
      </p>
      <form onSubmit={(e) => e.preventDefault()} autoComplete="off">
        {FIELDS.map((f) => (
          <label key={f.key}>
            <span><code>{f.key}</code> <em>{f.hint}</em></span>
            <input type={f.secret ? "password" : "text"} value={vals[f.key]} spellCheck={false}
              onChange={(e) => setVals({ ...vals, [f.key]: e.target.value })} />
          </label>
        ))}
      </form>
      <div className="buttons">
        <button onClick={download}>Download .env</button>
        <button onClick={copy} className="secondary">{copied ? "Copied" : "Copy to clipboard"}</button>
      </div>
    </div>
  );
}
