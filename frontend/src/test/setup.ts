import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { useMocks } from "../app/api";
import { mockMotion, resetShellMock } from "../app/mock";

useMocks(true);

/** jsdom has no media queries: a phone unless a test says otherwise. */
let wide = false;
export function setWide(on: boolean): void {
  wide = on;
}

window.matchMedia = (query: string) =>
  ({
    matches: query.includes("min-width") ? wide : false,
    media: query,
    onchange: null,
    addEventListener: () => {},
    removeEventListener: () => {},
    addListener: () => {},
    removeListener: () => {},
    dispatchEvent: () => false,
  }) as MediaQueryList;

/** jsdom does not lay the page out, so there is nothing to scroll. */
window.scrollTo = () => {};

/** Component tests keep the page still, so waits for motion are instant (ui/motion.ts). */
document.documentElement.dataset.motion = "off";
mockMotion(false);

afterEach(() => {
  cleanup();
  resetShellMock();
  wide = false;
  delete document.documentElement.dataset.stock;
  delete document.documentElement.dataset.theme;
  delete document.documentElement.dataset.text;
  document.documentElement.dataset.motion = "off";
  document.documentElement.lang = "en";
});
