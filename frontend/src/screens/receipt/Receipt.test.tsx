import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TestApp } from "../../app/App";
import { spec } from "../../test/spec";
import { world } from "../../world";

function papersTab() {
  return screen.findByRole("radio", { name: /Papers/ });
}

spec(["ACT-013.a"], "a filed paper is put back, stamped, and its undo restores it", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/receipt" />);
  await user.click(await papersTab());
  const line = await screen.findByText("Put De Regenboog, trip form away.");
  const card = line.closest("article") as HTMLElement;
  expect(await papersTab()).toHaveTextContent("2");
  await user.click(within(card).getByRole("button", { name: "Put it back" }));
  await waitFor(() => expect(card).toHaveAttribute("data-put-back", "true"));
  expect(within(card).getByText("Put back")).toBeInTheDocument();
  expect(await papersTab()).toHaveTextContent("1");
  await user.click(within(card).getByRole("button", { name: "Undo" }));
  await waitFor(() => expect(card).not.toHaveAttribute("data-put-back"));
  expect(await papersTab()).toHaveTextContent("2");
});

spec(["ACT-011.c"], "a line with nothing to put back says so", async () => {
  const [first] = world.receipt;
  world.receipt.push({ ...(first as (typeof world.receipt)[number]), id: "never", undo: "never" });
  onTestFinished(() => {
    world.receipt.pop();
  });
  render(<TestApp at="/receipt" />);
  const nothing = (await screen.findByText("Nothing to put back.")).closest("article") as HTMLElement;
  expect(within(nothing).queryByRole("button", { name: /Put/ })).toBeNull();
});

test("a grouped line shows its members", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/receipt" />);
  const news = (await screen.findByText("Put 14 mails away.")).closest("article") as HTMLElement;
  await user.click(within(news).getByRole("button", { name: "Show them" }));
  expect(await within(news).findByText("LinkedIn: 3 notifications")).toBeInTheDocument();
});

spec(["ACT-021.a"], "opened on a place, it shows that place", async () => {
  render(<TestApp at="/receipt?place=mail" />);
  expect(await screen.findByText("Put 14 mails away.")).toBeInTheDocument();
  expect(screen.getByRole("radio", { name: /Mail/ })).toBeChecked();
  expect(screen.queryByText(/trip form away/)).toBeNull();
});

spec(["ACT-021.b"], "only what was asked first", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/receipt" />);
  await screen.findByText("Put 14 mails away.");
  expect(screen.getByText("Put Museum trip on the Calendar.")).toBeInTheDocument();
  await user.click(screen.getByRole("radio", { name: "After asking" }));
  await waitFor(() => expect(screen.queryByText("Put 14 mails away.")).toBeNull());
  const shown = [...document.querySelectorAll("[data-line]")];
  expect(shown).toHaveLength(world.receipt.filter((l) => l.how === "asked").length);
  expect(shown.length).toBeGreaterThan(0);
});

spec(["ACT-020.b"], "the summary counts since yesterday and the tab counts every line", async () => {
  const paper = world.receipt.find((l) => l.place === "papers") as (typeof world.receipt)[number];
  world.receipt.push({ ...paper, id: "last-week", at: "2026-12-02T10:00:00" });
  onTestFinished(() => {
    world.receipt.pop();
  });
  render(<TestApp at="/receipt" />);
  expect(await screen.findByText(/^Since yesterday I put away 20 mails and 2 papers/)).toBeInTheDocument();
  expect(await papersTab()).toHaveTextContent("3");
});
