import type { Mocks } from "../../app/mocks";
import { world } from "../../world";
import { areaId, eur, inArea } from "../../world/answers";
import { worldCard } from "../today/mock";
import type { Behind, Choice, Endpoints, Maybe, PaymentRow, Payments, Sentence } from "./contract";

type WorldPayment = (typeof world.payments)[number];

/**
 * A payment whose paper autodo is not sure of, so Confirm, Not this and Link a paper can be tried in the
 * gallery and the tests without a backend (LED-025, LED-026). It lives in the mock only: the shared world
 * stays as it is.
 */
const ZIENS: WorldPayment = {
  id: "ziens",
  area: "household",
  account: "cur",
  who: "Optiek Ziens",
  day: "2026-12-06",
  amount: -6100,
  state: "needs_you",
  matched: null,
  says: "Payment 3391",
  paper: null,
  card: null,
  where: "Household",
  why: "One paper has the same amount and a date close by.",
};
const ZIENS_PAPER: Maybe = {
  link: 901,
  paper: { place: "papers", id: "ziens-3391", title: "Optiek Ziens, invoice 3391" },
  day: "2026-12-01",
  amount: eur(6100),
  area: areaId("household"),
};

/** What the presses did to the mock: the proposals confirmed or turned down, and the paper each payment is linked to. */
const pressed: { gone: Set<number>; linked: Map<string, string>; confirmed: Set<number> } = {
  gone: new Set(),
  linked: new Map(),
  confirmed: new Set(),
};

/** The world's payments, and Optiek Ziens while its account is in the world. */
function all(): WorldPayment[] {
  const here = world.accounts.some((a) => a.id === ZIENS.account);
  return here ? [...world.payments, ZIENS] : world.payments;
}

function maybeOf(p: WorldPayment): Maybe[] {
  if (p.id !== ZIENS.id || pressed.linked.has(p.id)) return [];
  return [ZIENS_PAPER].filter((m) => !pressed.gone.has(m.link) && !pressed.confirmed.has(m.link));
}

function choicesOf(p: WorldPayment, narrow = ""): Choice[] {
  if (p.paper || pressed.linked.has(p.id)) return [];
  const papers: Choice[] = [
    {
      paper: ZIENS_PAPER.paper,
      day: ZIENS_PAPER.day,
      amount: ZIENS_PAPER.amount,
      area: ZIENS_PAPER.area,
      same_amount: false,
    },
    {
      paper: { place: "papers" as const, id: "linde", title: "Tandartspraktijk Linde, bill 2026-1187" },
      day: "2026-11-12",
      amount: eur(8640),
      area: areaId("household"),
      same_amount: false,
    },
  ].filter((c) => !maybeOf(p).some((m) => m.paper.id === c.paper.id));
  const found = papers
    .map((c) => ({ ...c, same_amount: c.amount?.minor === Math.abs(p.amount) }))
    .filter((c) => c.paper.title.toLowerCase().includes(narrow.toLowerCase()));
  return found.sort((a, b) => Number(b.same_amount) - Number(a.same_amount));
}

function paperTitle(id: string): string | null {
  if (id === ZIENS_PAPER.paper.id) return ZIENS_PAPER.paper.title;
  return world.papers.find((x) => x.id === id)?.title ?? null;
}

/** The world's "no paper" is "no paper needed" in a household and "no paper yet" in the business. */
function state(p: WorldPayment): PaymentRow["state"] {
  if (p.state !== "no_paper") return p.state;
  return p.area === "business" ? "no_paper_yet" : "no_paper_needed";
}

function row(p: WorldPayment): PaymentRow {
  const linked = pressed.linked.get(p.id);
  const maybe = maybeOf(p);
  return {
    id: p.id,
    account: p.account,
    area: areaId(p.area),
    who: p.who,
    day: p.day,
    matched: linked ? paperTitle(linked) : p.matched,
    amount: eur(p.amount),
    state: linked ? "matched" : p.id === ZIENS.id && maybe.length === 0 ? "no_paper_needed" : state(p),
    on_today: p.card !== null || maybe.length > 0,
    maybe,
  };
}

const PAGE = 50;

function payments(area: number | null | undefined, account: string | null | undefined, offset = 0): Payments {
  const found = all()
    .filter((p) => p.area === null || inArea(p.area, area))
    .filter((p) => !account || p.account === account)
    .sort((a, b) => b.day.localeCompare(a.day));
  const more = Math.max(found.length - offset - PAGE, 0);
  return { rows: found.slice(offset, offset + PAGE).map(row), more, next: more ? offset + PAGE : null };
}

function paper(id: string, minor: number): Behind {
  const found = world.papers.find((p) => p.id === id);
  return {
    text: found?.title ?? id,
    amount: eur(minor),
    link: found ? { place: "papers", id, title: found.title } : null,
    account: null,
  };
}

export const mock: Mocks<Endpoints> = {
  "money.home": ({ query }) => {
    const area = query?.area;
    const business = area === undefined || area === null || area === areaId("business");
    const accounts = world.accounts.filter((a) => inArea(a.area, area));
    const worth = accounts.reduce((sum, a) => sum + a.balance, 0);
    const sentences: Sentence[] = [
      { kind: "to_pay", amount: eur(8640), due: null, change: null, behind: [paper("linde", 8640)] },
    ];
    if (business) {
      sentences.push(
        {
          kind: "owed",
          amount: eur(242000),
          due: null,
          change: null,
          behind: [
            { text: "Invoice 2026-031 to Studio Vos", amount: eur(242000), link: null, account: null },
          ],
        },
        {
          kind: "vat",
          amount: eur(61874),
          due: "2027-01-31",
          change: null,
          behind: [
            { text: "VAT due: the VAT of 1a to 4b", amount: eur(63000), link: null, account: null },
            {
              text: "Input VAT: VAT you paid on purchases and may deduct",
              amount: eur(-1126),
              link: null,
              account: null,
            },
          ],
        },
      );
    }
    sentences.push({
      kind: "worth",
      amount: eur(worth),
      due: null,
      change: eur(112000),
      behind: accounts.map((a) => ({ text: a.last4, amount: eur(a.balance), link: null, account: a.id })),
    });
    return {
      sentences,
      accounts: accounts.map((a) => ({
        id: a.id,
        kind: "bank" as const,
        area: areaId(a.area),
        name: null,
        number: a.last4,
        balance: eur(a.balance),
        on: world.today,
      })),
      payments: payments(area, null),
    };
  },
  "money.payments": ({ query }) => payments(query?.area, query?.account, query?.offset ?? 0),
  "money.get": ({ params }) => {
    const p = all().find((x) => x.id === params.payment) ?? world.payments[0];
    if (!p) throw new Error("the world has no payments");
    const account = world.accounts.find((a) => a.id === p.account);
    const found = p.paper ? world.papers.find((x) => x.id === p.paper) : undefined;
    const linked = found ? null : (pressed.linked.get(p.id) ?? null);
    const linkedTitle = linked ? paperTitle(linked) : null;
    return {
      row: row(p),
      bank: { description: p.says, counterparty: p.who, booked: p.day, account: account?.last4 ?? "" },
      papers: found
        ? [{ paper: { place: "papers", id: found.id, title: found.title }, how: "unique" }]
        : linked && linkedTitle
          ? [{ paper: { place: "papers", id: linked, title: linkedTitle }, how: "by_hand" }]
          : [],
      folder: found ? `${found.folder} / ${found.sub}` : null,
      asks: p.card ? [worldCard(p.card)].filter((c) => c !== null) : [],
      choices: found || linked ? [] : choicesOf(p),
    };
  },
  "money.choices": ({ params, query }) => {
    const p = all().find((x) => x.id === params.payment);
    return { choices: p ? choicesOf(p, query?.narrow ?? "") : [] };
  },
  "money.confirm": ({ params }) => {
    pressed.confirmed.add(Number(params.link));
    pressed.linked.set(ZIENS.id, ZIENS_PAPER.paper.id);
    return { undo: `confirm:${params.link}` };
  },
  "money.dismiss": ({ params }) => {
    pressed.gone.add(Number(params.link));
    return { undo: `dismiss:${params.link}` };
  },
  "money.link": ({ params, body }) => {
    pressed.linked.set(String(params.payment), String(body.paper));
    return { undo: `link:${params.payment}` };
  },
  "money.undo": ({ body }) => {
    const [kind, key = ""] = body.undo.split(":");
    if (kind === "confirm") {
      pressed.confirmed.delete(Number(key));
      pressed.linked.delete(ZIENS.id);
    }
    if (kind === "dismiss") pressed.gone.delete(Number(key));
    if (kind === "link") pressed.linked.delete(key);
    return { ok: true as const };
  },
};
