import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TestApp } from "../../app/App";
import { setWide } from "../../test/setup";
import { spec } from "../../test/spec";
import { world } from "../../world";
import { decimal, typedMinor } from "./format";
import { balanceSays, resetBalances } from "./mock";

afterEach(resetBalances);

spec(
  ["LED-022.a"],
  "How so unfolds a figure, the account picker narrows the payments, a payment opens",
  async () => {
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

    const picker = screen.getByRole("button", { name: /Accounts: All accounts/ });
    expect(picker).toHaveAttribute("aria-haspopup", "menu");
    await user.click(picker);
    const menu = screen.getByRole("menu", { name: "Accounts" });
    expect(
      within(menu)
        .getAllByRole("menuitemradio")
        .map((b) => b.querySelector("span span")?.textContent),
    ).toEqual([
      "All accounts",
      "Account ending in 4821",
      "Account ending in 7702",
      "Savings",
      "Tax savings",
      "Investments",
    ]);
    await user.click(within(menu).getByRole("menuitemradio", { name: /Account ending in 7702/ }));
    expect(screen.queryByRole("menu")).toBeNull();
    expect(screen.getByRole("button", { name: /Accounts: Account ending in 7702/ })).toBeInTheDocument();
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
    expect(within(opened).getByRole("region", { name: "What happened" })).toBeInTheDocument();
    expect(document.querySelector("canvas, svg[role='img']")).toBeNull();
  },
);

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
  expect(await screen.findByRole("button", { name: /Accounts: All accounts/ })).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: /Accounts: All accounts/ }));
  expect(screen.getByRole("menuitemradio", { name: /Account ending in 4821/ })).toBeInTheDocument();
  expect(screen.queryByRole("menuitemradio", { name: /Account ending in 7702/ })).toBeNull();
  expect(screen.queryByText(/is owed to you/)).toBeNull();
  expect(screen.queryByText(/VAT so far/)).toBeNull();
});

test("amounts stay whole numbers until they are shown", () => {
  expect(decimal(-14210, 2)).toBe("-142.10");
  expect(decimal(5, 2)).toBe("0.05");
  expect(decimal(1200, 0)).toBe("1200");
});

test("an amount is read with its thousands apart or not", () => {
  const read: [string, number | undefined][] = [
    ["450", 45000],
    ["450,5", 45050],
    ["450.50", 45050],
    ["2.500,00", 250000],
    ["2,500.00", 250000],
    ["14.650", 1465000],
    ["1 234 567,89", 123456789],
    ["1.500.00", undefined],
    ["-5", undefined],
    ["", undefined],
  ];
  for (const [typed, minor] of read) expect([typed, typedMinor(typed)]).toEqual([typed, minor]);
});

async function pickAccount(user: ReturnType<typeof userEvent.setup>, name: RegExp) {
  await user.click(await screen.findByRole("button", { name: /^Accounts: / }));
  await user.click(
    within(screen.getByRole("menu", { name: "Accounts" })).getByRole("menuitemradio", { name }),
  );
}

const accountView = () => document.querySelector("[data-account-view]") as HTMLElement;

spec(["LED-037.a"], "the picker groups the accounts by kind, and one says what it did", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/money" />);
  await user.click(await screen.findByRole("button", { name: /^Accounts: All accounts/ }));
  const menu = screen.getByRole("menu", { name: "Accounts" });
  const inGroup = (name: string) =>
    within(within(menu).getByRole("group", { name }))
      .getAllByRole("menuitemradio")
      .map((b) => b.querySelector("span span")?.textContent);
  expect(inGroup("Everyday")).toEqual(["Account ending in 4821", "Account ending in 7702"]);
  expect(inGroup("Savings")).toEqual(["Savings", "Tax savings"]);
  expect(inGroup("Investments")).toEqual(["Investments"]);
  expect(within(menu).getByRole("menuitem", { name: "Add an account" })).toBeInTheDocument();
  await user.click(within(menu).getByRole("menuitemradio", { name: /^Investments/ }));
  expect(await screen.findByText("In and out, Investments")).toBeInTheDocument();
  expect(accountView()).toHaveTextContent("+€2,200.00 since you started. You put in €12,000.00.");
  expect(accountView()).toHaveTextContent(
    /You said it was worth €14,000.00 on (30 November|November 30), and I added the €200.00 you moved in since./,
  );
  const moves = document.querySelector("[data-moves]") as HTMLElement;
  expect(await within(moves).findByText("Broker Noord")).toBeInTheDocument();
  expect(accountView().compareDocumentPosition(moves) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();

  await pickAccount(user, /^Savings/);
  expect(await screen.findByText("In and out, Savings")).toBeInTheDocument();
  expect(accountView()).toHaveTextContent("€24.80 interest this year.");
  expect(within(accountView()).queryByRole("button", { name: "Update the value" })).toBeNull();
});

spec(["NW-011.a"], "an account is added by hand, and undone", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/money" />);
  await user.click(await screen.findByRole("button", { name: /^Accounts: All accounts/ }));
  await user.click(screen.getByRole("menuitem", { name: "Add an account" }));
  const sheet = await screen.findByRole("region", { name: "Add an account" });
  const add = within(sheet).getByRole("button", { name: "Add it" });
  expect(add).toBeDisabled();
  await user.type(within(sheet).getByLabelText("Name"), "Holiday savings");
  const areas = within(sheet).getByRole("radiogroup", { name: "Area" });
  const business = within(areas).getByRole("radio", { name: "Business" });
  expect(business.querySelector("[data-area-mark='sky']")).not.toBeNull();
  expect(within(areas).getByRole("radio", { name: "Household" })).toBeChecked();
  await user.click(add);
  expect(within(sheet).getByText(/Write an amount/)).toBeInTheDocument();
  await user.type(within(sheet).getByLabelText("Worth, in €"), "2.500,00");
  await user.type(within(sheet).getByLabelText("Find another name"), "groen");
  await user.click(await within(sheet).findByRole("button", { name: "Supermarkt Groen" }));
  await user.click(add);
  expect(await screen.findByText("Holiday savings is added.")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: /^Accounts: Holiday savings, €2,500.00/ })).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Undo" }));
  await user.click(await screen.findByRole("button", { name: /^Accounts: All accounts/ }));
  expect(screen.queryByRole("menuitemradio", { name: /Holiday savings/ })).toBeNull();
});

spec(["NW-012.b"], "the value of an account by hand is updated, and undone", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/money" />);
  await pickAccount(user, /^Investments/);
  await user.click(await screen.findByRole("button", { name: /Update the value/ }));
  const sheet = await screen.findByRole("region", { name: "Update the value" });
  expect(sheet).toHaveTextContent(/Investments was worth €14,000.00 on/);
  const worth = within(sheet).getByLabelText("Worth, in €");
  await user.clear(worth);
  await user.type(worth, "14650");
  await user.click(within(sheet).getByRole("button", { name: "Save" }));
  expect(await screen.findByText(/Investments was worth €14,650.00 on/)).toBeInTheDocument();
  expect(accountView()).toHaveTextContent("+€2,650.00 since you started.");
  await user.click(screen.getByRole("button", { name: "Undo" }));
  await waitFor(() => expect(accountView()).toHaveTextContent("+€2,200.00 since you started."));
});

spec(["NW-013.a"], "an account by hand is removed, and brought back", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/money" />);
  await pickAccount(user, /^Investments/);
  await user.click(await screen.findByRole("button", { name: "Change this account" }));
  const sheet = await screen.findByRole("region", { name: "Change this account" });
  expect(within(sheet).getByRole("button", { name: "Broker Noord" })).toHaveAttribute("aria-pressed", "true");
  expect(within(sheet).queryByRole("radio", { name: "Everyday" })).toBeNull();
  await user.click(within(sheet).getByRole("button", { name: "Remove this account" }));
  expect(await screen.findByText("Investments is removed.")).toBeInTheDocument();
  expect(accountView()).toBeNull();
  await user.click(screen.getByRole("button", { name: "Undo" }));
  expect(await screen.findByRole("button", { name: /^Accounts: Investments/ })).toBeInTheDocument();
});

spec(["LED-033.b"], "a bank account gets a name and a kind", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/money" />);
  await pickAccount(user, /Account ending in 7702/);
  await user.click(await screen.findByRole("button", { name: "Change this account" }));
  const sheet = await screen.findByRole("region", { name: "Change this account" });
  expect(within(sheet).queryByLabelText(/Put in before/)).toBeNull();
  await user.type(within(sheet).getByLabelText("Name"), "Stocks");
  await user.click(within(sheet).getByRole("radio", { name: "Investments" }));
  await user.type(within(sheet).getByLabelText(/Put in before the first payment/), "100");
  await user.click(within(sheet).getByRole("button", { name: "Save" }));
  expect(await screen.findByText("The changes to Stocks are saved.")).toBeInTheDocument();
  expect(accountView()).toHaveTextContent("since you started. You put in €100.00.");
  await user.click(screen.getByRole("button", { name: "Undo" }));
  expect(
    await screen.findByRole("button", { name: /^Accounts: Account ending in 7702/ }),
  ).toBeInTheDocument();
});

const everyday = () => world.accounts.find((a) => a.last4 === "4821")?.id ?? "";

spec(["LED-040.a"], "a difference is said at once, and asked about only later", async () => {
  const user = userEvent.setup();
  balanceSays(everyday(), { off: { amount: -500, since: "2026-12-08", asks: false } });
  render(<TestApp at="/money" />);
  await pickAccount(user, /Account ending in 4821/);
  expect(accountView()).toHaveTextContent(
    /€5.00 less in this account than its payments explain, since .*This often settles by itself/,
  );
  expect(within(accountView()).queryByRole("button", { name: "It's interest" })).toBeNull();
});

spec(["LED-040.b", "LED-039.a"], "It's interest counts it as one line of the month", async () => {
  const user = userEvent.setup();
  balanceSays(everyday(), { off: { amount: 35, since: "2026-12-01", asks: true } });
  render(<TestApp at="/money" />);
  await pickAccount(user, /Account ending in 4821/);
  expect(accountView()).toHaveTextContent(/€0.35 more in this account .* What is it\?/);
  await user.click(within(accountView()).getByRole("button", { name: "It's interest" }));
  await waitFor(() => expect(accountView()).toHaveTextContent("€0.35 interest this year."));
  expect(accountView().querySelector("[data-difference]")).toBeNull();
  const line = await screen.findByRole("button", { name: /Interest, December/ });
  expect(line).toHaveTextContent("So far");
  expect(line).toHaveTextContent("€0.35");
  await user.click(screen.getByRole("button", { name: "Undo" }));
  await waitFor(() => expect(accountView()).toHaveTextContent(/What is it\?/));
  expect(screen.queryByRole("button", { name: /Interest, December/ })).toBeNull();
});

spec(
  ["LED-040.c"],
  "Use the bank's balance ends the difference without interest, and is undone",
  async () => {
    const user = userEvent.setup();
    balanceSays(everyday(), { off: { amount: 2500, since: "2026-12-01", asks: true } });
    render(<TestApp at="/money" />);
    await pickAccount(user, /Account ending in 4821/);
    await user.click(within(accountView()).getByRole("button", { name: "Use the bank's balance" }));
    expect(await screen.findByText("I start again from your bank's balance.")).toBeInTheDocument();
    await waitFor(() => expect(accountView().querySelector("[data-difference]")).toBeNull());
    expect(accountView()).not.toHaveTextContent("interest");
    await user.click(screen.getByRole("button", { name: "Undo" }));
    await waitFor(() => expect(accountView()).toHaveTextContent("€25.00 more in this account"));
  },
);

spec(["LED-039.b"], "a month's interest opens with how it was worked out", async () => {
  const user = userEvent.setup();
  balanceSays(everyday(), { way: "balance", interest: 30 });
  render(<TestApp at="/money" />);
  await user.click(await screen.findByRole("button", { name: /Interest, December/ }));
  const sheet = await screen.findByRole("region", { name: "Interest, December" });
  const how = sheet.querySelector("[data-interest-how]");
  expect(how).toHaveTextContent("€3,412.18, on December 9");
  expect(how).toHaveTextContent("€3,411.88 without interest");
  expect(how).toHaveTextContent("€0.30, from December 1 to December 9");
  expect(within(sheet).queryByText("Match a paper")).toBeNull();
  await user.click(within(sheet).getByRole("button", { name: /What happened/ }));
  expect(sheet).toHaveTextContent(
    "read the balance at Example Bank and worked out €0.20 of interest from it.",
  );
});

spec(["LED-038.d"], "how interest comes in is changed on the account", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/money" />);
  await pickAccount(user, /Account ending in 4821/);
  await user.click(await screen.findByRole("button", { name: "Change this account" }));
  const sheet = await screen.findByRole("region", { name: "Change this account" });
  expect(within(sheet).getByRole("radio", { name: "As a payment" })).toBeChecked();
  await user.click(within(sheet).getByRole("radio", { name: "Only in the balance" }));
  await user.click(within(sheet).getByRole("button", { name: "Save" }));
  await waitFor(() => expect(accountView()).toHaveTextContent("Your bank adds it to the balance"));
});

test("the account picker says when the bank was last read, or the statement's day", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/money" />);
  await user.click(await screen.findByRole("button", { name: /Accounts: All accounts/ }));
  const menu = screen.getByRole("menu", { name: "Accounts" });
  const line = (name: RegExp) => within(menu).getByRole("menuitemradio", { name });
  expect(line(/Account ending in 4821/)).toHaveTextContent(/Example Bank, fetched (9 Dec|Dec 9)/);
  expect(line(/^Savings/)).toHaveTextContent(/ends in 0937 · on (9 Dec|Dec 9)/);
  expect(line(/^Investments/)).toHaveTextContent(/By hand, value of (30 Nov|Nov 30)/);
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
  "Match a paper lists likely papers, narrows by name and links one",
  async () => {
    const user = userEvent.setup();
    setWide(true);
    render(<TestApp at="/money/groen" />);
    const opened = await screen.findByRole("region", { name: "Supermarkt Groen" });
    await user.click(await within(opened).findByRole("button", { name: "Match a paper" }));
    const picker = within(opened).getByRole("region", { name: "Match a paper" });
    expect(
      within(picker)
        .getAllByRole("button")
        .map((b) => b.querySelector("span")?.textContent),
    ).toEqual(["Optiek Ziens, invoice 3391", "Tandartspraktijk Linde, bill 2026-1187", undefined]);
    await user.type(within(picker).getByLabelText("Narrow by name"), "linde");
    await user.click(await within(picker).findByRole("button", { name: /Tandartspraktijk Linde/ }));
    expect(
      await within(opened).findByText("Matched with Tandartspraktijk Linde, bill 2026-1187."),
    ).toBeInTheDocument();
    await user.click(within(opened).getByRole("button", { name: "Undo" }));
    expect(await within(opened).findByRole("button", { name: "Match a paper" })).toBeInTheDocument();
  },
);

spec(
  ["SUB-008.a", "SUB-008.b"],
  "what comes back: the sentence, How so and the list with its tags",
  async () => {
    setWide(true);
    const user = userEvent.setup();
    render(<TestApp at="/money" />);
    await user.click(await screen.findByRole("button", { name: /Area/ }));
    await user.click(screen.getByRole("menuitemradio", { name: "Household" }));
    const sentence = (await screen.findByText(/goes out every month on 7 things that come back/)).closest(
      "[data-sentence]",
    ) as HTMLElement;
    expect(within(sentence).getByText("€723.58")).toBeInTheDocument();
    await user.click(within(sentence).getByRole("button", { name: "How so?" }));
    const rows = within(sentence)
      .getAllByRole("listitem")
      .map((li) => li.textContent);
    expect(rows[0]).toBe("De Kleine Beer€412.00");
    expect(rows).toContain("Allianz€51.00");
    const list = document.querySelector("[data-comes-back]") as HTMLElement;
    expect(within(list).getByText("Comes back")).toBeInTheDocument();
    expect(within(list).getAllByRole("button")).toHaveLength(7);
    expect(within(list).getByRole("button", { name: /Spotify/ })).toHaveTextContent("New");
    expect(within(list).getByRole("button", { name: /Netflix/ })).toHaveTextContent("Went up");
    expect(within(list).getByRole("button", { name: /Allianz/ })).toHaveTextContent("Cancel by Jan 10");
    expect(within(list).getByRole("button", { name: /Vodafone/ })).toHaveTextContent(
      "every month · next Dec 14",
    );
    expect(within(list).getByRole("button", { name: /Eneco/ })).toHaveTextContent("Fixed until Feb 1");
    expect(within(list).getByRole("button", { name: /Ziggo/ })).toHaveTextContent("Runs on monthly");
  },
);

spec(["SUB-009.b"], "a phone contract opened: Contract instead of Dates, and who it is for", async () => {
  setWide(true);
  render(<TestApp at="/money/plan-vodafone" />);
  const opened = await screen.findByRole("region", { name: "Vodafone" });
  const terms = within(opened).getByRole("region", { name: "Contract" });
  expect(terms).toHaveTextContent("Phone");
  expect(terms).toHaveTextContent("April 22, 2027");
  expect(terms).toHaveTextContent("Phone paid off");
  expect(within(opened).queryByRole("region", { name: "Dates" })).toBeNull();
  expect(within(opened).getByRole("region", { name: "For" })).toHaveTextContent("Noor");
});

spec(["SUB-016.a"], "Change the contract: a later end, then Undo", async () => {
  setWide(true);
  const user = userEvent.setup();
  render(<TestApp at="/money/plan-eneco" />);
  const opened = await screen.findByRole("region", { name: "Eneco" });
  const terms = within(opened).getByRole("region", { name: "Contract" });
  expect(terms).toHaveTextContent("A todo to compare offers comes 60 days before February 1, 2027.");
  await user.click(within(terms).getByRole("button", { name: "Change the contract" }));
  const fixed = within(terms).getByLabelText("Fixed until");
  await user.clear(fixed);
  await user.type(fixed, "2028-02-01");
  await user.click(within(terms).getByRole("button", { name: "Save" }));
  expect(await within(opened).findByText("Contract changed.")).toBeInTheDocument();
  expect(await within(opened).findByText("February 1, 2028")).toBeInTheDocument();
  await user.click(within(opened).getByRole("button", { name: "Undo" }));
  expect(await within(opened).findByText("February 1, 2027")).toBeInTheDocument();
});

spec(["SUB-009.a"], "a subscription opened: its question, dates, payments with the rise marked", async () => {
  setWide(true);
  render(<TestApp at="/money/plan-netflix" />);
  const opened = await screen.findByRole("region", { name: "Netflix" });
  expect(within(opened).getByText("Netflix went up from €11.99 to €13.99 a month.")).toBeInTheDocument();
  const question = await within(opened).findByRole("region", { name: "A question for you" });
  expect(within(question).getByRole("button", { name: "Keep it" })).toBeInTheDocument();
  const payments = within(opened).getByRole("region", { name: "Payments" });
  const items = within(payments).getAllByRole("listitem");
  expect(items).toHaveLength(4);
  expect(items[0]).toHaveTextContent("Up");
  expect(items[1]).not.toHaveTextContent("Up");
  const dates = within(opened).getByRole("region", { name: "Dates" });
  expect(dates).toHaveTextContent("A monthly plan gets no todo for these dates.");
  await userEvent.click(within(opened).getByRole("button", { name: "Improve this" }));
  expect(within(opened).getByText(/I can't cancel anything for you/)).toBeInTheDocument();
});

spec(["SUB-007.a"], "Not a subscription takes it out of Comes back, and Undo brings it back", async () => {
  setWide(true);
  const user = userEvent.setup();
  render(<TestApp at="/money/plan-vodafone" />);
  const opened = await screen.findByRole("region", { name: "Vodafone" });
  await user.click(within(opened).getByRole("button", { name: "Improve this" }));
  await user.click(within(opened).getByRole("button", { name: "Not a subscription" }));
  expect(
    await within(opened).findByText("Vodafone is not a subscription. I won't suggest it again."),
  ).toBeInTheDocument();
  const list = document.querySelector("[data-comes-back]") as HTMLElement;
  await within(list).findByText("Netflix");
  expect(within(list).queryByText("Vodafone")).toBeNull();
  await user.click(within(opened).getByRole("button", { name: "Undo" }));
  expect(await within(list).findByText("Vodafone")).toBeInTheDocument();
});

spec(["SUB-007.c"], "Set the dates of a yearly plan", async () => {
  setWide(true);
  const user = userEvent.setup();
  render(<TestApp at="/money/plan-allianz" />);
  const opened = await screen.findByRole("region", { name: "Allianz" });
  const dates = within(opened).getByRole("region", { name: "Dates" });
  expect(dates).toHaveTextContent("A todo comes 30 days before Cancel by.");
  await user.click(within(dates).getByRole("button", { name: "Set the dates" }));
  const cancel = within(dates).getByLabelText("Cancel by");
  await user.clear(cancel);
  await user.type(cancel, "2027-01-05");
  await user.click(within(dates).getByRole("button", { name: "Save" }));
  expect(await within(opened).findByText("Dates saved.")).toBeInTheDocument();
  expect(await within(opened).findByText("January 5, 2027")).toBeInTheDocument();
  await user.click(within(opened).getByRole("button", { name: "Undo" }));
});

spec(
  ["LED-022.b", "BUD-003.a"],
  "What went out this month names its largest categories and its limit; a category shows its payments",
  async () => {
    setWide(true);
    const user = userEvent.setup();
    render(<TestApp at="/money" />);
    const spent = (await screen.findByText(/went out this month/)).closest("[data-sentence]") as HTMLElement;
    expect(spent).toHaveTextContent(
      "€566.12 went out this month, most of it on energy and water, then on office and supplies. Groceries is €8.12 over its limit.",
    );
    await user.click(within(spent).getByRole("button", { name: "How so?" }));
    const rows = spent.querySelector("[data-categories]") as HTMLElement;
    expect(within(rows).getByText("Not sorted yet")).toBeInTheDocument();
    expect(within(rows).getByText("€8.12 over your €50 limit")).toBeInTheDocument();
    await user.click(within(rows).getByRole("button", { name: /Groceries/ }));

    const chip = screen.getByRole("button", { name: "Groceries: show every category" });
    expect(chip).toBeInTheDocument();
    const moves = document.querySelector("[data-moves]") as HTMLElement;
    await screen.findByText("€58.12 on groceries this month.");
    expect(
      within(moves)
        .getAllByRole("button")
        .map((b) => b.querySelector("span")?.textContent),
    ).toEqual(["Supermarkt Groen"]);
    await user.click(chip);
    expect(screen.queryByRole("button", { name: /show every category/ })).toBeNull();
  },
);

spec(["LED-022.c"], "The filter button beside In and out lists this month's categories", async () => {
  setWide(true);
  const user = userEvent.setup();
  render(<TestApp at="/money" />);
  await user.click(await screen.findByRole("button", { name: "Show one category" }));
  const menu = screen.getByRole("menu", { name: "Categories" });
  const names = within(menu)
    .getAllByRole("menuitemradio")
    .map((b) => b.querySelector("span")?.textContent);
  expect(names).toEqual([
    "Every category",
    "Energy and water",
    "Office and supplies",
    "Health",
    "Groceries",
    "Not sorted yet",
  ]);
  await user.click(within(menu).getByRole("menuitemradio", { name: /Office and supplies/ }));
  expect(await screen.findByText("€64.90 on office and supplies this month.")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Show one category" })).toHaveAttribute("aria-expanded", "false");
});

spec(["BUD-002.a", "BUD-004.a"], "A monthly limit is set, and taken back", async () => {
  setWide(true);
  const user = userEvent.setup();
  render(<TestApp at="/money" />);
  await user.click(await screen.findByRole("button", { name: "Show one category" }));
  await user.click(screen.getByRole("menuitemradio", { name: /Energy and water/ }));
  await user.click(await screen.findByRole("button", { name: "Set a monthly limit" }));
  const field = screen.getByLabelText("A monthly limit for energy and water in Household");
  await user.clear(field);
  await user.type(field, "100");
  await user.click(screen.getByRole("button", { name: "Save" }));
  expect(await screen.findByText("A limit of €100 a month for energy and water.")).toBeInTheDocument();
  expect(await screen.findByText("€42.10 over your limit of €100.")).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Undo" }));
  await screen.findByRole("button", { name: "Set a monthly limit" });
  expect(screen.queryByText(/over your limit of €100/)).toBeNull();
});

spec(["LED-023.c", "CAT-004.a"], "A payment's category changes, for every payment to that name", async () => {
  setWide(true);
  const user = userEvent.setup();
  render(<TestApp at="/money/groen" />);
  const opened = await screen.findByRole("region", { name: "Supermarkt Groen" });
  const part = opened.querySelector("[data-payment-category]") as HTMLElement;
  expect(part).toHaveTextContent("GroceriesEvery payment to Supermarkt Groen goes here.");
  expect(within(part).queryByRole("button")).toBeNull();
  await user.click(within(opened).getByRole("button", { name: "Improve this" }));
  await user.click(within(opened).getByRole("button", { name: "Move to another category" }));
  const picks = within(opened).getByRole("group", { name: "Move to another category" });
  expect(await within(picks).findByRole("button", { name: "Groceries", pressed: true })).toBeInTheDocument();
  expect(within(picks).getByText("Not spending").closest("div")).toHaveTextContent("Between your accounts");
  await user.click(within(picks).getByRole("button", { name: "Shopping" }));
  expect(
    await within(opened).findByText(
      "Shopping. Every payment to Supermarkt Groen goes here now, the earlier ones too.",
    ),
  ).toBeInTheDocument();
  await within(part).findByText("Shopping");
  await user.click(within(opened).getByRole("button", { name: "Undo" }));
  expect(await within(part).findByText("Groceries")).toBeInTheDocument();
});

spec(["LED-023.d"], "A payment not sorted yet says so once, and takes a new category", async () => {
  setWide(true);
  const user = userEvent.setup();
  render(<TestApp at="/money/bakker" />);
  const opened = await screen.findByRole("region", { name: "Bakker Dakwerken" });
  const part = opened.querySelector("[data-payment-category]") as HTMLElement;
  expect(within(part).getAllByText(/sort/)).toHaveLength(1);
  expect(part).toHaveTextContent("I couldn't sort this one.");
  await user.click(within(opened).getByRole("button", { name: "Improve this" }));
  await user.click(within(opened).getByRole("button", { name: "Pick a category" }));
  const picks = within(opened).getByRole("group", { name: "Pick a category" });
  await user.click(await within(picks).findByRole("button", { name: "New category" }));
  await user.type(within(picks).getByRole("textbox", { name: "New category" }), "Hobby");
  await user.click(within(picks).getByRole("button", { name: "Add" }));
  expect(await within(opened).findByText(/^Hobby\. Every payment to Bakker Dakwerken/)).toBeInTheDocument();
  await within(part).findByText("Hobby");
  await user.click(within(opened).getByRole("button", { name: "Undo" }));
  expect(await within(part).findByText("I couldn't sort this one.")).toBeInTheDocument();
});

spec(["LED-022.e"], "The filter is there while nothing is sorted, and shows what is not sorted", async () => {
  setWide(true);
  const user = userEvent.setup();
  const groen = world.payments.find((p) => p.id === "groen");
  const saved = world.payments.splice(0);
  if (groen) world.payments.push({ ...groen, category: null });
  try {
    render(<TestApp at="/money" />);
    await user.click(await screen.findByRole("button", { name: "Show one category" }));
    const menu = screen.getByRole("menu", { name: "Categories" });
    await user.click(within(menu).getByRole("menuitemradio", { name: /Not sorted yet/ }));
    expect(
      await screen.findByRole("button", { name: "Not sorted yet: show every category" }),
    ).toBeInTheDocument();
    const moves = document.querySelector("[data-moves]") as HTMLElement;
    await within(moves).findByText("Supermarkt Groen");
    expect(within(moves).queryByText("Optiek Ziens")).toBeNull();
  } finally {
    world.payments.splice(0, world.payments.length, ...saved);
  }
});

spec(
  ["SUB-019.b"],
  "A subscription's other name, on its sheet, in Comes back and on its payment",
  async () => {
    setWide(true);
    const user = userEvent.setup();
    render(<TestApp at="/money/plan-eneco" />);
    const opened = await screen.findByRole("region", { name: "Eneco" });
    await user.click(within(opened).getByRole("button", { name: "Improve this" }));
    await user.click(within(opened).getByRole("button", { name: "Give it another name" }));
    const field = within(opened).getByLabelText("What do you call it?");
    expect(field).toHaveValue("Eneco");
    await user.clear(field);
    await user.type(field, "Power at home");
    await user.click(within(opened).getByRole("button", { name: "Save" }));
    const renamed = await screen.findByRole("region", { name: "Power at home" });
    expect(within(renamed).getByText("Paid to Eneco.")).toBeInTheDocument();
    expect(within(renamed).getByText("You call it Power at home now.")).toBeInTheDocument();
    const list = document.querySelector("[data-comes-back]") as HTMLElement;
    expect(await within(list).findByText("Power at home")).toBeInTheDocument();
    const moves = document.querySelector("[data-moves]") as HTMLElement;
    expect(await within(moves).findByText("Power at home")).toBeInTheDocument();
    await user.click(within(renamed).getByRole("button", { name: "Undo" }));
    expect(await screen.findByRole("region", { name: "Eneco" })).toBeInTheDocument();
  },
);

spec(["LED-022.d"], "On a phone, what comes back starts folded", async () => {
  setWide(false);
  const user = userEvent.setup();
  render(<TestApp at="/money" />);
  const toggle = await screen.findByRole("button", { name: /Show what comes back/ });
  expect(toggle).toHaveAttribute("aria-expanded", "false");
  const rows = document.getElementById("comes-back-rows") as HTMLElement;
  expect(rows).not.toBeVisible();
  await user.click(toggle);
  expect(rows).toBeVisible();
  expect(screen.getByRole("button", { name: /Hide what comes back/ })).toHaveAttribute(
    "aria-expanded",
    "true",
  );
});
