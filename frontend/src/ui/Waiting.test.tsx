import { act, fireEvent, render, renderHook, screen } from "@testing-library/react";
import { TextButton } from "../screens/office/parts";
import { spec } from "../test/spec";
import { Button } from "./Button";
import { DoneLine } from "./Done";
import { FilterRow } from "./Pill";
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

/** Work that waits until the test says how it ends. */
function held() {
  let done: () => void = () => {};
  let fail: (error: Error) => void = () => {};
  const work = new Promise<void>((resolve, reject) => {
    done = resolve;
    fail = reject;
  });
  return { work, done: () => done(), fail: () => fail(new Error("no")) };
}

test("a press that returns its work is busy at once and until the work is done", async () => {
  const { work, done } = held();
  const undo = vi.fn(() => work);
  render(<DoneLine stamp="done" text="Dentist bill paid." onUndo={undo} />);
  const button = screen.getByRole("button", { name: "Undo" });
  fireEvent.click(button);
  expect(button).toBeDisabled();
  expect(button).toHaveAttribute("aria-busy", "true");
  fireEvent.click(button);
  expect(undo).toHaveBeenCalledTimes(1);
  await act(async () => done());
  expect(button).toBeEnabled();
  expect(button).not.toHaveAttribute("aria-busy");
});

spec(["UIX-037.c"], "a press that fails takes a press again", async () => {
  const { work, fail } = held();
  // The screen says what went wrong; the button only lets go.
  const failed = work.catch(() => undefined);
  render(<Button onClick={() => failed}>Put it away</Button>);
  const button = screen.getByRole("button", { name: "Put it away" });
  fireEvent.click(button);
  expect(button).toBeDisabled();
  await act(async () => fail());
  expect(button).toBeEnabled();
});

test("a press that only opens something is never busy", () => {
  render(<Button onClick={() => undefined}>Show me how</Button>);
  const button = screen.getByRole("button", { name: "Show me how" });
  fireEvent.click(button);
  expect(button).toBeEnabled();
});

spec(
  ["UIX-037.d"],
  "a pressed pill shows as chosen before the answer, and goes back when refused",
  async () => {
    const { work, done } = held();
    render(
      <FilterRow
        label="Motion"
        value="on"
        onChange={() => work}
        choices={[
          { value: "on", label: "On" },
          { value: "off", label: "Off" },
        ]}
      />,
    );
    fireEvent.click(screen.getByRole("radio", { name: "Off" }));
    expect(screen.getByRole("radio", { name: "Off" })).toBeChecked();
    expect(screen.getByRole("radio", { name: "On" })).not.toBeChecked();
    // Refused: the work ends and the value is still the earlier one.
    await act(async () => done());
    expect(screen.getByRole("radio", { name: "On" })).toBeChecked();
  },
);
