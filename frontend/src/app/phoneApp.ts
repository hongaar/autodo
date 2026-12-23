/** The autodo app for Android (APP-002, APP-007): inside it, the page finds one bridge object, `autodoApp`,
 * that the app gives only to its connected origin. Messages are JSON with the bridge's version `v`. */
export const BRIDGE_VERSION = 1;

interface Bridge {
  postMessage(message: string): void;
}

/** The app's bridge, or `null` in a browser. */
export function phoneApp(): Bridge | null {
  const found = (window as unknown as { autodoApp?: Bridge }).autodoApp;
  return found && typeof found.postMessage === "function" ? found : null;
}

/** Opens the app's own This phone page (APP-007). */
export function openThisPhone(): void {
  phoneApp()?.postMessage(JSON.stringify({ v: BRIDGE_VERSION, type: "phone" }));
}

/** The colours next to the phone's own bars: the page's paper at the top, and at the bottom the bar with the
 * places while the page has one. */
function colors(): { top: string; bottom: string } {
  const look = getComputedStyle(document.documentElement);
  const paper = look.getPropertyValue("--paper").trim();
  const bar = look.getPropertyValue("--bar").trim();
  return { top: paper, bottom: document.querySelector("[data-phone-bar]") ? bar : paper };
}

/** Tells the app the page's colours (APP-008), now and whenever the paper, the theme or the page changes. In a
 * browser it does nothing. Returns a function that stops it. */
export function followColors(): () => void {
  const app = phoneApp();
  if (!app) return () => {};
  let last = "";
  let asked = 0;
  const tell = () => {
    asked = 0;
    const message = JSON.stringify({ v: BRIDGE_VERSION, type: "colors", ...colors() });
    if (message !== last) app.postMessage(message);
    last = message;
  };
  const soon = () => {
    if (!asked) asked = requestAnimationFrame(tell);
  };
  const watch = new MutationObserver(soon);
  watch.observe(document.documentElement, {
    attributes: true,
    attributeFilter: ["data-stock", "data-theme"],
  });
  watch.observe(document.body, { childList: true, subtree: true });
  const night = window.matchMedia("(prefers-color-scheme: dark)");
  night.addEventListener("change", soon);
  soon();
  return () => {
    watch.disconnect();
    night.removeEventListener("change", soon);
    cancelAnimationFrame(asked);
  };
}
