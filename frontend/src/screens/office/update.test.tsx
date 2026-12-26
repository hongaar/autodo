import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TestApp } from "../../app/App";
import { spec } from "../../test/spec";
import { resetTodayMock } from "../today/mock";
import { newerOut, resetOfficeMock, updated } from "./mock";

const NEWER = {
  version: "0.9.3",
  changelog: null,
  way: "link",
  wanted: false,
  went_back: false,
} as const;

let assigned: string[] = [];
const reload = vi.fn();
const real = window.location;

beforeEach(() => {
  assigned = [];
  reload.mockClear();
  Object.defineProperty(window, "location", {
    configurable: true,
    value: { ...real, pathname: "/", assign: (to: string) => assigned.push(to), reload },
  });
});

afterEach(() => {
  vi.useRealTimers();
  Object.defineProperty(window, "location", { configurable: true, value: real });
  resetOfficeMock();
  resetTodayMock();
});

async function version(): Promise<HTMLElement> {
  render(<TestApp at="/office/installation" />);
  return waitFor(() => {
    const row = document.querySelector<HTMLElement>('[data-row="version"]');
    if (!row) throw new Error("no version yet");
    return row;
  });
}

const row = () => document.querySelector<HTMLElement>('[data-row="version"]') as HTMLElement;
const press = (name: string) => within(row()).getByRole("button", { name });

spec(
  ["REL-025.a", "REL-025.d"],
  "Update opens the launcher's link and waits, until Stop waiting",
  async () => {
    newerOut({ way: "link" });
    const user = userEvent.setup();
    expect(await version()).toHaveTextContent("Version 0.9.3 is out.");
    await user.click(press("Update"));
    expect(assigned).toEqual(["autodo://update"]);
    expect(row()).toHaveTextContent("Waiting for the window…");
    await user.click(press("Try again"));
    expect(assigned).toHaveLength(2);
    await user.click(press("Stop waiting"));
    expect(press("Update")).toBeInTheDocument();
  },
);

spec(["REL-025.b"], "the page loads again once another version runs", async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true });
  newerOut({ way: "link" });
  const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
  await version();
  await user.click(press("Update"));
  await vi.advanceTimersByTimeAsync(7000);
  expect(reload).not.toHaveBeenCalled();
  updated();
  await vi.advanceTimersByTimeAsync(4000);
  expect(reload).toHaveBeenCalled();
});

spec(["REL-022.a", "REL-025.c"], "anywhere else: the steps, and no Update", async () => {
  newerOut({ way: "steps" });
  const user = userEvent.setup();
  expect(await version()).toHaveTextContent("Version 0.9.3 is out. You update me on the computer I run on.");
  expect(within(row()).queryByRole("button", { name: /^Update/ })).toBeNull();
  await user.click(press("Show me how"));
  expect(row()).toHaveTextContent("autodo upgrade");
  expect(within(row()).getByRole("link", { name: "How to update at night on a NAS" })).toBeInTheDocument();
  expect(within(row()).getByRole("link", { name: "What's new" })).toHaveAttribute(
    "href",
    "https://autodo.now/changelog/#v0.9.3",
  );
});

spec(["REL-026.a", "REL-026.b"], "Update tonight, and not after all", async () => {
  newerOut({ way: "tonight" });
  const user = userEvent.setup();
  await version();
  await user.click(press("Update tonight"));
  await waitFor(() => expect(row()).toHaveTextContent("I update to version 0.9.3 tonight."));
  await user.click(press("Don't update"));
  await waitFor(() => expect(press("Update tonight")).toBeInTheDocument());
});

spec(["REL-026.d"], "it didn't start: said, with another try", async () => {
  newerOut({ way: "tonight", went_back: true });
  expect(await version()).toHaveTextContent("I tried version 0.9.3, but it didn't start.");
  expect(row()).toHaveTextContent("I went back to 0.9.2");
  await userEvent.setup().click(press("Try again tonight"));
  await waitFor(() => expect(press("Don't update")).toBeInTheDocument());
});

const notice = () => screen.findByRole("heading", { name: "Version 0.9.3 is out" });

spec(["REL-024.a", "REL-025.a"], "on Today: under the cards, no card itself", async () => {
  resetTodayMock(undefined, NEWER);
  const user = userEvent.setup();
  render(<TestApp at="/" />);
  const heading = await notice();
  expect(screen.getAllByRole("article")).toHaveLength(3);
  const more = screen.getByRole("button", { name: /^and \d+ more$/ });
  expect(more.compareDocumentPosition(heading)).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
  await user.click(screen.getByRole("button", { name: "Update" }));
  expect(assigned).toEqual(["autodo://update"]);
  expect(screen.getByRole("heading", { name: "Updating to version 0.9.3" })).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Stop waiting" }));
  expect(await notice()).toBeInTheDocument();
});

spec(["REL-024.b"], "on Today: the weather stays clear", async () => {
  resetTodayMock([], NEWER);
  render(<TestApp at="/" />);
  await notice();
  expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("All clear.");
  expect(screen.queryByText("Nothing needs you. Enjoy the quiet.")).toBeNull();
});

spec(["REL-024.c"], "on Today: Not now, with Undo", async () => {
  resetTodayMock([], NEWER);
  const user = userEvent.setup();
  render(<TestApp at="/" />);
  await notice();
  await user.click(screen.getByRole("button", { name: "Not now" }));
  const line = await screen.findByText("I'll tell you about the next version.");
  await waitFor(() => expect(screen.queryByRole("heading", { name: "Version 0.9.3 is out" })).toBeNull());
  await user.click(
    within(line.closest("[role=status]") as HTMLElement).getByRole("button", { name: "Undo" }),
  );
  expect(await notice()).toBeInTheDocument();
});

spec(["REL-026.a"], "on Today: Update tonight", async () => {
  newerOut({ way: "tonight" });
  resetTodayMock([], { ...NEWER, way: "tonight" });
  render(<TestApp at="/" />);
  await notice();
  await userEvent.setup().click(screen.getByRole("button", { name: "Update tonight" }));
  expect(await screen.findByText("I'll update tonight. Log in again tomorrow.")).toBeInTheDocument();
  await waitFor(() => expect(screen.queryByRole("heading", { name: "Version 0.9.3 is out" })).toBeNull());
});

test("on Today: the steps are in the Back office", async () => {
  newerOut();
  resetTodayMock([], { ...NEWER, way: "steps" });
  render(<TestApp at="/" />);
  await notice();
  await userEvent.setup().click(screen.getByRole("link", { name: "Show me how" }));
  expect(await screen.findByText(/autodo upgrade/)).toBeInTheDocument();
});
