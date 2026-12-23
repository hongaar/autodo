import { waitFor } from "@testing-library/react";
import { spec } from "../test/spec";
import { followColors } from "./phoneApp";

spec(["APP-008.a"], "the page tells the app its colours, and again when the paper changes", async () => {
  const sent: unknown[] = [];
  const holder = window as unknown as { autodoApp?: unknown };
  holder.autodoApp = { postMessage: (m: string) => sent.push(JSON.parse(m)) };
  const root = document.documentElement;
  root.style.setProperty("--paper", "#cff3dd");
  root.style.setProperty("--bar", "#1f2dba");
  const stop = followColors();
  const bar = document.createElement("footer");
  bar.dataset.phoneBar = "";
  try {
    // Before the login there is no bar with places: the paper runs to the bottom.
    await waitFor(() => expect(sent).toEqual([{ v: 1, type: "colors", top: "#cff3dd", bottom: "#cff3dd" }]));
    document.body.append(bar);
    await waitFor(() =>
      expect(sent.at(-1)).toEqual({ v: 1, type: "colors", top: "#cff3dd", bottom: "#1f2dba" }),
    );
    root.style.setProperty("--paper", "#cfe6ff");
    root.dataset.stock = "sky";
    await waitFor(() =>
      expect(sent.at(-1)).toEqual({ v: 1, type: "colors", top: "#cfe6ff", bottom: "#1f2dba" }),
    );
    expect(sent).toHaveLength(3);
  } finally {
    stop();
    bar.remove();
    root.removeAttribute("style");
    delete holder.autodoApp;
  }
});
