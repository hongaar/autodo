import type { ScreenRoute } from "../../app/routes";
import { Office } from "./Office";

/** The Back office and its sections (CFG-007), opened from your menu (UIX-027). */
export const route: ScreenRoute[] = [
  { path: "/office", element: <Office />, chrome: "plain" },
  { path: "/office/:section", element: <Office />, chrome: "plain" },
];
