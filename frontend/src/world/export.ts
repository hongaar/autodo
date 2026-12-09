import { world } from "./index";

/** Where the world is written for the Python seed, relative to `frontend/`. */
export const WORLD_JSON = "../tests/fixtures/synthetic/world.json";

export function worldJson(): string {
  return `${JSON.stringify(world, null, 2)}\n`;
}
