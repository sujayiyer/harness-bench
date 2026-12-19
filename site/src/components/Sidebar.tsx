"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";

const NAV = [
  { href: "/", label: "Overview", icon: "▦" },
  { href: "/leaderboard/", label: "Leaderboard", icon: "≡" },
  { href: "/runs/", label: "Run explorer", icon: "▶" },
  { href: "/tasks/", label: "Tasks", icon: "☰" },
  { href: "/run/", label: "Run it yourself", icon: "⚙" },
  { href: "/about/", label: "How it works", icon: "?" },
];

export default function Sidebar({ runs, preliminary }: { runs: number; preliminary: boolean }) {
  const path = usePathname();
  const [open, setOpen] = useState(false);
  const norm = (p: string) => p.replace(/\/+$/, "") || "/";
  const here = norm(path ?? "/");
  const active = (href: string) => { const h = norm(href); return h === "/" ? here === "/" : here === h || here.startsWith(h + "/"); };
  return (
    <aside className={`sidebar${open ? " open" : ""}`}>
      <div className="brand">
        <span className="logo" aria-hidden>HB</span>
        <span>HarnessBench</span>
        <button className="menu" aria-label="Toggle navigation" aria-expanded={open} onClick={() => setOpen(!open)}>☰</button>
      </div>
      <nav aria-label="Main">
        {NAV.map((n) => (
          <Link key={n.href} href={n.href} className={active(n.href) ? "active" : ""} aria-current={active(n.href) ? "page" : undefined}
            onClick={() => setOpen(false)}>
            <span className="icon" aria-hidden>{n.icon}</span>{n.label}
          </Link>
        ))}
      </nav>
      <div className="side-foot">
        {preliminary && <span className="pill warn">Preliminary</span>}
        <span className="muted">{runs} runs recorded</span>
        <a href="https://github.com/sujayiyer/harness-bench" className="muted">GitHub ↗</a>
      </div>
    </aside>
  );
}
