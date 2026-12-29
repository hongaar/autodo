import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TestApp } from "../../app/App";
import { setWide } from "../../test/setup";
import { spec } from "../../test/spec";
import { resetCalendarMock } from "../calendar/mock";
import { askKind, kinds, resetMailMock } from "./mock";

beforeEach(() => resetMailMock());

function state() {
  return document.querySelector("[data-mail-state]");
}

spec(["MTR-024.a", "MTR-058.a"], "reading a mail and putting it away", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/mail" />);
  await waitFor(() => expect(state()).toHaveTextContent("4 mails need you. 2 are for reading"));
  expect(screen.getAllByText("On Today")).toHaveLength(3);
  await user.click(screen.getByRole("radio", { name: /For reading/ }));
  const letter = await screen.findByText(/The museum trip is on 17 December/);
  await user.click(letter);
  const opened = await screen.findByRole("region", { name: "Weekly letter, group 5" });
  for (const name of [/Open in Proton Mail/, /Answer in Proton Mail/])
    expect(within(opened).getByRole("link", { name })).toHaveAttribute(
      "href",
      expect.stringMatching(/^https:\/\/mail\.proton\.me\/u\/0\/all-mail#begin=\d+&end=\d+$/),
    );
  expect(within(opened).queryByRole("link", { name: /Answer in your mail app/ })).toBeNull();
  await user.click(within(opened).getByRole("button", { name: "Put it away" }));
  const line = await screen.findByRole("status");
  expect(line).toHaveTextContent("De Regenboog: Weekly letter, group 5.");
  await waitFor(() => expect(state()).toHaveTextContent("1 is for reading"));
  // The opened mail slides out before it goes.
  await waitFor(() => expect(screen.queryByText(/The museum trip/)).not.toBeInTheDocument());
  await user.click(screen.getByRole("radio", { name: /Put away/ }));
  expect(await screen.findByText(/The museum trip/)).toBeInTheDocument();
  expect(screen.getByText("Show them")).toHaveAttribute("href", "/receipt?place=mail");
});

spec(["MTR-045.c"], "a todo that comes later says the day it comes on Today", async () => {
  setWide(true);
  const user = userEvent.setup();
  render(<TestApp at="/mail" />);
  const row = await screen.findByText(/Your summer tyres are stored with them/);
  const link = row.closest("a");
  if (!link) throw new Error("no row link");
  expect(within(link).getByText(/^On Today from (Mar 1|1 Mar)$/)).toBeInTheDocument();
  expect(within(link).queryByText("On Today")).not.toBeInTheDocument();
  await user.click(link);
  const opened = await screen.findByRole("region", { name: "Your tyres are stored with us" });
  const todos = within(opened).getByRole("region", { name: "To do" });
  expect(within(todos).getByText(/^On Today from (Mar 1|1 Mar)$/)).toBeInTheDocument();
  expect(within(todos).getByRole("button", { name: /I've booked it/ })).toBeInTheDocument();
  expect(within(todos).queryByRole("button", { name: /Later/ })).not.toBeInTheDocument();
});

test("undo brings the mail back to For reading", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/mail/regenboog?folder=for_reading" />);
  const opened = await screen.findByRole("region", { name: "Weekly letter, group 5" });
  await user.click(within(opened).getByRole("button", { name: "Put it away" }));
  await user.click(await screen.findByRole("button", { name: "Undo" }));
  await waitFor(() => expect(state()).toHaveTextContent("2 are for reading"));
  expect(await screen.findByText(/The museum trip/)).toBeInTheDocument();
});

spec(["MTR-048.a"], "putting a mail away from its card, and Undo", async () => {
  setWide(true);
  const user = userEvent.setup();
  render(<TestApp at="/mail?folder=for_reading" />);
  await screen.findByText(/The museum trip is on 17 December/);
  await user.click(screen.getByRole("button", { name: "Put it away: De Regenboog, Weekly letter, group 5" }));
  expect(await screen.findByRole("status")).toHaveTextContent("De Regenboog: Weekly letter, group 5.");
  await waitFor(() => expect(screen.queryByText(/The museum trip/)).not.toBeInTheDocument());
  expect(screen.queryByRole("region", { name: "Weekly letter, group 5" })).not.toBeInTheDocument();
  // One mail is left: its card has the button, so there is no Put all away.
  expect(screen.getAllByRole("button", { name: /^Put it away/ })).toHaveLength(1);
  expect(screen.queryByRole("button", { name: /Put all/ })).not.toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Undo" }));
  expect(await screen.findByText(/The museum trip/)).toBeInTheDocument();
  await user.click(screen.getByRole("radio", { name: /Needs you/ }));
  await waitFor(() => expect(screen.queryByText(/The museum trip/)).not.toBeInTheDocument());
  expect(screen.queryByRole("button", { name: /^Put it away/ })).not.toBeInTheDocument();
});

test("putting one mail away leaves another open beside the list", async () => {
  setWide(true);
  const user = userEvent.setup();
  render(<TestApp at="/mail/regenboog?folder=for_reading" />);
  await screen.findByRole("region", { name: "Weekly letter, group 5" });
  const other = screen
    .getAllByRole("button", { name: /^Put it away: / })
    .find((b) => !b.getAttribute("aria-label")?.includes("Weekly letter"));
  await user.click(other as HTMLElement);
  await waitFor(() => expect(state()).toHaveTextContent("1 is for reading"));
  expect(screen.getByRole("region", { name: "Weekly letter, group 5" })).toBeInTheDocument();
});

spec(["MTR-042.b"], "putting all mail for reading away, and back with one Undo", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/mail?folder=for_reading" />);
  await screen.findByText(/The museum trip is on 17 December/);
  await user.click(screen.getByRole("button", { name: "Put all 2 away" }));
  expect(await screen.findByRole("status")).toHaveTextContent("2 mails for reading put away.");
  await waitFor(() => expect(state()).toHaveTextContent("Nothing is waiting to be read."));
  expect(screen.queryByText(/The museum trip/)).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /Put all/ })).not.toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Undo" }));
  await waitFor(() => expect(state()).toHaveTextContent("2 are for reading"));
  expect(await screen.findByText(/The museum trip/)).toBeInTheDocument();
});

spec(
  ["MTR-024.b", "MTR-030.a"],
  "a mail shows its todo, which opens inside Mail and is done there",
  async () => {
    setWide(true);
    const user = userEvent.setup();
    render(<TestApp at="/mail/beer" />);
    const opened = await screen.findByRole("region", { name: "Renewal 2027" });
    expect(within(opened).queryByRole("button", { name: "Put it away" })).not.toBeInTheDocument();
    expect(within(opened).getByText("I put it away when its todos are done.")).toBeInTheDocument();
    expect(within(opened).queryByRole("link", { name: /Go to todo/ })).not.toBeInTheDocument();
    expect(within(opened).getByRole("link", { name: /Renewal-2027\.pdf/ })).toHaveAttribute(
      "href",
      "/papers?paper=beer",
    );
    const todos = within(opened).getByRole("region", { name: "To do" });
    expect(within(todos).getByText("Sign the daycare renewal")).toBeInTheDocument();
    await user.click(within(todos).getByRole("button", { name: "Sign the daycare renewal" }));
    const todo = await screen.findByRole("region", { name: "Sign the daycare renewal" });
    expect(within(todo).getByRole("region", { name: "How to do it" })).toBeInTheDocument();
    await user.click(within(todo).getByRole("button", { name: "Back to the mail" }));
    const back = await screen.findByRole("region", { name: "Renewal 2027" });
    await user.click(within(back).getByRole("button", { name: /I've signed it|It's done/ }));
    expect(await within(back).findByRole("status")).toHaveTextContent("Sign the daycare renewal");
  },
);

spec(["MTR-043.a"], "a mail's events on the mail, a Maybe kept right there", async () => {
  resetCalendarMock();
  const user = userEvent.setup();
  render(<TestApp at="/mail/regenboog?folder=for_reading" />);
  const opened = await screen.findByRole("region", { name: "Weekly letter, group 5" });
  const events = within(opened).getByRole("region", { name: "In Calendar" });
  expect(within(events).getByRole("link", { name: /Parents' evening/ })).toHaveAttribute(
    "href",
    "/calendar?week=2026-W50&event=evening",
  );
  expect(within(events).getByText("Maybe")).toBeInTheDocument();
  await user.click(within(events).getByRole("button", { name: "Keep" }));
  await waitFor(() => expect(within(events).queryByText("Maybe")).not.toBeInTheDocument());
  expect(within(events).getByRole("link", { name: /Christmas dinner at school/ })).toBeInTheDocument();
});

spec(["MTR-030.b"], "which kind of mail is this, answered on the mail", async () => {
  askKind("smit");
  const user = userEvent.setup();
  render(<TestApp at="/mail/smit?folder=put_away" />);
  const opened = await screen.findByRole("region", { name: "Free slots in January" });
  const question = within(opened).getByRole("region", { name: "A question for you" });
  expect(within(question).getByText("Which kind of mail is this?")).toBeInTheDocument();
  expect(within(opened).getByText("It stays here until you answer.")).toBeInTheDocument();
  await user.click(within(question).getByRole("button", { name: "For reading" }));
  expect(await within(opened).findByText(/For reading\. I moved it there/)).toBeInTheDocument();
  expect(kinds.smit).toBe("fyi");
});

spec(["MTR-047.b"], "answering that it is nothing closes the mail, and Undo asks again", async () => {
  askKind("smit");
  const user = userEvent.setup();
  for (const at of ["/mail/smit?folder=put_away", "/?mail=smit"]) {
    const { unmount } = render(<TestApp at={at} />);
    const name = "Free slots in January";
    const opened = await screen.findByRole("region", { name });
    await user.click(within(opened).getByRole("button", { name: "Nothing, put it away" }));
    const line = await screen.findByRole("status");
    expect(line).toHaveTextContent("Put away. I'll put mail like it away too.");
    expect(kinds.smit).toBe("noise");
    await waitFor(() => expect(screen.queryByRole("region", { name })).toBeNull());
    expect(screen.queryByRole("alert")).toBeNull();
    await user.click(within(line).getByRole("button", { name: "Undo" }));
    await waitFor(() => expect(screen.queryByRole("status")).toBeNull());
    expect(screen.queryByRole("alert")).toBeNull();
    unmount();
    const again = render(<TestApp at={at} />);
    expect(await screen.findByText("Which kind of mail is this?")).toBeInTheDocument();
    again.unmount();
  }
});

spec(["MTR-033.a", "MTR-033.b"], "make a todo from a mail for reading, and undo it", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/mail/regenboog?folder=for_reading" />);
  const opened = await screen.findByRole("region", { name: "Weekly letter, group 5" });
  const make = opened.querySelector("[data-make-todo]") as HTMLElement;
  expect(within(make).getByText("No todo: I read it as nothing to do.")).toBeInTheDocument();
  expect(within(make).queryByRole("img")).toBeNull();
  await user.click(within(make).getByRole("button", { name: "Make a todo from this" }));
  const line = await within(opened).findByText(/Made a todo from it, and moved it to Needs you/);
  expect(opened.querySelector("[data-make-todo]")).toBeNull();
  expect(within(opened).getByRole("region", { name: "To do" })).toBeInTheDocument();
  await user.click(
    within(line.closest("[role=status]") as HTMLElement).getByRole("button", { name: "Undo" }),
  );
  expect(await within(opened).findByRole("button", { name: "Make a todo from this" })).toBeInTheDocument();
});

spec(["MTR-039.c"], "a mail you sent waits for an answer, and They answered ends the wait", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/mail" />);
  await waitFor(() => expect(state()).toHaveTextContent("2 mails you sent wait for an answer."));
  await user.click(screen.getByRole("radio", { name: /Waiting/ }));
  const list = await screen.findByRole("list", { name: "Waiting" });
  expect(within(list).getByText("You, to Gemeente")).toBeInTheDocument();
  await user.click(within(list).getByText(/whether the permit can move/));
  const opened = await screen.findByRole("region", { name: "Parking permit for the new car" });
  const wait = within(opened).getByRole("region", { name: "A question for you" });
  expect(within(wait).getByText("Waiting for an answer")).toBeInTheDocument();
  expect(within(wait).getByText(/You asked whether the parking permit can move/)).toBeInTheDocument();
  expect(within(opened).queryByRole("button", { name: "Make a todo from this" })).toBeNull();
  await user.click(within(wait).getByRole("button", { name: "They answered" }));
  const line = await within(opened).findByRole("status");
  expect(line).toHaveTextContent("Put away. I stopped waiting.");
  await waitFor(() => expect(state()).toHaveTextContent("1 mail you sent waits for an answer."));
  await user.click(within(line).getByRole("button", { name: "Undo" }));
  await waitFor(() => expect(state()).toHaveTextContent("2 mails you sent wait for an answer."));
});

spec(["MTR-044.b"], "always putting mail like this away, and Undo", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/mail/regenboog?folder=for_reading" />);
  const opened = await screen.findByRole("region", { name: "Weekly letter, group 5" });
  const row = opened.querySelector("[data-mail-away]");
  expect(row).not.toBeNull();
  expect(within(row as HTMLElement).getByRole("button", { name: "Put it away" })).toBeInTheDocument();
  await user.click(within(opened).getByRole("button", { name: "Always put mail like this away" }));
  expect(await screen.findByRole("status")).toHaveTextContent("Put away. I'll put mail like it away too.");
  await waitFor(() => expect(state()).toHaveTextContent("1 is for reading"));
  await waitFor(() => expect(screen.queryByText(/The museum trip/)).not.toBeInTheDocument());
  await user.click(screen.getByRole("radio", { name: /Put away/ }));
  await screen.findByText("Show them");
  expect(screen.queryByText(/The museum trip/)).not.toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Undo" }));
  await user.click(screen.getByRole("radio", { name: /For reading/ }));
  expect(await screen.findByText(/The museum trip/)).toBeInTheDocument();
});
