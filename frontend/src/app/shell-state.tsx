/**
 * What every screen knows about the shell (API-006): who is here, the areas, and the area in view.
 * Picking an area sets the paper of the whole page (UIX-026) and is stored for the user. With one area there is
 * nothing to pick: the paper is that area's stock and lists are not narrowed.
 */

import { createContext, type ReactNode, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { client } from "./api";
import { type Area, type Endpoints, endpoints, type Shell } from "./contract";

const api = client<Endpoints>(endpoints);

/** Pages that are shown before anyone is logged in, so there is no shell to load (CFG-020, CFG-021). */
const OPEN_PAGES = /^\/next\/(setup|login|recovery)\/?$/;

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
}

const Context = createContext<ShellState>({
  shell: undefined,
  area: null,
  several: false,
  chooseArea: () => {},
  areaById: () => undefined,
  stock: "pink",
});

export function ShellProvider({ children }: { children: ReactNode }) {
  const [shell, setShell] = useState<Shell>();
  const [area, setArea] = useState<number | null>(null);
  useEffect(() => {
    if (OPEN_PAGES.test(window.location.pathname)) return;
    api.call("shell.get").then((found) => {
      setShell(found);
      setArea(found.area);
    });
  }, []);
  const chooseArea = useCallback((next: number | null) => {
    setArea(next);
    void api.call("shell.area", { body: { area: next } });
  }, []);
  const value = useMemo<ShellState>(() => {
    const areaById = (id: number | null | undefined) => shell?.areas.find((a) => a.id === id);
    const areas = shell?.areas ?? [];
    const several = areas.length > 1;
    const inView = several ? area : null;
    const only = areas.length === 1 ? areas[0] : undefined;
    const stock = only?.stock ?? areaById(inView)?.stock ?? "pink";
    return { shell, area: inView, several, chooseArea, areaById, stock };
  }, [shell, area, chooseArea]);
  useEffect(() => {
    document.documentElement.dataset.stock = value.stock;
  }, [value.stock]);
  return <Context.Provider value={value}>{children}</Context.Provider>;
}

export function useShell(): ShellState {
  return useContext(Context);
}
