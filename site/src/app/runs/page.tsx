import { Suspense } from "react";
import RunExplorer from "@/components/RunExplorer";
import { PageHeader } from "@/components/ui";
import { runs } from "@/lib/data";

export default function RunsPage() {
  return (
    <>
      <PageHeader title="Run explorer" subtitle="Replay any run step by step: what the agent thought, which tools it called and what came back." />
      <Suspense fallback={null}><RunExplorer runs={runs} /></Suspense>
    </>
  );
}
