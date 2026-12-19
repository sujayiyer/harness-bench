"use client";
import { useState } from "react";

export default function CopyBlock({ code }: { code: string }) {
  const [done, setDone] = useState(false);
  return (
    <div className="copyblock">
      <pre><code>{code}</code></pre>
      <button className="secondary" onClick={async () => { await navigator.clipboard.writeText(code); setDone(true); setTimeout(() => setDone(false), 1500); }}>
        {done ? "Copied" : "Copy"}
      </button>
    </div>
  );
}
