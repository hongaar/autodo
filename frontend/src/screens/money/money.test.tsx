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

spec(["LED-024.a"], "Money says it can only look", async () => {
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

spec(
  ["LED-025.a", "LED-025.c"],
  "Confirm on the row matches the payment, and Undo takes it back",
  async () => {
    const user = userEvent.setup();
    render(<TestApp at="/money" />);
    const row = (await screen.findByText("Optiek Ziens")).closest("li") as HTMLElement;
    expect(within(row).getByText(/Could be: Optiek Ziens, invoice 3391/)).toBeInTheDocument();
    await user.click(within(row).getByRole("button", { name: "Confirm: Optiek Ziens, invoice 3391" }));
    expect(await within(row).findByText("Matched with Optiek Ziens, invoice 3391.")).toBeInTheDocument();
    expect(within(row).queryByRole("button", { name: /^Confirm/ })).toBeNull();
    await user.click(within(row).getByRole("button", { name: "Undo" }));
    expect(await within(row).findByRole("button", { name: /^Confirm/ })).toBeInTheDocument();
  },
);

spec(["LED-025.b"], "Not this in the sheet turns the paper down", async () => {
  const user = userEvent.setup();
  setWide(true);
  render(<TestApp at="/money/ziens" />);
  const opened = await screen.findByRole("region", { name: "Optiek Ziens" });
  const maybe = await within(opened).findByRole("region", { name: "Could it be?" });
  await user.click(within(maybe).getByRole("button", { name: "Not this: Optiek Ziens, invoice 3391" }));
  expect(
    await within(opened).findByText("Not Optiek Ziens, invoice 3391. I won't suggest it again."),
  ).toBeInTheDocument();
  await user.click(within(opened).getByRole("button", { name: "Undo" }));
  expect(await within(opened).findByRole("region", { name: "Could it be?" })).toBeInTheDocument();
});

spec(
  ["LED-026.a", "LED-026.b"],
  "Link a paper lists likely papers, narrows by name and links one",
  async () => {
    const user = userEvent.setup();
    setWide(true);
    render(<TestApp at="/money/groen" />);
    const opened = await screen.findByRole("region", { name: "Supermarkt Groen" });
    await user.click(await within(opened).findByRole("button", { name: "Link a paper" }));
    const picker = within(opened).getByRole("region", { name: "Link a paper" });
    expect(
      within(picker)
        .getAllByRole("button")
        .map((b) => b.querySelector("span")?.textContent),
    ).toEqual(["Optiek Ziens, invoice 3391", "Tandartspraktijk Linde, bill 2026-1187", undefined]);
    await user.type(within(picker).getByLabelText("Narrow by name"), "linde");
    await user.click(await within(picker).findByRole("button", { name: /Tandartspraktijk Linde/ }));
    expect(
      await within(opened).findByText("Linked to Tandartspraktijk Linde, bill 2026-1187."),
    ).toBeInTheDocument();
    await user.click(within(opened).getByRole("button", { name: "Undo" }));
    expect(await within(opened).findByRole("button", { name: "Link a paper" })).toBeInTheDocument();
  },
);
