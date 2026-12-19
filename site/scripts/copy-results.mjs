// Copy ../results/*.json into src/data so the static build only ever reads runner output.
import { cpSync, existsSync, readdirSync } from "node:fs";
const src = new URL("../../results/", import.meta.url);
const dst = new URL("../src/data/", import.meta.url);
if (!existsSync(src)) {
  console.log("results/ not found; keeping existing src/data");
} else {
  for (const f of readdirSync(src).filter((f) => f.endsWith(".json"))) cpSync(new URL(f, src), new URL(f, dst));
  console.log("copied results into src/data");
}
