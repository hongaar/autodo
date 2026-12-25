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

test("a line with nothing to put back says so, and a grouped line shows its members", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/receipt" />);
  const backup = (await screen.findByText("Made a backup.")).closest("article") as HTMLElement;
  expect(within(backup).getByText("Nothing to put back.")).toBeInTheDocument();
  expect(within(backup).queryByRole("button", { name: /Put/ })).toBeNull();
  const news = (await screen.findByText("Put 14 mails away.")).closest("article") as HTMLElement;
  await user.click(within(news).getByRole("button", { name: "Show them" }));
  expect(await within(news).findByText("LinkedIn: 3 notifications")).toBeInTheDocument();
});

describe("with a paper put away last week", () => {
  const paper = world.receipt.find((l) => l.place === "papers") as (typeof world.receipt)[number];
  beforeEach(() => {
    world.receipt.push({ ...paper, id: "last-week", at: "2026-12-02T10:00:00" });
  });
  afterEach(() => {
    world.receipt.pop();
  });

  spec(["ACT-020.b"], "the summary counts since yesterday and the tab counts every line", async () => {
    render(<TestApp at="/receipt" />);
    expect(await screen.findByText(/^Since yesterday I put away 20 mails and 2 papers/)).toBeInTheDocument();
    expect(await papersTab()).toHaveTextContent("3");
  });
});
