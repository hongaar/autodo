import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TestApp } from "../../app/App";
import { client } from "../../app/api";
import { type Endpoints as ShellEndpoints, endpoints as shellEndpoints } from "../../app/contract";
import { withoutPasskeys, withPasskeys } from "../../test/passkeys";
import { setWide } from "../../test/setup";
import { spec } from "../../test/spec";
import { resetCalendarMock } from "../calendar/mock";
import { type Endpoints as SettingsEndpoints, endpoints as settingsEndpoints } from "../settings/contract";
import { resetSettingsMock } from "../settings/mock";
import { type Endpoints, endpoints } from "./contract";
import {
  bankFetchFailed,
  findsByPath,
  nothingConnected,
  recording,
  releaseCheckOff,
  resetOfficeMock,
  shared,
} from "./mock";

const api = client<Endpoints>(endpoints);
const shell = client<ShellEndpoints>(shellEndpoints);
const settingsApi = client<SettingsEndpoints>(settingsEndpoints);

afterEach(() => {
  resetOfficeMock();
  resetCalendarMock();
  resetSettingsMock();
});

async function findRow(id: string): Promise<HTMLElement> {
  await waitFor(() => row(id));
  return row(id);
}

function row(id: string): HTMLElement {
  const found = document.querySelector<HTMLElement>(`[data-row="${id}"]`);
  if (!found) throw new Error(`no row ${id}`);
  return found;
}

spec(["CFG-007.b"], "plain and apart from the daily app, on a phone and wide", async () => {
  await shell.call("shell.area", { body: { area: 1 } });
  const user = userEvent.setup();
  const phone = render(<TestApp at="/office" />);
  const page = await screen.findByRole("heading", { name: "Back office" });
  expect(page.closest("[data-office]")).toHaveAttribute("data-plain");
  expect(screen.queryByRole("navigation", { name: "Places" })).not.toBeInTheDocument();
  const sections = within(screen.getByRole("navigation", { name: "Sections" })).getAllByRole("link");
  expect(sections.map((s) => s.querySelector("span")?.textContent)).toEqual([
    "What I may do",
    "What I know",
    "Connections",
    "Areas",
    "Regional settings",
    "Privacy",
    "This installation",
    "Logbook",
    "Settings",
  ]);
  await waitFor(() =>
    expect(sections[7]).toHaveTextContent("11 lines since yesterday. The last one was on 9 December."),
  );
  expect(sections[2]).toHaveTextContent("One connection needs you.");
  phone.unmount();

  setWide(true);
  render(<TestApp at="/office" />);
  await screen.findByRole("heading", { name: "What I may do" });
  expect(screen.getByRole("navigation", { name: "Sections" })).toBeInTheDocument();
  expect(screen.queryByRole("navigation", { name: "Places" })).not.toBeInTheDocument();
  await user.click(screen.getByRole("link", { name: "Back to Today" }));
  await waitFor(() => expect(screen.getByRole("navigation", { name: "Places" })).toBeInTheDocument());
  expect(screen.getByRole("button", { name: /Area/ })).toHaveTextContent("Household");
});

spec(["CFG-049.a", "USR-015.a"], "the Logbook, filtered by kind", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/logbook" />);
  expect(
    await screen.findByText("alex marked the todo “Sign the museum trip form” done"),
  ).toBeInTheDocument();
  expect(row("l1")).toHaveTextContent("11:36 · Mail, papers, todos");
  expect(row("l2")).toHaveTextContent("I made 4 backups. The last one was at 11:00");
  expect(row("l3")).toHaveTextContent("The calendar of alex was fetched 11 times by Google Calendar");
  expect(row("l9")).toHaveTextContent("A backup did not work");
  const rows = () => [...document.querySelectorAll("[data-row]")].map((x) => x.getAttribute("data-row"));
  await user.click(screen.getByRole("radio", { name: "Logins" }));
  await waitFor(() => expect(rows()).toEqual(["l5", "l8"]));
  await user.click(screen.getByRole("radio", { name: "All" }));
  await waitFor(() => expect(rows().slice(0, 3)).toEqual(["l1", "l2", "l3"]));
});

spec(["CFG-049.b"], "Show older goes on to the first day, each line once", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/logbook" />);
  await user.click(await screen.findByRole("button", { name: "Show older" }));
  await waitFor(() => expect(document.querySelectorAll("[data-row]")).toHaveLength(14));
  expect(screen.getByRole("heading", { name: "Mon 7 Dec" })).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Show older" })).not.toBeInTheDocument();
  await user.click(screen.getByRole("radio", { name: "Backups" }));
  await waitFor(() => expect(document.querySelectorAll("[data-row]")).toHaveLength(3));
});

spec(["CFG-049.c"], "from the Logbook to what I did", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/logbook" />);
  await user.click(await screen.findByRole("link", { name: "Open Put away" }));
  expect(await screen.findByRole("heading", { name: "Put away" })).toBeInTheDocument();
});

spec(["CFG-009.a"], "a kind set by hand, counted on the home and reset", async () => {
  const user = userEvent.setup();
  setWide(true);
  render(<TestApp at="/office/may" />);
  await screen.findByRole("radiogroup", { name: "Level of Put a mail away in a folder" });
  const level = () => screen.getByRole("radiogroup", { name: "Level of Put a mail away in a folder" });
  expect(within(level()).getByRole("radio", { name: "I do it, then tell you" })).toBeChecked();
  await user.click(within(level()).getByRole("radio", { name: "I ask first" }));
  await waitFor(() => expect(within(row("mail.file")).getByText("By hand")).toBeInTheDocument());
  expect((await api.call("office.may")).kinds.find((k) => k.id === "mail.file")?.by_hand).toBe(true);
  await user.click(within(row("mail.file")).getByRole("button", { name: "Follow the setting on top" }));
  await waitFor(() => expect(within(row("mail.file")).queryByText("By hand")).not.toBeInTheDocument());
});

spec(["CFG-009.a"], "the state line counts kinds set by hand", async () => {
  await api.call("office.level", { params: { kind: "mail.file" }, body: { level: "ask" } });
  render(<TestApp at="/office" />);
  const may = await screen.findByRole("link", { name: /What I may do/ });
  await waitFor(() => expect(may).toHaveTextContent("1 kind is set by hand."));
});

spec(["CFG-009.b"], "locked kinds show a lock and offer no choice", async () => {
  render(<TestApp at="/office/may" />);
  await screen.findByText("Send a reply");
  expect(within(row("mail.send")).getByText("I always ask")).toBeInTheDocument();
  expect(within(row("mail.send")).getByText(/can't be undone/)).toBeInTheDocument();
  expect(within(row("money.pay")).getByText("I never do this")).toBeInTheDocument();
  for (const id of ["mail.send", "money.pay"]) {
    expect(within(row(id)).queryByRole("radio")).not.toBeInTheDocument();
    expect(within(row(id)).getByText(/Locked/)).toBeInTheDocument();
  }
  await expect(
    api.call("office.level", { params: { kind: "money.pay" }, body: { level: "do" } }),
  ).rejects.toThrow("locked");
  expect((await api.call("office.may")).kinds.find((k) => k.id === "money.pay")?.level).toBe("never");
});

spec(["CFG-009.c"], "changing the trust setting here stores it and the line follows", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/may" />);
  await user.click(await screen.findByRole("radio", { name: "I always ask first" }));
  await waitFor(() => expect(screen.getByText("I ask before everything I do.")).toBeInTheDocument());
  expect((await api.call("office.may")).trust).toBe("ask_first");
});

spec(["CFG-010.b"], "Forget this and Undo", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/know" />);
  await user.click(await screen.findByRole("radio", { name: /Facts/ }));
  await screen.findByText(/energy contract ends/);
  await user.click(within(row("k8")).getByRole("button", { name: "Forget this" }));
  expect(row("k8")).toHaveAttribute("data-struck");
  expect(within(row("k8")).getByText("Forgotten")).toBeInTheDocument();
  expect((await api.call("office.know", { query: { area: null } })).facts.map((x) => x.id)).not.toContain(
    "k8",
  );
  await user.click(within(row("k8")).getByRole("button", { name: "Undo" }));
  expect(row("k8")).not.toHaveAttribute("data-struck");
  expect((await api.call("office.know", { query: { area: null } })).facts.map((x) => x.id)).toContain("k8");
});

test("What I know opens on the first list with something in it", async () => {
  render(<TestApp at="/office/know" />);
  expect(await screen.findByRole("radio", { name: /People and things/ })).toHaveAttribute(
    "aria-checked",
    "true",
  );
});

spec(["CFG-010.a"], "every item says where it comes from", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/know" />);
  await user.click(await screen.findByRole("radio", { name: /Facts/ }));
  await screen.findByText(/energy contract ends/);
  expect(row("k8")).toHaveTextContent("From the paper “Eneco, contract 2026”");
  await user.click(screen.getByRole("radio", { name: /Rules/ }));
  expect(row("k5")).toHaveTextContent("I learned this from what you did");
  expect(row("k4")).toHaveTextContent(/You told me on/);
});

spec(["CFG-010.c"], "telling autodo something with Household chosen", async () => {
  await shell.call("shell.area", { body: { area: 1 } });
  const user = userEvent.setup();
  render(<TestApp at="/office/know" />);
  await user.click(await screen.findByRole("radio", { name: /Facts/ }));
  await screen.findByText(/energy contract ends/);
  await user.type(screen.getByLabelText("What should I remember?"), "The bins go out on Tuesday{Enter}");
  const first = await waitFor(() => {
    const found = document.querySelector<HTMLElement>('[data-row]:not([data-row^="summary-"])');
    expect(found).toHaveTextContent("The bins go out on Tuesday");
    return found as HTMLElement;
  });
  expect(within(first).getByText("Remembered")).toBeInTheDocument();
  const stored = (await api.call("office.know", { query: { area: null } })).facts[0];
  expect([stored?.text, stored?.area, stored?.source.kind]).toEqual(["The bins go out on Tuesday", 1, "you"]);
});

spec(["CFG-044.a"], "the summary on top of Facts, and what it's made from", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/know" />);
  await user.click(await screen.findByRole("radio", { name: /Facts/ }));
  await screen.findByText(/A family of four/);
  expect(row("summary-1")).toHaveTextContent("Made from 3 facts and 1 rule");
  expect(within(row("summary-1")).queryByRole("button", { name: "Forget this" })).toBeNull();
  await user.click(within(row("summary-1")).getByRole("button", { name: "What it's made from" }));
  const sheet = await screen.findByRole("region", { name: "What the summary is made from" });
  expect(within(sheet).getByText(/instead of these 4/)).toBeInTheDocument();
  expect(within(sheet).getByText("Mail from Eneco with a bill goes to Bills, Energy.")).toBeInTheDocument();
  expect(within(sheet).getByText("The spare key is with the neighbours at number 12.")).toBeInTheDocument();
});

test("no summary on Rules", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/know" />);
  await user.click(await screen.findByRole("radio", { name: /Rules/ }));
  await screen.findByText(/Mail from Eneco/);
  expect(screen.queryByText(/A family of four/)).toBeNull();
});

spec(["CFG-035.a"], "changing a fact: its text and its area, saved together", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/know" />);
  await user.click(await screen.findByRole("radio", { name: /Facts/ }));
  await screen.findByText(/spare key/);
  await user.click(within(row("k13")).getByRole("button", { name: "Change" }));
  const sheet = await screen.findByRole("region", { name: "Change this fact" });
  const field = within(sheet).getByLabelText("What I know");
  await user.clear(field);
  await user.type(field, "The spare key is with the neighbours at number 12");
  await user.click(within(sheet).getByRole("button", { name: "Move to Business" }));
  expect(within(row("know-area-2")).getByText("Here")).toBeInTheDocument();
  await user.click(within(sheet).getByRole("button", { name: "Save" }));
  await waitFor(() => expect(row("k13")).toHaveTextContent("at number 12"));
  expect(row("k13")).toHaveTextContent("Business");
  expect(within(row("k13")).getByText("Changed")).toBeInTheDocument();
  const stored = (await api.call("office.know", { query: { area: 2 } })).facts.find((x) => x.id === "k13");
  expect(stored?.text).toBe("The spare key is with the neighbours at number 12");
});

spec(["CFG-035.b"], "learned examples among the rules, with Forget this and no Change", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/know" />);
  await user.click(await screen.findByRole("radio", { name: /Rules/ }));
  const example = await findRow("example:1");
  expect(example).toHaveTextContent("No todo for mail like “Sale ends tonight” from news@shop.example.");
  expect(example).toHaveTextContent(/Learned from what you did on/);
  expect(within(example).getByRole("button", { name: "Forget this" })).toBeInTheDocument();
  expect(within(example).queryByRole("button", { name: "Change" })).not.toBeInTheDocument();
  expect(within(row("k4")).getByRole("button", { name: "Change" })).toBeInTheDocument();
});

spec(["CFG-036.a"], "Same as, and undo on the struck-through row", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/know" />);
  await user.click(within(await findRow("noor-2")).getByRole("button", { name: "Change" }));
  const sheet = await screen.findByRole("region", { name: "Change Noor" });
  expect(within(sheet).queryByText("Eneco")).not.toBeInTheDocument();
  await user.click(within(sheet).getByRole("button", { name: "Same as Noor" }));
  await waitFor(() => expect(row("noor-2")).toHaveAttribute("data-struck"));
  expect(row("noor-2")).toHaveTextContent("Now one with Noor.");
  expect((await api.call("office.know", { query: { area: null } })).subjects.map((x) => x.id)).not.toContain(
    "noor-2",
  );
  await user.click(within(row("noor-2")).getByRole("button", { name: "Undo" }));
  await waitFor(() => expect(row("noor-2")).not.toHaveAttribute("data-struck"));
  expect((await api.call("office.know", { query: { area: null } })).subjects.map((x) => x.id)).toContain(
    "noor-2",
  );
});

spec(["CFG-036.b"], "moving a person or thing to another area", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/know" />);
  await user.click(within(await findRow("eneco")).getByRole("button", { name: "Change" }));
  const sheet = await screen.findByRole("region", { name: "Change Eneco" });
  await user.click(within(sheet).getByRole("button", { name: "Move to Business" }));
  await waitFor(() => expect(screen.queryByRole("region", { name: "Change Eneco" })).not.toBeInTheDocument());
  await waitFor(() => expect(row("eneco")).toHaveTextContent("Business"));
  expect(within(row("eneco")).getByText("Moved")).toBeInTheDocument();
});

spec(
  ["CFG-040.a", "CFG-040.b"],
  "ID papers in the Change sheet, the number masked until Show number",
  async () => {
    const user = userEvent.setup();
    render(<TestApp at="/office/know" />);
    await user.click(within(await findRow("noor")).getByRole("button", { name: "Change" }));
    const sheet = await screen.findByRole("region", { name: "Change Noor" });
    const passport = await within(sheet).findByText("Passport");
    const line = passport.closest<HTMLElement>("[data-row]");
    if (!line) throw new Error("no passport row");
    expect(line).toHaveTextContent("Runs out on 2 April 2027");
    expect(line).toHaveTextContent(/number •••••• \w{2}Change/);
    expect(within(sheet).getByText("Driving licence").closest("[data-row]")).toHaveTextContent(
      "I don't know this one yet",
    );
    const whole = (await api.call("office.paper_number", { params: { subject: "noor", paper: "passport" } }))
      .number;
    await user.click(within(line).getByRole("button", { name: "Show number" }));
    await waitFor(() => expect(line).toHaveTextContent(`number ${whole}`));
    await user.click(within(line).getByRole("button", { name: "Hide number" }));
    expect(line).not.toHaveTextContent(whole);
  },
);

spec(
  ["CFG-040.c", "CFG-041.a"],
  "Add one on a thing without ID papers, then Add on Passport and Save",
  async () => {
    const user = userEvent.setup();
    render(<TestApp at="/office/know" />);
    await user.click(within(await findRow("eneco")).getByRole("button", { name: "Change" }));
    const sheet = await screen.findByRole("region", { name: "Change Eneco" });
    await user.click(within(await findRow("papers-none")).getByRole("button", { name: "Add one" }));
    const passport = within(sheet).getByText("Passport").closest<HTMLElement>("[data-row]");
    if (!passport) throw new Error("no passport row");
    expect(within(sheet).getByText("ID card")).toBeInTheDocument();
    await user.click(within(passport).getByRole("button", { name: "Add" }));
    const form = await screen.findByRole("region", { name: "Passport of Eneco" });
    await user.type(within(form).getByLabelText("Runs out on"), "2027-04-02");
    await user.type(within(form).getByLabelText("Number (you can leave this empty)"), "AB12CD3");
    await user.click(within(form).getByRole("button", { name: "Save" }));
    const back = await screen.findByRole("region", { name: "Change Eneco" });
    await waitFor(() =>
      expect(within(back).getByText("Passport").closest("[data-row]")).toHaveTextContent(
        "Runs out on 2 April 2027 · number •••••• D3",
      ),
    );
  },
);

spec(["CFG-042.a", "WRT-004.a"], "the warranty on the row and in the Change sheet", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/know" />);
  const dishwasher = await findRow("dishwasher");
  expect(dishwasher).toHaveTextContent("Under warranty until 2 November 2028");
  await user.click(within(dishwasher).getByRole("button", { name: "Change" }));
  const sheet = await screen.findByRole("region", { name: "Change Bosch dishwasher" });
  const until = await findRow("warranty-until");
  expect(within(sheet).getByText("Warranty")).toBeInTheDocument();
  expect(until).toHaveTextContent("Under warrantyUntil 2 November 2028 · 2 years by law");
  expect(row("warranty-bought")).toHaveTextContent("2 November 2026 · Coolblue · € 649,00");
});

spec(["CFG-043.a"], "a longer warranty from the maker", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/know" />);
  await user.click(within(await findRow("dishwasher")).getByRole("button", { name: "Change" }));
  await user.click(within(await findRow("warranty-until")).getByRole("button", { name: "Change" }));
  const form = await screen.findByRole("region", { name: "Warranty of Bosch dishwasher" });
  await user.type(within(form).getByLabelText("Under warranty until"), "2031-11-02");
  await user.click(within(form).getByRole("button", { name: "Save" }));
  await screen.findByRole("region", { name: "Change Bosch dishwasher" });
  await waitFor(() => expect(row("warranty-until")).toHaveTextContent("Until 2 November 2031"));
  expect(row("warranty-until")).not.toHaveTextContent("2 years by law");
});

spec(["CFG-042.b", "CFG-043.b"], "Add one on a thing without a warranty, the end left empty", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/know" />);
  await user.click(within(await findRow("eneco")).getByRole("button", { name: "Change" }));
  await screen.findByRole("region", { name: "Change Eneco" });
  await user.click(within(await findRow("warranty-none")).getByRole("button", { name: "Add one" }));
  const form = await screen.findByRole("region", { name: "Warranty of Eneco" });
  await user.type(within(form).getByLabelText("Bought on"), "2026-05-31");
  await user.click(within(form).getByRole("button", { name: "Save" }));
  await screen.findByRole("region", { name: "Change Eneco" });
  await waitFor(() => expect(row("warranty-until")).toHaveTextContent("Until 31 May 2028 · 2 years by law"));
});

spec(["CFG-036.c"], "maybe the same, and not the same", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/know" />);
  const maybe = await findRow("noor-2");
  expect(within(maybe).getByText("Maybe the same as Noor")).toBeInTheDocument();
  expect(within(maybe).getByRole("button", { name: "Same as Noor" })).toBeInTheDocument();
  await user.click(within(maybe).getByRole("button", { name: "Not the same" }));
  await waitFor(() =>
    expect(within(row("noor-2")).queryByText("Maybe the same as Noor")).not.toBeInTheDocument(),
  );
  expect(within(row("noor-2")).queryByRole("button", { name: "Same as Noor" })).not.toBeInTheDocument();
  expect(row("noor")).toBeInTheDocument();
});

spec(["CFG-011.a", "CFG-011.b"], "a mailbox that needs you, and adding from a button", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  await screen.findByText("studio@example.com");
  expect(within(row("mail:2")).getByText("Needs you")).toBeInTheDocument();
  expect(within(row("mail:2")).getByRole("button", { name: "Sign in again" })).toBeInTheDocument();
  expect(within(row("mail:1")).getByText("Fine")).toBeInTheDocument();
  expect(within(row("mail:1")).queryByRole("button", { name: "Sign in again" })).not.toBeInTheDocument();
  expect(document.querySelector("[data-add]")).toBeNull();

  await user.click(screen.getByRole("button", { name: /Add a mailbox/ }));
  const mailbox = await screen.findByRole("radiogroup", { name: "What kind" });
  expect(
    within(mailbox)
      .getAllByRole("radio")
      .map((r) => r.textContent),
  ).toEqual(["Proton Mail, through Proton Bridge", "Gmail", "Another mail server"]);
  await user.click(within(mailbox).getByRole("radio", { name: "Gmail" }));
  expect(screen.getByLabelText("Server")).toHaveValue("imap.gmail.com");
  await user.click(screen.getByRole("button", { name: "Back" }));

  await user.click(within(row("add-service")).getByRole("button", { name: /Add an AI service/ }));
  const add = await screen.findByRole("region", { name: "Add an AI service" });
  expect(within(row("add-anthropic")).getByText("Connected")).toBeInTheDocument();
  expect(within(row("add-openrouter")).getByRole("button", { name: "Sign in" })).toBeInTheDocument();
  expect(within(add).getByText(/LM Studio or Ollama, on this computer/)).toBeInTheDocument();
});

spec(["CON-018.a", "CON-018.c"], "the guide for a key, and no sign-in with a Claude account", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  await user.click(await screen.findByRole("button", { name: /Add an AI service/ }));
  await screen.findByRole("region", { name: "Add an AI service" });
  // Anthropic is connected in the mock; remove it to connect it again.
  await user.click(within(row("ai:1")).getByRole("button", { name: "Remove" }));
  await waitFor(() => within(row("add-anthropic")).getByRole("button", { name: "Connect" }));
  await user.click(within(row("add-anthropic")).getByRole("button", { name: "Connect" }));
  const sheet = await screen.findByRole("region", { name: "Connect Anthropic" });
  expect(within(sheet).getByRole("link", { name: "Open Anthropic's key page" })).toHaveAttribute(
    "href",
    "https://platform.claude.com/settings/keys",
  );
  expect(sheet).toHaveTextContent(/monthly spend limit/);
  expect(within(sheet).getByLabelText("The key")).toHaveAttribute("type", "password");
  expect(within(sheet).queryByRole("button", { name: /sign in/i })).not.toBeInTheDocument();
  expect(sheet).toHaveTextContent(/does not let other apps sign in with your Claude account/);
  await user.type(within(sheet).getByLabelText("The key"), "sk-ant-test-0123");
  await user.click(within(sheet).getByRole("button", { name: "Check the key" }));
  expect(await screen.findByRole("region", { name: "Anthropic" })).toHaveTextContent("Claude Haiku 5.5");
});

spec(["CFG-011.i"], "choosing the model, grouped by service", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  expect(await within(await findRow("model")).findByText("Claude Haiku 5.5")).toBeInTheDocument();
  await user.click(within(row("model")).getByRole("button", { name: "Choose another model" }));
  const sheet = await screen.findByRole("region", { name: "Choose the model I use" });
  expect(
    within(sheet)
      .getAllByRole("heading", { level: 3 })
      .map((h) => h.textContent),
  ).toEqual(["Anthropic", "LM Studio, on this computer"]);
  expect(await findRow("work:sonnet")).toHaveTextContent(/€2\.85 per million words read, €14\.25 written/);
  expect(row("work:haiku")).toHaveTextContent("In use");
  expect(row("work:qwen")).toHaveTextContent("Free");
  expect(row("work:qwen")).toHaveTextContent("Nothing leaves this computer");
  expect(within(sheet).queryByText("nomic-embed")).not.toBeInTheDocument();
  await user.click(within(row("work:qwen")).getByRole("button", { name: "Use this" }));
  await waitFor(() => expect(row("model")).toHaveTextContent("Qwen 3.5"));
  await user.click(within(row("search")).getByRole("button", { name: "Choose another model" }));
  const search = await screen.findByRole("region", { name: "Choose the model for searching by meaning" });
  expect(await within(search).findByText("nomic-embed")).toBeInTheDocument();
  expect(within(search).queryByText("Qwen 3.5")).not.toBeInTheDocument();
});

spec(["CFG-011.j"], "a service's own models", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  await user.click(within(await findRow("ai:2")).getByRole("button", { name: "Its models" }));
  const sheet = await screen.findByRole("region", { name: "LM Studio, on this computer" });
  await within(sheet).findByText("Qwen 3.5");
  const groups = within(sheet).getAllByRole("heading", { level: 3 });
  expect(groups.map((h) => h.textContent)).toEqual(["For reading and writing", "For searching by meaning"]);
  expect(within(row("work:qwen")).getByRole("button", { name: "Use this" })).toBeInTheDocument();
  expect(row("search:embed")).toHaveTextContent("In use");
});

spec(["CFG-011.k"], "searching by meaning turned off", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  const search = await findRow("search");
  await within(search).findByText(/With nomic-embed, on this computer/);
  await user.click(within(row("search")).getByRole("button", { name: "Turn off" }));
  await waitFor(() => expect(row("search")).toHaveTextContent("Off. Find looks for the words you type"));
  await user.click(within(row("search")).getByRole("button", { name: "Turn on" }));
  expect(
    await screen.findByRole("region", { name: "Choose the model for searching by meaning" }),
  ).toBeInTheDocument();
});

spec(["RED-011.c"], "turning hiding names off asks first, naming the service", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  const toggle = within(await findRow("hide-names")).getByRole("switch");
  expect(toggle).toBeChecked();
  await user.click(toggle);
  expect(row("hide-names")).toHaveTextContent("go to Anthropic as they are");
  expect(row("hide-names")).toHaveTextContent("IBANs and other ID numbers stay hidden");
  await user.click(within(row("hide-names")).getByRole("button", { name: "No, keep it on" }));
  expect(within(row("hide-names")).getByRole("switch")).toBeChecked();
  await user.click(within(row("hide-names")).getByRole("switch"));
  await user.click(within(row("hide-names")).getByRole("button", { name: "Yes, stop hiding them" }));
  await waitFor(() => expect(within(row("hide-names")).getByRole("switch")).not.toBeChecked());
  expect(row("hide-names")).toHaveTextContent("IBANs and other ID numbers are always hidden");
});

spec(["CFG-011.e", "CFG-011.f"], "changing a mailbox in its sheet, and a key", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  await screen.findByText("studio@example.com");
  await user.click(within(row("mail:2")).getByRole("button", { name: "Change" }));
  const details = await screen.findByRole("region", { name: "studio@example.com" });
  await user.click(await within(details).findByRole("button", { name: "Change the sign-in" }));
  const sheet = await screen.findByRole("region", { name: "Change the sign-in for studio@example.com" });
  expect(await within(sheet).findByLabelText("Server")).toHaveValue("imap.example.com");
  expect(within(sheet).getByLabelText("Port")).toHaveValue("993");
  expect(within(sheet).getByLabelText("Password")).toHaveValue("");
  expect(within(sheet).getByLabelText("Password")).toHaveAttribute("placeholder", "Leave empty to keep it");
  await user.click(within(sheet).getByRole("button", { name: "Save" }));
  const back = await screen.findByRole("region", { name: "studio@example.com" });
  expect(await within(back).findByRole("button", { name: "Change the sign-in" })).toBeInTheDocument();

  await user.click(within(row("ai:1")).getByRole("button", { name: "Change the key" }));
  const key = await screen.findByRole("region", { name: "Change the key for Anthropic" });
  expect(within(key).getByLabelText("The key")).toHaveValue("");
  expect(within(key).getByRole("link", { name: "Open Anthropic's key page" })).toBeInTheDocument();
  await user.type(within(key).getByLabelText("The key"), "sk-ant-test-4567");
  await user.click(within(key).getByRole("button", { name: "Check the key" }));
  await waitFor(() =>
    expect(screen.queryByRole("region", { name: /^Change the key/ })).not.toBeInTheDocument(),
  );
});

spec(["CFG-034.a"], "trusting a mailbox's certificate", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  await screen.findByText("home@example.com");
  await user.click(within(row("mail:3")).getByRole("button", { name: "Check the certificate" }));
  const sheet = await screen.findByRole("region", { name: "Trust this certificate?" });
  expect(within(sheet).getByText(/^4F:9A:31/)).toBeInTheDocument();
  await user.click(within(sheet).getByRole("button", { name: "Trust it" }));
  const details = await screen.findByRole("region", { name: "home@example.com" });
  expect(await within(details).findByText("Trusted")).toBeInTheDocument();
});

spec(["CFG-034.b"], "tidying refused until its folder is named", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  await screen.findByText("studio@example.com");
  await user.click(within(row("mail:2")).getByRole("button", { name: "Change" }));
  const details = await screen.findByRole("region", { name: "studio@example.com" });
  await user.click(await within(details).findByRole("switch"));
  expect(
    await within(details).findByText(/couldn't find the folder for mail that is done/),
  ).toBeInTheDocument();
  await user.click(within(details).getByRole("button", { name: "Its settings" }));
  const settings = await screen.findByRole("region", { name: "Tidying studio@example.com" });
  const done = within(settings).getByLabelText("Mail that is done goes to");
  await user.clear(done);
  await user.type(done, "Done");
  await user.click(within(settings).getByRole("button", { name: "Save" }));
  const again = await screen.findByRole("region", { name: "studio@example.com" });
  await user.click(await within(again).findByRole("switch"));
  await waitFor(() => expect(within(again).getByRole("switch")).toHaveAttribute("aria-checked", "true"));
  expect(within(again).getByText(/moves to Done/)).toBeInTheDocument();
});

spec(["CFG-034.c"], "counting older mail before bringing it in", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  await screen.findByText("alex@example.com");
  await user.click(within(row("mail:1")).getByRole("button", { name: "Change" }));
  const details = await screen.findByRole("region", { name: "alex@example.com" });
  await user.click(await within(details).findByRole("button", { name: "Bring in older mail" }));
  const sheet = await screen.findByRole("region", { name: "Bring in older mail" });
  const days = within(sheet).getByLabelText("Days back");
  await user.clear(days);
  await user.type(days, "90");
  await user.click(within(sheet).getByRole("button", { name: "Count them" }));
  expect(await within(sheet).findByRole("status")).toHaveTextContent("312 mails from the last 90 days");
  await user.click(within(sheet).getByRole("button", { name: "Bring them in" }));
  const back = await screen.findByRole("region", { name: "alex@example.com" });
  expect(await within(back).findByText(/Bringing in the mail of the last 90 days/)).toBeInTheDocument();
});

spec(["CFG-011.g", "STO-018.a"], "an empty bank group, no backup, and adding cloud storage", async () => {
  nothingConnected();
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  expect(await screen.findByText(/No bank yet\. Connect your bank/)).toHaveTextContent(
    "A statement file from your bank, put in Papers, I read too.",
  );
  expect(screen.getByRole("button", { name: "Connect a bank" })).toBeInTheDocument();
  const storage = row("storage");
  expect(within(storage).getByText("No backup")).toBeInTheDocument();
  expect(within(storage).getByText("Needs you")).toBeInTheDocument();
  expect(row("no-drive")).toHaveTextContent("No cloud storage yet");
  await user.click(within(storage).getByRole("button", { name: "Add cloud storage" }));
  const sheet = await screen.findByRole("region", { name: "Add cloud storage" });
  expect(await within(sheet).findByText("ABCD-EFGH")).toBeInTheDocument();
});

spec(["CFG-012.b"], "the chosen model, and that IDs stay hidden", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/privacy" />);
  expect(await findRow("model")).toHaveTextContent("The AI model is Claude Haiku 5.5, online");
  expect(row("hide-names")).toHaveTextContent("On");
  expect(row("hide-names")).toHaveTextContent("IBANs and other ID numbers are always hidden");
  await user.click(within(row("hide-names")).getByRole("button", { name: "Change in Connections" }));
  expect(await screen.findByRole("heading", { name: "Connections", level: 2 })).toBeInTheDocument();
});

spec(
  ["CFG-012.a", "CFG-012.c"],
  "the cost against the limit, and what was sent in words, without its text",
  async () => {
    const user = userEvent.setup();
    render(<TestApp at="/office/privacy" />);
    expect(await screen.findByText("€3.12 of €10.00 spent on AI")).toBeInTheDocument();
    expect(row("p1")).toHaveTextContent("Keep what I know about an area up to date");
    expect(row("p2")).toHaveTextContent("Work out the steps for a todo on Today");
    expect(row("p1")).not.toHaveTextContent("memory.update");
    await user.click(within(row("p1")).getByRole("button", { name: "Show what was sent" }));
    expect(row("p1")).toHaveTextContent(
      "subject, body. 8 names and numbers were hidden first. I keep no copy",
    );
  },
);

spec(["CFG-046.a"], "recording AI calls asks first, and says what is kept", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/privacy" />);
  await findRow("recorder");
  await user.click(within(row("recorder")).getByRole("button", { name: "Record for a day" }));
  const sheet = await screen.findByRole("region", { name: "Record AI calls" });
  expect(sheet).toHaveTextContent("the text of the last 50 calls");
  expect(sheet).toHaveTextContent("in memory only");
  expect(sheet).toHaveTextContent("Everyone who can log in here can look inside");
  await user.click(within(sheet).getByRole("button", { name: "Cancel" }));
  expect(row("recorder")).toHaveTextContent("Off.");
  await user.click(within(row("recorder")).getByRole("button", { name: "Record for a day" }));
  await user.click(await screen.findByRole("button", { name: "Record for 24 hours" }));
  await waitFor(() =>
    expect(row("recorder")).toHaveTextContent("Turned on by Alex. It stops on 10 December"),
  );
});

spec(["CFG-046.b", "CFG-046.c"], "the recorded calls, ten at first, and Stop and delete", async () => {
  recording(8);
  const user = userEvent.setup();
  render(<TestApp at="/office/privacy" />);
  await findRow("call-c1");
  const calls = () => [...document.querySelectorAll("[data-row^=call-]")];
  expect(calls()).toHaveLength(10);
  expect(calls().slice(0, 3)).toEqual([row("call-c1"), row("call-c2"), row("call-c3")]);
  expect(row("call-c1")).toHaveTextContent("94% sure");
  expect(row("call-c1")).not.toHaveTextContent("Not usable");
  expect(row("call-c2")).toHaveTextContent("Not usable");
  await user.click(screen.getByRole("button", { name: "Show the one before these" }));
  expect(calls()).toHaveLength(11);
  await user.click(screen.getByRole("button", { name: "Stop and delete" }));
  await waitFor(() => expect(row("recorder")).toHaveTextContent("Off."));
  expect(calls()).toHaveLength(0);
});

async function lookInside(user: ReturnType<typeof userEvent.setup>, id: string) {
  await findRow(`call-${id}`);
  await user.click(within(row(`call-${id}`)).getByRole("button", { name: /^Look inside/ }));
  await findRow("input");
}

spec(["CFG-047.a"], "a placeholder shows its value and back, and the instructions are folded", async () => {
  recording();
  const user = userEvent.setup();
  render(<TestApp at="/office/privacy" />);
  await lookInside(user, "c1");
  expect(screen.queryByText(/Decide in which folder/)).not.toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Show the instructions" }));
  expect(screen.getByText(/Decide in which folder/)).toBeInTheDocument();
  expect(row("input")).not.toHaveTextContent("Eneco");
  await user.click(within(row("input")).getByRole("button", { name: "[NAME_1]" }));
  expect(row("input")).toHaveTextContent('"sender": "Eneco"');
  expect(row("answer")).toHaveTextContent("A bill of Eneco.");
  await user.click(within(row("input")).getByRole("button", { name: "Eneco" }));
  expect(row("input")).toHaveTextContent('"sender": "[NAME_1]"');
  expect(row("hidden-[NAME_1]")).toHaveTextContent("EnecoSent as [NAME_1]By the name finder");
});

spec(["CFG-047.b"], "an answer that was not usable, as it came back", async () => {
  recording();
  const user = userEvent.setup();
  render(<TestApp at="/office/privacy" />);
  await lookInside(user, "c2");
  expect(row("problem")).toHaveTextContent("it was cut off at the output limit");
  expect(row("answer")).toHaveTextContent('"about": "Service, with a list of every part that was');
});

spec(["CFG-047.c"], "trying the name hiding on a call of a model on this computer", async () => {
  await api.call("office.choose_model", { body: { service: "ai:2", model: "qwen" } });
  recording();
  const user = userEvent.setup();
  render(<TestApp at="/office/privacy" />);
  await lookInside(user, "c1");
  expect(row("input")).toHaveTextContent('"sender": "Eneco"');
  await user.click(screen.getByRole("button", { name: "Try the name hiding" }));
  await waitFor(() => expect(row("input")).toHaveTextContent('"sender": "[NAME_1]"'));
  expect(row("hiding")).toHaveTextContent("Nothing was sent.");
  expect(row("hidden-[NAME_1]")).toHaveTextContent("Eneco");
  await user.click(screen.getByRole("button", { name: "Show what was really sent" }));
  expect(row("input")).toHaveTextContent('"sender": "Eneco"');
});

spec(["CFG-048.a"], "how the model does per task", async () => {
  render(<TestApp at="/office/privacy" />);
  expect(await findRow("task-mail.triage")).toHaveTextContent("412 answers, 2 not usable, 31 unsure");
  expect(row("task-mail.triage")).toHaveTextContent("Usually 1.3 seconds · €0.37");
  expect(row("task-chat.respond")).toHaveTextContent("24 answers, all usable, 2 unsure");
});

spec(["CFG-013.a"], "Check now stamps the version up to date", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/installation" />);
  await user.click(await screen.findByRole("button", { name: "Check now" }));
  await waitFor(() => expect(within(row("version")).getByText("Up to date")).toBeInTheDocument());
  expect(row("version")).toHaveTextContent("09:30");
});

spec(["CFG-013.b"], "no Check now while the check is off", async () => {
  releaseCheckOff();
  render(<TestApp at="/office/installation" />);
  await screen.findByText(/I don't look for new versions/);
  expect(screen.queryByRole("button", { name: "Check now" })).not.toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Look for new versions" })).toBeInTheDocument();
});

spec(["STO-021.b"], "papers only in the app, and a folder on this computer", async () => {
  nothingConnected();
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  const papers = await findRow("papers");
  expect(papers).toHaveTextContent("Papers are not available outside the autodo app");
  await user.click(within(papers).getByRole("button", { name: "Change" }));
  const sheet = await screen.findByRole("region", { name: "Where your papers are kept" });
  expect(sheet).toHaveTextContent("Those files are not locked");
  await user.click(within(row("papers:this_computer")).getByRole("button", { name: "Use this" }));
  const here = await screen.findByRole("region", { name: "A folder on your computer" });
  expect(here).toHaveTextContent("autodo papers ~/autodo-papers");
});

spec(["STO-017.c", "STO-023.a"], "a cloud service's sheet names its folders", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  const drive = await findRow("drive:google_drive");
  await user.click(within(drive).getByRole("button", { name: "Change" }));
  const sheet = await screen.findByRole("region", { name: "Google Drive" });
  expect(sheet).toHaveTextContent("your papers in “autodo papers”");
  expect(sheet).toHaveTextContent("the locked backup in “autodo-0f959b9a”");
  await user.click(within(sheet).getByRole("button", { name: "Change the backup folder" }));
  const folder = await screen.findByRole("region", { name: "The backup folder" });
  expect(within(folder).getByLabelText("The folder")).toHaveValue("autodo-0f959b9a");
});

spec(["STO-022.a"], "moving the papers folder from its row", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  const papers = await findRow("papers");
  await user.click(within(papers).getByRole("button", { name: "Change the folder" }));
  const sheet = await screen.findByRole("region", { name: "The papers folder" });
  expect(sheet).toHaveTextContent("It starts at the top of your Google Drive");
  expect(sheet).toHaveTextContent("Google Drive shows a second one");
  const field = within(sheet).getByLabelText("The folder");
  await user.clear(field);
  await user.type(field, "Family / Papers");
  expect(sheet).toHaveTextContent("I move “autodo papers” with everything in it to “Family/Papers”");
  await user.click(within(sheet).getByRole("button", { name: "Save" }));
  await waitFor(() => expect(row("papers")).toHaveTextContent("“Family/Papers”"));
});

spec(["STO-022.b"], "a papers folder that is taken or can't be used", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  await user.click(within(await findRow("papers")).getByRole("button", { name: "Change the folder" }));
  const sheet = await screen.findByRole("region", { name: "The papers folder" });
  const field = within(sheet).getByLabelText("The folder");
  await user.clear(field);
  await user.type(field, "Documents/Scans");
  await user.click(within(sheet).getByRole("button", { name: "Save" }));
  expect(await within(sheet).findByRole("alert")).toHaveTextContent(
    "There is already a folder “Documents/Scans” in Google Drive",
  );
  await user.clear(field);
  await user.type(field, "Documents//Scans");
  await user.click(within(sheet).getByRole("button", { name: "Save" }));
  expect(await within(sheet).findByRole("alert")).toHaveTextContent("That can’t be a folder");
  expect(row("papers")).toHaveTextContent("“autodo papers”");
});

spec(["STO-023.b"], "the backup folder stays while another computer uses the data", async () => {
  shared("here");
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  const backup = await findRow("storage");
  expect(backup).toHaveTextContent("in “autodo-0f959b9a”");
  await user.click(within(backup).getByRole("button", { name: "Change the folder" }));
  const sheet = await screen.findByRole("region", { name: "The backup folder" });
  const field = within(sheet).getByLabelText("The folder");
  await user.clear(field);
  await user.type(field, "Backups/autodo");
  await user.click(within(sheet).getByRole("button", { name: "Save" }));
  expect(await within(sheet).findByRole("alert")).toHaveTextContent(
    "while another computer uses this data too",
  );
});

spec(["STO-024.a"], "other data found by the path of its folder", async () => {
  findsByPath();
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  await user.click(within(await findRow("drive:google_drive")).getByRole("button", { name: "Change" }));
  const drive = await screen.findByRole("region", { name: "Google Drive" });
  await user.click(within(drive).getByRole("button", { name: "Use other data from Google Drive" }));
  const other = await screen.findByRole("region", { name: "Use other data from Google Drive" });
  const field = within(other).getByLabelText("Not listed? The folder it is in");
  await user.type(field, "Elsewhere");
  await user.click(within(other).getByRole("button", { name: "Look there" }));
  expect(await within(other).findByRole("alert")).toHaveTextContent("There is no autodo data in “Elsewhere”");
  await user.clear(field);
  await user.type(field, "Backups/autodo");
  await user.click(within(other).getByRole("button", { name: "Look there" }));
  await user.click(within(await findRow("other:vault-moved")).getByRole("button", { name: "Use this" }));
  expect(await screen.findByRole("region", { name: "Unlock autodo of kim" })).toBeVisible();
});

// ── who makes the changes (SHR-012 to SHR-014) ─────────────────────────────────
spec(["SHR-012.a"], "a reader asks to take over, and withdraws", async () => {
  shared("reader");
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  const sharing = await findRow("sharing");
  expect(sharing).toHaveTextContent("Read-only here");
  expect(sharing).toHaveTextContent("alex is making changes on alex-laptop");
  await user.click(within(sharing).getByRole("button", { name: "Ask to take over" }));
  await waitFor(() => expect(row("sharing")).toHaveTextContent("Asked alex"));
  await user.click(within(row("sharing")).getByRole("button", { name: "Withdraw" }));
  await waitFor(() =>
    expect(within(row("sharing")).getByRole("button", { name: "Ask to take over" })).toBeVisible(),
  );
});

spec(["SHR-012.a"], "the holder hands over to who asks", async () => {
  shared("asked");
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  const sharing = await findRow("sharing");
  expect(sharing).toHaveTextContent("sam asks to make changes on sam-laptop");
  await user.click(within(sharing).getByRole("button", { name: "Hand over" }));
  await waitFor(() => expect(row("sharing")).toHaveTextContent("Read-only here"));
});

spec(["SHR-012.b"], "taking over asks first", async () => {
  shared("holder_gone");
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  await user.click(within(await findRow("sharing")).getByRole("button", { name: "Take over" }));
  const sheet = await screen.findByRole("region", { name: "Take over from alex-laptop?" });
  expect(sheet).toHaveTextContent("a second version");
  await user.click(within(sheet).getByRole("button", { name: "Take over" }));
  await waitFor(() => expect(row("sharing")).toHaveTextContent("Taking over"));
});

spec(["SHR-012.c"], "no sharing row while no other computer uses the data", async () => {
  render(<TestApp at="/office/connections" />);
  await findRow("papers");
  expect(document.querySelector('[data-row="sharing"]')).toBeNull();
});

spec(["SHR-013.a", "SHR-013.b"], "choosing one of two versions, then deleting the other", async () => {
  shared("two_versions");
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  await user.click(within(await findRow("sharing")).getByRole("button", { name: "Choose one" }));
  const sheet = await screen.findByRole("region", { name: "Two versions of your data" });
  expect(row("version:alex-laptop")).toHaveTextContent("41 papers · 210 mails · 96 payments");
  await user.click(within(row("version:sam-laptop")).getByRole("button", { name: "Go on with this one" }));
  await waitFor(() => expect(sheet).not.toBeInTheDocument());
  const sharing = row("sharing");
  expect(sharing).toHaveTextContent("The other version, from alex-laptop, is kept aside in Google Drive");
  await user.click(within(sharing).getByRole("button", { name: "Delete the other version" }));
  const ask = await screen.findByRole("region", { name: "Delete the other version?" });
  await user.click(within(ask).getByRole("button", { name: "Delete it" }));
  await waitFor(() => expect(row("sharing")).not.toHaveTextContent("kept aside"));
});

spec(
  ["SHR-014.a", "SHR-014.b"],
  "using other data from a service, after naming unsaved changes",
  async () => {
    const user = userEvent.setup();
    render(<TestApp at="/office/connections" />);
    await user.click(within(await findRow("drive:google_drive")).getByRole("button", { name: "Change" }));
    const drive = await screen.findByRole("region", { name: "Google Drive" });
    await user.click(within(drive).getByRole("button", { name: "Use other data from Google Drive" }));
    await user.click(within(await findRow("other:vault-kim")).getByRole("button", { name: "Use this" }));
    const unlock = await screen.findByRole("region", { name: "Unlock autodo of kim" });
    expect(unlock).toHaveTextContent("are in no copy yet");
    expect(within(unlock).getByLabelText("Login name")).toHaveValue("kim");
    await user.type(within(unlock).getByLabelText("Password"), "wrong");
    await user.click(within(unlock).getByRole("button", { name: "Replace, and lose those changes" }));
    expect(await within(unlock).findByRole("alert")).toHaveTextContent("That did not unlock it");
  },
);

// ── who can log in, Your profile (CFG-013.d, CFG-032, USR-010, USR-011) ────────────
afterEach(() => withoutPasskeys());

spec(["CFG-013.d", "USR-011.c"], "who can log in, with picture or initial and passkeys", async () => {
  const user = userEvent.setup();
  await api.call("office.remove_passkey", { params: { passkey: "pk3" } });
  render(<TestApp at="/office/installation" />);
  const alex = await findRow("login-alex");
  expect(alex).toHaveTextContent("Alex");
  expect(alex).toHaveTextContent("Logs in as alex. A password and 2 passkeys.");
  expect(alex.querySelector("[data-avatar]")).toHaveAttribute("data-avatar", "picture");
  expect(within(alex).queryByRole("button", { name: "Remove" })).not.toBeInTheDocument();
  const sam = row("login-sam");
  expect(sam).toHaveTextContent("Sam");
  expect(sam).toHaveTextContent("A password, no passkey.");
  expect(sam.querySelector("[data-avatar]")).toHaveAttribute("data-avatar", "initial");
  expect(sam.querySelector("[data-avatar]")).toHaveTextContent("S");
  await user.click(within(sam).getByRole("button", { name: "Set a new password" }));
  const sheet = await screen.findByRole("region", { name: "A new password for sam" });
  await user.type(within(sheet).getByLabelText("Password"), "short");
  await user.type(within(sheet).getByLabelText("The password again"), "short");
  await user.click(within(sheet).getByRole("button", { name: "Set it" }));
  expect(await within(sheet).findByRole("alert")).toHaveTextContent("at least 12 characters");
  await user.click(within(alex).getByRole("button", { name: "Open your profile" }));
  expect(await screen.findByRole("heading", { name: "Your profile", level: 1 })).toBeInTheDocument();
});

spec(["USR-003.a"], "removing someone else's login asks once more", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/installation" />);
  const sam = await findRow("login-sam");
  await user.click(within(sam).getByRole("button", { name: "Remove" }));
  await user.click(within(sam).getByRole("button", { name: "Yes, remove Sam" }));
  await waitFor(() => expect(document.querySelector('[data-row="login-sam"]')).toBeNull());
});

spec(["CFG-032.a", "USR-010.g"], "your passkeys in Your profile", async () => {
  const user = userEvent.setup();
  const key = withPasskeys();
  render(<TestApp at="/profile" />);
  const mac = await findRow("passkey-pk1");
  expect(mac).toHaveTextContent("MacBook · iCloud Keychain");
  expect(mac).toHaveTextContent("For localhost. Added 2 December, last used 9 December.");
  expect(within(mac).getByRole("button", { name: "Remove" })).toBeInTheDocument();
  const old = row("passkey-pk3");
  expect(old).toHaveTextContent("an address I am no longer opened at");
  expect(old).toHaveTextContent("Not in use");
  expect(within(old).getByRole("button", { name: "Remove" })).toBeInTheDocument();
  expect(screen.queryByText(/sam/i)).not.toBeInTheDocument();
  const add = row("passkey-add");
  expect(add).toHaveTextContent("You have 2 in use.");
  await user.click(within(add).getByRole("button", { name: "Add a passkey on this device" }));
  await waitFor(() =>
    expect(within(row("passkey-add")).getByText("You have 3 in use.", { exact: false })).toBeInTheDocument(),
  );
  expect(key.created).toBe(1);
  await user.click(within(row("passkey-pk3")).getByRole("button", { name: "Remove" }));
  await waitFor(() => expect(document.querySelector('[data-row="passkey-pk3"]')).toBeNull());
});

spec(["CFG-032.b"], "changing your name and password in Your profile", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/profile" />);
  const me = await findRow("me");
  expect(me).toHaveTextContent("Alex");
  await user.click(within(me).getByRole("button", { name: "Change your name" }));
  const name = await screen.findByRole("region", { name: "Your name" });
  await user.clear(within(name).getByLabelText("Name"));
  await user.type(within(name).getByLabelText("Name"), "Alexandra");
  await user.click(within(name).getByRole("button", { name: "Save" }));
  await waitFor(() => expect(row("me")).toHaveTextContent("Alexandra"));
  await user.click(within(row("password")).getByRole("button", { name: "Change your password" }));
  const password = await screen.findByRole("region", { name: "Change your password" });
  await user.type(within(password).getByLabelText("New password"), "synthetic-password-2");
  await user.type(within(password).getByLabelText("The new password again"), "synthetic-password-2");
  await user.click(within(password).getByRole("button", { name: "Change it" }));
  await waitFor(() => expect(row("password")).toHaveTextContent("Your password is changed."));
});

spec(["USR-011.a"], "a picture in Your profile", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/profile" />);
  const me = await findRow("me");
  await user.click(within(me).getByRole("button", { name: "Remove the picture" }));
  await waitFor(() =>
    expect(row("me").querySelector("[data-avatar]")).toHaveAttribute("data-avatar", "initial"),
  );
  await user.click(within(row("me")).getByRole("button", { name: "Add a picture" }));
  const sheet = await screen.findByRole("region", { name: "Your picture" });
  await user.upload(
    within(sheet).getByLabelText("Photo"),
    new File(["jpeg"], "me.jpg", { type: "image/jpeg" }),
  );
  await user.click(within(sheet).getByRole("button", { name: "Use this picture" }));
  await waitFor(() =>
    expect(row("me").querySelector("[data-avatar]")).toHaveAttribute("data-avatar", "picture"),
  );
});

spec(["USR-014.b", "USR-014.c"], "your phones in Your profile, with Remove", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/profile" />);
  const pixel = await findRow("phone-ph1");
  expect(pixel).toHaveTextContent("Pixel 8");
  expect(pixel).toHaveTextContent(/Last asked for news \d+ December at 0?9:45/);
  expect(row("phone-ph2")).toHaveTextContent("It hasn't asked for news since I last started.");
  await user.click(within(pixel).getByRole("button", { name: "Remove" }));
  const sheet = await screen.findByRole("region", { name: "Remove Pixel 8" });
  expect(sheet).toHaveTextContent("also remove its passkey");
  await user.click(within(sheet).getByRole("button", { name: "Remove it" }));
  await waitFor(() => expect(document.querySelector('[data-row="phone-ph1"]')).toBeNull());
  expect(row("phone-ph2")).toBeInTheDocument();
});

spec(["USR-012.a"], "Add a phone in Your profile shows the code for the autodo app", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/profile" />);
  const add = await findRow("phone-add");
  await user.click(within(add).getByRole("button", { name: "Add a phone" }));
  const sheet = await screen.findByRole("region", { name: "Add a phone" });
  const code = await within(sheet).findByRole("img", { name: "Add a phone" });
  expect(code).toHaveAttribute("src", "/api/office/profile/phone.svg");
  expect(code).toHaveAttribute("data-phone-code", "autodo://connect?u=https://autodo.example-tailnet.ts.net");
  expect(sheet).toHaveTextContent("https://autodo.example-tailnet.ts.net");
  await user.click(within(sheet).getByRole("button", { name: "Close" }));
  await waitFor(() => expect(screen.queryByRole("region", { name: "Add a phone" })).not.toBeInTheDocument());
});

spec(["CFG-033.a"], "the list of areas, with their paper, what they are about and the default", async () => {
  render(<TestApp at="/office/areas" />);
  const house = await findRow("area-1");
  expect(house).toHaveTextContent("Household");
  expect(house).toHaveTextContent("Our family in Voorbeeld");
  expect(house).toHaveTextContent("Default");
  expect(house).toHaveTextContent("1,284 things");
  expect(house.querySelector("[data-swatch]")).toHaveAttribute("data-swatch", "mint");
  expect(row("area-2").querySelector("[data-swatch]")).toHaveAttribute("data-swatch", "sky");
  expect(row("area-2")).not.toHaveTextContent("Default");
  expect(row("area-add")).toHaveTextContent("Add an area");
});

spec(["CFG-033.e"], "which mail in an area becomes a todo", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/areas" />);
  await findRow("area-1");
  await user.click(within(row("area-1")).getByRole("button", { name: "Open Household" }));
  const sheet = await screen.findByRole("region", { name: "Household" });
  const never = within(sheet).getByRole("radio", { name: "Never" });
  expect(within(sheet).getByRole("radio", { name: "Only clear requests" })).toHaveAttribute(
    "aria-checked",
    "true",
  );
  await user.click(never);
  await waitFor(() => expect(never).toHaveAttribute("aria-checked", "true"));
});

spec(["CFG-033.b"], "adding an area and changing what it is about", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/areas" />);
  await user.click(within(await findRow("area-add")).getByRole("button", { name: "Add an area" }));
  const add = await screen.findByRole("region", { name: "Add an area" });
  expect(add).toHaveTextContent("Its colour will be Butter.");
  await user.type(within(add).getByLabelText("Name"), "Garden");
  await user.type(within(add).getByLabelText("What this area is about"), "Allotment");
  await user.click(within(add).getByRole("button", { name: "Add it" }));
  await waitFor(() => expect(row("area-3")).toHaveTextContent("Garden"));
  expect(row("area-3").querySelector("[data-swatch]")).toHaveAttribute("data-swatch", "butter");
  await user.click(within(row("area-3")).getByRole("button", { name: "Open Garden" }));
  const garden = await screen.findByRole("region", { name: "Garden" });
  await user.clear(within(garden).getByLabelText("Name"));
  await user.type(within(garden).getByLabelText("Name"), "Allotment garden");
  await user.clear(within(garden).getByLabelText("What this area is about"));
  await user.type(within(garden).getByLabelText("What this area is about"), "Allotment, plot 12");
  await user.click(within(garden).getByRole("button", { name: "Save" }));
  await waitFor(() => expect(row("area-3")).toHaveTextContent("Allotment, plot 12"));
  await user.click(within(row("area-3")).getByRole("button", { name: "Open Allotment garden" }));
  const opened = await screen.findByRole("region", { name: "Allotment garden" });
  expect(opened).toHaveTextContent("Earlier versions of what it is about");
  expect(opened).toHaveTextContent(/Written by Alex/);
  await user.clear(within(opened).getByLabelText("Name"));
  await user.type(within(opened).getByLabelText("Name"), "household");
  await user.click(within(opened).getByRole("button", { name: "Save" }));
  expect(await within(opened).findByRole("alert")).toHaveTextContent(
    "There is already an area with that name.",
  );
});

spec(["CFG-033.c"], "the default area and removing one", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/areas" />);
  await user.click(within(await findRow("area-1")).getByRole("button", { name: "Open Household" }));
  const house = await screen.findByRole("region", { name: "Household" });
  expect(within(house).queryByRole("button", { name: "Make this the default" })).not.toBeInTheDocument();
  await user.click(within(house).getByRole("button", { name: "Remove this area" }));
  expect(await within(house).findByRole("alert")).toHaveTextContent(
    "Household is the default area, so it stays.",
  );
  await user.click(within(row("area-2")).getByRole("button", { name: "Open Business" }));
  const business = await screen.findByRole("region", { name: "Business" });
  await user.click(within(business).getByRole("button", { name: "Make this the default" }));
  await waitFor(() => expect(row("area-2")).toHaveTextContent("Default"));
  expect(row("area-1")).not.toHaveTextContent("Default");
  await user.click(within(row("area-1")).getByRole("button", { name: "Open Household" }));
  const again = await screen.findByRole("region", { name: "Household" });
  await user.click(within(again).getByRole("button", { name: "Remove this area" }));
  expect(await within(again).findByRole("alert")).toHaveTextContent("Household still holds 1,284 things.");
});

spec(["CFG-033.d"], "picking a paper shows in the area switch at once", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/areas" />);
  await user.click(within(await findRow("area-2")).getByRole("button", { name: "Open Business" }));
  const business = await screen.findByRole("region", { name: "Business" });
  for (const paper of ["mint", "sky", "butter", "lilac"])
    expect(business.querySelector(`[data-row="paper-${paper}"] [data-swatch="${paper}"]`)).not.toBeNull();
  expect(within(business).getByText("In use")).toBeInTheDocument();
  await user.click(within(business).getByRole("button", { name: "Use Lilac" }));
  await waitFor(() => expect(row("paper-lilac")).toHaveTextContent("In use"));
  const answer = await shell.call("shell.get");
  expect(answer.areas.find((a) => a.name === "Business")?.stock).toBe("lilac");
});

spec(
  ["CFG-037.a", "CFG-037.b"],
  "Regional settings: the language and the time format for everyone",
  async () => {
    setWide(true);
    const user = userEvent.setup();
    render(<TestApp at="/office/region" />);
    expect(await screen.findByRole("heading", { name: "Regional settings" })).toBeInTheDocument();
    const entry = document.querySelector('[data-section="region"]') as HTMLElement;
    expect(entry).toBeInTheDocument();
    const time = await screen.findByRole("radiogroup", { name: "Time format" });
    await user.click(within(time).getByRole("radio", { name: "12-hour" }));
    await waitFor(() =>
      expect(within(time).getByRole("radio", { name: "12-hour" })).toHaveAttribute("aria-checked", "true"),
    );
    const language = screen.getByRole("radiogroup", { name: "Language" });
    await user.click(within(language).getByRole("radio", { name: "Nederlands" }));
    await waitFor(() => expect(document.documentElement.lang).toBe("nl"));
    expect(await screen.findByRole("heading", { name: "Regio-instellingen" })).toBeInTheDocument();
    setWide(false);
  },
);

spec(["CFG-038.a"], "Connections: what AI may cost, and changing the limit", async () => {
  setWide(true);
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  const cost = await findRow("cost");
  expect(cost).toHaveTextContent("€3.12 of €10.00 spent this month");
  await user.click(within(cost).getByRole("button", { name: "Change the limit" }));
  const limit = await screen.findByRole("textbox", { name: "Most per month" });
  await user.clear(limit);
  await user.type(limit, "15");
  await user.click(screen.getByRole("button", { name: "Save" }));
  await waitFor(() => expect(row("cost")).toHaveTextContent("€3.12 of €15.00 spent this month"));
  setWide(false);
});

spec(["CFG-039.a"], "Your profile: your look, applied at once", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/profile" />);
  const night = await screen.findByRole("radiogroup", { name: "Night shift" });
  await user.click(within(night).getByRole("radio", { name: "Always" }));
  await waitFor(() => expect(document.documentElement.dataset.theme).toBe("dark"));
  const size = screen.getByRole("radiogroup", { name: "Text size" });
  await user.click(within(size).getByRole("radio", { name: "Large" }));
  await waitFor(() => expect(document.documentElement.dataset.text).toBe("large"));
});

spec(["LNG-012.a", "LNG-012.b"], "times follow the instance's time format", async () => {
  const home = render(<TestApp at="/office" />);
  const connections = await screen.findByText(/backup made at/);
  expect(connections).toHaveTextContent("backup made at 03:00");
  home.unmount();
  await settingsApi.call("settings.set", { params: { key: "region.time_format" }, body: { value: "12h" } });
  render(<TestApp at="/office" />);
  expect(await screen.findByText(/backup made at 3:00\s?am/i)).toBeInTheDocument();
});

spec(["WEB-006.a", "WEB-006.b"], "open from anywhere asks for the Tailscale key first", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  const tailnet = await findRow("tailnet");
  expect(within(tailnet).getByText("Off")).toBeInTheDocument();
  expect(within(row("tailscale-key")).getByText("No key yet.")).toBeInTheDocument();
  await user.click(within(tailnet).getByRole("button", { name: "Turn on" }));
  const sheet = await screen.findByRole("region", { name: "Tailscale key" });
  await user.type(within(sheet).getByLabelText("New Tailscale auth key"), `tskey-${"auth"}-example`);
  await user.click(within(sheet).getByRole("button", { name: "Use this key" }));
  await waitFor(() =>
    expect(row("tailnet")).toHaveTextContent("open me at https://autodo.example-tailnet.ts.net"),
  );
  expect(row("tailscale-key")).toHaveTextContent("Key added");
  await user.click(within(row("tailnet")).getByRole("button", { name: "Turn off" }));
  await waitFor(() => expect(row("tailnet")).toHaveTextContent("Off."));
});

spec(["HLT-015.a"], "a failed job is said in plain words, its own message only after a press", async () => {
  setWide(true);
  bankFetchFailed();
  const user = userEvent.setup();
  render(<TestApp at="/office/region" />);
  await user.click(await screen.findByRole("radio", { name: "Nederlands" }));
  await waitFor(() => expect(document.documentElement.lang).toBe("nl"));
  await user.click(document.querySelector('[data-section="installation"]') as HTMLElement);
  const jobs = await findRow("health-jobs");
  expect(jobs).toHaveTextContent(/Ik kon de betalingen niet ophalen bij je bank\. Dat was op .* om 03:10\./);
  expect(jobs).not.toHaveTextContent("bank-fetch");
  expect(jobs).not.toHaveTextContent("could not be reached");
  await user.click(within(jobs).getByRole("button", { name: "Toon de technische melding" }));
  expect(jobs).toHaveTextContent("Example Bank: the bank could not be reached");
  await user.click(within(jobs).getByRole("button", { name: "Verberg de technische melding" }));
  expect(jobs).not.toHaveTextContent("could not be reached");
  setWide(false);
});
