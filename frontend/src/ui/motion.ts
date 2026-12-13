/**
 * Timing for motion that changes what is on the page (guidelines §4 Motion). When the page is to keep still,
 * by the device's reduced-motion preference or "Things move when they change: off" (UIX-029, UIX-030),
 * every wait is zero, so the change is instant.
 */
export function still(): boolean {
  if (typeof document === "undefined") return true;
  if (document.documentElement.dataset.motion === "off") return true;
  return window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;
}

/** Wait `ms`, or not at all when the page keeps still. */
export function after(ms: number, then: () => void): void {
  if (still()) then();
  else window.setTimeout(then, ms);
}

/** A card leaving: its stamp lands, then it folds shut (prototype `remove`: about one second). */
export const LEAVE_MS = 950;
/** A line folding shut after Undo (prototype `undo`). */
export const UNDO_MS = 420;
/** How long a newly shown card or line is marked to unfold. */
export const FRESH_MS = 800;
/** An opened sheet sliding out on close (prototype `close`, `.a-slideout`). */
export const CLOSE_MS = 240;
