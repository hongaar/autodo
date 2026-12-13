import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TestApp } from "../../app/App";
import { client } from "../../app/api";
import { type Endpoints as ShellEndpoints, endpoints as shellEndpoints } from "../../app/contract";
import { setWide } from "../../test/setup";
import { spec } from "../../test/spec";
import { type Endpoints, endpoints } from "./contract";
import { nothingConnected, releaseCheckOff, resetOfficeMock } from "./mock";

const api = client<Endpoints>(endpoints);
const shell = client<ShellEndpoints>(shellEndpoints);

afterEach(() => resetOfficeMock());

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
    "What I did",
    "What I may do",
    "What I know",
    "Connections",
    "Privacy",
    "This computer",
    "Settings",
  ]);
  await waitFor(() =>
    expect(sections[0]).toHaveTextContent("38 things since yesterday. Nothing was put back."),
  );
  expect(sections[3]).toHaveTextContent("One connection needs you.");
  phone.unmount();

  setWide(true);
  render(<TestApp at="/office" />);
  await screen.findByRole("heading", { name: "What I did" });
  expect(screen.getByRole("navigation", { name: "Sections" })).toBeInTheDocument();
  expect(screen.queryByRole("navigation", { name: "Places" })).not.toBeInTheDocument();
  await user.click(screen.getByRole("link", { name: "Back to Today" }));
  await waitFor(() => expect(screen.getByRole("navigation", { name: "Places" })).toBeInTheDocument());
  expect(screen.getByRole("button", { name: /Area/ })).toHaveTextContent("Household");
});

spec(["CFG-008.a"], "filtering What I did by place and by how", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/did" />);
  await screen.findByText(/Put the mail Newsletter/);
  await user.click(screen.getByRole("radio", { name: "Mail" }));
  await user.click(screen.getByRole("radio", { name: "After asking" }));
  await waitFor(() => expect(document.querySelectorAll("[data-row]")).toHaveLength(2));
  expect(row("d4")).toHaveTextContent("after I asked");
  expect(screen.queryByText(/Matched a payment/)).not.toBeInTheDocument();
});

spec(
  ["CFG-008.b", "CFG-008.c"],
  "Why? unfolds, Put it back strikes the line, and some lines can't",
  async () => {
    const user = userEvent.setup();
    render(<TestApp at="/office/did" />);
    await screen.findByText(/Put the mail Your bill/);
    await user.click(within(row("d1")).getByRole("button", { name: "Why?" }));
    expect(within(row("d1")).getByText(/A rule you confirmed/)).toBeInTheDocument();
    await user.click(within(row("d1")).getByRole("button", { name: "Put it back" }));
    expect(row("d1")).toHaveAttribute("data-struck");
    expect(within(row("d1")).getByText("Put back")).toBeInTheDocument();
    await user.click(within(row("d1")).getByRole("button", { name: "Undo" }));
    expect(row("d1")).not.toHaveAttribute("data-struck");
    expect(within(row("d8")).getByText("This can't be put back.")).toBeInTheDocument();
    expect(within(row("d8")).queryByRole("button", { name: "Put it back" })).not.toBeInTheDocument();
  },
);

spec(["CFG-009.a"], "a kind set by hand, counted on the home and reset", async () => {
  const user = userEvent.setup();
  setWide(true);
  render(<TestApp at="/office/may" />);
  await screen.findByRole("radiogroup", { name: "Level of File a mail in a folder" });
  const level = () => screen.getByRole("radiogroup", { name: "Level of File a mail in a folder" });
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
    const found = document.querySelector<HTMLElement>("[data-row]");
    expect(found).toHaveTextContent("The bins go out on Tuesday");
    return found as HTMLElement;
  });
  expect(within(first).getByText("Remembered")).toBeInTheDocument();
  const stored = (await api.call("office.know", { query: { area: null } })).facts[0];
  expect([stored?.text, stored?.area, stored?.source.kind]).toEqual(["The bins go out on Tuesday", 1, "you"]);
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

  await user.click(screen.getByRole("button", { name: /Add an AI model/ }));
  const model = await screen.findByRole("radiogroup", { name: "What kind" });
  await user.click(within(model).getByRole("radio", { name: "Ollama, on this computer" }));
  expect(screen.getByLabelText("Address")).toHaveValue("http://host.containers.internal:11434/v1");
  expect(screen.queryByLabelText("Key")).not.toBeInTheDocument();
});

spec(["CFG-011.e", "CFG-011.f"], "changing a mailbox or a model in its sheet, filled in", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  await screen.findByText("studio@example.com");
  await user.click(within(row("mail:2")).getByRole("button", { name: "Change" }));
  const sheet = await screen.findByRole("region", { name: "Change studio@example.com" });
  expect(await within(sheet).findByLabelText("Server")).toHaveValue("imap.example.com");
  expect(within(sheet).getByLabelText("Port")).toHaveValue("993");
  expect(within(sheet).getByLabelText("Password")).toHaveValue("");
  expect(within(sheet).getByLabelText("Password")).toHaveAttribute("placeholder", "Leave empty to keep it");
  await user.click(within(sheet).getByRole("button", { name: "Save" }));
  await waitFor(() => expect(screen.queryByRole("region", { name: /^Change/ })).not.toBeInTheDocument());

  await user.click(within(row("model:1")).getByRole("button", { name: "Change" }));
  const model = await screen.findByRole("region", { name: "Change A large model, online" });
  expect(await within(model).findByLabelText("Model")).toHaveValue("large-1");
  expect(within(model).getByLabelText("Key")).toHaveValue("");
});

spec(["CFG-011.g", "STO-018.a"], "an empty bank group, and keeping a copy in the cloud", async () => {
  nothingConnected();
  const user = userEvent.setup();
  render(<TestApp at="/office/connections" />);
  expect(
    await screen.findByText(/No bank account yet\. Put a statement file from your bank in Papers/),
  ).toHaveTextContent("Connecting to your bank directly comes later.");
  const storage = row("storage");
  expect(within(storage).getByText("Kept on this computer only")).toBeInTheDocument();
  expect(within(storage).getByText("Needs you")).toBeInTheDocument();
  await user.click(within(storage).getByRole("button", { name: "Keep a copy in the cloud" }));
  const sheet = await screen.findByRole("region", { name: "Keep a copy in the cloud" });
  expect(await within(sheet).findByText("ABCD-EFGH")).toBeInTheDocument();
});

spec(["CFG-012.b"], "the masking switch says hard identifiers stay masked", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/privacy" />);
  const toggle = await screen.findByRole("switch");
  expect(toggle).toBeChecked();
  await user.click(toggle);
  await waitFor(() => expect(row("hide-names")).toHaveTextContent(/now sees real names/));
  expect(row("hide-names")).toHaveTextContent(/hard identifiers are still masked/);
});

spec(
  ["CFG-012.a", "CFG-012.c"],
  "the cost against the limit, and what was sent without its text",
  async () => {
    const user = userEvent.setup();
    render(<TestApp at="/office/privacy" />);
    expect(await screen.findByText("€3.12 of €10.00 spent on AI")).toBeInTheDocument();
    await user.click(within(row("p1")).getByRole("button", { name: "Show what was sent" }));
    expect(row("p1")).toHaveTextContent(
      "subject, body. 8 names and numbers were masked first. I keep no copy",
    );
  },
);

spec(["CFG-013.a"], "Check now stamps the version up to date", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/office/computer" />);
  await user.click(await screen.findByRole("button", { name: "Check now" }));
  await waitFor(() => expect(within(row("version")).getByText("Up to date")).toBeInTheDocument());
  expect(row("version")).toHaveTextContent("09:30");
});

spec(["CFG-013.b"], "no Check now while the check is off", async () => {
  releaseCheckOff();
  render(<TestApp at="/office/computer" />);
  await screen.findByText(/I don't look for new versions/);
  expect(screen.queryByRole("button", { name: "Check now" })).not.toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Look for new versions" })).toBeInTheDocument();
});
