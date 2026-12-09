import { useCallback, useEffect, useState } from "react";
import { ApiError } from "./api";

export interface Answer<T> {
  data: T | undefined;
  error: ApiError | undefined;
  loading: boolean;
  reload: () => void;
}

/** Load an answer and load it again when `deps` change: `useAnswer(() => api.call("x"), [area])`. */
export function useAnswer<T>(load: () => Promise<T>, deps: readonly unknown[]): Answer<T> {
  const [data, setData] = useState<T>();
  const [error, setError] = useState<ApiError>();
  const [loading, setLoading] = useState(true);
  const [round, setRound] = useState(0);
  useEffect(() => {
    let live = true;
    setLoading(true);
    load()
      .then((found) => {
        if (!live) return;
        setData(found);
        setError(undefined);
      })
      .catch((found: unknown) => {
        if (live) setError(found instanceof ApiError ? found : new ApiError(0, "unreachable"));
      })
      .finally(() => {
        if (live) setLoading(false);
      });
    return () => {
      live = false;
    };
  }, [...deps, round]);
  const reload = useCallback(() => setRound((n) => n + 1), []);
  return { data, error, loading, reload };
}
