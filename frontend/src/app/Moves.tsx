/**
 * How the page moves when you go somewhere else (UIX-033, guidelines §4 Motion): the app is a pile of paper. The
 * next page is there at once. A picture of the page you leave lies over or under it for as long as the move takes;
 * the animations are in `ui/moves.css`, chosen by `data-moving` and `data-dir` on `<html>`.
 */
import { Component, createRef, type ReactNode } from "react";
import { still, textZoom } from "../ui/motion";
import { canAnimate, type Picture, picture } from "../ui/picture";

/** The places in the order of the rail and the tabs: further on is a sheet on the pile, back takes it off. */
const ORDER = ["/", "/calendar", "/mail", "/papers", "/money"];

type Side = "daily" | "office" | "plain" | "find";
type Kind = "place" | "area" | "office" | "fade";
interface Move {
  kind: Kind;
  dir: "on" | "off";
}

function sideOf(path: string): Side {
  if (/^\/(office|settings|profile)(\/|$)/.test(path)) return "office";
  if (/^\/(setup|login|recovery|tls|firstrun)(\/|$)/.test(path)) return "plain";
  return /^\/find(\/|$)/.test(path) ? "find" : "daily";
}

function placeOf(path: string): string {
  return path.startsWith("/card/") ? "/" : `/${path.split("/")[1] ?? ""}`;
}

/** The move from one address to another; opening an item or a section inside the same place is none. */
export function moveBetween(from: string, to: string): Move | undefined {
  const [a, b] = [sideOf(from), sideOf(to)];
  if (a !== b && a !== "plain" && b !== "plain" && (a === "office" || b === "office"))
    return { kind: "office", dir: b === "office" ? "on" : "off" };
  if (a !== b || a === "plain") return from === to ? undefined : { kind: "fade", dir: "on" };
  if (a !== "daily" || placeOf(from) === placeOf(to)) return undefined;
  const [i, j] = [ORDER.indexOf(placeOf(from)), ORDER.indexOf(placeOf(to))];
  // A page outside the menu (What I did) is opened from a place, so it lies on top of it.
  return { kind: "place", dir: j === -1 || (i !== -1 && j > i) ? "on" : "off" };
}

/** What the page is without the item opened on it: another one starts at its top. */
function pageOf(path: string): string {
  return /^\/(office|settings|papers)\//.test(path) ? path : placeOf(path);
}

/** Points on the edge of a blot of ink of about this size, as a hole in the page: a circle, not quite round. */
function hole(x: number, y: number, size: number): string {
  const points = Array.from({ length: 73 }, (_, i) => {
    const a = (i / 72) * 2 * Math.PI;
    const r = size * (1 + 0.07 * Math.sin(3 * a + 0.6) + 0.05 * Math.sin(7 * a + 2));
    return `${(x + r * Math.cos(a)).toFixed(1)}px ${(y + r * Math.sin(a)).toFixed(1)}px`;
  });
  return `polygon(evenodd,0 0,100% 0,100% 100%,0 100%,0 0,${points.join(",")},0 0)`;
}

/** Another area: its ink runs from the area switch over the page (`ink`), and leaves its paper behind. */
function spread(old: HTMLElement, ink: HTMLElement): void {
  const from = document.querySelector("[data-area-switch]")?.getBoundingClientRect();
  const zoom = textZoom();
  const [x, y] = from ? [from.left + 12, from.top + from.height / 2] : [0, 0];
  const far = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y)) * 1.16;
  const run = (el: HTMLElement, delay: number) =>
    el.animate(
      { clipPath: [0, 0.3, 1].map((part) => hole(x / zoom, y / zoom, (far * part) / zoom)) },
      { id: "move-ink", duration: 380, delay, easing: "cubic-bezier(0.4, 0.1, 0.5, 1)", fill: "both" },
    );
  run(old, 0);
  run(ink, 60);
}

/** Ends the move that is running, if any: the page simply is where it was going. */
let land: () => void = () => {};

function play(move: Move, old: Picture, stock: string): void {
  const root = document.documentElement;
  root.dataset.moving = move.kind;
  root.dataset.dir = move.dir;
  // The browser may scroll the page back to where it was after it has started to move.
  const scrolled = () => root.style.setProperty("--scrolled", `${window.scrollY / textZoom()}px`);
  scrolled();
  window.addEventListener("scroll", scrolled);
  old.box.dataset.picture = move.kind;
  old.hang();
  const ink = document.createElement("div");
  if (move.kind === "area") {
    ink.dataset.ink = "";
    ink.dataset.stock = stock;
    old.box.before(ink);
    spread(old.box, ink);
  }
  const done = () => {
    land = () => {};
    old.box.remove();
    ink.remove();
    delete root.dataset.moving;
    delete root.dataset.dir;
    window.removeEventListener("scroll", scrolled);
    root.style.removeProperty("--scrolled");
  };
  land = done;
  const moving = document
    .getAnimations()
    .filter((one) => (one instanceof CSSAnimation ? one.animationName : one.id).startsWith("move-"));
  void Promise.allSettled(moving.map((one) => one.finished)).then(() => {
    if (land === done) done();
  });
}

interface Props {
  path: string;
  /** Whether this address was gone to, and not come back to: then the page starts at its top. */
  pushed: boolean;
  /** The area in view, once it is known. */
  area: number | null | undefined;
  stock: string;
  children: ReactNode;
}

/** What an area gives its colour to (`tokens.css`): a picture keeps the ones it was taken in. */
const PAPERS = ["--paper", "--sheet", "--highlighter", "--icon-tone", "--bar-text", "--rail-text"];

/** The whole app, which takes a picture of itself just before it shows something else. */
export class Moves extends Component<Props> {
  private app = createRef<HTMLDivElement>();

  override getSnapshotBeforeUpdate(before: Props): { move: Move; old: Picture } | null {
    const { path, area } = this.props;
    const picked = before.area !== undefined && area !== undefined && before.area !== area;
    const move: Move | undefined = picked ? { kind: "area", dir: "on" } : moveBetween(before.path, path);
    if (!move || !this.app.current || still() || !canAnimate()) return null;
    land();
    const old = picture(this.app.current);
    // The rules for the page that is there are not for its picture.
    old.box.querySelector("[data-app]")?.removeAttribute("data-app");
    const at = window.scrollY / textZoom();
    const look = getComputedStyle(document.documentElement);
    for (const name of PAPERS) old.box.style.setProperty(name, look.getPropertyValue(name));
    const hang = old.hang;
    old.hang = () => {
      hang();
      old.box.scrollTop = at;
    };
    return { move, old };
  }

  override componentDidUpdate(before: Props, _: unknown, found: { move: Move; old: Picture } | null): void {
    const { path, pushed, stock } = this.props;
    if (pushed && pageOf(before.path) !== pageOf(path)) window.scrollTo({ top: 0, behavior: "instant" });
    if (found) play(found.move, found.old, stock);
  }

  override componentWillUnmount(): void {
    land();
  }

  override render(): ReactNode {
    return (
      <div ref={this.app} data-app>
        {this.props.children}
      </div>
    );
  }
}
