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
