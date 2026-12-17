import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TestApp } from "../../app/App";
import { spec } from "../../test/spec";

spec(
  ["ACT-018.a"],
  "an opened mail ends with what happened: the newest step, all after Show all",
  async () => {
    const user = userEvent.setup();
    render(<TestApp at="/mail/regenboog?folder=for_reading" />);
    const story = await screen.findByRole("region", { name: "What happened" });
    expect(within(story).getAllByRole("listitem")).toHaveLength(1);
    expect(within(story).getByText(/put it away in your mailbox\./)).toBeInTheDocument();
    await user.click(within(story).getByRole("button", { name: "Show all 3 steps" }));
    const steps = within(story).getAllByRole("listitem");
    expect(steps).toHaveLength(3);
    expect(steps[2]).toHaveTextContent("took it in from your mailbox, in Household.");
    expect(within(steps[1] as HTMLElement).getByText("Learned from you")).toBeInTheDocument();
    expect(steps[1]).toHaveTextContent("You corrected 3 mails from this sender before.");
    await user.click(within(story).getByRole("button", { name: "Put it back" }));
    await waitFor(() => expect(steps[0]).toHaveAttribute("data-put-back", "true"));
    await user.click(within(story).getByRole("button", { name: "Undo" }));
    await waitFor(() =>
      expect(within(story).getByRole("button", { name: "Put it back" })).toBeInTheDocument(),
    );
  },
);
