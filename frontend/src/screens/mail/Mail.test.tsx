import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TestApp } from "../../app/App";
import { setWide } from "../../test/setup";
import { spec } from "../../test/spec";
import { resetMailMock } from "./mock";

beforeEach(() => resetMailMock());

function state() {
  return document.querySelector("[data-mail-state]");
}

spec(["MTR-024.a"], "reading a mail and putting it away", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/mail" />);
  await waitFor(() => expect(state()).toHaveTextContent("3 mails need you. 2 are for reading"));
  expect(screen.getAllByText("On Today")).toHaveLength(3);
  await user.click(screen.getByRole("radio", { name: /For reading/ }));
  const letter = await screen.findByText(/The museum trip is on 17 December/);
  await user.click(letter);
  const opened = await screen.findByRole("region", { name: "Weekly letter, group 5" });
  expect(within(opened).getByText("Answer in your mail app")).toHaveAttribute(
    "href",
    expect.stringMatching(/^mailto:.*\?subject=Re%3A%20Weekly%20letter/),
  );
  await user.click(within(opened).getByRole("button", { name: "Read it, put it away" }));
  const line = await screen.findByRole("status");
  expect(line).toHaveTextContent("De Regenboog: Weekly letter, group 5.");
  await waitFor(() => expect(state()).toHaveTextContent("1 is for reading"));
  // The opened mail slides out before it goes.
  await waitFor(() => expect(screen.queryByText(/The museum trip/)).not.toBeInTheDocument());
  await user.click(screen.getByRole("radio", { name: /Put away/ }));
  expect(await screen.findByText(/The museum trip/)).toBeInTheDocument();
  expect(screen.getByText("the receipt")).toHaveAttribute("href", "/receipt?place=mail");
});

test("undo brings the mail back to For reading", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/mail/regenboog?folder=for_reading" />);
  const opened = await screen.findByRole("region", { name: "Weekly letter, group 5" });
  await user.click(within(opened).getByRole("button", { name: "Read it, put it away" }));
  await user.click(await screen.findByRole("button", { name: "Undo" }));
  await waitFor(() => expect(state()).toHaveTextContent("2 are for reading"));
  expect(await screen.findByText(/The museum trip/)).toBeInTheDocument();
});

test("a mail with a card cannot be put away from Mail", async () => {
  setWide(true);
  render(<TestApp at="/mail/beer" />);
  const opened = await screen.findByRole("region", { name: "Renewal 2027" });
  expect(within(opened).queryByRole("button", { name: "Read it, put it away" })).not.toBeInTheDocument();
  expect(within(opened).getByText(/It goes away when the card on Today is done/)).toBeInTheDocument();
  expect(within(opened).getByRole("link", { name: "Go to todo" })).toHaveAttribute("href", "/card/daycare");
  expect(within(opened).getByRole("link", { name: "Renewal-2027.pdf, in Papers" })).toHaveAttribute(
    "href",
    "/papers?paper=beer",
  );
});
