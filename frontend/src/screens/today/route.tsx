import type { ScreenRoute } from "../../app/routes";
import { Today } from "./Today";

/** Today, and a card of it opened (screens.md 1 and 2). */
export const route: ScreenRoute[] = [
  { path: "/", element: <Today />, place: "today" },
  { path: "/card/:card", element: <Today />, place: "today" },
];
