import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TestApp } from "../../app/App";
import { setWide } from "../../test/setup";
import { spec } from "../../test/spec";
import { world } from "../../world";
import { decimal } from "./route";

spec(["LED-022.a"], "How so unfolds a figure, an account narrows the payments, a payment opens", async () => {
  setWide(true);
  const user = userEvent.setup();
  render(<TestApp at="/money" />);
  const toPay = (await screen.findByText(/is left to pay on your bills/)).closest(
    "[data-sentence]",
  ) as HTMLElement;
  expect(within(toPay).getByText("€86.40")).toBeInTheDocument();
  await user.click(within(toPay).getByRole("button", { name: "How so?" }));
  expect(within(toPay).getByText("Tandartspraktijk Linde, bill 2026-1187")).toBeInTheDocument();
  expect(within(toPay).getByRole("button", { name: "Less" })).toHaveAttribute("aria-expanded", "true");

  await user.click(screen.getByRole("button", { name: /Account ending in 7702/ }));
  expect(await screen.findByText("In and out, account ending in 7702")).toBeInTheDocument();
  const moves = document.querySelector("[data-moves]") as HTMLElement;
  const who = within(moves)
    .getAllByRole("button")
    .map((b) => b.querySelector("span")?.textContent);
  expect(who).toEqual(["Studio Vos", "Kantoorhal"]);

  await user.click(within(moves).getByRole("button", { name: /Kantoorhal/ }));
  const opened = await screen.findByRole("region", { name: "Kantoorhal" });
  expect(within(opened).getByText("Matched")).toBeInTheDocument();
  expect(within(opened).getByText("What the bank says")).toBeInTheDocument();
  expect(within(opened).getByText("Card payment, order 48213")).toBeInTheDocument();
  expect(within(opened).getByText("Where I put it")).toBeInTheDocument();
  expect(document.querySelector("canvas, svg[role='img']")).toBeNull();
});

spec(["LED-021.a"], "Money says it can only look", async () => {
  render(<TestApp at="/money" />);
  expect(await screen.findByText("I can only look. I can't pay or move money.")).toBeInTheDocument();
});

test("the business figures only while Business is in view", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/money" />);
  expect(await screen.findByText(/is owed to you/)).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: /Area/ }));
  await user.click(screen.getByRole("menuitemradio", { name: "Household" }));
  expect(await screen.findByText(/Account ending in 4821/)).toBeInTheDocument();
  expect(screen.queryByText(/is owed to you/)).toBeNull();
  expect(screen.queryByText(/VAT so far/)).toBeNull();
});

test("amounts stay whole numbers until they are shown", () => {
  expect(decimal(-14210, 2)).toBe("-142.10");
  expect(decimal(5, 2)).toBe("0.05");
  expect(decimal(1200, 0)).toBe("1200");
});

test("before any bank statement, Money says how to give me one", async () => {
  const lists = [world.accounts, world.payments] as unknown[][];
  const saved = lists.map((list) => list.splice(0));
  try {
    render(<TestApp at="/money" />);
    const empty = (await screen.findByText(/I haven't read a bank statement yet/)).closest(
      "[data-no-statement]",
    ) as HTMLElement;
    expect(within(empty).getByText(/MT940 or CAMT.053/)).toBeInTheDocument();
    expect(within(empty).getByRole("link", { name: "Add a statement in Papers" })).toHaveAttribute(
      "href",
      "/papers",
    );
    expect(screen.queryByText("Accounts")).toBeNull();
  } finally {
    for (const [i, list] of lists.entries()) list.push(...(saved[i] ?? []));
  }
});

spec(["LED-023.b"], "a payment's question, answered on the payment", async () => {
  setWide(true);
  const user = userEvent.setup();
  render(<TestApp at="/money/bakker" />);
  const opened = await screen.findByRole("region", { name: "Bakker Dakwerken" });
  const question = await within(opened).findByRole("region", { name: "A question for you" });
  expect(within(question).getByText("€240 to Bakker Dakwerken. Home or business?")).toBeInTheDocument();
  await user.click(within(question).getByRole("button", { name: "Business" }));
  expect(await within(question).findByText("Business. I'll remember that.")).toBeInTheDocument();
  expect(within(question).getByRole("button", { name: "Undo" })).toBeInTheDocument();
  expect(within(opened).getByText("What the bank says")).toBeInTheDocument();
  expect(within(opened).getByText("Gutter repair, invoice 1182")).toBeInTheDocument();
});
