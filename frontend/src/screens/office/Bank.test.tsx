import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TestApp } from "../../app/App";
import { spec } from "../../test/spec";
import { bankFetchOff, noBankYet, resetOfficeMock } from "./mock";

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

spec(["CON-024.a", "LED-029.b"], "a fetch that did not add up says Needs you with the reason", async () => {
  bankFetchOff();
  render(<TestApp at="/office/connections" />);
  const fakebank = await findRow("bankc:1");
  expect(within(fakebank).getByText("Needs you")).toBeInTheDocument();
  expect(fakebank.querySelector("[data-bank-reason]")).toHaveAttribute("data-bank-reason", "off");
  expect(fakebank).toHaveTextContent(/off the balance your bank gives, so I added nothing/);
});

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
  await user.type(within(sheet).getByRole("searchbox", { name: "Find your bank" }), "test");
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

spec(["SEB-008.a", "SEB-008.b"], "no account to read says why and what to do", async () => {
  const back = render(<TestApp at="/office/connections?bank_error=no_accounts" />);
  const alert = await screen.findByRole("alert");
  expect(alert).toHaveTextContent("only the accounts you linked");
  expect(within(alert).getByRole("link", { name: "Open Enable Banking" })).toHaveAttribute(
    "href",
    "https://enablebanking.com/cp/",
  );
  back.unmount();
  render(<TestApp at="/office/connections?bank_error=no_iban" />);
  const noIban = await screen.findByRole("alert");
  expect(noIban).toHaveTextContent("have no IBAN");
  expect(within(noIban).queryByRole("link")).not.toBeInTheDocument();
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
