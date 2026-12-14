import type { ScreenRoute } from "../../app/routes";
import { Calendar } from "./Calendar";

/** The Calendar (EVT-007): the week fills the window on a wide screen. */
export const route: ScreenRoute[] = [
  { path: "/calendar", element: <Calendar />, place: "calendar", fill: true },
];
