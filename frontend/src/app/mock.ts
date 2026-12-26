import { mockSetting } from "../screens/settings/mock";
import { world } from "../world";
import type { Endpoints } from "./contract";
import type { Mocks } from "./mocks";

/** One area as the mocks keep it: the shell, the Back office's Areas and every screen read the same list. */
export interface MockArea {
  id: number;
  name: string;
  stock: "mint" | "sky" | "butter" | "lilac";
  default: boolean;
  charter: string;
  /** `Todos from mail`; the default when it is left out. */
  todos?: "clear" | "every" | "never";
  earlier: { text: string; by: string; at: string }[];
}

const startAreas = (): MockArea[] =>
  world.areas.map((a) => ({
    id: a.id,
    name: a.name,
    stock: a.stock,
    default: a.key === "household",
    charter:
      a.key === "household"
        ? "Our family in Voorbeeld: Alex, Sam, Noor and Daan. Bills, school, the house and the car."
        : "Studio Vos Design, a one-person design studio. Invoices, costs and VAT every quarter.",
    earlier:
      a.key === "household"
        ? [
            {
              text: "Our family in Voorbeeld. Bills, school and the house.",
              by: "Alex",
              at: "2026-12-02T14:05:00Z",
            },
          ]
        : [],
  }));

/** The shell's mock answers: Alex with Household and Business, as the seed makes them. */
const state = { area: null as number | null, areas: startAreas(), onlyHousehold: false, picture: true };

export function resetShellMock(): void {
  state.area = null;
  state.areas = startAreas();
  state.onlyHousehold = false;
  state.picture = true;
}

/** Alex's stored motion, which the shell puts on the page (UIX-030.c). Component tests keep it off. */
let motion = true;

export function mockMotion(on: boolean): void {
  motion = on;
}

/** Whether Alex has a picture: the shell and Your profile read the same answer. */
export function mockPicture(): boolean {
  return state.picture;
}

export function setMockPicture(picture: boolean): void {
  state.picture = picture;
}

/** Answer as a fresh instance would: the one default area, `Household` (UIX-026.d). */
export function answerWithOneArea(): void {
  state.onlyHousehold = true;
}

/** The areas, in name order, as the mocks share them. */
export function mockAreas(): MockArea[] {
  return state.areas
    .filter((a) => !state.onlyHousehold || a.name === "Household")
    .sort((a, b) => a.name.localeCompare(b.name));
}

/** Change the shared list of areas (the Back office's Areas mock). */
export function setMockAreas(next: MockArea[]): void {
  state.areas = next;
}

export const mock: Mocks<Endpoints> = {
  "shell.get": () => ({
    user: world.user.login,
    name: world.user.name,
    picture: state.picture,
    language: "en",
    time_format: mockSetting("region.time_format") === "12h" ? "12h" : "24h",
    theme: null,
    text_size: "normal",
    motion,
    areas: mockAreas().map((a) => ({ id: a.id, name: a.name, stock: a.stock })),
    area: state.area,
  }),
  "shell.area": ({ body }) => {
    state.area = body.area;
    return { ok: true };
  },
  "shell.logout": () => ({ ok: true }),
};
