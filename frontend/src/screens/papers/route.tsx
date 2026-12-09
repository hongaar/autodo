import type { ScreenRoute } from "../../app/routes";
import { Papers } from "./Papers";

/** Papers (screens.md 5): the shelf at `/papers`, a folder at `/papers/folders/<path>`, a paper at `?paper=`. */
export const route: ScreenRoute[] = [
  { path: "/papers", element: <Papers />, place: "papers" },
  { path: "/papers/folders/*", element: <Papers />, place: "papers" },
];
