import TaskBrowser from "@/components/TaskBrowser";
import { PageHeader } from "@/components/ui";
import { tasks } from "@/lib/data";

export default function TasksPage() {
  return (
    <>
      <PageHeader title="Tasks" subtitle="50 core tasks plus 10 held out, all set in a fictional, deterministic world so models can't answer from memory." />
      <TaskBrowser tasks={tasks} />
    </>
  );
}
