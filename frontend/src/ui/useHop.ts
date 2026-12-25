import { type RefObject, useLayoutEffect, useRef } from "react";
import { still, textZoom } from "./motion";

/** What was current last, for a row that is made anew with each page (the Back office's sections). */
const remembered = new Map<string, string>();
const HOP_MS = 380;

/**
 * The marker behind the current one of a row (a place, a folder, a section) hops along (UIX-033): it stretches to
 * the next one and snaps in. Each choice carries `data-hop` with its value. The marker is there only while it
 * hops; before and after, the current one simply has its own background.
 */
export function useHop<T extends HTMLElement>(
  current: string | null | undefined,
  name?: string,
): RefObject<T | null> {
  const row = useRef<T>(null);
  const last = useRef<string>(undefined);
  useLayoutEffect(() => {
    const before = name ? remembered.get(name) : last.current;
    if (current == null) return;
    last.current = current;
    if (name) remembered.set(name, current);
    const box = row.current;
    if (!box || before === undefined || before === current || still()) return;
    const find = (value: string) => box.querySelector<HTMLElement>(`[data-hop="${CSS.escape(value)}"]`);
    const [from, to] = [find(before), find(current)];
    if (!from || !to || !box.animate) return;
    const zoom = textZoom();
    const edge = box.getBoundingClientRect();
    const place = (el: HTMLElement) => {
      const r = el.getBoundingClientRect();
      const x = (r.left - edge.left) / zoom + box.scrollLeft - box.clientLeft;
      const y = (r.top - edge.top) / zoom + box.scrollTop - box.clientTop;
      return { x, y, right: x + r.width / zoom, bottom: y + r.height / zoom };
    };
    const [a, b] = [place(from), place(to)];
    const both = {
      x: Math.min(a.x, b.x),
      y: Math.min(a.y, b.y),
      right: Math.max(a.right, b.right),
      bottom: Math.max(a.bottom, b.bottom),
    };
    const frame = (r: typeof a) => ({
      transform: `translate(${r.x}px, ${r.y}px)`,
      width: `${r.right - r.x}px`,
      height: `${r.bottom - r.y}px`,
    });
    const ink = document.createElement("span");
    ink.dataset.hopInk = "";
    ink.setAttribute("aria-hidden", "true");
    // The colour it ends on, not the one a running change of background happens to be at.
    to.style.transition = "none";
    const look = getComputedStyle(to);
    ink.style.background = look.backgroundColor;
    ink.style.borderRadius = look.borderRadius;
    to.style.transition = "";
    box.append(ink);
    box.dataset.hopping = "";
    const hop = ink.animate(
      [
        { ...frame(a), easing: "cubic-bezier(0.5, 0, 0.6, 1)" },
        { ...frame(both), offset: 0.42, easing: "cubic-bezier(0.2, 1.3, 0.5, 1)" },
        frame(b),
      ],
      { duration: HOP_MS, fill: "both" },
    );
    const done = () => {
      ink.remove();
      if (!box.querySelector("[data-hop-ink]")) delete box.dataset.hopping;
    };
    hop.onfinish = done;
    return () => {
      hop.cancel();
      done();
    };
  }, [current, name]);
  return row;
}
