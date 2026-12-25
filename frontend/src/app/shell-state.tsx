/**
 * What every screen knows about the shell (API-006): who is here, the areas, and the area in view.
 * Picking an area sets the paper of the whole page (UIX-026) and is stored for the user. With one area there is
 * nothing to pick: the paper is that area's stock and lists are not narrowed.
 */

import { createContext, type ReactNode, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { client, OPEN_PAGES } from "./api";
import { type Area, type Endpoints, endpoints, type Shell } from "./contract";
import { useStale } from "./live";
import { moveArea } from "./moves";

const api = client<Endpoints>(endpoints);

export type Stock = Area["stock"] | "pink";

export interface ShellState {
  shell: Shell | undefined;
  /** The area in view, or `null` for All areas (and while there is only one area). */
  area: number | null;
  /** Whether the user has more than one area, so there is an area switch and edges. */
  several: boolean;
  chooseArea: (area: number | null) => void;
  /** The area with this id, for an item's edge and name. */
  areaById: (id: number | null | undefined) => Area | undefined;
  /** The paper of the page: the stock of the area in view, pink for All areas. */
  stock: Stock;
  /** Show a changed setting at once (UIX-030): the look, the language and the time format. */
  relook: (key: string, value: unknown) => void;
  /** Fetch the shell again after the areas or your picture changed in the Back office (CFG-033, UIX-027.c). */
  refresh: () => void;
  /** Counts the fetches, so a changed picture at the same address is fetched again (UIX-027.c). */
  version: number;
}

type Look = "look.night_shift" | "look.text_size" | "look.motion";
const NIGHT: Record<string, "dark" | "light" | undefined> = { always: "dark", never: "light" };

/** Put one look setting on the `<html>` element, as the server does on the entry page (UIX-023, UIX-030). */
export function applyLook(key: Look, value: unknown): void {
  const root = document.documentElement.dataset;
  const set = (name: "theme" | "text" | "motion", to: string | undefined) => {
    if (to === undefined) delete root[name];
    else root[name] = to;
  };
  if (key === "look.night_shift") set("theme", NIGHT[String(value)]);
  if (key === "look.text_size") set("text", value === "large" ? "large" : undefined);
  if (key === "look.motion") set("motion", value === false ? "off" : undefined);
}

/** Put the user's stored look on `<html>`, also when the entry page did not carry it (UIX-030.c). */
function applyShellLook(shell: Shell): void {
  const night = Object.keys(NIGHT).find((key) => NIGHT[key] === shell.theme) ?? "follow_device";
  applyLook("look.night_shift", night);
  applyLook("look.text_size", shell.text_size);
  applyLook("look.motion", shell.motion);
}

const Context = createContext<ShellState>({
  shell: undefined,
  area: null,
  several: false,
  chooseArea: () => {},
  areaById: () => undefined,
  stock: "pink",
  relook: () => {},
  refresh: () => {},
  version: 0,
});

export function ShellProvider({ children }: { children: ReactNode }) {
  const [shell, setShell] = useState<Shell>();
  const [area, setArea] = useState<number | null>(null);
  const [version, setVersion] = useState(0);
  const load = useCallback((first: boolean) => {
    api.call("shell.get").then((found) => {
      applyShellLook(found);
      setShell(found);
      setVersion((v) => v + 1);
      if (first) setArea(found.area);
    });
  }, []);
  useEffect(() => {
    if (OPEN_PAGES.test(window.location.pathname)) return;
    load(true);
  }, [load]);
  const relook = useCallback((key: string, value: unknown) => {
    if (key === "look.night_shift" || key === "look.text_size" || key === "look.motion")
      applyLook(key, value);
    if (key === "region.language" && (value === "en" || value === "nl")) {
      document.documentElement.lang = value;
      setShell((now) => (now ? { ...now, language: value } : now));
    }
    if (key === "region.time_format" && (value === "24h" || value === "12h"))
      setShell((now) => (now ? { ...now, time_format: value } : now));
  }, []);
  const refresh = useCallback(() => load(false), [load]);
  useStale("shell", refresh);
  const chooseArea = useCallback((next: number | null) => {
    moveArea(() => setArea(next));
    void api.call("shell.area", { body: { area: next } });
  }, []);
  const value = useMemo<ShellState>(() => {
    const areaById = (id: number | null | undefined) => shell?.areas.find((a) => a.id === id);
    const areas = shell?.areas ?? [];
    const several = areas.length > 1;
    const inView = several ? area : null;
    const only = areas.length === 1 ? areas[0] : undefined;
    const stock = only?.stock ?? areaById(inView)?.stock ?? "pink";
    return { shell, area: inView, several, chooseArea, areaById, stock, relook, refresh, version };
  }, [shell, area, chooseArea, relook, refresh, version]);
  useEffect(() => {
    document.documentElement.dataset.stock = value.stock;
  }, [value.stock]);
  return <Context.Provider value={value}>{children}</Context.Provider>;
}

export function useShell(): ShellState {
  return useContext(Context);
}

/** A time of day in the instance's time format (LNG-012): `13:30`, or `1:30 PM` with `12h`. */
export function useClock(): (at: Date, locale: string, options?: Intl.DateTimeFormatOptions) => string {
  const twelve = useShell().shell?.time_format === "12h";
  return (at, locale, options) =>
    at.toLocaleTimeString(locale, {
      hour: twelve ? "numeric" : "2-digit",
      minute: "2-digit",
      hourCycle: twelve ? "h12" : "h23",
      ...options,
    });
}
