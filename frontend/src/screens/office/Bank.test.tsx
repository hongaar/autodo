import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TestApp } from "../../app/App";
import { spec } from "../../test/spec";
import { bankRefused, noBankYet, resetOfficeMock } from "./mock";

afterEach(() => {
  resetOfficeMock();
  vi.restoreAllMocks();
});

function row(id: string): HTMLElement {
  const found = document.querySelector<HTMLElement>(`[data-row="${id}"]`);
  if (!found) throw new Error(`no row ${id}`);
  return found;
}

async function findRow(id: string): Promise<HTMLElement> {
  await waitFor(() => row(id));
  return row(id);
}

spec(["CON-023.a"], "the Bank group: connections with their accounts, areas and last fetch", async () => {
  render(<TestApp at="/office/connections" />);
  const fakebank = await findRow("bankc:1");
  expect(fakebank).toHaveTextContent("Fakebank");
  expect(fakebank).toHaveTextContent("Current account ends in 4821, in Household");
  expect(fakebank).toHaveTextContent("Savings account ends in 0937, in Household");
  expect(fakebank).toHaveTextContent("I can only look.");
  expect(fakebank).toHaveTextContent(/03:10/);
  expect(fakebank).toHaveTextContent(/Your permission ends 14 June/);
  const revolut = row("bankc:2");
  expect(revolut).toHaveTextContent("Revolut Business");
  expect(revolut).toHaveTextContent("Main ends in 7702, in Business");
  expect(revolut).not.toHaveTextContent("Your permission ends");
  expect(row("bank:1")).toHaveTextContent(/8 December/);
});

spec(
  ["CON-024.a"],
  "a fetch the bank refused says Needs you with the reason, the other bank doesn't",
  async () => {
    bankRefused();
    render(<TestApp at="/office/connections" />);
    const fakebank = await findRow("bankc:1");
    expect(within(fakebank).getByText("Needs you")).toBeInTheDocument();
    expect(fakebank.querySelector("[data-bank-reason]")).toHaveAttribute("data-bank-reason", "refused");
    expect(within(row("bankc:2")).queryByText("Needs you")).toBeNull();
  },
);

spec(["SEB-003.c"], "Fetch now says when it was fetched", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  const fakebank = await findRow("bankc:1");
  await user.click(within(fakebank).getByRole("button", { name: "Fetch now" }));
  await waitFor(() => expect(row("bankc:1")).toHaveTextContent("Fetched just now"));
});

spec(["CON-025.a"], "Connect a bank opens one list of banks, the service behind them unsaid", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  await user.click(await screen.findByRole("button", { name: "Connect a bank" }));
  const sheet = await screen.findByRole("region", { name: "Connect a bank" });
  await waitFor(() => expect(within(sheet).getByText("Testbank")).toBeInTheDocument());
  expect(within(sheet).getByText("Fakebank")).toBeInTheDocument();
  expect(within(sheet).getByText("Revolut Business")).toBeInTheDocument();
  expect(sheet).not.toHaveTextContent("Enable Banking");
  await user.type(within(sheet).getByRole("searchbox", { name: "Find your bank or broker" }), "test");
  expect(within(sheet).queryByText("Fakebank")).not.toBeInTheDocument();
  expect(within(sheet).getByText("Your bank is not in the list?")).toBeInTheDocument();
});

spec(
  ["SEB-001.a", "SEB-002.b", "SEB-007.a", "SEB-007.b"],
  "the first bank: setup once, sign in, then each account's area or left out",
  async () => {
    noBankYet();
    const tab = { location: { href: "" }, close: vi.fn() };
    vi.spyOn(window, "open").mockReturnValue(tab as unknown as Window);
    const user = userEvent.setup();
    render(<TestApp at="/office/connections" />);
    await user.click(await screen.findByRole("button", { name: "Connect a bank" }));
    const choose = await screen.findByRole("region", { name: "Connect a bank" });
    await waitFor(() => within(choose).getByText("Testbank"));
    await user.click(within(row("bank-choice:Testbank")).getByRole("button", { name: "Choose" }));

    const setup = await screen.findByRole("region", { name: "One-time setup for Testbank" });
    expect(setup).toHaveTextContent("Enable Banking");
    expect(within(setup).getByRole("button", { name: "Download the public key" })).toBeEnabled();
    const field = within(setup).getByRole("textbox", { name: "Application id" });
    await user.type(field, "not an id");
    await user.click(within(setup).getByRole("button", { name: "Next: sign in at Testbank" }));
    expect(await within(setup).findByRole("alert")).toHaveTextContent("That is not an application id");
    await user.clear(field);
    await user.type(field, "1a2b3c4d-0000-4000-8000-000000000001");
    await user.click(within(setup).getByRole("button", { name: "Next: sign in at Testbank" }));

    const signing = await screen.findByRole("region", { name: "Sign in at Testbank" });
    await user.click(within(signing).getByRole("button", { name: "Sign in at Testbank" }));
    expect(tab.location.href).toBe("https://bank.example.net/sign-in");
    expect(await within(signing).findByRole("status")).toHaveTextContent("Waiting for you to sign in");
    await user.type(
      within(signing).getByRole("textbox", { name: "The address you landed on" }),
      "https://autodo.example.com/api/office/connections/bank/back?state=s1&code=c1",
    );
    await user.click(within(signing).getByRole("button", { name: "Go on" }));

    const areas = await screen.findByRole("region", { name: "Which area is each account for?" });
    const joint = await findRow("bank-account:31");
    const business = row("bank-account:32");
    expect(joint).not.toHaveTextContent("business account");
    expect(business).toHaveTextContent("A business account.");
    await user.click(within(joint).getByRole("radio", { name: "Household" }));
    await user.click(within(business).getByRole("radio", { name: "Leave out" }));
    expect(within(business).getByRole("radio", { name: "Leave out" })).toBeChecked();
    expect(within(joint).getByRole("radio", { name: "Household" })).toBeChecked();
    await user.click(within(areas).getByRole("button", { name: "Connect 1 account" }));

    const made = await findRow("bankc:3");
    expect(made).toHaveTextContent("Joint account ends in 5512, in Household");
    expect(made).not.toHaveTextContent("Business account ends in 5520");
  },
);

spec(["SEB-010.a"], "no account to read says why and what to do", async () => {
  render(<TestApp at="/office/connections?bank_error=no_accounts" />);
  const alert = await screen.findByRole("alert");
  expect(alert).toHaveTextContent("only the accounts you linked");
  expect(within(alert).getByRole("link", { name: "Open Enable Banking" })).toHaveAttribute(
    "href",
    "https://enablebanking.com/cp/",
  );
});

test("a pasted address that gave no accounts says to link them", async () => {
  vi.spyOn(window, "open").mockReturnValue({ location: { href: "" }, close: vi.fn() } as unknown as Window);
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  await user.click(await screen.findByRole("button", { name: "Connect a bank" }));
  await waitFor(() => row("bank-choice:Testbank"));
  await user.click(within(row("bank-choice:Testbank")).getByRole("button", { name: "Choose" }));
  const signing = await screen.findByRole("region", { name: "Sign in at Testbank" });
  await user.click(within(signing).getByRole("button", { name: "Sign in at Testbank" }));
  await user.type(
    await within(signing).findByRole("textbox", { name: "The address you landed on" }),
    "https://autodo.example.com/api/office/connections/bank/back?state=s1&code=unlinked",
  );
  await user.click(within(signing).getByRole("button", { name: "Go on" }));
  const alert = await within(signing).findByRole("alert");
  expect(within(alert).getByRole("link", { name: "Open Enable Banking" })).toBeInTheDocument();
});

spec(["SRB-001.b"], "a Revolut Business key that is refused", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  await user.click(await screen.findByRole("button", { name: "Connect a bank" }));
  await waitFor(() => row("bank-choice:Revolut Business"));
  await user.click(within(row("bank-choice:Revolut Business")).getByRole("button", { name: "Choose" }));
  const sheet = await screen.findByRole("region", { name: "Connect Revolut Business" });
  await user.type(within(sheet).getByLabelText("The key"), "wrong-key");
  await user.click(within(sheet).getByRole("button", { name: "Check the key" }));
  expect(await within(sheet).findByRole("alert")).toHaveTextContent("Revolut refused the key");
});

spec(["ST2-001.a", "ST2-001.b", "ST2-001.c"], "Trading 212 with a key and its secret", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  await user.click(await screen.findByRole("button", { name: "Connect a bank" }));
  await waitFor(() => row("bank-choice:Trading 212"));
  await user.click(within(row("bank-choice:Trading 212")).getByRole("button", { name: "Choose" }));
  const sheet = await screen.findByRole("region", { name: "Connect Trading 212" });
  expect(sheet).toHaveTextContent("Tick only account data, dividend history and transaction history");
  expect(within(sheet).getByRole("link", { name: /How to make the key/ })).toBeInTheDocument();
  const key = within(sheet).getByLabelText("The key");
  const check = within(sheet).getByRole("button", { name: "Check the key" });
  await user.type(key, "wrong-key");
  expect(check).toBeDisabled();
  await user.type(within(sheet).getByLabelText("The secret"), "a-secret");
  await user.click(check);
  expect(await within(sheet).findByRole("alert")).toHaveTextContent("Trading 212 refused the key");
  await user.clear(key);
  await user.type(key, "half-key");
  await user.click(check);
  await waitFor(() =>
    expect(within(sheet).getByRole("alert")).toHaveTextContent("may not see your dividend history"),
  );
  await user.clear(key);
  await user.type(key, "good-key");
  await user.click(check);
  const areas = await screen.findByRole("region", { name: "Which area is this account for?" });
  expect(areas).toHaveTextContent("I found your investment account at Trading 212");
});

spec(["CON-026.a"], "changing the key keeps the connection", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  const revolut = await findRow("bankc:2");
  await user.click(within(revolut).getByRole("button", { name: "Change" }));
  const change = await screen.findByRole("region", { name: "Revolut Business" });
  await user.click(within(change).getByRole("button", { name: "Change the key" }));
  const sheet = await screen.findByRole("region", { name: "A new key for Revolut Business" });
  await user.type(within(sheet).getByLabelText("The key"), "new-key");
  await user.click(within(sheet).getByRole("button", { name: "Check the key" }));
  await waitFor(() =>
    expect(screen.queryByRole("region", { name: "A new key for Revolut Business" })).not.toBeInTheDocument(),
  );
  expect(row("bankc:2")).toHaveTextContent("Main ends in 7702, in Business");
  expect(document.querySelectorAll('[data-row^="bankc:"]')).toHaveLength(2);
});
