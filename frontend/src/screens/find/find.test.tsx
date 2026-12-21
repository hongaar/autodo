import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TestApp } from "../../app/App";
import { setWide } from "../../test/setup";
import { spec } from "../../test/spec";
import { resetTodayMock } from "../today/mock";
import { money, shortDay } from "./format";
import { resetFindMock } from "./mock";

afterEach(resetFindMock);

async function typeInFind(text: string, at = "/find") {
  const user = userEvent.setup();
  render(<TestApp at={at} />);
  const field = await screen.findByRole("searchbox", { name: "Find or ask" });
  await user.type(field, text);
  return user;
}

spec(["SRH-017.a"], "a word finds in groups, a question offers to ask and gets an answer", async () => {
  const user = await typeInFind("eneco");
  const people = await screen.findByRole("heading", { name: "People and things" });
  expect(people).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Mail" })).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Papers" })).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Money" })).toBeInTheDocument();
  expect(screen.queryByText("Ask me this as a question.")).not.toBeInTheDocument();

  const field = screen.getByRole("searchbox", { name: "Find or ask" });
  await user.clear(field);
  await user.type(field, "How much did I spend on energy this year?");
  expect(await screen.findByText("Ask me this as a question.")).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Ask" }));
  const answer = await screen.findByText(/€ 1.612,40 so far in 2026/);
  expect(answer).toBeInTheDocument();
  const sources = screen.getByRole("heading", { name: "Where I got this" }).closest("section");
  if (!sources) throw new Error("no sources");
  expect(within(sources).getByRole("button", { name: /Eneco, bill for November/ })).toBeInTheDocument();
});

spec(["CHT-018.b"], "a source opens beside the chat, which stays as it was", async () => {
  setWide(true);
  const user = userEvent.setup();
  render(<TestApp at="/find" />);
  await user.click(await screen.findByRole("button", { name: /How much did I spend on energy this year/ }));
  await user.click(await screen.findByRole("button", { name: /Eneco, bill for November/ }));
  expect(
    await screen.findByRole("heading", { name: "Eneco, bill for November", level: 2 }),
  ).toBeInTheDocument();
  expect(screen.getByRole("link", { name: /Open in Papers/ })).toHaveAttribute("href", "/papers?paper=eneco");
  expect(screen.getByText(/€ 1.612,40 so far in 2026/)).toBeInTheDocument();
  await user.keyboard("{Escape}");
  expect(await screen.findByRole("textbox", { name: "Ask on about this" })).toBeInTheDocument();
  expect(screen.queryByRole("link", { name: /Open in Papers/ })).not.toBeInTheDocument();
});

spec(
  ["SRH-016.a"],
  "a mail opens in place like every side sheet: where it was found, its gist, then its facts",
  async () => {
    setWide(true);
    const user = await typeInFind("daycare");
    await user.click(await screen.findByRole("button", { name: /Renewal 2027/ }));
    const opened = await screen.findByRole("region", { name: "De Kleine Beer: Renewal 2027" });
    expect(within(opened).getByText("Found in Mail")).toBeInTheDocument();
    const short = within(opened).getByRole("region", { name: "In short" });
    expect(short).toHaveTextContent("The daycare contract for 2027 is ready to sign.");
    const facts = within(opened).getByRole("region", { name: "Mail" });
    expect(facts).toHaveTextContent("De Kleine Beer");
    expect(within(opened).getByRole("link", { name: /Open in Mail/ })).toHaveAttribute("href", "/mail/beer");
  },
);

spec(["BRF-025.f"], "a payment opened in place shows Today's question and is answered there", async () => {
  setWide(true);
  resetTodayMock();
  const user = await typeInFind("bakker");
  await user.click(await screen.findByRole("button", { name: /240,00/ }));
  const question = await screen.findByRole("region", { name: "A question for you" });
  expect(within(question).getByText(/Home or business\?/)).toBeInTheDocument();
  await user.click(within(question).getByRole("button", { name: "Business" }));
  expect(await within(question).findByRole("status")).toHaveTextContent("Business");
});

spec(["CHT-019.b"], "with nothing typed: the recent chats, Show all, then things to try", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/find" />);
  const recent = (await screen.findByRole("heading", { name: "Recent chats" })).closest("section");
  if (!recent) throw new Error("no recent chats");
  expect(within(recent).getAllByRole("listitem")).toHaveLength(5);
  await user.click(within(recent).getByRole("button", { name: "Show all 8 chats" }));
  expect(
    await within(recent).findByRole("button", { name: /When did we last pay the water board/ }),
  ).toBeInTheDocument();
  expect(within(recent).getAllByRole("listitem")).toHaveLength(8);
  expect(screen.getByRole("heading", { name: "Find something" })).toBeInTheDocument();
  await user.click(within(recent).getByRole("button", { name: /Did Studio Vos pay the last invoice/ }));
  expect(await screen.findByText(/Invoice 2026-031 for € 2.420,00/)).toBeInTheDocument();
});

spec(["SRH-017.b"], "focusing the find field opens Find; Close goes back where it came from", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/mail" />);
  await user.click(await screen.findByRole("searchbox", { name: "Find in mail, or ask" }));
  expect(await screen.findByRole("heading", { name: "Recent chats" })).toBeInTheDocument();
  await user.click(screen.getByRole("link", { name: "Close" }));
  expect(await screen.findByRole("searchbox", { name: "Find in mail, or ask" })).toBeInTheDocument();
});

test("a person or thing unfolds What I know, a sensitive fact hidden until asked", async () => {
  const user = await typeInFind("eneco");
  await user.click(await screen.findByRole("button", { name: "What I know" }));
  expect(await screen.findByText("Customer number 55 20 183")).toBeInTheDocument();
  expect(screen.queryByText(/blue mug/)).not.toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Show" }));
  expect(screen.getByText(/blue mug/)).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Less" })).toHaveAttribute("aria-expanded", "true");
});

test("a paper opens in place with a way to Papers", async () => {
  setWide(true);
  const user = await typeInFind("eneco");
  const papers = (await screen.findByRole("heading", { name: "Papers" })).closest("section");
  if (!papers) throw new Error("no papers");
  await user.click(within(papers).getByRole("button", { name: /Eneco, bill for November/ }));
  expect(
    await screen.findByRole("heading", { name: "Eneco, bill for November", level: 2 }),
  ).toBeInTheDocument();
  expect(screen.getByRole("link", { name: /Open in Papers/ })).toHaveAttribute("href", "/papers?paper=eneco");
  await user.keyboard("{Escape}");
  expect(screen.queryByRole("link", { name: /Open in Papers/ })).not.toBeInTheDocument();
});

test("from the field on Mail, Find looks in mail only", async () => {
  await typeInFind("eneco", "/find?in=mail");
  expect(await screen.findByRole("heading", { name: "Mail" })).toBeInTheDocument();
  expect(screen.queryByRole("heading", { name: "Papers" })).not.toBeInTheDocument();
  expect(screen.getByText("Finding in mail only.")).toBeInTheDocument();
});

test("amounts and days are written as on the screens", () => {
  expect(money({ minor: -14210, currency: "EUR" })).toBe("− € 142,10");
  expect(money({ minor: 161240, currency: "EUR" })).toBe("€ 1.612,40");
  expect(shortDay("2026-12-08T09:00:00")).toBe("8 Dec");
});

test("an answer folds its steps under How I found this, and asks on in the same conversation", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/find" />);
  await user.click(await screen.findByRole("button", { name: /How much did I spend on energy this year/ }));
  const how = await screen.findByRole("button", { name: "How I found this (2 steps)" });
  expect(screen.queryByText("Searched for “Eneco”: 11 found")).not.toBeInTheDocument();
  await user.click(how);
  expect(screen.getByText("Searched for “Eneco”: 11 found")).toBeInTheDocument();
  await user.type(screen.getByRole("textbox", { name: "Ask on about this" }), "And last year?");
  await user.click(screen.getByRole("button", { name: "Ask" }));
  expect(await screen.findByText(/€ 1.648,90 in 2025/)).toBeInTheDocument();
  expect(screen.getByText("How much did I spend on energy this year?")).toBeInTheDocument();
});

spec(["SRH-017.b"], "the find field stays the same field, in its place, when Find opens", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/mail" />);
  const field = await screen.findByRole("searchbox", { name: "Find in mail, or ask" });
  await user.click(field);
  expect(await screen.findByRole("heading", { name: "Recent chats" })).toBeInTheDocument();
  expect(screen.getByRole("searchbox", { name: "Find or ask" })).toBe(field);
  expect(field).toHaveFocus();
  await user.type(field, "eneco");
  expect(await screen.findByRole("heading", { name: "Mail" })).toBeInTheDocument();
  await user.keyboard("{Escape}");
  expect(await screen.findByRole("searchbox", { name: "Find in mail, or ask" })).toHaveValue("");
});
