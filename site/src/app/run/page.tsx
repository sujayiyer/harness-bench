import CommandBuilder from "@/components/CommandBuilder";
import EnvPanel from "@/components/EnvPanel";
import { Card, PageHeader } from "@/components/ui";
import { meta } from "@/lib/data";

export default function RunPage() {
  return (
    <>
      <PageHeader title="Run it yourself" subtitle="Everything runs on your machine for free. Local Ollama models need no keys." />
      <div className="grid two">
        <Card title="1 · Your environment" subtitle="Builds a .env file in this tab. Nothing is stored or sent anywhere.">
          <EnvPanel />
        </Card>
        <Card title="2 · Choose what to run" subtitle="Pick models and harnesses to get the exact commands.">
          <CommandBuilder models={meta.models} harnesses={meta.harnesses} />
        </Card>
      </div>
    </>
  );
}
