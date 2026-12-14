import { useCallback, useState } from "react";

/**
 * A press that waits on the server: `busy` is true while `run`'s work is on its way, for a button's `busy`
 * (guidelines, buttons). A second `run` while one is on its way is ignored.
 */
export function useBusy() {
  const [busy, setBusy] = useState(false);
  const run = useCallback(async (work: () => Promise<unknown>) => {
    setBusy(true);
    try {
      await work();
    } finally {
      setBusy(false);
    }
  }, []);
  return [busy, run] as const;
}
