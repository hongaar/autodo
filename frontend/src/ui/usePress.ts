import { useCallback, useState } from "react";

/**
 * What a press starts. A press that waits on the server returns its work, so its button can show it (UIX-037).
 */
export type OnPress<A extends unknown[] = []> = (...args: A) => unknown;

/** `busy` from the press until the work it returned is done, failed or not; a press that returns none is never busy. */
export function usePress<A extends unknown[]>(onPress: OnPress<A> | undefined) {
  const [busy, setBusy] = useState(false);
  const press = useCallback(
    (...args: A) => {
      const work = onPress?.(...args);
      if (!(work instanceof Promise)) return;
      setBusy(true);
      void work.finally(() => setBusy(false));
    },
    [onPress],
  );
  return [busy, press] as const;
}
