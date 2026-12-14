import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TestApp } from "../../app/App";
import { spec } from "../../test/spec";
import { resetSettingsMock, withoutSetting } from "./mock";
import { api } from "./model";

beforeEach(() => resetSettingsMock());

async function sentence(text: RegExp) {
  return (await screen.findByText(text)).closest("div") as HTMLElement;
}

spec(["CFG-016.a"], "a choice shows its options as pills and sets at once", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/settings" />);
  const night = await screen.findByRole("radiogroup", { name: "Night shift" });
  const pills = within(night).getAllByRole("radio");
  expect(pills.map((p) => p.textContent)).toEqual(["Follow this device", "Always", "Never"]);
  expect(within(night).getByRole("radio", { name: "Follow this device" })).toHaveAttribute(
    "aria-checked",
    "true",
  );
  expect(screen.queryByRole("button", { name: "Save" })).not.toBeInTheDocument();
  await user.click(within(night).getByRole("radio", { name: "Always" }));
  await waitFor(() =>
    expect(within(night).getByRole("radio", { name: "Always" })).toHaveAttribute("aria-checked", "true"),
  );
  const stored = (await api.call("settings.list")).settings.find((s) => s.key === "look.night_shift");
  expect(stored?.value).toBe("always");
});

spec(["CFG-016.b"], "a refused number says what was kept", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/settings" />);
  const field = await screen.findByRole("textbox", { name: 'What "soon" means' });
  await user.clear(field);
  await user.type(field, "45");
  await user.tab();
  const line = await screen.findByText("This has to be from 2 to 30. I kept 7.");
  expect(line).toHaveAttribute("data-refusal");
  expect(line.closest("div")).toHaveTextContent('"Soon" means the next');
  expect(field).toHaveValue("7");
  const stored = (await api.call("settings.list")).settings.find((s) => s.key === "today.soon_days");
  expect(stored?.value).toBe(7);
});

spec(["CFG-016.c"], "a sentence shows only when its setting is registered", async () => {
  withoutSetting("today.soon_days");
  render(<TestApp at="/settings" />);
  const today = await screen.findByRole("region", { name: "Today" });
  expect(within(today).queryByText(/"Soon" means/)).not.toBeInTheDocument();
  expect(within(today).getByText(/comes back at/)).toBeInTheDocument();
  expect(screen.getByText(/I call you/)).toBeInTheDocument();
  expect(await sentence(/Night shift/)).toBeInTheDocument();
});

spec(["CFG-016.d"], "no area's paper in Settings", async () => {
  render(<TestApp at="/settings" />);
  expect(await screen.findByRole("region", { name: "Look" })).toBeInTheDocument();
  expect(screen.queryByRole("region", { name: "Areas" })).not.toBeInTheDocument();
  expect(screen.queryByText(/is on/)).not.toBeInTheDocument();
  const keys = (await api.call("settings.list")).settings.map((s) => s.key);
  expect(keys.filter((k) => k.startsWith("areas."))).toEqual([]);
});

spec(["CFG-017.a"], "search covers keys, names and help", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/settings/all" />);
  const search = await screen.findByRole("searchbox", { name: "Search settings" });
  const total = (await api.call("settings.list")).settings.length;
  await user.type(search, "minutes");
  expect(screen.getByText("mail.check_minutes")).toBeInTheDocument();
  expect(screen.getByText(`1 of ${total} settings.`)).toBeInTheDocument();
  await user.clear(search);
  await user.type(search, "newsletter");
  const rows = document.querySelectorAll("[data-row]");
  expect([...rows].map((r) => r.getAttribute("data-row"))).toEqual(["mail.noise_folder"]);
  expect(screen.getByText(`1 of ${total} settings.`)).toBeInTheDocument();
});

spec(["CFG-017.b"], "changed only, and reset", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/settings/all" />);
  const toggle = await screen.findByRole("button", { name: "Changed only (3)" });
  await user.click(toggle);
  const changed = () => [...document.querySelectorAll("[data-row]")].map((r) => r.getAttribute("data-row"));
  expect(changed()).toEqual(["mail.noise_folder", "ai.monthly_limit", "computer.name"]);
  const first = changed()[0] as string;
  await user.click(screen.getAllByRole("button", { name: /^Reset / })[0] as HTMLElement);
  await waitFor(() => expect(changed()).toHaveLength(2));
  expect(screen.getByRole("button", { name: "Changed only (2)" })).toHaveAttribute("aria-pressed", "true");
  const stored = (await api.call("settings.list")).settings.find((s) => s.key === first);
  expect(stored?.changed).toBe(false);
  expect(stored?.value).toEqual(stored?.default);
});

spec(["CFG-017.c"], "one store, every view", async () => {
  const user = userEvent.setup();
  const view = render(<TestApp at="/settings/all" />);
  const motion = await screen.findByRole("radiogroup", { name: "Things move when they change" });
  await user.click(within(motion).getByRole("radio", { name: "off" }));
  await waitFor(() =>
    expect(within(motion).getByRole("radio", { name: "off" })).toHaveAttribute("aria-checked", "true"),
  );
  view.unmount();
  const short = render(<TestApp at="/settings" />);
  const again = await screen.findByRole("radiogroup", { name: "Things move when they change" });
  expect(within(again).getByRole("radio", { name: "off" })).toHaveAttribute("aria-checked", "true");
  short.unmount();
  render(<TestApp at="/settings/text" />);
  const text = (await screen.findByRole("textbox", { name: "Settings as text" })) as HTMLTextAreaElement;
  expect(text.value).toContain("look.motion = off");
});

async function editLine(user: ReturnType<typeof userEvent.setup>, from: string, to: string) {
  const area = (await screen.findByRole("textbox", { name: "Settings as text" })) as HTMLTextAreaElement;
  const next = area.value.replace(from, to);
  await user.clear(area);
  await user.click(area);
  await user.paste(next);
  return { area, line: next.split("\n").findIndex((l) => l === to) + 1 };
}

spec(["CFG-018.a"], "a wrong line blocks Save", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/settings/text" />);
  const { line } = await editLine(user, "mail.check_minutes = 15", "mail.check_minute = 20");
  const box = await screen.findByRole("alert");
  expect(box).toHaveTextContent(
    `Line ${line} I do not know a setting called mail.check_minute. Did you mean mail.check_minutes?`,
  );
  const number = document.querySelector(`[data-line="${line}"]`);
  expect(number).toHaveAttribute("data-wrong", "true");
  expect(screen.getByRole("button", { name: "Save" })).toBeDisabled();
});

spec(["CFG-018.b"], "saving says what changes, and the table shows it", async () => {
  const user = userEvent.setup();
  const view = render(<TestApp at="/settings/text" />);
  await editLine(user, "mail.check_minutes = 15", "mail.check_minutes = 20");
  expect(
    await screen.findByText("One setting changes. Nothing is applied until you save."),
  ).toBeInTheDocument();
  const save = screen.getByRole("button", { name: "Save" });
  await waitFor(() => expect(save).toBeEnabled());
  await user.click(save);
  expect(await screen.findByText("Saved. One setting changed.")).toBeInTheDocument();
  view.unmount();
  render(<TestApp at="/settings/all" />);
  const field = await screen.findByRole("textbox", { name: "How often I look for new mail" });
  expect(field).toHaveValue("20");
  const row = field.closest("[data-row]") as HTMLElement;
  expect(within(row).getByText(/Changed/)).toBeInTheDocument();
});

spec(["CFG-019.a"], "from a thing to its settings", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/settings/all?only=mail.check_minutes,mail.noise_folder,mail.not_here" />);
  await screen.findByText("Showing the settings behind one thing.");
  const rows = () => [...document.querySelectorAll("[data-row]")].map((r) => r.getAttribute("data-row"));
  expect(rows()).toEqual(["mail.check_minutes", "mail.noise_folder"]);
  await user.click(screen.getByRole("button", { name: "Show all settings" }));
  await waitFor(() => expect(rows().length).toBeGreaterThan(2));
  expect(screen.queryByText("Showing the settings behind one thing.")).not.toBeInTheDocument();
});

spec(["UIX-030.a"], "a pressed pill changes the page at once", async () => {
  const user = userEvent.setup();
  const root = document.documentElement;
  delete root.dataset.motion;
  render(<TestApp at="/settings" />);
  const night = await screen.findByRole("radiogroup", { name: "Night shift" });
  await user.click(within(night).getByRole("radio", { name: "Always" }));
  await waitFor(() => expect(root).toHaveAttribute("data-theme", "dark"));
  const text = screen.getByRole("radiogroup", { name: "Text size" });
  await user.click(within(text).getByRole("radio", { name: "large" }));
  await waitFor(() => expect(root).toHaveAttribute("data-text", "large"));
  const motion = screen.getByRole("radiogroup", { name: "Things move when they change" });
  await user.click(within(motion).getByRole("radio", { name: "off" }));
  await waitFor(() => expect(root).toHaveAttribute("data-motion", "off"));
  const language = screen.getByRole("radiogroup", { name: "Language" });
  await user.click(within(language).getByRole("radio", { name: "Nederlands" }));
  await waitFor(() => expect(root).toHaveAttribute("lang", "nl"));
  expect(await screen.findByRole("heading", { name: "Instellingen" })).toBeInTheDocument();
});
