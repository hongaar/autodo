import { useEffect, useState } from "react";

export const WIDE = "(min-width: 900px)";

/** Phone below 900px, wide from 900px (design D6); a screen that needs more room gives its own query. */
export function useWide(from: string = WIDE): boolean {
  const [wide, setWide] = useState(() => window.matchMedia(from).matches);
  useEffect(() => {
    const query = window.matchMedia(from);
    const changed = () => setWide(query.matches);
    query.addEventListener("change", changed);
    return () => query.removeEventListener("change", changed);
  }, [from]);
  return wide;
}
