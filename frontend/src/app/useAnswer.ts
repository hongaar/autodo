import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { ApiError, type Asked } from "./api";
import { useScreenTopic, useStale } from "./live";

export interface Answer<T> {
  data: T | undefined;
  error: ApiError | undefined;
  loading: boolean;
  /** The `deps` that `data` answers: they lag behind the screen's own until the next answer is in. */
  of: readonly unknown[] | undefined;
  /** Ask again; resolves when the new answer is in, so a press can wait until it shows. */
  reload: () => Promise<void>;
}

/**
 * Load an answer and load it again when `deps` change: `useAnswer(() => api.call("x"), [area])`. When the screen's
 * topic is announced as stale, it loads again quietly: the answer on show stays until the new one is in, and
 * `loading` stays false (UIX-032). What was asked before shows at once, in the first frame, and is then loaded again
 * just as quietly (UIX-035).
 */
export function useAnswer<T>(load: () => Asked<T>, deps: readonly unknown[]): Answer<T> {
  const [found, setFound] = useState<{ data: T; of: readonly unknown[] }>();
  const [error, setError] = useState<ApiError>();
  const [loading, setLoading] = useState(true);
  const [round, setRound] = useState(0);
  const quiet = useRef(false);
  const waiting = useRef<(() => void)[]>([]);
  const settle = useCallback(() => {
    for (const done of waiting.current.splice(0)) done();
  }, []);
  useEffect(() => settle, [settle]);
  useLayoutEffect(() => {
    let live = true;
    const answer = load();
    const { known } = answer;
    if (known !== undefined && !quiet.current) setFound({ data: known, of: deps });
    const still = quiet.current || known !== undefined;
    quiet.current = false;
    setLoading(!still);
    if (known !== undefined) setError(undefined);
    answer
      .then((data) => {
        if (!live) return;
        setFound({ data, of: deps });
        setError(undefined);
      })
      .catch((found: unknown) => {
        // A quiet load that fails keeps the answer on show; the next announcement tries again.
        if (live && !still) setError(found instanceof ApiError ? found : new ApiError(0, "unreachable"));
      })
      .finally(() => {
        if (!live) return;
        setLoading(false);
        settle();
      });
    return () => {
      live = false;
    };
  }, [...deps, round]);
  const reload = useCallback(
    () =>
      new Promise<void>((done) => {
        waiting.current.push(done);
        setRound((n) => n + 1);
      }),
    [],
  );
  useStale(useScreenTopic(), () => {
    quiet.current = true;
    setRound((n) => n + 1);
  });
  return { data: found?.data, of: found?.of, error, loading, reload };
}
