import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TestApp } from "../../app/App";
import { spec } from "../../test/spec";
import { world } from "../../world";

spec(["ARC-022.a"], "into a folder, a paper opened in place, and back", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/papers" />);
  await user.click(await screen.findByRole("link", { name: /Bills/ }));
  await user.click(await screen.findByRole("link", { name: /Energy/ }));
  const back = await screen.findByRole("link", { name: /Bills/ });
  expect(screen.getByRole("heading", { level: 1, name: "Energy" })).toBeInTheDocument();
  await user.click(await screen.findByRole("button", { name: /Eneco, bill for November/ }));
  const opened = await screen.findByRole("region", { name: "Eneco, bill for November" });
  expect(within(opened).getByRole("group", { name: "The paper, in short" })).toHaveTextContent(
    "Invoice from Eneco",
  );
  await user.keyboard("{Escape}");
  await waitFor(() => expect(screen.queryByRole("region", { name: "Eneco, bill for November" })).toBeNull());
  await user.click(back);
  expect(await screen.findByRole("heading", { level: 1, name: "Bills" })).toBeInTheDocument();
  expect(screen.getByRole("link", { name: /Health/ })).toBeInTheDocument();
});

test("adding a paper shows reading, then where it was filed", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/papers" />);
  const input = (await screen.findByText("Add a paper")).closest("div")?.querySelector("input");
  if (!input) throw new Error("no file field");
  await user.upload(input, new File(["%PDF-1.4"], "bill.pdf", { type: "application/pdf" }));
  expect(await screen.findByText("Reading it…")).toBeInTheDocument();
  expect(await screen.findByText(/Put away in Bills \/ Energy/, {}, { timeout: 3000 })).toBeInTheDocument();
});

spec(["ARC-030.b"], "the paper in short, a value corrected by pressing it, and its todo done", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/papers?paper=linde" />);
  const opened = await screen.findByRole("region", { name: "Tandartspraktijk Linde, bill 2026-1187" });
  const page = await within(opened).findByRole("group", { name: "The paper, in short" });
  expect(page).toHaveTextContent("Invoice from Tandartspraktijk Linde, dated 12 Nov 2026.");
  expect(within(opened).queryByText("What I read in it")).toBeNull();
  await user.click(within(page).getByRole("button", { name: /^Correct: Amount/ }));
  const field = within(opened).getByRole("textbox", { name: "The right amount" });
  await user.clear(field);
  await user.type(field, "€ 68,40");
  await user.click(within(opened).getByRole("button", { name: "Save" }));
  expect(await within(page).findByText("€ 68,40")).toBeInTheDocument();
  const todos = within(opened).getByRole("region", { name: "To do" });
  await user.click(within(todos).getByRole("button", { name: /I've paid it/ }));
  expect(await within(todos).findByText(/Done: /)).toBeInTheDocument();
  expect(within(todos).getByRole("button", { name: "Undo" })).toBeInTheDocument();
  const original = within(opened).getByRole("link", { name: "Open the original" });
  expect(original).toHaveAttribute("href", expect.stringMatching(/\/papers\/linde\/file$/));
  expect(original).toHaveAttribute("target", "_blank");
});

test("a field is corrected in place", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/papers?paper=eneco" />);
  await user.click(await screen.findByRole("button", { name: /^Correct: Amount/ }));
  const field = screen.getByRole("textbox", { name: "The right amount" });
  await user.clear(field);
  await user.type(field, "€ 124,10");
  await user.click(screen.getByRole("button", { name: "Save" }));
  const line = (await screen.findByText("€ 124,10")).closest("[data-read]");
  expect(line).toHaveTextContent("corrected");
});

test("with nothing filed, Papers says what fills it", async () => {
  const lists = [world.folders, world.papers, world.inbox] as unknown[][];
  const saved = lists.map((list) => list.splice(0));
  try {
    render(<TestApp at="/papers" />);
    expect(await screen.findByText("No papers yet.")).toBeInTheDocument();
    const empty = screen.getByText("Nothing is put away yet.").closest("[data-nothing-filed]") as HTMLElement;
    expect(within(empty).getByText(/I make the folders as the papers come/)).toBeInTheDocument();
    expect(screen.getByText("Add a paper")).toBeInTheDocument();
    expect(screen.queryByText("Folders")).toBeNull();
  } finally {
    for (const [i, list] of lists.entries()) list.push(...(saved[i] ?? []));
  }
});
