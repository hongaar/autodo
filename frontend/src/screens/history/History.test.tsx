import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TestApp } from "../../app/App";
import { spec } from "../../test/spec";
import { Story } from "./History";

spec(["ACT-018.a"], "an opened mail ends with what happened, closed until you open it", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/mail/regenboog?folder=for_reading" />);
  const story = await screen.findByRole("region", { name: "What happened" });
  expect(within(story).queryByRole("listitem")).toBeNull();
  expect(story.querySelector("[data-mail-where]")).toBeNull();
  await user.click(within(story).getByRole("button", { name: "What happened" }));
  expect(await within(story).findAllByRole("listitem")).toHaveLength(3);
  expect(story.querySelector("[data-mail-where]")).not.toBeNull();
  expect(within(story).getByText(/put it away in your mailbox\./)).toBeInTheDocument();
  const steps = within(story).getAllByRole("listitem");
  expect(steps[2]).toHaveTextContent("took it in from your mailbox, in Household.");
  expect(within(steps[1] as HTMLElement).getByText("Learned from you")).toBeInTheDocument();
  expect(steps[1]).toHaveTextContent("You corrected 3 mails from this sender before.");
  await user.click(within(story).getByRole("button", { name: "Put it back" }));
  await waitFor(() => expect(steps[0]).toHaveAttribute("data-put-back", "true"));
  await user.click(within(story).getByRole("button", { name: "Undo" }));
  await waitFor(() => expect(within(story).getByRole("button", { name: "Put it back" })).toBeInTheDocument());
});

spec(
  ["ACT-019.a"],
  "the place line heads the fine print, its reason is not said twice, and days read as days",
  async () => {
    const user = userEvent.setup();
    const step = (id: string, code: string, facts: Record<string, string>, reason = "") => ({
      id,
      at: "2026-12-16T17:47:00Z",
      who: "autodo",
      code,
      facts,
      reason,
      learned: 0,
      how: null,
      undo: "never" as const,
      action: null,
    });
    render(
      <Story
        steps={[
          step("e1", "todo.later", { until: "2026-12-17" }),
          step("t1", "triaged", { category: "fyi" }, "A newsletter."),
        ]}
        shown="A newsletter."
        where={<p>Household, For reading. A newsletter.</p>}
        onPress={() => {}}
      />,
    );
    const story = screen.getByRole("region", { name: "What happened" });
    await user.click(within(story).getByRole("button", { name: "What happened" }));
    expect(within(story).getByText("Household, For reading. A newsletter.")).toBeInTheDocument();
    expect(within(story).getAllByRole("listitem")[0]).toHaveTextContent(
      "put it off until December 17, 2026.",
    );
    expect(within(story).getAllByText(/A newsletter\./)).toHaveLength(1);
  },
);
