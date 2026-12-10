import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TestApp } from "../../app/App";
import { spec } from "../../test/spec";

function papersTab() {
  return screen.findByRole("radio", { name: /Papers/ });
}

spec(["ACT-013.a"], "a filed paper is put back, stamped, and its undo restores it", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/receipt" />);
  await user.click(await papersTab());
  const line = await screen.findByText("Filed De Regenboog, trip form.");
  const card = line.closest("article") as HTMLElement;
  expect(await papersTab()).toHaveTextContent("2");
  await user.click(within(card).getByRole("button", { name: "Put it back" }));
  await waitFor(() => expect(card).toHaveAttribute("data-put-back", "true"));
  expect(within(card).getByText("Put back")).toBeInTheDocument();
  expect(await papersTab()).toHaveTextContent("1");
  await user.click(within(card).getByRole("button", { name: "Undo" }));
  await waitFor(() => expect(card).not.toHaveAttribute("data-put-back"));
  expect(await papersTab()).toHaveTextContent("2");
});

test("a line with nothing to put back says so, and a grouped line shows its members", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/receipt" />);
  const backup = (await screen.findByText("Made the nightly backup.")).closest("article") as HTMLElement;
  expect(within(backup).getByText("Nothing to put back.")).toBeInTheDocument();
  expect(within(backup).queryByRole("button", { name: /Put/ })).toBeNull();
  const news = (await screen.findByText("Put 14 mails away.")).closest("article") as HTMLElement;
  await user.click(within(news).getByRole("button", { name: "Show them" }));
  expect(await within(news).findByText("LinkedIn: 3 notifications")).toBeInTheDocument();
});
