import { useEffect, useRef } from "react";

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
/** A sheet going back into the row it grew out of. */
export const SHRINK_MS = 300;
/** A sheet growing out of the row that was pressed. */
export const GROW_MS = 450;

/** How much large text zooms the page (`--text-zoom`): a measured length divided by it is a length in the page. */
export function textZoom(): number {
  return Number(getComputedStyle(document.documentElement).getPropertyValue("--text-zoom")) || 1;
}

export type Step = "on" | "back";

/** Which way a row of choices goes when `at` changes: on to a later one, or back (UIX-033). */
export function useStep(at: number | string, name?: string): Step {
  const last = useRef<{ at: number | string; step: Step }>(undefined);
  const before = last.current ?? (name ? steps.get(name) : undefined);
  if (before?.at !== at) last.current = { at, step: before === undefined || at > before.at ? "on" : "back" };
  else last.current = before;
  const now = last.current as { at: number | string; step: Step };
  useEffect(() => {
    if (name) steps.set(name, now);
  }, [name, now]);
  return now.step;
}
const steps = new Map<string, { at: number | string; step: Step }>();
