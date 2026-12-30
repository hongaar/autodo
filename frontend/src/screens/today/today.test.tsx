import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TestApp } from "../../app/App";
import { spec } from "../../test/spec";
import { type WorldCard, world } from "../../world";
import { fixProblems, resetTodayMock } from "./mock";

function only(...ids: string[]): WorldCard[] {
  return ids.map((id) => {
    const found = world.cards.find((c) => c.id === id);
    if (!found) throw new Error(id);
    return found;
  });
}

const fog: WorldCard = {
  id: "fog",
  area: null,
  kind: "failure",
  title: "I can't reach your mailbox alex@example.com.",
  why: "Since 08:14. Change the password under Connections.",
  due: null,
  detailed: false,
  detailLabel: null,
  doneLabel: null,
  answers: [],
  stamp: "fixed",
  meta: "Mailbox",
  body: "",
  facts: [],
  steps: [],
  go: null,
  copy: [],
  sources: [],
};

beforeEach(() => resetTodayMock());

function cardOf(title: string): HTMLElement {
  const found = screen.getByRole("heading", { name: title }).closest("article");
  if (!found) throw new Error(title);
  return found;
}

spec(["BRF-010.a"], "a question is answered on the card", async () => {
  resetTodayMock(only("bakker"));
  render(<TestApp at="/" />);
  const heading = await screen.findByRole("heading", { name: /Bakker Dakwerken/ });
  const card = cardOf(heading.textContent ?? "");
  const buttons = within(card)
    .getAllByRole("button")
    .map((b) => b.textContent);
  expect(buttons).toContain("Home");
  expect(buttons).toContain("Business");
  expect(within(card).queryByText(/Open it/)).toBeNull();
});

spec(["BRF-010.b"], "a thing to do opens by its title, with its done words and Later", async () => {
  resetTodayMock(only("vos"));
  render(<TestApp at="/" />);
  await screen.findByRole("heading", { name: /Studio Vos/ });
  const card = cardOf("Studio Vos has not paid invoice 2026-031");
  const buttons = within(card)
    .getAllByRole("button")
    .map((b) => b.textContent);
  expect(buttons).toEqual(["Studio Vos has not paid invoice 2026-031", "I've sent it", "Later"]);
});

spec(["BRF-010.d"], "a plain todo opens first, and is done from the card", async () => {
  resetTodayMock(only("car"));
  render(<TestApp at="/" />);
  const user = userEvent.setup();
  await screen.findByRole("heading", { name: "Book the car inspection" });
  const card = cardOf("Book the car inspection");
  const buttons = within(card)
    .getAllByRole("button")
    .map((b) => b.textContent);
  expect(buttons).toEqual(["Book the car inspection", "I've booked it", "Later"]);
  await user.click(within(card).getByRole("button", { name: "I've booked it" }));
  expect(await screen.findByRole("status")).toHaveTextContent("Done");
});

spec(["BRF-028.a"], "a choice on a todo's card has its answers and a link, and no done words", async () => {
  resetTodayMock([
    {
      ...fog,
      id: "streaming",
      area: "household",
      kind: "question",
      title: "New subscription: Example Streaming. Keep it?",
      why: "€13.99 every month since October.",
      detailLabel: "Look at the payments",
      answers: ["Keep it", "I'll cancel it"],
      stamp: "noted",
      goesTo: { place: "money", id: "plan-spotify" },
    },
  ]);
  render(<TestApp at="/" />);
  await screen.findByRole("heading", { name: /Example Streaming/ });
  const card = cardOf("New subscription: Example Streaming. Keep it?");
  const buttons = within(card)
    .getAllByRole("button")
    .map((b) => b.textContent);
  expect(buttons.slice(0, 2)).toEqual(["Keep it", "I'll cancel it"]);
  expect(buttons).not.toContain("New subscription: Example Streaming. Keep it?");
  expect(buttons).not.toContain("It's done");
  expect(buttons).not.toContain("Not needed");
  expect(within(card).getByRole("link", { name: /Look at the payments/ })).toHaveAttribute(
    "href",
    "/money/plan-spotify",
  );
});

spec(["BRF-010.c"], "in three days and next week are reachable from the keyboard and named", async () => {
  resetTodayMock(only("daycare"));
  render(<TestApp at="/" />);
  await screen.findByRole("heading", { name: "Sign the daycare renewal" });
  const user = userEvent.setup();
  const later = screen.getByRole("button", { name: "Later: Sign the daycare renewal" });
  expect(screen.queryByRole("button", { name: /Next week/ })).toBeNull();
  while (document.activeElement !== later) await user.tab();
  expect(screen.queryByRole("button", { name: /Next week/ })).toBeNull();
  await user.keyboard("{Enter}");
  const tomorrow = screen.getByRole("button", { name: "Tomorrow: Sign the daycare renewal" });
  const three = screen.getByRole("button", { name: "In three days: Sign the daycare renewal" });
  const next = screen.getByRole("button", { name: "Next week: Sign the daycare renewal" });
  await user.tab();
  expect(document.activeElement).toBe(tomorrow);
  await user.tab();
  expect(document.activeElement).toBe(three);
  await user.tab();
  expect(document.activeElement).toBe(next);
  await user.keyboard("{Enter}");
  expect(await screen.findByText("Back next week: sign the daycare renewal.")).toBeInTheDocument();
  expect(screen.queryByRole("heading", { name: "Sign the daycare renewal" })).toBeNull();
});

spec(["BRF-009.b"], "three cards and N more", async () => {
  resetTodayMock(only("dentist", "daycare", "vos", "school", "car"));
  render(<TestApp at="/" />);
  await screen.findByRole("heading", { name: "The dentist bill is due today" });
  expect(screen.getAllByRole("article")).toHaveLength(3);
  await userEvent.setup().click(screen.getByRole("button", { name: "and 2 more" }));
  expect(screen.getAllByRole("article")).toHaveLength(5);
});

spec(["BRF-009.c"], "nothing needs you: said once, and no card", async () => {
  resetTodayMock([]);
  render(<TestApp at="/" />);
  expect(await screen.findByText("Nothing is waiting, and nothing is due this week.")).toBeInTheDocument();
  expect(screen.getByRole("region", { name: "What needs you" })).toBeEmptyDOMElement();
  expect(screen.queryAllByRole("article")).toHaveLength(0);
  expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("All clear.");
});

spec(["BRF-011.a"], "done leaves a stamped line with Undo", async () => {
  resetTodayMock(only("school"));
  render(<TestApp at="/" />);
  const user = userEvent.setup();
  await user.click(await screen.findByRole("button", { name: "I've returned it" }));
  const line = await screen.findByRole("status");
  expect(within(line).getByText("Done")).toBeInTheDocument();
  expect(screen.getByText("That was the last one. Go outside.")).toBeInTheDocument();
  await user.click(within(line).getByRole("button", { name: "Undo" }));
  expect(
    await screen.findByRole("heading", { name: "The school wants the trip form back" }),
  ).toBeInTheDocument();
  expect(screen.queryByRole("status")).toBeNull();
});

spec(
  ["BRF-012.a", "BRF-012.b"],
  "an opened card shows what to copy and opens a draft in the mail app",
  async () => {
    resetTodayMock(only("dentist", "vos"));
    render(<TestApp at="/card/dentist" />);
    const opened = await screen.findByRole("region", { name: "The dentist bill is due today" });
    for (const key of ["Amount", "Account", "Reference"]) {
      expect(within(opened).getByRole("button", { name: `Copy: ${key}` })).toBeInTheDocument();
    }
    expect(within(opened).getByRole("link", { name: /Tandartspraktijk Linde/ })).toBeInTheDocument();
    expect(within(opened).getByRole("button", { name: "I've paid it" })).toBeInTheDocument();
    expect(within(opened).getByRole("button", { name: "Improve this" })).toBeInTheDocument();
    expect(within(opened).getByRole("region", { name: "In short" })).toBeInTheDocument();
    const how = within(opened).getByRole("heading", { name: "How to do it" });
    const related = within(opened).getByRole("region", { name: "Related" });
    expect(within(related).getByRole("link", { name: /Tandartspraktijk Linde/ })).toBeInTheDocument();
    expect(how.compareDocumentPosition(related) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  },
);

test("an opened card with nothing to explain has no empty How to do it", async () => {
  resetTodayMock([fog]);
  render(<TestApp at="/card/fog" />);
  const opened = await screen.findByRole("region", { name: fog.title });
  expect(within(opened).queryByRole("heading", { name: "How to do it" })).toBeNull();
});

spec(["BRF-026.a", "BRF-026.c"], "an opened card has the site's button on its step, once", async () => {
  resetTodayMock(only("daycare"));
  render(<TestApp at="/card/daycare" />);
  const opened = await screen.findByRole("region", { name: "Sign the daycare renewal" });
  const step = within(opened)
    .getByText(/Log in at portal/)
    .closest("li") as HTMLElement;
  const open = within(step).getByRole("link", { name: "Open portal.dekleinebeer.example" });
  expect(open).toHaveAttribute("href", "https://portal.dekleinebeer.example");
  expect(open).toHaveAttribute("target", "_blank");
  expect(within(opened).getAllByRole("link", { name: /^Open portal/ })).toHaveLength(1);
});

spec(["BRF-012.c"], "steps are written for a todo without them", async () => {
  const plain: WorldCard = {
    ...fog,
    id: "news",
    area: "household",
    kind: "task",
    title: "Confirm the newsletter subscription",
    why: "",
    doneLabel: "It's done",
    stamp: "done",
    sources: [{ place: "mail", id: "beer", title: "Please confirm your subscription" }],
  };
  resetTodayMock([plain]);
  render(<TestApp at="/card/news" />);
  const opened = await screen.findByRole("region", { name: "Confirm the newsletter subscription" });
  expect(await within(opened).findByText("Press Confirm in it.")).toBeInTheDocument();
  const how = within(opened).getByRole("heading", { name: "How to do it" });
  const from = within(opened).getByRole("heading", { name: "The mail it came from" });
  expect(how.compareDocumentPosition(from) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
});

spec(["BRF-031.b"], "Not now on a learned rule says nothing is learned", async () => {
  const rule: WorldCard = {
    ...fog,
    id: "rule",
    area: "household",
    kind: "question",
    title: "Shall I always do this for Household from now on?",
    why: "",
    answers: ["Yes", "Not now"],
    stamp: "noted",
  };
  resetTodayMock([rule]);
  const user = userEvent.setup();
  render(<TestApp at="/" />);
  await screen.findByRole("heading", { name: rule.title });
  await user.click(within(cardOf(rule.title)).getByRole("button", { name: "Not now" }));
  expect(await screen.findByText("Not now. I learn nothing from that.")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: /^Undo/ })).toBeInTheDocument();
});

spec(["BRF-023.a"], "a proposal from a mail links to that mail", async () => {
  const away: WorldCard = {
    ...fog,
    id: "away",
    area: "household",
    kind: "question",
    title: "Put the mail “School closed” away?",
    why: "The school is closed on Friday.",
    answers: ["Yes", "No"],
    stamp: "noted",
    goesTo: { place: "mail", id: "beer" },
    sources: [],
  };
  resetTodayMock([away, { ...away, id: "plain", title: "Add the todo?", goesTo: undefined }]);
  render(<TestApp at="/" />);
  const card = await screen.findByRole("heading", { name: away.title });
  const sheet = card.closest("[data-card]") as HTMLElement;
  expect(within(sheet).getByRole("button", { name: "Yes" })).toBeInTheDocument();
  expect(within(sheet).getByRole("link", { name: /Look at the mail/ })).toHaveAttribute(
    "href",
    "/?mail=beer",
  );
  const plain = (await screen.findByRole("heading", { name: "Add the todo?" })).closest(
    "[data-card]",
  ) as HTMLElement;
  expect(within(plain).queryByRole("link", { name: /Look at the mail/ })).toBeNull();
});

spec(["BRF-023.b"], "the mail opens over Today and closes back to it", async () => {
  const away: WorldCard = {
    ...fog,
    id: "away",
    area: "household",
    kind: "question",
    title: "Put the mail “Renewal 2027” away?",
    why: "",
    answers: ["Yes", "No"],
    stamp: "noted",
    goesTo: { place: "mail", id: "beer" },
    sources: [],
  };
  resetTodayMock([away]);
  const user = userEvent.setup();
  render(<TestApp at="/" />);
  const card = (await screen.findByRole("heading", { name: away.title })).closest(
    "[data-card]",
  ) as HTMLElement;
  const look = within(card).getByRole("link", { name: /Look at the mail/ });
  const later = within(card).getByRole("button", { name: /Later/ });
  expect(look.compareDocumentPosition(later) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  await user.click(look);
  expect(await screen.findByRole("region", { name: "Renewal 2027" })).toBeInTheDocument();
  // On Today behind it, and on the mail itself (BRF-025).
  expect(screen.getAllByRole("heading", { name: away.title })).toHaveLength(2);
  await user.click(screen.getByRole("button", { name: /^(Close|Back)$/ }));
  await waitFor(() => expect(screen.queryByRole("region", { name: "Renewal 2027" })).toBeNull());
  expect(screen.getByRole("heading", { name: away.title })).toBeInTheDocument();
});

spec(["BRF-025.e"], "the mail opened from its card and from Mail shows the same question", async () => {
  const away: WorldCard = {
    ...fog,
    id: "away",
    area: "household",
    kind: "question",
    title: "Put the mail “Renewal 2027” away?",
    why: "It is signed.",
    answers: ["Yes", "No"],
    stamp: "noted",
    goesTo: { place: "mail", id: "beer" },
    sources: [],
  };
  const user = userEvent.setup();
  for (const at of ["/?mail=beer", "/mail/beer"]) {
    resetTodayMock([away, ...only("daycare")]);
    const { unmount } = render(<TestApp at={at} />);
    const opened = await screen.findByRole("region", { name: "Renewal 2027" });
    const question = await within(opened).findByRole("region", { name: "A question for you" });
    expect(within(question).getByText(away.title)).toBeInTheDocument();
    expect(within(question).queryByRole("link", { name: /Look at the mail/ })).toBeNull();
    const short = within(opened).getByRole("region", { name: "In short" });
    const todo = within(opened).getByRole("region", { name: "To do" });
    expect(short.compareDocumentPosition(question) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(question.compareDocumentPosition(todo) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    await user.click(within(question).getByRole("button", { name: "Yes" }));
    expect(await within(question).findByRole("status")).toHaveTextContent("Yes");
    await waitFor(() => expect(within(question).queryByText(away.title)).toBeNull());
    await user.click(within(question).getByRole("button", { name: "Undo" }));
    expect(await within(opened).findByText(away.title)).toBeInTheDocument();
    unmount();
  }
});

spec(["BRF-019.a", "MTR-058.a"], "the mail it came from, inside the todo", async () => {
  resetTodayMock(only("daycare"));
  render(<TestApp at="/card/daycare" />);
  const user = userEvent.setup();
  const opened = await screen.findByRole("region", { name: "Sign the daycare renewal" });
  const mail = within(opened).getByRole("region", { name: "The mail it came from" });
  expect(within(mail).getByText(/De Kleine Beer/)).toBeInTheDocument();
  expect(within(mail).getByText("Renewal 2027")).toBeInTheDocument();
  expect(within(mail).getByText("Dear parents,")).toBeInTheDocument();
  expect(within(mail).queryByText(/Kind regards/)).toBeNull();
  expect(opened.querySelector('a[href="/mail/beer"]')).toBeNull();
  expect(within(opened).getByRole("link", { name: /Answer in Proton Mail/ })).toHaveAttribute(
    "href",
    expect.stringMatching(/^https:\/\/mail\.proton\.me\/u\/0\/all-mail#begin=\d+&end=\d+$/),
  );
  expect(within(opened).queryByRole("link", { name: /Answer in your mail app/ })).toBeNull();
  await user.click(within(mail).getByRole("button", { name: "Show the whole mail" }));
  expect(within(mail).getByText(/Kind regards/)).toBeInTheDocument();
});

spec(["BRF-011.d"], "this isn't for me is on a todo that asks for a choice", async () => {
  const streaming: WorldCard = {
    ...fog,
    id: "streaming",
    area: "household",
    kind: "question",
    title: "New subscription: Example Streaming. Keep it?",
    why: "",
    answers: ["Keep it", "I'll cancel it"],
    stamp: "noted",
    sources: [],
  };
  resetTodayMock([streaming]);
  render(<TestApp at="/card/streaming" />);
  const user = userEvent.setup();
  const opened = await screen.findByRole("region", { name: /Example Streaming/ });
  const improve = opened.querySelector("[data-sheet-foot]") as HTMLElement;
  expect(within(improve).queryByRole("button", { name: "Improve this" })).toBeNull();
  expect(within(opened).queryByRole("button", { name: /^Don't make todos like this/ })).toBeNull();
  await user.click(within(improve).getByRole("button", { name: "This isn't for me" }));
  expect(await screen.findByText("Removed. I won't bring this one up again.")).toBeInTheDocument();
});

spec(["BRF-030.a"], "not needed closes a todo from its opened card, with undo", async () => {
  resetTodayMock(only("car"));
  render(<TestApp at="/" />);
  const user = userEvent.setup();
  await screen.findByRole("heading", { name: "Book the car inspection" });
  await user.click(screen.getByRole("button", { name: "Book the car inspection" }));
  const opened = await screen.findByRole("region", { name: "Book the car inspection" });
  await user.click(within(opened).getByRole("button", { name: "Not needed" }));
  expect(await screen.findByText("Not needed: Book the car inspection.")).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Undo" }));
  expect(await screen.findByRole("heading", { name: "Book the car inspection" })).toBeInTheDocument();
});

spec(["BRF-011.e", "BRF-029.b"], "don't make todos like this, inside improve this", async () => {
  resetTodayMock(only("daycare"));
  render(<TestApp at="/card/daycare" />);
  const user = userEvent.setup();
  const opened = await screen.findByRole("region", { name: "Sign the daycare renewal" });
  const improve = opened.querySelector("[data-sheet-foot]") as HTMLElement;
  expect(within(opened).queryByRole("button", { name: "This isn't for me" })).toBeNull();
  expect(within(opened).queryByRole("button", { name: /^Don't make todos like this/ })).toBeNull();
  await user.click(within(improve).getByRole("button", { name: "Improve this" }));
  const change = opened.querySelector("[data-change]") as HTMLElement;
  await user.click(within(change).getByRole("button", { name: /^Don't make todos like this/ }));
  expect(await screen.findByText("Removed. Mail like this gets no todo next time.")).toBeInTheDocument();
});

spec(["BRF-029.a"], "improve this: no more todos from the sender, and back", async () => {
  resetTodayMock(only("daycare"));
  render(<TestApp at="/card/daycare" />);
  const user = userEvent.setup();
  const opened = await screen.findByRole("region", { name: "Sign the daycare renewal" });
  await user.click(within(opened).getByRole("button", { name: "Improve this" }));
  const mute = /^No more todos from this sender/;
  expect(within(opened).getByRole("button", { name: mute })).toHaveTextContent("info@dekleinebeer");
  await user.click(within(opened).getByRole("button", { name: mute }));
  const line = await within(opened).findByText(/No more todos from info@dekleinebeer/);
  expect(within(opened).queryByRole("button", { name: mute })).toBeNull();
  await user.click(
    within(line.closest("[role=status]") as HTMLElement).getByRole("button", { name: "Undo" }),
  );
  expect(await within(opened).findByRole("button", { name: mute })).toBeInTheDocument();
});

spec(["BRF-012.b"], "a draft opens as a new message to its recipient", async () => {
  resetTodayMock(only("vos"));
  render(<TestApp at="/card/vos" />);
  const write = await screen.findByRole("link", { name: "Write it in your mail app" });
  expect(write.getAttribute("href")).toMatch(/^mailto:sanne@example\.com\?subject=/);
  expect(screen.getByRole("button", { name: "Copy: The draft" })).toBeInTheDocument();
});

spec(["BRF-015.b"], "checking a problem again: it stays while it fails, then leaves", async () => {
  resetTodayMock([fog, ...only("daycare")]);
  render(<TestApp at="/" />);
  const user = userEvent.setup();
  await screen.findByRole("heading", { name: fog.title });
  expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Foggy.");
  const card = cardOf(fog.title);
  expect(within(card).queryByRole("button", { name: /Later/ })).toBeNull();
  await user.click(within(card).getByRole("button", { name: "Check again" }));
  expect(await screen.findByText(/It still fails/)).toBeInTheDocument();
  fixProblems();
  await user.click(within(cardOf(fog.title)).getByRole("button", { name: "Check again" }));
  await waitFor(() => expect(screen.queryByRole("heading", { name: fog.title })).toBeNull());
  const line = screen.getByRole("status");
  expect(within(line).getByText("Fixed")).toBeInTheDocument();
  expect(within(line).queryByRole("button", { name: "Undo" })).toBeNull();
});

spec(["LNG-002.e"], "the outlook names a VAT period and a known deadline in the page's words", async () => {
  render(<TestApp at="/" />);
  expect(await screen.findByText(/Decide on renewal for/)).toBeInTheDocument();
  expect(screen.getByText(/for quarter 4 of 2026 on/)).toBeInTheDocument();
  expect(screen.queryByText(/2026-Q4/)).toBeNull();
});

const werf: WorldCard = {
  id: "mailarea:41",
  area: "household",
  kind: "question",
  title: "Invoice December, flex desk",
  why: "The bill for a flex desk in December.",
  due: null,
  detailed: false,
  detailLabel: null,
  doneLabel: null,
  answers: ["Business", "Household"],
  asksArea: "Coworking De Werf",
  stamp: "noted",
  meta: "",
  body: "",
  facts: [],
  steps: [],
  go: null,
  copy: [],
  sources: [],
};

spec(["MTR-034.a"], "which area a mail is for, each answer with its area's colour", async () => {
  resetTodayMock([werf]);
  render(<TestApp at="/" />);
  const card = cardOf(
    await screen.findByRole("heading", { name: /Coworking De Werf/ }).then((h) => h.textContent ?? ""),
  );
  expect(within(card).getByRole("heading").textContent).toBe(
    "Which area is the mail from “Coworking De Werf” for?",
  );
  const business = within(card).getByRole("button", { name: "Business" });
  const household = within(card).getByRole("button", { name: "Household" });
  expect(business.querySelector("[data-area-mark]")?.getAttribute("data-area-mark")).toBe("sky");
  expect(household.querySelector("[data-area-mark]")?.getAttribute("data-area-mark")).toBe("mint");
});

const { asksArea: _, ...plainQuestion } = werf;
const interest: WorldCard = {
  ...plainQuestion,
  id: "interest:bank:1",
  title: "",
  why: "",
  answers: ["Yes", "No"],
  asksInterest: { account: "Euro balance", bank: "Example Bank", amount: 35 },
};

spec(["LED-041.a"], "asks once whether it is interest, and says what a yes does", async () => {
  const user = userEvent.setup();
  resetTodayMock([interest]);
  render(<TestApp at="/" />);
  const title = "Is this interest on your Example Bank account?";
  await screen.findByRole("heading", { name: title });
  const card = cardOf(title);
  expect(card).toHaveTextContent("€0.35 came in on Euro balance without a payment");
  expect(within(card).getByRole("button", { name: "No" })).toBeInTheDocument();
  await user.click(within(card).getByRole("button", { name: "Yes, it's interest" }));
  expect(
    await screen.findByText(/I count the interest on Euro balance as income from now on/),
  ).toBeInTheDocument();
});
