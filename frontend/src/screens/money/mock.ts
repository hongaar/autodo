import type { Mocks } from "../../app/mocks";
import { world } from "../../world";
import { areaId, eur, inArea } from "../../world/answers";
import { worldCard } from "../today/mock";
import type { Behind, Endpoints, PaymentRow, Payments, Sentence } from "./contract";

type WorldPayment = (typeof world.payments)[number];

/** The world's "no paper" is "no paper needed" in a household and "no paper yet" in the business. */
function state(p: WorldPayment): PaymentRow["state"] {
  if (p.state !== "no_paper") return p.state;
  return p.area === "business" ? "no_paper_yet" : "no_paper_needed";
}

function row(p: WorldPayment): PaymentRow {
  return {
    id: p.id,
    account: p.account,
    area: areaId(p.area),
    who: p.who,
    day: p.day,
    matched: p.matched,
    amount: eur(p.amount),
    state: state(p),
    on_today: p.card !== null,
  };
}

const PAGE = 50;

function payments(area: number | null | undefined, account: string | null | undefined, offset = 0): Payments {
  const found = world.payments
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
    const p = world.payments.find((x) => x.id === params.payment) ?? world.payments[0];
    if (!p) throw new Error("the world has no payments");
    const account = world.accounts.find((a) => a.id === p.account);
    const found = p.paper ? world.papers.find((x) => x.id === p.paper) : undefined;
    return {
      row: row(p),
      bank: { description: p.says, counterparty: p.who, booked: p.day, account: account?.last4 ?? "" },
      papers: found ? [{ paper: { place: "papers", id: found.id, title: found.title }, how: "unique" }] : [],
      folder: found ? `${found.folder} / ${found.sub}` : null,
      asks: p.card ? [worldCard(p.card)].filter((c) => c !== null) : [],
    };
  },
};
