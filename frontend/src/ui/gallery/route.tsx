import type { ScreenRoute } from "../../app/routes";
import { Gallery } from "./Gallery";

/** The kit's gallery, behind the login (UIX-024). `/gallery/:row` opens a row (UIX-028). */
export const route: ScreenRoute[] = [
  { path: "/gallery", element: <Gallery />, chrome: "plain" },
  { path: "/gallery/:row", element: <Gallery />, chrome: "plain" },
];
