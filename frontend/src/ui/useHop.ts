import { type RefObject, useContext, useLayoutEffect, useRef } from "react";
import { still, textZoom } from "./motion";
import { canAnimate } from "./picture";
import { StepsContext } from "./useDeal";

const HOP_MS = 320;

/**
 * The ink behind the current one of a row (a place, a folder, a section) hops along (UIX-033). While it does, a copy
 * of the row in the current one's colours lies over it, and only the part under the ink shows: so every word the ink
 * passes stays readable. Each choice carries `data-hop` with its value. A row that is made anew on each page (the Back
 * office's sections) has a `name` to be remembered by.
 */
export function useHop<T extends HTMLElement>(
  current: string | null | undefined,
  name?: string,
): RefObject<T | null> {
  const row = useRef<T>(null);
  const last = useRef<string>(undefined);
  const steps = useContext(StepsContext);
  useLayoutEffect(() => {
    const before = last.current ?? (name ? steps.get(`hop:${name}`) : undefined);
    last.current = current ?? undefined;
    if (name && current != null) steps.set(`hop:${name}`, current);
    const box = row.current;
    if (!box || before === undefined || current == null || before === current) return;
    if (still() || !canAnimate()) return;
    const find = (value: unknown) =>
      box.querySelector<HTMLElement>(`[data-hop="${CSS.escape(String(value))}"]`);
    const [from, to] = [find(before), find(current)];
    if (!from || !to) return;
    const zoom = textZoom();
    const edge = box.getBoundingClientRect();
    const [width, height] = [box.scrollWidth, box.scrollHeight];
    /** A choice's place in the row, as the four sides cut off around it. */
    const around = (el: HTMLElement) => {
      const r = el.getBoundingClientRect();
      const left = (r.left - edge.left) / zoom + box.scrollLeft - box.clientLeft;
      const top = (r.top - edge.top) / zoom + box.scrollTop - box.clientTop;
      return [top, width - left - r.width / zoom, height - top - r.height / zoom, left];
    };
    const [a, b] = [around(from), around(to)];
    const both = a.map((side, i) => Math.min(side, b[i] as number));
    const look = getComputedStyle(to);
    const cut = (sides: number[]) => ({
      clipPath: `inset(${sides.map((side) => `${side.toFixed(2)}px`).join(" ")} round ${look.borderRadius})`,
    });
    const ink = box.cloneNode(true) as HTMLElement;
    for (const el of [ink, ...ink.querySelectorAll("[id], [data-hop]")]) {
      el.removeAttribute("id");
      el.removeAttribute("data-hop");
    }
    ink.dataset.hopInk = "";
    ink.setAttribute("aria-hidden", "true");
    ink.inert = true;
    Object.assign(ink.style, {
      width: `${width}px`,
      height: `${height}px`,
      background: look.backgroundColor,
      color: look.color,
      maskImage: "none",
      overflow: "hidden",
      border: "none",
    });
    box.style.setProperty("--hop-plain", getComputedStyle(from).color);
    box.append(ink);
    box.dataset.hopping = "";
    const hop = ink.animate(
      [
        { ...cut(a), easing: "cubic-bezier(0.5, 0, 0.7, 0.6)" },
        { ...cut(both), offset: 0.4, easing: "cubic-bezier(0.2, 0.7, 0.2, 1)" },
        cut(b),
      ],
      { duration: HOP_MS, fill: "both" },
    );
    const done = () => {
      ink.remove();
      delete box.dataset.hopping;
      box.style.removeProperty("--hop-plain");
    };
    hop.onfinish = done;
    return () => {
      hop.cancel();
      done();
    };
  }, [current, name, steps]);
  return row;
}
