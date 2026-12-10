import { world } from "../world";
import type { Endpoints } from "./contract";
import type { Mocks } from "./mocks";

/** The shell's mock answers: Alex with Household and Business, as the seed makes them. */
const state = { area: null as number | null, stocks: new Map<number, string>(), onlyHousehold: false };

export function resetShellMock(): void {
  state.area = null;
  state.stocks.clear();
  state.onlyHousehold = false;
}

/** Answer as a fresh instance would: the one default area, `Household` (UIX-026.d). */
export function answerWithOneArea(): void {
  state.onlyHousehold = true;
}

export const mock: Mocks<Endpoints> = {
  "shell.get": () => ({
    user: world.user.login,
    name: world.user.name,
    language: "en",
    theme: null,
    areas: world.areas
      .filter((a) => !state.onlyHousehold || a.name === "Household")
      .sort((a, b) => a.name.localeCompare(b.name))
      .map((a) => ({ id: a.id, name: a.name, stock: (state.stocks.get(a.id) ?? a.stock) as typeof a.stock })),
    area: state.area,
  }),
  "shell.area": ({ body }) => {
    state.area = body.area;
    return { ok: true };
  },
  "shell.stock": ({ params, body }) => {
    state.stocks.set(Number(params.area), body.stock);
    return { ok: true };
  },
  "shell.logout": () => ({ ok: true }),
};
