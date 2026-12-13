import { forcedCss, forceSelector, splitSelectors } from "./force";

test("a state rule is copied under its switch, without the pseudo-class", () => {
  expect(forceSelector(".pill:not(.chosen):hover", "hover")).toBe('[data-force="hover"] .pill:not(.chosen)');
  expect(forceSelector(".row:hover .arrow", "hover")).toBe('[data-force="hover"] .row .arrow');
  expect(forceSelector(".button:active", "pressed")).toBe('[data-force="pressed"] .button');
  expect(forceSelector(".button:hover", "focus")).toBeNull();
  expect(forceSelector(":focus-visible", "focus")).toMatch(/^\[data-force="focus"\] :is\(a, button/);
});

test("a selector list splits at its own commas only", () => {
  expect(splitSelectors(".a:hover, .b:is(.c, .d):hover")).toEqual([".a:hover", ".b:is(.c, .d):hover"]);
});

test("the page's state rules come out forced, media queries and all", () => {
  const style = document.createElement("style");
  style.textContent = "@media (hover: hover) { .x:hover { color: red; } } .y { color: blue; }";
  document.head.append(style);
  const css = forcedCss();
  style.remove();
  expect(css).toContain('[data-force="hover"] .x');
  expect(css).toContain("color: red");
  expect(css).not.toContain(".y");
});
