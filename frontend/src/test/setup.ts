import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { useMocks } from "../app/api";
import { resetShellMock } from "../app/mock";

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

afterEach(() => {
  cleanup();
  resetShellMock();
  wide = false;
  delete document.documentElement.dataset.stock;
});
