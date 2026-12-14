import { act, render, screen } from "@testing-library/react";
import { WAITING_MS, Waiting } from "./Waiting";

afterEach(() => {
  vi.useRealTimers();
});

test("the waiting mark shows only after a moment, so a quick load never flickers", () => {
  vi.useFakeTimers();
  render(<Waiting />);
  const status = screen.getByRole("status");
  expect(status).toBeEmptyDOMElement();
  act(() => vi.advanceTimersByTime(WAITING_MS));
  expect(status.querySelector("svg")).toHaveAttribute("aria-hidden", "true");
});

test("without a line of its own it says One moment to screen readers only", () => {
  vi.useFakeTimers();
  render(<Waiting />);
  act(() => vi.advanceTimersByTime(WAITING_MS));
  expect(screen.getByText("One moment.")).toHaveClass("visually-hidden");
});

test("a screen's own line stands visible next to the mark", () => {
  vi.useFakeTimers();
  render(<Waiting line="I'm adding it up." />);
  act(() => vi.advanceTimersByTime(WAITING_MS));
  expect(screen.getByRole("status")).toHaveTextContent("I'm adding it up.");
  expect(screen.getByText("I'm adding it up.")).not.toHaveClass("visually-hidden");
});
