import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError } from "./api";
import { useScreenTopic, useStale } from "./live";

export interface Answer<T> {
  data: T | undefined;
  error: ApiError | undefined;
  loading: boolean;
  reload: () => void;
}

/** How many answers are on their way, so a page that moves in can wait for its content (`app/moves.ts`). */
let loadingNow = 0;
export function answersLoading(): boolean {
  return loadingNow > 0;
}

/**
 * Load an answer and load it again when `deps` change: `useAnswer(() => api.call("x"), [area])`. When the screen's
 * topic is announced as stale, it loads again quietly: the answer on show stays until the new one is in, and
 * `loading` stays false (UIX-032).
 */
export function useAnswer<T>(load: () => Promise<T>, deps: readonly unknown[]): Answer<T> {
  const [data, setData] = useState<T>();
  const [error, setError] = useState<ApiError>();
  const [loading, setLoading] = useState(true);
  const [round, setRound] = useState(0);
  const quiet = useRef(false);
  useEffect(() => {
    let live = true;
    const still = quiet.current;
    quiet.current = false;
    if (!still) setLoading(true);
    loadingNow += 1;
    load()
      .then((found) => {
        if (!live) return;
        setData(found);
        setError(undefined);
      })
      .catch((found: unknown) => {
        // A quiet load that fails keeps the answer on show; the next announcement tries again.
        if (live && !still) setError(found instanceof ApiError ? found : new ApiError(0, "unreachable"));
      })
      .finally(() => {
        loadingNow -= 1;
        if (live) setLoading(false);
      });
    return () => {
      live = false;
    };
  }, [...deps, round]);
  const reload = useCallback(() => setRound((n) => n + 1), []);
  useStale(useScreenTopic(), () => {
    quiet.current = true;
    setRound((n) => n + 1);
  });
  return { data, error, loading, reload };
}
