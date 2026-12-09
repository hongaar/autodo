/** Helpers for mock answers built from the world: area ids and the area filter of API-005. */

import { type AreaKey, world } from "./index";

export function areaId(key: AreaKey | null): number | null {
  return key === null ? null : (world.areas.find((a) => a.key === key)?.id ?? null);
}

/** Keep an item for the area in view, as the API does with `?area=` (API-005). */
export function inArea(key: AreaKey | null, area: number | null | undefined): boolean {
  return area === null || area === undefined || areaId(key) === area;
}

export function eur(minor: number) {
  return { minor, currency: "EUR" };
}
