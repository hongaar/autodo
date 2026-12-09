import type { ScreenRoute } from "../../app/routes";
import { FirstRun } from "./FirstRun";
import { Login, Recovery } from "./Login";
import { Setup } from "./Setup";

/** Setting up this computer, logging in, and First run (screens.md §10), without the bar or the rail. */
export const route: ScreenRoute[] = [
  { path: "/firstrun", element: <FirstRun />, chrome: "plain" },
  { path: "/setup", element: <Setup />, chrome: "plain" },
  { path: "/login", element: <Login />, chrome: "plain" },
  { path: "/recovery", element: <Recovery />, chrome: "plain" },
];
