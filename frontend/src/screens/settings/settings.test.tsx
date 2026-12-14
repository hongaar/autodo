import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TestApp } from "../../app/App";
import { spec } from "../../test/spec";
import { resetSettingsMock } from "./mock";
import { api } from "./model";

beforeEach(() => resetSettingsMock());

spec(["CFG-017.d"], "the table is the page: every setting, no short list, no area paper", async () => {
  render(<TestApp at="/settings" />);
  expect(await screen.findByRole("region", { name: "Look" })).toBeInTheDocument();
  expect(screen.queryByRole("radiogroup", { name: "View" })).not.toBeInTheDocument();
  const rows = () => [...document.querySelectorAll("[data-row]")].map((r) => r.getAttribute("data-row"));
  expect(rows()).toEqual(expect.arrayContaining(["look.night_shift", "region.language", "ai.monthly_limit"]));
  expect(rows().filter((k) => k?.startsWith("areas."))).toEqual([]);
  const night = screen.getByRole("radiogroup", { name: "Night shift" });
  expect(
    within(night)
      .getAllByRole("radio")
      .map((p) => p.textContent),
  ).toEqual(["Follow this device", "Always", "Never"]);
});

spec(["CFG-017.a"], "search covers keys, names and help", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/settings" />);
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
  render(<TestApp at="/settings" />);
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
  const view = render(<TestApp at="/settings" />);
  const motion = await screen.findByRole("radiogroup", { name: "Things move when they change" });
  await user.click(within(motion).getByRole("radio", { name: "Off" }));
  await waitFor(() =>
    expect(within(motion).getByRole("radio", { name: "Off" })).toHaveAttribute("aria-checked", "true"),
  );
  view.unmount();
  const profile = render(<TestApp at="/profile" />);
  const again = await screen.findByRole("radiogroup", { name: "Things move when they change" });
  expect(within(again).getByRole("radio", { name: "Off" })).toHaveAttribute("aria-checked", "true");
  profile.unmount();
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
  render(<TestApp at="/settings" />);
  const field = await screen.findByRole("textbox", { name: "How often I look for new mail" });
  expect(field).toHaveValue("20");
  const row = field.closest("[data-row]") as HTMLElement;
  expect(within(row).getByText(/Changed/)).toBeInTheDocument();
});

spec(["CFG-019.a"], "from a thing to its settings", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/settings?only=mail.check_minutes,mail.noise_folder,mail.not_here" />);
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
  const profile = render(<TestApp at="/profile" />);
  const night = await screen.findByRole("radiogroup", { name: "Night shift" });
  await user.click(within(night).getByRole("radio", { name: "Always" }));
  await waitFor(() => expect(root).toHaveAttribute("data-theme", "dark"));
  const text = screen.getByRole("radiogroup", { name: "Text size" });
  await user.click(within(text).getByRole("radio", { name: "Large" }));
  await waitFor(() => expect(root).toHaveAttribute("data-text", "large"));
  const motion = screen.getByRole("radiogroup", { name: "Things move when they change" });
  await user.click(within(motion).getByRole("radio", { name: "Off" }));
  await waitFor(() => expect(root).toHaveAttribute("data-motion", "off"));
  profile.unmount();
  render(<TestApp at="/office/region" />);
  const language = await screen.findByRole("radiogroup", { name: "Language" });
  await user.click(within(language).getByRole("radio", { name: "Nederlands" }));
  await waitFor(() => expect(root).toHaveAttribute("lang", "nl"));
  expect(await screen.findByRole("heading", { name: "Regio-instellingen" })).toBeInTheDocument();
});
