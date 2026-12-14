/**
 * Screens are found by folder: every `screens/<name>/route.tsx` (and the kit's gallery) exports `route`.
 * Adding a screen edits no shared list (design D1).
 */

import type { ReactNode } from "react";

export type PlaceName = "today" | "calendar" | "mail" | "papers" | "money";

export interface ScreenRoute {
  /** The screen's address, e.g. `"/mail"` or `"/mail/:mail"`. */
  path: string;
  element: ReactNode;
  /** The place in the bar or rail that is current on this screen. */
  place?: PlaceName;
  /** `daily` sits in the bar or rail; `plain` is the Back office and First run, without them. */
  chrome?: "daily" | "plain";
  /** On a wide screen the screen fills the window below the find field, and the page does not scroll (EVT-007.a). */
  fill?: boolean;
}

const modules = import.meta.glob<{ route: ScreenRoute | ScreenRoute[] }>(
  ["../screens/*/route.tsx", "../ui/gallery/route.tsx"],
  { eager: true },
);

export const screenRoutes: ScreenRoute[] = Object.values(modules).flatMap((m) =>
  Array.isArray(m.route) ? m.route : [m.route],
);
