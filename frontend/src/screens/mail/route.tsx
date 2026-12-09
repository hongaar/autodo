import type { ScreenRoute } from "../../app/routes";
import { Mail } from "./Mail";

export const route: ScreenRoute[] = [
  { path: "/mail", element: <Mail />, place: "mail" },
  { path: "/mail/:mail", element: <Mail />, place: "mail" },
];
