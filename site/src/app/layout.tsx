import type { Metadata } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import Sidebar from "@/components/Sidebar";
import { meta } from "@/lib/data";
import "./globals.css";

const sans = Inter({ subsets: ["latin"], variable: "--font-sans" });
const mono = JetBrains_Mono({ subsets: ["latin"], variable: "--font-mono" });

export const metadata: Metadata = {
  title: "HarnessBench: agent harness benchmark",
  description: "Compare ReAct, Plan-and-Execute and Reflection agent harnesses across free LLMs on 50 tasks.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${sans.variable} ${mono.variable}`}>
      <body>
        <div className="shell">
          <Sidebar runs={meta.core_runs} preliminary={meta.preliminary} />
          <main className="content">{children}</main>
        </div>
      </body>
    </html>
  );
}
