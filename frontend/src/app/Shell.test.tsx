import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { setWide } from "../test/setup";
import { spec } from "../test/spec";
import { Card } from "../ui/Sheet";
import { TestApp } from "./App";
import { client } from "./api";
import { type Endpoints, endpoints } from "./contract";
import { answerWithOneArea } from "./mock";
import { ShellProvider } from "./shell-state";

const api = client<Endpoints>(endpoints);

async function openSwitch() {
  const user = userEvent.setup();
  await user.click(await screen.findByRole("button", { name: /Area/ }));
  return user;
}

spec(["UIX-026.a"], "picking Business recolours the paper and is stored", async () => {
  render(<TestApp at="/mail" />);
  const user = await openSwitch();
  await user.click(screen.getByRole("menuitemradio", { name: "Business" }));
  await waitFor(() => expect(document.documentElement.dataset.stock).toBe("sky"));
  expect(screen.getByRole("button", { name: /Area/ })).toHaveTextContent("Business");
  expect((await api.call("shell.get")).area).toBe(2);
});

spec(["UIX-026.b"], "in All areas a card has the strong edge of its area, named", async () => {
  render(
    <ShellProvider>
      <Card area={1}>Household row</Card>
      <Card area={2}>Business row</Card>
    </ShellProvider>,
  );
  const household = await screen.findByText(/Household row/);
  await waitFor(() => expect(household).toHaveAttribute("data-edge", "mint"));
  expect(screen.getByText(/Business row/)).toHaveAttribute("data-edge", "sky");
  expect(within(household).getByText("Household:")).toHaveClass("visually-hidden");
});

spec(["UIX-026.d"], "with one area there is no switch and no edge", async () => {
  answerWithOneArea();
  for (const wide of [false, true]) {
    setWide(wide);
    const view = render(
      <>
        <TestApp at="/mail" />
        <ShellProvider>
          <Card area={1}>Household row</Card>
        </ShellProvider>
      </>,
    );
    await waitFor(() => expect(document.documentElement.dataset.stock).toBe("mint"));
    expect(screen.queryByRole("button", { name: /area/i })).not.toBeInTheDocument();
    expect(screen.getByText(/Household row/)).not.toHaveAttribute("data-edge");
    view.unmount();
  }
});

spec(["UIX-026.c"], "the area in view is remembered", async () => {
  const first = render(<TestApp at="/" />);
  const user = await openSwitch();
  await user.click(screen.getByRole("menuitemradio", { name: "Household" }));
  first.unmount();
  render(<TestApp at="/" />);
  await waitFor(() => expect(screen.getByRole("button", { name: /Area/ })).toHaveTextContent("Household"));
  // The root's stock is set by an effect after that render; wait for it too.
  await waitFor(() => expect(document.documentElement.dataset.stock).toBe("mint"));
});

spec(["UIX-027.a"], "your menu holds Your profile, Back office and Log out", async () => {
  render(<TestApp at="/" />);
  const user = userEvent.setup();
  await user.click(await screen.findByRole("button", { name: "Your menu" }));
  const items = within(screen.getByRole("menu", { name: "Your menu" })).getAllByRole("menuitem");
  expect(items.map((i) => i.textContent)).toEqual(["Your profile", "Back office", "Log out"]);
  await user.keyboard("{Escape}");
  expect(screen.queryByRole("menu")).not.toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Your menu" })).toHaveFocus();
  await user.click(screen.getByRole("button", { name: "Your menu" }));
  await user.click(screen.getByRole("menuitem", { name: "Back office" }));
  expect(await screen.findByRole("heading", { name: "Back office" })).toBeInTheDocument();
  expect(screen.queryByRole("navigation", { name: "Places" })).not.toBeInTheDocument();
});

spec(
  ["APP-007.a"],
  "inside the autodo app, your menu has This phone, opened through the app's bridge",
  async () => {
    const sent: string[] = [];
    (window as unknown as { autodoApp?: unknown }).autodoApp = { postMessage: (m: string) => sent.push(m) };
    try {
      render(<TestApp at="/" />);
      const user = userEvent.setup();
      await user.click(await screen.findByRole("button", { name: "Your menu" }));
      const items = within(screen.getByRole("menu", { name: "Your menu" })).getAllByRole("menuitem");
      expect(items.map((i) => i.textContent)).toEqual([
        "Your profile",
        "This phone",
        "Back office",
        "Log out",
      ]);
      await user.click(screen.getByRole("menuitem", { name: "This phone" }));
      expect(sent.map((m) => JSON.parse(m))).toEqual([{ v: 1, type: "phone" }]);
      expect(screen.queryByRole("menu")).not.toBeInTheDocument();
    } finally {
      delete (window as unknown as { autodoApp?: unknown }).autodoApp;
    }
  },
);

spec(["UIX-027.a", "CFG-032.c"], "Your profile in your menu opens a page of its own", async () => {
  for (const wide of [false, true]) {
    setWide(wide);
    const shown = render(<TestApp at="/" />);
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", { name: /Your menu/ }));
    expect(screen.getByRole("menuitem", { name: "Your profile" })).toHaveAttribute("href", "/profile");
    await user.click(screen.getByRole("menuitem", { name: "Your profile" }));
    expect(await screen.findByRole("heading", { name: "Your profile", level: 1 })).toBeInTheDocument();
    expect(await screen.findByRole("button", { name: "Remove the picture" })).toBeInTheDocument();
    expect(document.querySelector("[data-profile][data-plain]")).toBeInTheDocument();
    expect(screen.queryByRole("navigation", { name: "Sections" })).not.toBeInTheDocument();
    expect(screen.queryByRole("navigation", { name: "Places" })).not.toBeInTheDocument();
    await user.click(screen.getByRole("link", { name: "Back to Today" }));
    expect(await screen.findByRole("navigation", { name: "Places" })).toBeInTheDocument();
    shown.unmount();
  }
});

spec(["UIX-027.c"], "your picture on the rail and the phone, your initial once it is removed", async () => {
  const phone = render(<TestApp at="/" />);
  const button = await screen.findByRole("button", { name: "Your menu" });
  await waitFor(() =>
    expect(button.querySelector("[data-avatar]")).toHaveAttribute("data-avatar", "picture"),
  );
  phone.unmount();
  setWide(true);
  render(<TestApp at="/" />);
  const user = userEvent.setup();
  const rail = async () =>
    (await screen.findByRole("button", { name: /Your menu/ })).querySelector("[data-avatar]");
  await waitFor(async () => expect(await rail()).toHaveAttribute("data-avatar", "picture"));
  await user.click(await screen.findByRole("button", { name: /Your menu/ }));
  await user.click(screen.getByRole("menuitem", { name: "Your profile" }));
  await user.click(await screen.findByRole("button", { name: "Remove the picture" }));
  await user.click(screen.getByRole("link", { name: /Back to Today/ }));
  await waitFor(async () => expect(await rail()).toHaveAttribute("data-avatar", "initial"));
  expect(await rail()).toHaveTextContent("A");
});

test("the phone has five tabs and the find field; Mail, Papers and Money are icons", async () => {
  render(<TestApp at="/" />);
  const nav = await screen.findByRole("navigation", { name: "Places" });
  const tabs = within(nav).getAllByRole("link");
  expect(tabs.map((t) => t.textContent)).toEqual(["Today", "Calendar", "Mail", "Papers", "Money"]);
  expect(tabs.map((t) => t.querySelector("svg") !== null)).toEqual([false, false, true, true, true]);
  expect(tabs[0]).toHaveAttribute("aria-current", "page");
  expect(screen.getByRole("searchbox", { name: "Find or ask" })).toBeInTheDocument();
});

test("on a phone the area switch starts the find field; with one area the magnifying glass does", async () => {
  const several = render(<TestApp at="/" />);
  const field = await screen.findByRole("search");
  expect(await within(field).findByRole("button", { name: /Area/ })).toBeInTheDocument();
  expect(field.querySelector("svg circle")).toBeNull();
  several.unmount();
  answerWithOneArea();
  render(<TestApp at="/" />);
  await waitFor(() => expect(document.documentElement.dataset.stock).toBe("mint"));
  expect(screen.getByRole("search").querySelector("svg circle")).not.toBeNull();
  expect(screen.getByRole("searchbox", { name: "Find or ask" })).toBeInTheDocument();
});

test("the rail on a wide screen marks the place and scopes the find field", async () => {
  setWide(true);
  render(<TestApp at="/money" />);
  const nav = await screen.findByRole("navigation", { name: "Places" });
  expect(within(nav).getByRole("link", { name: "Money" })).toHaveAttribute("aria-current", "page");
  expect(screen.getByRole("link", { name: "autodo" })).toHaveAttribute("href", "/");
  expect(screen.getByRole("searchbox", { name: "Find in money, or ask" })).toBeInTheDocument();
});

test("typing in the find field goes on to Find and keeps typing there", async () => {
  setWide(true);
  const user = userEvent.setup();
  render(<TestApp at="/money" />);
  await user.type(await screen.findByRole("searchbox", { name: "Find in money, or ask" }), "e");
  const field = await screen.findByRole("searchbox", { name: /Find or ask/ });
  expect(field).toHaveValue("e");
  expect(field).toHaveFocus();
  await user.keyboard("neco");
  expect(field).toHaveValue("eneco");
});
