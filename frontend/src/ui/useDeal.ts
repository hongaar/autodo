import { createContext, type RefObject, useContext, useLayoutEffect, useRef } from "react";
import { still } from "./motion";
import { canAnimate } from "./picture";

/** Where each named row of choices on this page was last, for parts that are made anew at each step. */
export const StepsContext = createContext(new Map<string, number | string>());

const DEAL_MS = 220;
/** What is dealt comes one by one, but the last is never more than this behind the first. */
const SPREAD_MS = 110;

/**
 * A folder, a week or a section (UIX-033): when `at` changes, what is in the element is dealt from the side you go
 * to, a later one from the right and an earlier one from the left. `at` is the position of what is *on show*: take it
 * from the answer (`answer.of`), not from what was pressed, or the old rows are dealt first. Arriving on a page deals
 * nothing: there the page itself moves.
 */
export function useDeal<T extends HTMLElement>(
  at: number | string | undefined,
  name?: string,
): RefObject<T | null> {
  const list = useRef<T>(null);
  const last = useRef<number | string>(undefined);
  const steps = useContext(StepsContext);
  useLayoutEffect(() => {
    if (at === undefined) return;
    const before = last.current ?? (name ? steps.get(name) : undefined);
    last.current = at;
    if (name) steps.set(name, at);
    if (!list.current || before === undefined || before === at || still() || !canAnimate()) return;
    const side = at > before ? 1 : -1;
    const dealt = [...list.current.children].slice(0, 24);
    dealt.forEach((one, i) => {
      one.animate(
        { opacity: [0, 1], translate: [`${side * 28}px 0`, "0 0"] },
        {
          duration: DEAL_MS,
          delay: i * Math.min(24, SPREAD_MS / dealt.length),
          easing: "cubic-bezier(0.2, 0.7, 0.2, 1)",
          fill: "backwards",
        },
      );
    });
  }, [at, name, steps]);
  return list;
}
