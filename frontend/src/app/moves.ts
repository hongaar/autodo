/**
 * How the page moves when you go somewhere else (UIX-033, guidelines §4 Motion): the app is a pile of paper.
 * Another place lays a sheet on the pile or takes one off, another area spreads its paper like ink, and the Back
 * office is the back of the sheet. The browser takes the picture before and after (a view transition); the
 * animations are in `ui/moves.css`, chosen by `data-move` and `data-dir` on `<html>`.
 */
import { flushSync } from "react-dom";
import type { DataRouter } from "react-router";
import { still } from "../ui/motion";
import { answersLoading } from "./useAnswer";

/** The longest the page waits for the next one's content, so what arrives is a page and not a blank. */
const FILL_MS = 150;
/** The longest a move takes; the ink runs from the script, the rest from `--slow`. */
const INK_MS = 450;

interface Transition {
  ready: Promise<void>;
  finished: Promise<void>;
  skipTransition: () => void;
}
type Start = (update: () => Promise<void>) => Transition;

let running: Transition | undefined;

/** Whether the page can move as a whole: the browser knows how, and it is not to keep still. */
export function canMove(): boolean {
  return typeof document !== "undefined" && "startViewTransition" in document && !still();
}

/** Whether the page is moving as a whole right now. */
export function isMoving(): boolean {
  return typeof document !== "undefined" && document.documentElement.dataset.move !== undefined;
}

/** Wait until the screen's answers are in. */
async function filled(): Promise<void> {
  const until = performance.now() + FILL_MS;
  do await new Promise((done) => window.setTimeout(done, 8));
  while (answersLoading() && performance.now() < until);
}

/**
 * A press during a move ends it and still counts: until then the browser's pictures lie over the page and catch it,
 * so the press is handed on to what is under it.
 */
function pressThrough(transition: Transition): () => void {
  const down = () => {
    transition.skipTransition();
    window.addEventListener(
      "click",
      (event) => {
        if (event.target !== document.documentElement) return;
        const under = document.elementFromPoint(event.clientX, event.clientY);
        const pressable = under?.closest<HTMLElement>("a, button, input, select, textarea, label");
        pressable?.focus();
        pressable?.click();
      },
      { capture: true, once: true },
    );
  };
  window.addEventListener("pointerdown", down, { capture: true, once: true });
  return () => window.removeEventListener("pointerdown", down, { capture: true });
}

type Move = "place" | "area" | "office";

function move(kind: Move, dir: "on" | "off", update: () => void, ready?: () => void): void {
  const root = document.documentElement;
  running?.skipTransition();
  root.dataset.move = kind;
  root.dataset.dir = dir;
  const top = () => document.querySelector("[data-page]")?.getBoundingClientRect().top ?? 0;
  const start = (document as unknown as { startViewTransition: Start }).startViewTransition.bind(document);
  const transition = start(async () => {
    const before = top();
    update();
    await filled();
    // The page that leaves keeps its place on the screen, however far it was scrolled.
    root.style.setProperty("--was-at", `${before - top()}px`);
  });
  running = transition;
  transition.ready.then(ready).catch(() => undefined);
  const letGo = pressThrough(transition);
  const done = () => {
    letGo();
    if (running !== transition) return;
    running = undefined;
    delete root.dataset.move;
    delete root.dataset.dir;
    root.style.removeProperty("--was-at");
  };
  transition.finished.then(done, done);
}

/** The places in the order of the rail and the tabs: further on is a sheet on the pile, back takes it off. */
const ORDER = ["/", "/calendar", "/mail", "/papers", "/money"];

type Side = "daily" | "office" | "plain" | "find";

function sideOf(path: string): Side {
  if (/^\/(office|settings|profile)(\/|$)/.test(path)) return "office";
  if (/^\/(setup|login|recovery|tls|firstrun)(\/|$)/.test(path)) return "plain";
  return /^\/find(\/|$)/.test(path) ? "find" : "daily";
}

function placeOf(path: string): string {
  return path.startsWith("/card/") ? "/" : `/${path.split("/")[1] ?? ""}`;
}

/** The move from one address to another, if the page moves as a whole; Find has its own (SRH-017). */
export function moveBetween(from: string, to: string): { kind: Move; dir: "on" | "off" } | undefined {
  const [a, b] = [sideOf(from), sideOf(to)];
  if (a === "plain" || b === "plain") return undefined;
  if (a !== b && (a === "office" || b === "office"))
    return { kind: "office", dir: b === "office" ? "on" : "off" };
  if (a !== "daily" || b !== "daily" || placeOf(from) === placeOf(to)) return undefined;
  const [i, j] = [ORDER.indexOf(placeOf(from)), ORDER.indexOf(placeOf(to))];
  // A page outside the menu (What I did) is opened from a place, so it lies on top of it.
  return { kind: "place", dir: j === -1 || (i !== -1 && j > i) ? "on" : "off" };
}

/** Let every change of address, the browser's Back included, move the page (UIX-033). */
export function withMoves(router: DataRouter): DataRouter {
  const subscribe = router.subscribe.bind(router);
  router.subscribe = (show) => {
    let shown = router.state;
    return subscribe((state, options) => {
      const found = canMove() ? moveBetween(shown.location.pathname, state.location.pathname) : undefined;
      shown = state;
      if (!found) {
        // A page still on its way in is shown by its own move, which takes the newest state.
        show(state, isMoving() ? { ...options, flushSync: true } : options);
        return;
      }
      move(found.kind, found.dir, () => {
        flushSync(() => show(shown, { ...options, flushSync: true }));
        if (state.historyAction === "PUSH") window.scrollTo(0, 0);
      });
    });
  };
  return router;
}

/** Points on the edge of a blot of ink of about this size: a circle that is not quite round. */
function blot(x: number, y: number, size: number): string {
  const points = Array.from({ length: 90 }, (_, i) => {
    const a = (i / 90) * 2 * Math.PI;
    const r =
      size * (1 + 0.07 * Math.sin(3 * a + 0.6) + 0.05 * Math.sin(7 * a + 2) + 0.03 * Math.sin(13 * a));
    return `${(x + r * Math.cos(a)).toFixed(1)}px ${(y + r * Math.sin(a)).toFixed(1)}px`;
  });
  return `polygon(${points.join(",")})`;
}

/** Another area (UIX-026): its paper spreads like ink from the area switch over the whole page. */
export function moveArea(update: () => void): void {
  if (!canMove()) {
    update();
    return;
  }
  const from = document.querySelector("[data-area-switch]")?.getBoundingClientRect();
  move(
    "area",
    "on",
    () => flushSync(update),
    () => {
      const x = from ? from.left + 12 : 0;
      const y = from ? from.top + from.height / 2 : 0;
      const far = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
      document.documentElement.animate(
        { clipPath: [blot(x, y, 0), blot(x, y, far * 0.16), blot(x, y, far * 1.22)], offset: [0, 0.25, 1] },
        {
          duration: INK_MS,
          easing: "cubic-bezier(0.45, 0.05, 0.35, 1)",
          fill: "both",
          pseudoElement: "::view-transition-new(root)",
        },
      );
    },
  );
}
