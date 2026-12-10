import type { Mocks } from "../../app/mocks";
import type { Endpoints } from "./contract";

export const mock: Mocks<Endpoints> = {
  "tls.get": () => ({ fingerprint: "AB:CD:EF:01:23:45:67:89" }),
};
