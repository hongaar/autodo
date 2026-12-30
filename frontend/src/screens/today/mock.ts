import { fact, type Mocks } from "../../app/mocks";
import { type WorldCard, world } from "../../world";
import { areaId, eur, inArea } from "../../world/answers";
import { eventsOn } from "../calendar/mock";
import type { Card, CardDetail, Endpoints, FromMail, Today, Update } from "./contract";

/** What was pressed in the mock: cards that left Today, until they are undone. */
const state = {
  gone: new Set<string>(),
  failing: true,
  cards: undefined as WorldCard[] | undefined,
  update: null as Update | null,
  putAway: false,
};

/** The update was asked for tonight, or taken back (REL-026): the notice goes and comes with it. */
export function updateAsked(on: boolean): void {
  if (state.update) state.update = { ...state.update, wanted: on };
}

/** Start again from the world; component tests may give their own cards, and a newer version. */
export function resetTodayMock(cards?: WorldCard[], update: Update | null = null): void {
  state.update = update;
  state.putAway = false;
  state.gone.clear();
  state.failing = true;
  state.cards = cards;
}

function cards(): WorldCard[] {
  return state.cards ?? world.cards;
}

/** What a question is about: whose mail an area is for, or what came into an account (LED-041). */
function asksOf(c: WorldCard): Card["asks"] {
  if (c.asksArea) return { kind: "area", one: c.asksArea, other: "", amount: null };
  if (!c.asksInterest) return null;
  const { account, bank, amount } = c.asksInterest;
  return { kind: "interest", one: account, other: bank, amount: { minor: amount, currency: "EUR" } };
}

function card(c: WorldCard): Card {
  const problem = c.kind === "failure";
  return {
    id: c.id,
    area: areaId(c.area),
    kind: c.kind === "question" ? "question" : "do",
    problem,
    title: c.title,
    why: c.why || null,
    due: c.due,
    since: null,
    open_label: c.detailLabel,
    done_label: c.doneLabel,
    answers: c.answers.map((label) => ({
      id: c.asksArea
        ? String(world.areas.find((a) => a.name === label)?.id)
        : label.toLowerCase().replaceAll(" ", "_"),
      label: c.asksInterest ? null : label,
    })),
    stamp: c.stamp,
    can_later: !problem,
    can_drop: !problem,
    can_skip: c.kind === "task" && !c.goesTo,
    goes_to: c.goesTo ?? null,
    fix: problem ? "connections" : null,
    cause: null,
    proposal: null,
    asks: asksOf(c),
    later: c.later ?? null,
  };
}

/** The address of the mail a card was made from, for "No more todos from" (BRF-029). */
function senderOf(c: WorldCard): string | null {
  return world.mail.find((m) => m.card === c.id)?.address ?? null;
}

function weather(list: Card[], today: string): Pick<Today, "weather" | "without_fog"> {
  const rest = list.filter((c) => !c.problem);
  const tomorrow = new Date(`${today}T12:00:00Z`);
  tomorrow.setUTCDate(tomorrow.getUTCDate() + 1);
  const next = tomorrow.toISOString().slice(0, 10);
  const plain: Today["weather"] = rest.some((c) => c.due !== null && c.due <= today)
    ? "rain"
    : rest.length >= 3 || rest.some((c) => c.due === next)
      ? "cloudy"
      : rest.length > 0
        ? "mostly_clear"
        : "clear";
  return rest.length < list.length
    ? { weather: "fog", without_fog: plain }
    : { weather: plain, without_fog: null };
}

function today(area: number | null | undefined): Today {
  const shown = cards()
    .filter((c) => !state.gone.has(c.id) && !c.later && (c.kind === "failure" || inArea(c.area, area)))
    .map(card)
    .sort(
      (a, b) => Number(b.problem) - Number(a.problem) || (a.due ?? "9999").localeCompare(b.due ?? "9999"),
    );
  return {
    today: world.today,
    ...weather(shown, world.today),
    cards: shown,
    events: eventsOn(world.today, area),
    outlook: [
      {
        day: "2026-12-10",
        kind: "event",
        title: "Call with Studio Vos",
        what: null,
        key: null,
        area: areaId("business"),
        vat: null,
        link: null,
        event: "vos",
      },
      {
        day: "2026-12-15",
        kind: "deadline",
        title: "Family car",
        what: "Inspection due",
        key: null,
        area: areaId("household"),
        vat: null,
        link: null,
        event: null,
      },
      {
        day: "2027-01-01",
        kind: "deadline",
        title: "De Kleine Beer",
        what: "Renewal",
        key: "contract.end_date",
        area: areaId("household"),
        vat: null,
        link: null,
        event: null,
      },
      {
        day: "2027-01-31",
        kind: "vat",
        title: "Business",
        what: "2026-Q4",
        key: null,
        area: areaId("business"),
        vat: eur(21000),
        link: null,
        event: null,
      },
    ],
    outlook_more: 0,
    put_away: { mail: 19, papers: 4, money: 6, noise: 14 },
    update: state.putAway || state.update?.wanted ? null : state.update,
  };
}

function find(id: string): WorldCard {
  const found = cards().find((x) => x.id === id);
  if (!found) throw new Error(`the world has no card ${id}`);
  return found;
}

function leave(id: string, area: number | null | undefined) {
  state.gone.add(id);
  return { today: today(area), done: true };
}

/** The mail a card follows up, from the world's mail (BRF-019). */
function fromMail(c: WorldCard): FromMail | null {
  const source = c.sources.find((s) => s.place === "mail");
  const m = source && world.mail.find((x) => x.id === source.id);
  if (!m) return null;
  return {
    id: m.id,
    sender: m.from,
    address: m.address,
    at: m.at,
    subject: m.subject,
    body: m.body.map((text) => ({ kind: "paragraph" as const, runs: [{ text, href: null }], label: "" })),
    webmail: {
      name: "Proton Mail",
      url: `https://mail.proton.me/u/0/all-mail#begin=${Date.parse(m.at) / 1000 - 1}&end=${Date.parse(m.at) / 1000 + 1}`,
    },
  };
}

/** A card of the world as the Today API sends it, for another screen's mock (MTR-030.a). */
export function worldCard(id: string): Card | null {
  const c = cards().find((x) => x.id === id);
  return c && !state.gone.has(c.id) ? card(c) : null;
}

/** The question cards that ask about an item, for its sheet (BRF-025). */
export function worldQuestions(place: string, id: string): Card[] {
  return cards()
    .filter((c) => c.kind === "question" && !state.gone.has(c.id))
    .filter((c) => [c.goesTo, ...c.sources].some((s) => s?.place === place && s.id === id))
    .map(card);
}

/** A step, with a button to the site it names, as the server finds it in the mail (TDO-015). */
function step(text: string): CardDetail["steps"][number] {
  const site = /(?:[a-z]+\.)+example\b/.exec(text)?.[0];
  return {
    text,
    actions: site ? [{ kind: "open", value: `https://${site}`, label: site, came_from: null }] : [],
  };
}

function detail(c: WorldCard): CardDetail {
  const draft = c.copy.find(([key]) => key === "Draft");
  const mail = fromMail(c);
  const sender = c.kind === "task" ? senderOf(c) : null;
  return {
    card: card(c),
    body: c.body,
    facts: c.facts.map(([key, value]) => fact(key, value)),
    steps: c.steps.map(step),
    go: c.go ? { url: c.go, label: null } : null,
    copy_values: c.copy.filter(([key]) => key !== "Draft").map(([key, value]) => ({ key, value })),
    draft: draft ? { to: c.draftTo ?? null, subject: c.title, body: draft[1] } : null,
    sources: c.sources.filter((s) => !(mail && s.place === "mail" && s.id === mail.id)),
    mail,
    writes_how: c.kind === "task" && c.steps.length === 0,
    choices: sender ? { sender } : null,
  };
}

export const mock: Mocks<Endpoints> = {
  "today.get": ({ query }) => today(query?.area),
  "today.card": ({ params }) => detail(find(String(params.card))),
  "today.how": ({ params }) => {
    const c = find(String(params.card));
    const steps = c.steps.length > 0 ? c.steps : ["Open the mail from the shop.", "Press Confirm in it."];
    return { detail: { ...detail(c), steps: steps.map(step), writes_how: false }, written: true };
  },
  "today.update": ({ body }) => {
    state.putAway = !body.show;
    return { ok: true };
  },
  "today.change": () => ({ undo: { what: "forget", value: "1" } }),
  "today.done": ({ params, query }) => {
    const c = find(String(params.card));
    if (c.kind === "failure" && state.failing) return { today: today(query?.area), done: false };
    return leave(c.id, query?.area);
  },
  "today.answer": ({ params, query }) => leave(String(params.card), query?.area),
  "today.later": ({ params, query }) => leave(String(params.card), query?.area),
  "today.not_needed": ({ params, query }) => leave(String(params.card), query?.area),
  "today.not_for_me": ({ params, query }) => leave(String(params.card), query?.area),
  "today.undo": ({ params, query }) => {
    state.gone.delete(String(params.card));
    return { today: today(query?.area), done: true };
  },
};

/** The mailbox accepts again: the next check of a problem card succeeds. */
export function fixProblems(): void {
  state.failing = false;
}
