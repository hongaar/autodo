import type { ScreenRoute } from "../../app/routes";
import { Tls } from "./Tls";

/** The certificate screen, shown without login and before setup (CTR-004.c). */
export const route: ScreenRoute = { path: "/tls", element: <Tls />, chrome: "plain" };
