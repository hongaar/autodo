/** Writes the synthetic world as JSON for the dev seed (`python -m tools.world`, DEV-006). */
import { writeFileSync } from "node:fs";
import { WORLD_JSON, worldJson } from "../src/world/export";

writeFileSync(new URL(`../${WORLD_JSON}`, import.meta.url), worldJson());
console.log(`wrote ${WORLD_JSON}`);
