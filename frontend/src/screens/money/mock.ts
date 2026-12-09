import type { Mocks } from "../../app/mocks";
import { world } from "../../world";
import { areaId, eur, inArea } from "../../world/answers";
import type { Endpoints, PaymentRow } from "./contract";

function row(p: (typeof world.payments)[number]): PaymentRow {
  return {
    id: p.id,
    area: areaId(p.area),
    who: p.who,
    day: p.day,
    matched: p.matched,
    amount: eur(p.amount),
    on_today: p.card !== null,
  };
}

export const mock: Mocks<Endpoints> = {
  "money.home": ({ query }) => {
    const business = query?.area === undefined || query.area === null || query.area === areaId("business");
    const accounts = world.accounts.filter((a) => inArea(a.area, query?.area));
    return {
      sentences: [
        { kind: "to_pay", amount: eur(8640), due: world.today, change: null },
        { kind: "owed", amount: eur(181500), due: null, change: null },
        ...(business ? [{ kind: "vat" as const, amount: eur(128400), due: "2027-01-31", change: null }] : []),
        {
          kind: "worth",
          amount: eur(accounts.reduce((sum, a) => sum + a.balance, 0)),
          due: null,
          change: eur(112000),
        },
      ],
      accounts: accounts.map((a) => ({
        id: a.id,
        area: areaId(a.area),
        name: a.name,
        number: `…${a.last4}`,
        balance: eur(a.balance),
      })),
      rows: world.payments
        .filter((p) => inArea(p.area, query?.area))
        .filter((p) => !query?.account || p.account === query.account)
        .map(row),
    };
  },
  "money.get": ({ params }) => {
    const p = world.payments.find((x) => x.id === params.payment) ?? world.payments[0];
    if (!p) throw new Error("the world has no payments");
    return {
      row: row(p),
      state: p.state,
      bank: [{ key: "Description", value: p.says }],
      paper: p.paper ? { place: "papers", id: p.paper, title: p.matched ?? p.paper } : null,
      where: { where: p.where, why: p.why },
    };
  },
};
