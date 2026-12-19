import Leaderboard from "@/components/Leaderboard";
import { Card, PageHeader } from "@/components/ui";
import { categories, leaderboard } from "@/lib/data";

export default function LeaderboardPage() {
  return (
    <>
      <PageHeader title="Leaderboard" subtitle="Each row is one harness × model combination on the core task set." />
      <Card>
        <Leaderboard rows={leaderboard} byCategory={categories} />
        <p className="muted small">Steps are LLM calls per run (budget 12). Combinations with no runs yet are not listed.</p>
      </Card>
    </>
  );
}
