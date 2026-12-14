import { act, render, renderHook, screen } from "@testing-library/react";
import { TextButton } from "../screens/office/parts";
import { Button } from "./Button";
import { useBusy } from "./useBusy";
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

test("a busy button takes no second press and shows the small scribble after a moment", () => {
  vi.useFakeTimers();
  render(
    <Button kind="act" busy>
      Add a passkey
    </Button>,
  );
  const button = screen.getByRole("button", { name: "Add a passkey" });
  expect(button).toBeDisabled();
  expect(button).toHaveAttribute("aria-busy", "true");
  expect(button.querySelector("[data-busy-mark]")).toBeNull();
  act(() => vi.advanceTimersByTime(WAITING_MS));
  expect(button.querySelector("[data-busy-mark]")).toHaveAttribute("aria-hidden", "true");
});

test("a busy ink button shows the scribble in place of its arrow", () => {
  vi.useFakeTimers();
  const { rerender } = render(<Button kind="open">Log in with a passkey</Button>);
  expect(screen.getByRole("button").querySelectorAll("svg")).toHaveLength(1);
  rerender(
    <Button kind="open" busy>
      Log in with a passkey
    </Button>,
  );
  act(() => vi.advanceTimersByTime(WAITING_MS));
  const marks = screen.getByRole("button").querySelectorAll("svg");
  expect(marks).toHaveLength(1);
  expect(marks[0]).toHaveAttribute("data-busy-mark");
});

test("a quiet text button in a row can be busy too", () => {
  vi.useFakeTimers();
  render(<TextButton busy>Remove</TextButton>);
  const button = screen.getByRole("button", { name: "Remove" });
  expect(button).toBeDisabled();
  act(() => vi.advanceTimersByTime(WAITING_MS));
  expect(button.querySelector("[data-busy-mark]")).not.toBeNull();
});

test("busy lasts while the work is on its way, failed or not", async () => {
  const { result } = renderHook(() => useBusy());
  let finish: () => void = () => {};
  let running: Promise<void> = Promise.resolve();
  act(() => {
    running = result.current[1](() => new Promise<void>((resolve) => (finish = resolve)));
  });
  expect(result.current[0]).toBe(true);
  await act(async () => {
    finish();
    await running;
  });
  expect(result.current[0]).toBe(false);
  await act(async () => {
    await result.current[1](() => Promise.reject(new Error("no"))).catch(() => undefined);
  });
  expect(result.current[0]).toBe(false);
});
