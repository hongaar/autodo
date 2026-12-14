import type { ScreenRoute } from "../../app/routes";
import { Office } from "./Office";
import { ProfilePage } from "./Profile";

/** The Back office and its sections (CFG-007), and Your profile (CFG-032), both opened from your menu (UIX-027). */
export const route: ScreenRoute[] = [
  { path: "/office", element: <Office />, chrome: "plain" },
  { path: "/office/:section", element: <Office />, chrome: "plain" },
  { path: "/profile", element: <ProfilePage />, chrome: "plain" },
];
