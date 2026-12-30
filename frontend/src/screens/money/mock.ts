import type { Mocks } from "../../app/mocks";
import { world } from "../../world";
import { areaId, eur, inArea } from "../../world/answers";
import type { Card } from "../today/contract";
import { worldCard } from "../today/mock";
import type {
  Account,
  Before,
  Behind,
  CategoryRef,
  Choice,
  Endpoints,
  Maybe,
  PayeeRef,
  PaymentRow,
  Payments,
  Plan,
  PlanDetail,
  Sentence,
  Spent,
  SpentLine,
} from "./contract";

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
  category: "health",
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

// ── categories and limits (CAT-001, BUD-001, BUD-002) ───────────────────────
const FIXED: [string, string][] = [
  ["housing", "Housing"],
  ["energy", "Energy and water"],
  ["phone", "Phone and internet"],
  ["groceries", "Groceries"],
  ["eating_out", "Eating out"],
  ["transport", "Transport"],
  ["insurance", "Insurance"],
  ["health", "Health"],
  ["children", "Children"],
  ["shopping", "Shopping"],
  ["leisure", "Leisure"],
  ["taxes", "Taxes"],
  ["gifts", "Gifts and giving"],
  ["office", "Office and supplies"],
  ["software", "Software and services"],
  ["other", "Other"],
];
const APART: [string, string][] = [
  ["income", "Income"],
  ["own", "Between your accounts"],
];

/** What was pressed in the mock: categories added, payments moved (by who) and the limits set. */
const sorted: { added: CategoryRef[]; moved: Map<string, number>; limits: Map<string, number> } = {
  added: [],
  moved: new Map(),
  limits: new Map(),
};

function categories(): CategoryRef[] {
  const fixed = [...FIXED, ...APART].map(([key, name], i) => ({
    id: i + 1,
    key,
    name,
    fixed: true,
    new: false,
    spending: !APART.some(([k]) => k === key),
  }));
  return [...fixed, ...sorted.added];
}

function categoryOf(p: WorldPayment): CategoryRef | null {
  const moved = sorted.moved.get(p.who);
  const list = categories();
  if (moved !== undefined) return list.find((c) => c.id === moved) ?? null;
  return list.find((c) => c.key === p.category) ?? null;
}

function limitKey(area: number, category: number): string {
  return `${area}:${category}`;
}

function limitOf(area: number, category: number): number | undefined {
  const set = sorted.limits.get(limitKey(area, category));
  if (set !== undefined) return set || undefined;
  const key = categories().find((c) => c.id === category)?.key;
  return world.limits.find((l) => areaId(l.area) === area && l.category === key)?.amount;
}

/** What went out this month in the areas in view, by category, largest first (BUD-001). */
function spentIn(area: number | null | undefined): Spent | null {
  const month = world.today.slice(0, 7);
  const out = all().filter(
    (p) => p.amount < 0 && p.day.startsWith(month) && (p.area === null || inArea(p.area, area)),
  );
  const lines = new Map<string, SpentLine>();
  for (const p of out) {
    const c = categoryOf(p);
    if (c && !c.spending) continue;
    const key = c?.key ?? "";
    const line = lines.get(key) ?? { category: c, amount: eur(0), usual: null, left: null, areas: [] };
    line.amount = eur(line.amount.minor - p.amount);
    const a = p.area ? areaId(p.area) : null;
    if (a !== null && !line.areas.includes(a)) line.areas.push(a);
    lines.set(key, line);
  }
  const found = [...lines.values()];
  for (const line of found) {
    const c = line.category;
    if (!c) continue;
    for (const a of line.areas) {
      const limit = limitOf(a, c.id);
      if (limit === undefined) continue;
      const here = out
        .filter((p) => p.area && areaId(p.area) === a && categoryOf(p)?.id === c.id)
        .reduce((sum, p) => sum - p.amount, 0);
      line.left = { limit: eur(limit), left: eur(limit - here), area: a };
    }
  }
  if (found.length === 0) return null;
  found.sort((x, y) => y.amount.minor - x.amount.minor);
  return { amount: eur(found.reduce((sum, l) => sum + l.amount.minor, 0)), lines: found, other: [] };
}

/** The world's "no paper" is "no paper needed" in a household and "no paper yet" in the business. */
function state(p: WorldPayment): PaymentRow["state"] {
  if (p.state !== "no_paper") return p.state;
  return p.area === "business" ? "no_paper_yet" : "no_paper_needed";
}

function row(p: WorldPayment): PaymentRow {
  const plan = planFor(p);
  const linked = pressed.linked.get(p.id);
  const maybe = maybeOf(p);
  return {
    id: p.id,
    account: p.account,
    area: areaId(p.area),
    who: (plan && plans.names.get(plan.id)) ?? p.who,
    day: p.day,
    matched: linked ? paperTitle(linked) : p.matched,
    amount: eur(p.amount),
    state: linked ? "matched" : p.id === ZIENS.id && maybe.length === 0 ? "no_paper_needed" : state(p),
    on_today: p.card !== null || maybe.length > 0,
    maybe,
    every: plan?.every ?? null,
    category: categoryOf(p),
    interest: null,
  };
}

// ── what comes back (SUB-008, SUB-009) ──────────────────────────────────────
type WorldPlan = (typeof world.subscriptions)[number];

/** The answers given in the mock: plans left out, the dates set and the contracts changed. */
const plans: {
  gone: Map<string, string>;
  dates: Map<string, { renews: string | null; cancel: string | null }>;
  terms: Map<string, { fixed: string | null; notice: string | null; device: string | null }>;
  names: Map<string, string>;
} = {
  gone: new Map(),
  dates: new Map(),
  terms: new Map(),
  names: new Map(),
};

/** The subscription a payment is one of, by the name it is paid to (SUB-008). */
function planFor(p: WorldPayment): WorldPlan | undefined {
  return p.amount < 0
    ? world.subscriptions.find((x) => x.who === p.who && x.account === p.account && !plans.gone.has(x.id))
    : undefined;
}

/** The payments of its area with the same other side, going the same way (LED-032). */
function beforeOf(p: WorldPayment): Before | null {
  if (p.category === "own") return null;
  const same = all().filter((x) => x.who === p.who && x.area === p.area && x.amount < 0 === p.amount < 0);
  const month = same.filter((x) => x.day.slice(0, 7) === p.day.slice(0, 7));
  const [last] = same.filter((x) => x.day < p.day).sort((a, b) => b.day.localeCompare(a.day));
  return {
    count: month.length,
    amount: eur(month.reduce((sum, x) => sum + x.amount, 0)),
    day: last?.day ?? null,
    last: last ? eur(last.amount) : null,
  };
}

/** A plan's contract with what was changed here, or `null` without one (SUB-011, SUB-016). */
function termsOf(p: WorldPlan) {
  if (!p.contract) return null;
  const changed = plans.terms.get(p.id);
  return {
    kind: p.contract.kind,
    fixed: changed ? changed.fixed : p.contract.fixedUntil,
    notice: changed ? changed.notice : p.contract.notice,
    after: p.contract.after,
    device: changed ? changed.device : p.contract.device,
    from: "user" as const,
  };
}

const MONTHS = { month: 1, quarter: 3, year: 12 } as const;

function areaOfPlan(p: WorldPlan) {
  return world.accounts.find((a) => a.id === p.account)?.area ?? "household";
}

function last(p: WorldPlan): [string, number] {
  return p.paid.at(-1) ?? ["", 0];
}

function datesOf(p: WorldPlan) {
  return plans.dates.get(p.id) ?? { renews: p.renews, cancel: p.cancel };
}

function nextDay(day: string, months: number): string {
  const d = new Date(`${day}T00:00:00Z`);
  d.setUTCMonth(d.getUTCMonth() + months);
  return d.toISOString().slice(0, 10);
}

function wentUp(p: WorldPlan): number | null {
  const before = p.paid.at(-2)?.[1];
  const now = last(p)[1];
  return before !== undefined && now * 100 > before * 105 ? before : null;
}

function planRow(p: WorldPlan): Plan {
  const [day, amount] = last(p);
  const dates = datesOf(p);
  const terms = termsOf(p);
  const tag = p.isNew
    ? "new"
    : wentUp(p) !== null
      ? "went_up"
      : p.every !== "month" && dates.cancel
        ? "cancel_by"
        : terms?.fixed
          ? terms.fixed >= world.today
            ? "fixed_until"
            : "runs_on"
          : null;
  return {
    id: p.id,
    area: areaId(areaOfPlan(p)),
    who: plans.names.get(p.id) ?? p.who,
    what: p.about.join(", ") || null,
    kind: terms?.kind ?? null,
    every: p.every,
    next: nextDay(day, MONTHS[p.every]),
    amount: eur(amount),
    tag,
    cancel_by: dates.cancel,
    fixed_until: terms?.fixed ?? null,
  };
}

function planNext(p: WorldPayment): string | null {
  const plan = planFor(p);
  return plan ? planRow(plan).next : null;
}

function perMonth(p: WorldPlan): number {
  const months = MONTHS[p.every];
  return Math.floor((last(p)[1] + Math.floor(months / 2)) / months);
}

function plansIn(area: number | null | undefined): WorldPlan[] {
  return world.subscriptions
    .filter((p) => inArea(areaOfPlan(p), area) && !plans.gone.has(p.id))
    .sort((a, b) => perMonth(b) - perMonth(a));
}

/** The question a rise asks on Today, as its card (SUB-006). */
function riseCard(p: WorldPlan): Card | null {
  const before = wentUp(p);
  if (before === null) return null;
  const amount = (minor: number) => `€ ${(minor / 100).toFixed(2).replace(".", ",")}`;
  return {
    id: `question:${p.id}`,
    area: areaId(areaOfPlan(p)),
    kind: "question",
    problem: false,
    title: `${p.who} went up from ${amount(before)} to ${amount(last(p)[1])} a ${p.every}. Keep it?`,
    why: null,
    due: null,
    since: null,
    open_label: null,
    done_label: null,
    answers: [
      { id: "Keep it", label: "Keep it" },
      { id: "I'll cancel it", label: "I'll cancel it" },
    ],
    stamp: "noted",
    can_later: true,
    can_drop: true,
    can_skip: false,
    goes_to: null,
    fix: null,
    cause: null,
    proposal: null,
    asks: null,
    later: null,
  };
}

function planDetail(p: WorldPlan): PlanDetail {
  const dates = datesOf(p);
  const before = wentUp(p);
  const account = world.accounts.find((a) => a.id === p.account);
  const paid = [...p.paid].reverse().slice(0, 4);
  const from = plans.dates.has(p.id) ? "user" : null;
  const ask = riseCard(p);
  const terms = termsOf(p);
  return {
    row: planRow(p),
    name: p.who,
    since: p.paid[0]?.[0] ?? world.today,
    account: account?.last4 ?? "",
    account_name: account ? calledOf(account) : null,
    previous: before === null ? null : eur(before),
    asks: ask ? [ask] : [],
    dates: {
      renews_on: dates.renews,
      renews_from: dates.renews ? (from ?? "user") : null,
      cancel_by: dates.cancel,
      cancel_from: dates.cancel ? (from ?? "user") : null,
      todo: p.every !== "month" && Boolean(dates.renews || dates.cancel),
    },
    contract: terms && {
      kind: terms.kind,
      fixed_until: terms.fixed,
      fixed_from: terms.fixed ? terms.from : null,
      notice: terms.notice,
      after_term: terms.after,
      device_paid_off: terms.device,
      compare_on: terms.fixed && terms.fixed >= world.today ? terms.fixed : null,
      paid_off_todo: Boolean(terms.device && terms.device >= world.today),
    },
    about: p.about.map((name) => ({ id: name, name })),
    payments: paid.map(([day, amount], i) => {
      const older = paid[i + 1]?.[1];
      return {
        id: `${p.id}-${day}`,
        day,
        amount: eur(-amount),
        up: older !== undefined && amount * 100 > older * 105,
      };
    }),
    papers: [],
  };
}

function planOf(id: string | number): WorldPlan {
  const found = world.subscriptions.find((p) => p.id === String(id));
  if (!found) throw new Error(`the world has no subscription ${id}`);
  return found;
}

// ── the accounts (LED-033, LED-036, NW-011 to NW-013) ────────────────────────
interface Hand {
  id: string;
  area: number | null;
  name: string;
  kind: "savings" | "investments";
  /** Every value given, the latest last. */
  values: { minor: number; on: string }[];
  put: { minor: number; on: string } | null;
  payees: PayeeRef[];
}
interface FromBalance {
  /** What no payment explains, in cents, and whether it asks what that is. */
  off: { amount: number; since: string; asks: boolean } | null;
  way: Account["interest_in"];
  interest: number;
}
const NOTHING: FromBalance = { off: null, way: null, interest: 0 };
interface Known {
  name: string | null;
  kind: NonNullable<Account["account_kind"]>;
  earlier: number;
}

/** What was pressed in the mock: the accounts by hand, and what was said of the others. */
const accountsSaid: {
  hand: Hand[];
  known: Map<string, Known>;
  /** What the bank's balance says that no payment does (LED-038 to LED-040). */
  balance: Map<string, FromBalance>;
  undo: Map<string, () => void>;
  serial: number;
} = {
  hand: world.handAccounts.map((h) => ({
    id: h.id,
    area: areaId(h.area),
    name: h.name,
    kind: h.kind,
    values: [{ minor: h.value, on: h.on }],
    put: { minor: h.put, on: h.on },
    payees: [{ key: `name:${h.payee.toLowerCase()}`, name: h.payee }],
  })),
  known: new Map(),
  balance: new Map(),
  undo: new Map(),
  serial: 0,
};

/** An account whose bank's balance has more or less than its payments, or interest in it. */
export function balanceSays(account: string, said: Partial<FromBalance>): void {
  accountsSaid.balance.set(account, { ...NOTHING, ...said });
}

export function resetBalances(): void {
  accountsSaid.balance.clear();
}

function balanceOf(account: string): FromBalance {
  return accountsSaid.balance.get(account) ?? NOTHING;
}

/** This month's interest of an account as its one line (LED-039). */
function interestRow(a: WorldBank): PaymentRow {
  return {
    id: `interest:${a.id}:${world.today.slice(0, 7)}`,
    account: a.id,
    area: areaId(a.area),
    who: null,
    day: world.today,
    matched: null,
    amount: eur(balanceOf(a.id).interest),
    state: "no_paper_needed",
    on_today: false,
    maybe: [],
    every: null,
    category: categories().find((c) => c.key === "income") ?? null,
    interest: "growing",
  };
}

type WorldBank = (typeof world.accounts)[number];

function knownOf(a: WorldBank): Known {
  const kept = { name: a.kind === "everyday" ? null : a.name, kind: a.kind, earlier: 0 };
  return accountsSaid.known.get(a.id) ?? kept;
}

function calledOf(a: WorldBank): string | null {
  return knownOf(a).name;
}

/** What the payees of an account by hand were paid after a day. */
function movedAfter(h: Hand, on: string): number {
  return -all()
    .filter((p) => p.day > on && h.payees.some((x) => x.name === p.who))
    .reduce((sum, p) => sum + p.amount, 0);
}

function goesTo(account: string, p: WorldPayment): boolean {
  return accountsSaid.hand.some((h) => h.id === account && h.payees.some((x) => x.name === p.who));
}

function bankAccount(a: WorldBank): Account {
  const { name, kind, earlier } = knownOf(a);
  const mine = all().filter((p) => p.account === a.id);
  const sum = (own: boolean) =>
    mine.filter((p) => (p.category === "own") === own).reduce((n, p) => n + p.amount, 0);
  const put = kind === "investments" ? earlier + sum(true) : null;
  // One account comes from a bank connection, the others from statement files (LED-030).
  const fetched = a.last4 === "4821";
  const { off, way, interest } = balanceOf(a.id);
  return {
    id: a.id,
    kind: "bank",
    area: areaId(a.area),
    name,
    number: a.last4,
    balance: eur(a.balance),
    on: world.today,
    fetched_from: fetched ? "Example Bank" : null,
    fetched_at: fetched ? `${world.today}T11:12:00.123456Z` : null,
    account_kind: kind,
    did:
      kind === "everyday"
        ? null
        : {
            interest: eur(sum(false)),
            dividends: eur(0),
            moved: eur(sum(true)),
            put_in: put === null ? null : eur(put),
            up: put === null ? null : eur(a.balance - put),
            earlier: put === null ? null : eur(earlier),
            given: null,
            added: eur(0),
          },
    payees: [],
    difference: off && { amount: eur(off.amount), since: off.since, asks: off.asks },
    interest_in: way,
    interest: way === "balance" ? eur(interest) : null,
    can_ask: fetched,
  };
}

function handAccount(h: Hand): Account {
  const given = h.values.at(-1) ?? { minor: 0, on: world.today };
  const added = movedAfter(h, given.on);
  const put = h.put && h.put.minor + movedAfter(h, h.put.on);
  return {
    id: h.id,
    kind: "holding",
    area: h.area,
    name: h.name,
    number: null,
    balance: eur(given.minor + added),
    on: given.on,
    fetched_from: null,
    fetched_at: null,
    account_kind: h.kind,
    did: {
      interest: eur(0),
      dividends: eur(0),
      moved: eur(added),
      put_in: put === null ? null : eur(put),
      up: put === null ? null : eur(given.minor + added - put),
      earlier: null,
      given: eur(given.minor),
      added: eur(added),
    },
    payees: h.payees,
    difference: null,
    interest_in: null,
    interest: null,
    can_ask: false,
  };
}

function accountsIn(area: number | null | undefined): Account[] {
  const banks = world.accounts.map(bankAccount);
  if (banks.length === 0) return [];
  return [...banks, ...accountsSaid.hand.map(handAccount)].filter(
    (a) => area === null || area === undefined || a.area === area,
  );
}

/** Do it, and keep how to take it back. */
function doing(change: () => void): { undo: string } {
  const before = {
    hand: structuredClone(accountsSaid.hand),
    known: new Map(accountsSaid.known),
    balance: new Map(accountsSaid.balance),
  };
  change();
  accountsSaid.serial += 1;
  const undo = `account:${accountsSaid.serial}`;
  accountsSaid.undo.set(undo, () => {
    accountsSaid.hand = before.hand;
    accountsSaid.known = before.known;
    accountsSaid.balance = before.balance;
  });
  return { undo };
}

function handOf(id: string | number): Hand {
  const found = accountsSaid.hand.find((h) => h.id === String(id));
  if (!found) throw new Error(`no account by hand ${id}`);
  return found;
}

const PAGE = 50;

function payments(
  area: number | null | undefined,
  account: string | null | undefined,
  offset = 0,
  category: number | null = null,
): Payments {
  const found = all()
    .filter((p) => p.area === null || inArea(p.area, area))
    .filter((p) => !account || p.account === account || goesTo(account, p))
    .filter((p) => category === null || (categoryOf(p)?.id ?? 0) === category)
    .map(row)
    .concat(
      world.accounts
        .filter((a) => balanceOf(a.id).interest && inArea(a.area, area) && (!account || a.id === account))
        .map(interestRow)
        .filter((r) => category === null || r.category?.id === category),
    )
    .sort((a, b) => b.day.localeCompare(a.day));
  const more = Math.max(found.length - offset - PAGE, 0);
  return { rows: found.slice(offset, offset + PAGE), more, next: more ? offset + PAGE : null };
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
    const accounts = accountsIn(area);
    const worth = accounts.reduce((sum, a) => sum + (a.balance?.minor ?? 0), 0);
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
    const comes = plansIn(area);
    if (comes.length > 0) {
      sentences.splice(1, 0, {
        kind: "comes_back",
        amount: eur(comes.reduce((sum, p) => sum + perMonth(p), 0)),
        due: null,
        change: null,
        behind: comes.map((p) => ({
          text: plans.names.get(p.id) ?? p.who,
          amount: eur(perMonth(p)),
          link: null,
          account: null,
        })),
      });
    }
    sentences.push({
      kind: "worth",
      amount: eur(worth),
      due: null,
      change: eur(112000),
      behind: accounts.map((a) => ({
        text: a.number ?? a.name ?? "",
        amount: a.balance ?? eur(0),
        link: null,
        account: a.id,
      })),
    });
    return {
      spent: spentIn(area),
      sentences,
      accounts,
      payments: payments(area, null),
      plans: plansIn(area).map(planRow),
    };
  },
  "money.plan": ({ params }) => planDetail(planOf(params.plan)),
  "money.not_a_plan": ({ params }) => {
    plans.gone.set(String(params.plan), "not");
    return { undo: `plan:gone:${params.plan}` };
  },
  "money.plan_stopped": ({ params }) => {
    plans.gone.set(String(params.plan), "stopped");
    return { undo: `plan:gone:${params.plan}` };
  },
  "money.plan_name": ({ params, body }) => {
    const id = String(params.plan);
    const before = plans.names.get(id) ?? "";
    const name = body.name.trim();
    if (name && name !== planOf(id).who) plans.names.set(id, name);
    else plans.names.delete(id);
    return { undo: `plan:name:${id}:${before}` };
  },
  "money.plan_dates": ({ params, body }) => {
    const id = String(params.plan);
    const before = plans.dates.get(id);
    plans.dates.set(id, { renews: body.renews_on, cancel: body.cancel_by });
    return { undo: before ? `plan:dates:${id}` : `plan:nodates:${id}` };
  },
  "money.plan_terms": ({ params, body }) => {
    const id = String(params.plan);
    plans.terms.set(id, {
      fixed: body.fixed_until ?? null,
      notice: body.notice ?? null,
      device: body.device_paid_off ?? null,
    });
    return { undo: `plan:terms:${id}` };
  },
  "money.payments": ({ query }) =>
    payments(query?.area, query?.account, query?.offset ?? 0, query?.category ?? null),
  "money.get": ({ params }) => {
    const p = all().find((x) => x.id === params.payment) ?? world.payments[0];
    if (!p) throw new Error("the world has no payments");
    const account = world.accounts.find((a) => a.id === p.account);
    const found = p.paper ? world.papers.find((x) => x.id === p.paper) : undefined;
    const linked = found ? null : (pressed.linked.get(p.id) ?? null);
    const linkedTitle = linked ? paperTitle(linked) : null;
    return {
      row: row(p),
      bank: {
        description: p.says,
        counterparty: p.who,
        booked: p.day,
        account: account?.last4 ?? "",
        account_name: account ? calledOf(account) : null,
      },
      papers: found
        ? [{ paper: { place: "papers", id: found.id, title: found.title }, how: "unique" }]
        : linked && linkedTitle
          ? [{ paper: { place: "papers", id: linked, title: linkedTitle }, how: "by_hand" }]
          : [],
      folder: found ? `${found.folder} / ${found.sub}` : null,
      asks: p.card ? [worldCard(p.card)].filter((c) => c !== null) : [],
      choices: found || linked ? [] : choicesOf(p),
      placed_by: sorted.moved.has(p.who)
        ? "user"
        : p.category === "income"
          ? "income"
          : p.category
            ? "rule"
            : null,
      plan: null,
      next: planNext(p),
      before: beforeOf(p),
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
  "money.categories": () => ({ categories: categories() }),
  "money.category": ({ params, body }) => {
    const p = all().find((x) => x.id === params.payment);
    if (!p) throw new Error("no such payment");
    const before = sorted.moved.get(p.who);
    let id = body.category ?? null;
    let added = "";
    if (body.new) {
      const made = {
        id: 100 + sorted.added.length,
        key: `my:${body.new.toLowerCase()}`,
        name: body.new,
        fixed: false,
        new: true,
        spending: true,
      };
      sorted.added.push(made);
      id = made.id;
      added = String(made.id);
    }
    if (id === null) throw new Error("pick a category");
    sorted.moved.set(p.who, id);
    return { undo: `category:set:${p.who}:${before ?? ""}:${added}` };
  },
  "money.limit": ({ body }) => {
    const key = limitKey(body.area, body.category);
    const before = sorted.limits.get(key);
    sorted.limits.set(key, body.amount ? body.amount.minor : 0);
    return { undo: `category:limit:${key}:${before ?? ""}` };
  },
  "money.payees": ({ query }) => {
    const narrow = (query?.narrow ?? "").toLowerCase();
    const taken = accountsSaid.hand.flatMap((h) => h.payees.map((p) => p.name));
    const names = [
      ...new Set(
        all()
          .filter((p) => p.amount < 0)
          .map((p) => p.who),
      ),
    ].filter((n) => !taken.includes(n) && n.toLowerCase().includes(narrow));
    return { payees: names.slice(0, 8).map((name) => ({ key: `name:${name.toLowerCase()}`, name })) };
  },
  "money.add_account": ({ body }) =>
    doing(() => {
      accountsSaid.hand.push({
        id: `hand-${accountsSaid.serial + 1}`,
        area: body.area,
        name: body.name,
        kind: body.kind,
        values: [{ minor: body.value.minor, on: body.on }],
        put: body.put === null || body.put === undefined ? null : { minor: body.put, on: body.on },
        payees: body.payees ?? [],
      });
    }),
  "money.change_account": ({ params, body }) =>
    doing(() => {
      const id = String(params.account);
      if (world.accounts.some((a) => a.id === id)) {
        accountsSaid.known.set(id, { name: body.name || null, kind: body.kind, earlier: body.put ?? 0 });
        if (body.interest) balanceSays(id, { ...balanceOf(id), way: body.interest });
        return;
      }
      const found = handOf(id);
      found.name = body.name;
      found.kind = body.kind === "savings" ? "savings" : "investments";
      found.payees = body.payees ?? [];
      found.put = body.put === null || body.put === undefined ? null : { minor: body.put, on: world.today };
    }),
  "money.difference": ({ params, body }) =>
    doing(() => {
      const id = String(params.account);
      const now = balanceOf(id);
      if (body.what === "balance") balanceSays(id, { ...now, off: null });
      else balanceSays(id, { off: null, way: "balance", interest: now.interest + (now.off?.amount ?? 0) });
    }),
  "money.interest": ({ params }) => {
    const account = world.accounts.find((a) => a.id === String(params.account));
    if (!account) throw new Error(`the world has no account ${params.account}`);
    const { interest } = balanceOf(account.id);
    const counted = (id: string, day: string, minor: number) => ({
      id,
      at: `${day}T03:10:00Z`,
      who: "autodo",
      code: "interest.counted",
      facts: { minor: String(minor), currency: "EUR", bank: "Example Bank" },
      reason: "",
      learned: 0,
      how: null,
      undo: "never" as const,
      action: null,
    });
    return {
      row: interestRow(account),
      balance: eur(account.balance),
      without: eur(account.balance - interest),
      start: "2026-12-01",
      end: world.today,
      account: account.last4,
      account_name: calledOf(account),
      bank: "Example Bank",
      steps: [counted("i2", world.today, interest - 10), counted("i1", "2026-12-07", 10)],
    };
  },
  "money.set_value": ({ params, body }) =>
    doing(() => {
      handOf(params.account).values.push({ minor: body.value.minor, on: body.on });
    }),
  "money.remove_account": ({ params }) =>
    doing(() => {
      const gone = handOf(params.account);
      accountsSaid.hand = accountsSaid.hand.filter((h) => h !== gone);
    }),
  "money.undo": ({ body }) => {
    accountsSaid.undo.get(body.undo)?.();
    const [kind, key = ""] = body.undo.split(":");
    if (kind === "confirm") {
      pressed.confirmed.delete(Number(key));
      pressed.linked.delete(ZIENS.id);
    }
    if (kind === "dismiss") pressed.gone.delete(Number(key));
    if (kind === "category") {
      const [what = "", ...rest] = body.undo.split(":").slice(1);
      if (what === "set") {
        const [who = "", before = "", added = ""] = rest;
        if (before) sorted.moved.set(who, Number(before));
        else sorted.moved.delete(who);
        if (added) sorted.added = sorted.added.filter((c) => c.id !== Number(added));
      } else {
        const [area = "", category = "", before = ""] = rest;
        const k = `${area}:${category}`;
        if (before) sorted.limits.set(k, Number(before));
        else sorted.limits.delete(k);
      }
    }
    if (kind === "link") pressed.linked.delete(key);
    if (kind === "plan") {
      const [what = "", id = "", before = ""] = body.undo.split(":").slice(1);
      if (what === "gone") plans.gone.delete(id);
      else if (what === "name") {
        if (before) plans.names.set(id, before);
        else plans.names.delete(id);
      } else if (what === "terms") plans.terms.delete(id);
      else plans.dates.delete(id);
    }
    return { ok: true as const };
  },
};
