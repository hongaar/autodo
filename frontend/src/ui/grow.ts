/**
 * An opened sheet grows out of the row that was pressed, and goes back into it when it closes (UIX-034). The sheet is
 * a frame around its content: the frame itself runs from the row's place to its own, with a picture of the row on it
 * that gives way to the sheet. Without a row on the screen it slides in and out on the right.
 */
import { still, textZoom } from "./motion";
import { canAnimate, picture } from "./picture";

const GROW_MS = 380;
const SHRINK_MS = 280;
const SLIDE_MS = 280;
const EASE = "cubic-bezier(0.2, 0.75, 0.2, 1)";

/** What was pressed last, by hand or by key: not every browser gives a pressed button the focus. */
let pressed: { what: Element; at: number } | undefined;
if (typeof window !== "undefined")
  window.addEventListener(
    "click",
    (event) => {
      if (event.target instanceof Element) pressed = { what: event.target, at: performance.now() };
    },
    { capture: true },
  );

/** The row, card or event that was just pressed; the button or link itself when it stands alone. */
export function pressedRow(): HTMLElement | null {
  if (!pressed || performance.now() - pressed.at > 1000) return null;
  return pressed.what.closest<HTMLElement>("article, li") ?? pressed.what.closest<HTMLElement>("button, a");
}

/** Whether a sheet can run to or from this row: it is on the page, and at least partly on the screen. */
function within(row: HTMLElement | null): row is HTMLElement {
  if (!row?.isConnected) return false;
  const r = row.getBoundingClientRect();
  return (
    r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth
  );
}

/** A frame at this place on the screen, in the lengths of the page. */
function frameAt(at: DOMRect): Keyframe {
  const zoom = textZoom();
  const { clientWidth, clientHeight } = document.documentElement;
  return {
    top: `${at.top / zoom}px`,
    right: `${(clientWidth - at.right) / zoom}px`,
    bottom: `${(clientHeight - at.bottom) / zoom}px`,
    width: `${at.width / zoom}px`,
  };
}

/**
 * Move `sheet` out of `row`, or back into it; the promise ends when it is there. A sheet that was still on its way
 * out starts back from where it was (`was`).
 */
function run(
  sheet: HTMLElement,
  row: HTMLElement | null,
  way: "out" | "back",
  was?: DOMRect,
): Promise<unknown> {
  const direction = way === "out" ? "normal" : "reverse";
  if (!within(row)) {
    const slide = sheet.animate(
      { transform: ["translateX(105%)", "none"] },
      {
        duration: SLIDE_MS,
        easing: way === "out" ? EASE : "cubic-bezier(0.1, 0.4, 0.5, 1)",
        direction,
        fill: "backwards",
      },
    );
    return slide.finished;
  }
  const zoom = textZoom();
  const at = row.getBoundingClientRect();
  const look = getComputedStyle(row);
  const from = { ...frameAt(at), borderRadius: look.borderRadius === "0px" ? "12px" : look.borderRadius };
  const face = picture(row).box;
  Object.assign(face.style, {
    position: "absolute",
    inset: "-2px auto auto -2px",
    width: `${at.width / zoom}px`,
    height: `${at.height / zoom}px`,
    listStyle: "none",
  });
  // It keeps the colour it has in its row: cards on a sheet have another.
  face.style.setProperty("--card", look.getPropertyValue("--card") || "var(--sheet)");
  sheet.append(face);
  sheet.dataset.growing = way;
  const timing: KeyframeAnimationOptions = {
    duration: way === "out" ? GROW_MS : SHRINK_MS,
    direction,
    fill: "backwards",
  };
  // Back, the timing runs in reverse and so does its easing: these start fast both ways.
  const easing = way === "out" ? EASE : "cubic-bezier(0.8, 0, 0.8, 0.25)";
  const frame = sheet.animate([from, was ? frameAt(was) : {}], { ...timing, easing });
  face.animate({ opacity: [1, 1, 0, 0], offset: [0, 0.08, 0.35, 1] }, { ...timing, fill: "both" });
  const done = () => {
    face.remove();
    delete sheet.dataset.growing;
  };
  // Back in its row, the sheet stays as it is until it is taken away.
  if (way === "out") void frame.finished.then(done, done);
  return frame.finished;
}

/** A sheet that is gone from the page and whose picture has yet to leave. */
let leaving: { of: HTMLElement; drop: () => void } | undefined;

/** A sheet opens. In the place of one that closes at the same moment without a row of its own, it is simply there. */
export function open(sheet: HTMLElement, row: HTMLElement | null): void {
  const before = leaving;
  leaving = undefined;
  if (still() || !canAnimate() || (before && (before.of === sheet || !within(row)))) {
    before?.drop();
    return;
  }
  // The one that was open lies under it until it is there.
  const there = run(sheet, row, "out");
  void there.catch(() => undefined).then(() => before?.drop());
}

/** A sheet closes, however that came about: its picture goes back into its row while the page is already yours. */
export function close(sheet: HTMLElement, row: HTMLElement | null): void {
  if (still() || !canAnimate()) return;
  const was = sheet.dataset.growing ? sheet.getBoundingClientRect() : undefined;
  const { box, hang } = picture(sheet);
  const old = box.firstElementChild as HTMLElement;
  // A sheet that closes while it grows: only its content is taken along.
  for (const extra of old.querySelectorAll(":scope > [data-picture]")) extra.remove();
  box.dataset.picture = "sheet";
  hang();
  const drop = () => box.remove();
  const mine = { of: sheet, drop };
  leaving = mine;
  // Once this change is on the page, the row is there or it is not, and another sheet has opened or it has not.
  queueMicrotask(() => {
    if (leaving !== mine) return;
    leaving = undefined;
    run(old, row, "back", was).then(drop, drop);
  });
}
