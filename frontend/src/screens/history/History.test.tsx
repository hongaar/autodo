import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, it, vi } from "vitest";
import { TestApp } from "../../app/App";
import { spec } from "../../test/spec";
import type { Step } from "./contract";
import { Story } from "./History";

spec(["ACT-018.a"], "an opened mail ends with what happened, closed until you open it", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/mail/regenboog?folder=for_reading" />);
  const story = await screen.findByRole("region", { name: "What happened" });
  expect(within(story).queryByRole("listitem")).toBeNull();
  await user.click(within(story).getByRole("button", { name: "What happened" }));
  expect(await within(story).findAllByRole("listitem")).toHaveLength(3);
  expect(within(story).getByText(/moved it to the folder “Archive” in your mailbox\./)).toBeInTheDocument();
  const steps = within(story).getAllByRole("listitem");
  expect(steps[2]).toHaveTextContent("found it in your mailbox and put it in the area Household.");
  expect(within(steps[1] as HTMLElement).getByText("Learned from you")).toBeInTheDocument();
  expect(steps[1]).toHaveTextContent("You corrected 3 mails from this sender before.");
  await user.click(within(story).getByRole("button", { name: "Put it back" }));
  await waitFor(() => expect(steps[0]).toHaveAttribute("data-put-back", "true"));
  await user.click(within(story).getByRole("button", { name: "Undo" }));
  await waitFor(() => expect(within(story).getByRole("button", { name: "Put it back" })).toBeInTheDocument());
});

afterEach(() => {
  vi.useRealTimers();
});

const step = (id: string, at: string, code: string, facts: Record<string, string>): Step => ({
  id,
  at,
  who: "autodo",
  code,
  facts,
  reason: "",
  learned: 0,
  how: null,
  undo: "never",
  action: null,
});

const opened = async (steps: Step[]) => {
  render(<Story steps={steps} onPress={() => {}} />);
  const story = screen.getByRole("region", { name: "What happened" });
  await userEvent.click(within(story).getByRole("button", { name: "What happened" }));
  return story;
};

spec(["ACT-018.b"], "steps stand under their day, a time they share shown once", async () => {
  vi.useFakeTimers({ toFake: ["Date"], now: new Date("2026-12-16T13:00:00Z") }); // a day of this year has no year
  const story = await opened([
    step("a2", "2026-12-16T12:05:40Z", "action", { name: "mail_move", folder: "Archive" }),
    step("a1", "2026-12-16T12:05:10Z", "action", { name: "mail_label", label: "Household" }),
    step("i1", "2026-12-15T12:05:00Z", "came", { kind: "mail", area: "Household" }),
  ]);
  const days = within(story).getAllByRole("heading", { level: 4 });
  expect(days.map((d) => d.textContent)).toEqual(["Wednesday, December 16", "Tuesday, December 15"]);
  const again = [...story.querySelectorAll("time")].map((time) => time.hasAttribute("data-again"));
  expect(again).toEqual([false, true, false]);
  expect(within(story).getByText(/gave it the label “Household” in your mailbox\./)).toBeInTheDocument();
});

spec(["ACT-019.a"], "a day in a step reads as a day", async () => {
  const story = await opened([step("e1", "2026-12-16T17:47:00Z", "todo.later", { until: "2026-12-17" })]);
  expect(within(story).getByRole("listitem")).toHaveTextContent("put it off until December 17, 2026.");
});

it("says a user's answer as an answer, and autodo's question as a question", async () => {
  const story = await opened([
    step("e1", "2026-12-16T17:47:00Z", "mail.category", { category: "fyi", old: "needs review" }),
    step("t1", "2026-12-16T17:40:00Z", "triaged", { category: "needs review" }),
  ]);
  expect(within(story).getByText(/said this mail is for reading\./)).toBeInTheDocument();
  expect(
    within(story).getByText(/wasn't sure what kind of mail this is, and asked you\./),
  ).toBeInTheDocument();
});
