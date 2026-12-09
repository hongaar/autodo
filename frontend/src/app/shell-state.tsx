/**
 * What every screen knows about the shell (API-006): who is here, the areas, and the area in view.
 * Picking an area sets the paper of the whole page (UIX-026) and is stored for the user.
 */

import { createContext, type ReactNode, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { client } from "./api";
import { type Area, type Endpoints, endpoints, type Shell } from "./contract";

const api = client<Endpoints>(endpoints);

export type Stock = Area["stock"] | "pink";

export interface ShellState {
  shell: Shell | undefined;
  /** The area in view, or `null` for All areas. */
  area: number | null;
  chooseArea: (area: number | null) => void;
  /** The area with this id, for an item's edge and name. */
  areaById: (id: number | null | undefined) => Area | undefined;
  /** The paper of the page: the stock of the area in view, pink for All areas. */
  stock: Stock;
}

const Context = createContext<ShellState>({
  shell: undefined,
  area: null,
  chooseArea: () => {},
  areaById: () => undefined,
  stock: "pink",
});

export function ShellProvider({ children }: { children: ReactNode }) {
  const [shell, setShell] = useState<Shell>();
  const [area, setArea] = useState<number | null>(null);
  useEffect(() => {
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
    return { shell, area, chooseArea, areaById, stock: areaById(area)?.stock ?? "pink" };
  }, [shell, area, chooseArea]);
  useEffect(() => {
    document.documentElement.dataset.stock = value.stock;
  }, [value.stock]);
  return <Context.Provider value={value}>{children}</Context.Provider>;
}

export function useShell(): ShellState {
  return useContext(Context);
}
