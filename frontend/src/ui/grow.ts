/**
 * An opened sheet grows out of the row that was pressed, and shrinks back into it (UIX-034): a box runs between
 * the two places, and the sheet shows through it, held at the box's corner.
 */
import { GROW_MS, SHRINK_MS, still, textZoom } from "./motion";

interface Box {
  left: number;
  top: number;
  width: number;
  height: number;
}

/** The row, card or event an opener belongs to; the opener itself when it stands alone. */
export function rowOf(opener: Element | null): HTMLElement | null {
  if (!(opener instanceof HTMLElement) || opener === document.body) return null;
  return opener.closest<HTMLElement>("article, li") ?? opener;
}

/** Whether a sheet can run to or from this row: it is on the page, and at least partly on the screen. */
function within(row: HTMLElement | null): row is HTMLElement {
  if (!row?.isConnected || !row.animate || still()) return false;
  const r = row.getBoundingClientRect();
  return (
    r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth
  );
}

/**
 * Run `sheet` out of `row`, or back into it. Returns `false` when there is no row to run to (the sheet then
 * slides), else a way to stop early. It starts `since` ms along; `then` runs when it has arrived.
 */
export function run(
  sheet: HTMLElement,
  row: HTMLElement | null,
  way: "out" | "back",
  since: number,
  then?: () => void,
): false | (() => void) {
  if (!within(row)) return false;
  // Its own slide would shift the measure.
  sheet.style.animation = "none";
  const at = sheet.getBoundingClientRect();
  const from = row.getBoundingClientRect();
  const zoom = textZoom();
  const look = getComputedStyle(sheet);
  const box = document.createElement("div");
  box.dataset.grow = way;
  box.setAttribute("aria-hidden", "true");
  Object.assign(box.style, {
    position: "fixed",
    zIndex: "19",
    boxSizing: "border-box",
    pointerEvents: "none",
    background: look.backgroundColor,
    border: `2px solid ${look.color}`,
  });
  // Outside the body, which large text zooms, so its lengths are the measured ones.
  document.documentElement.append(box);
  const place = (r: Box, radius: string) => ({
    left: `${r.left}px`,
    top: `${r.top}px`,
    width: `${r.width}px`,
    height: `${r.height}px`,
    borderRadius: radius,
  });
  const cut = (r: Box) => {
    const right = Math.max(0, at.width - r.width) / zoom;
    const bottom = Math.max(0, at.height - r.height) / zoom;
    return {
      transform: `translate(${(r.left - at.left) / zoom}px, ${(r.top - at.top) / zoom}px)`,
      clipPath: `inset(0 ${right}px ${bottom}px 0 round 18px)`,
    };
  };
  const timing: KeyframeAnimationOptions = {
    duration: way === "out" ? GROW_MS : SHRINK_MS,
    easing: way === "out" ? "cubic-bezier(0.3, 1.12, 0.4, 1)" : "cubic-bezier(0.4, 0, 0.3, 1)",
    direction: way === "out" ? "normal" : "reverse",
    fill: "both",
  };
  const end = look.borderRadius;
  const running = [
    box.animate([place(from, "18px"), place(at, end)], timing),
    sheet.animate([cut(from), cut(at)], timing),
    sheet.animate({ opacity: [0, 0, 1, 1], offset: [0, 0.1, 0.55, 1] }, { ...timing, easing: "linear" }),
    box.animate({ opacity: [0, 1, 1], offset: [0, 0.08, 1] }, { ...timing, easing: "linear" }),
  ];
  for (const one of running) one.currentTime = since;
  const clear = () => {
    for (const one of running) one.cancel();
    box.remove();
  };
  (running[1] as Animation).onfinish = () => {
    if (way === "out") {
      clear();
      return;
    }
    // Back in its row the sheet is clear already, and stays so until its caller takes it away.
    box.remove();
    then?.();
  };
  return clear;
}
