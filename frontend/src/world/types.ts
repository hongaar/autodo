/**
 * The synthetic world (DEV-006): the prototype's cast, the same on every screen. Everything here is made
 * up: fake names, example.com addresses, FAKE bank accounts built at runtime (constitution P2).
 */

export type AreaKey = "household" | "business";
export type Place = "mail" | "papers" | "money";

export interface WorldArea {
  key: AreaKey;
  id: number;
  name: string;
  stock: "mint" | "sky" | "butter" | "lilac";
}

export interface Organisation {
  key: string;
  name: string;
  area: AreaKey | null;
}

export interface WorldCard {
  id: string;
  area: AreaKey | null;
  kind: "question" | "task" | "failure";
  title: string;
  why: string;
  due: string | null;
  detailed: boolean;
  detailLabel: string | null;
  doneLabel: string | null;
  answers: string[];
  stamp: "done" | "paid" | "fixed" | "noted";
  meta: string;
  body: string;
  facts: [string, string][];
  steps: string[];
  go: string | null;
  copy: [string, string][];
  /** Which area the mail from this sender is for (MTR-034): the answers are area names. */
  asksArea?: string;
  /** Whether what came into this account without a payment is interest (LED-041), in cents. */
  asksInterest?: { account: string; bank: string; amount: number };
  /** The recipient of a drafted message, when the card has one. */
  draftTo?: string;
  /** For a proposal that came from a mail: that mail, linked beside the answers (BRF-023). */
  goesTo?: { place: Place; id: string };
  sources: { place: Place; id: string; title: string }[];
  /** A todo not on Today yet: the day it comes (MTR-045). Today leaves it out until then. */
  later?: string;
}

export interface WorldMail {
  id: string;
  folder: "needs_you" | "for_reading" | "waiting" | "put_away";
  area: AreaKey;
  /** For a mail the person sent: who it went to. */
  from: string;
  address: string;
  at: string;
  subject: string;
  short: string;
  card: string | null;
  attachments: { name: string; paper: string | null }[];
  where: string;
  why: string;
  body: string[];
  /** A mail the person sent that waits for an answer: what it asks (MTR-036). */
  ask?: string;
}

export interface WorldPaper {
  id: string;
  area: AreaKey;
  folder: string;
  sub: string;
  year: string;
  fresh: boolean;
  title: string;
  day: string;
  facts: [string, string][];
  links: { place: Place; id: string; title: string }[];
  card: string | null;
  where: string;
  why: string;
}

/** A file from the Inbox folder that needs a look (ARC-026); a `check` one became `paper`. */
export interface WorldInboxFile {
  id: string;
  name: string;
  area: AreaKey;
  kind: "not_added" | "check" | "waiting";
  statement: boolean;
  paper: string | null;
  /** When the sweep took it, on the world's today or the days before. */
  at: string;
}

export interface WorldFolder {
  name: string;
  subs: string[];
  /** Papers per year, [household, business]. */
  counts: Record<"2026" | "2025" | "older", [number, number]>;
}

export interface WorldAccount {
  id: string;
  area: AreaKey;
  name: string;
  last4: string;
  balance: number;
  kind: "everyday" | "savings";
}

/** A savings or investment account kept by hand (NW-011). */
export interface WorldHandAccount {
  id: string;
  area: AreaKey;
  name: string;
  kind: "savings" | "investments";
  value: number;
  on: string;
  /** What was put in up to that day. */
  put: number;
  /** Whose payments go there. */
  payee: string;
}

export interface WorldPayment {
  id: string;
  area: AreaKey | null;
  account: string;
  who: string;
  day: string;
  amount: number;
  state: "matched" | "needs_you" | "no_paper";
  matched: string | null;
  says: string;
  paper: string | null;
  card: string | null;
  where: string;
  why: string;
  /** The key of the fixed category it is in (finance/categorisation); `null` while not sorted. */
  category: string | null;
}

/** A monthly limit for a category in an area (finance/budgeting): `amount` in cents. */
export interface WorldLimit {
  area: AreaKey;
  category: string;
  amount: number;
}

/** Payments that come back, found by the seed's import (finance/subscriptions). `paid` is oldest
 * first: each day and the amount paid, in cents. */
export interface WorldSubscription {
  id: string;
  account: string;
  who: string;
  every: "month" | "quarter" | "year";
  paid: [string, number][];
  /** The subjects it is about, by name. */
  about: string[];
  /** Its Renews on and Cancel by, set by you. */
  renews: string | null;
  cancel: string | null;
  /** True when it is new: its "New subscription" todo stays open. */
  isNew: boolean;
  /** The contract behind it, as read in its paper (SUB-011). */
  contract: WorldContract | null;
}

/** A contract's terms on its plan: what it is, its fixed term and what comes after. */
export interface WorldContract {
  kind: "energy" | "phone" | "internet";
  fixedUntil: string;
  notice: string;
  after: "monthly" | "renews";
  /** The day the phone in it is paid off, for a phone contract. */
  device: string | null;
}

export interface WorldLine {
  id: string;
  at: string;
  place: Place | null;
  area: AreaKey | null;
  count: number;
  /** The kind's name code; the frontend writes the sentence (ADR 0018). */
  code: string;
  titles: string[];
  reason: string;
  how: "own" | "asked";
  /** For a filed paper: the world's paper, which the seed files as this line. */
  paper?: string;
  members: string[];
  undo: "can" | "never";
  stamp: "filed" | "put_away" | "done" | null;
}

export interface WorldSubject {
  key: string;
  name: string;
  kind: string;
  area: AreaKey;
  facts: { text: string; sensitive: boolean }[];
}

/** An event on the Calendar (EVT-001); `start` and `end` are local times, both `null` all day. */
export interface WorldEvent {
  id: string;
  area: AreaKey;
  title: string;
  day: string;
  start: string | null;
  end: string | null;
  place: string | null;
  /** `proposed` is a Maybe (EVT-004). */
  state: "planned" | "proposed";
  /** The world's mail or paper it came from. */
  mail: string | null;
  paper: string | null;
  /** The todo that goes with it (EVT-008.d). */
  card?: string;
  /** The last day of a stay over several days (EVT-013). */
  last_day?: string;
  /** What the mail gave to have at hand (EVT-014). */
  at_hand?: {
    note: string | null;
    copy_values: { label: string; value: string }[];
    link: string | null;
    link_label: string | null;
  };
}

export interface World {
  today: string;
  user: { login: string; name: string; email: string };
  areas: WorldArea[];
  organisations: Organisation[];
  cards: WorldCard[];
  mail: WorldMail[];
  papers: WorldPaper[];
  inbox: WorldInboxFile[];
  folders: WorldFolder[];
  accounts: WorldAccount[];
  handAccounts: WorldHandAccount[];
  payments: WorldPayment[];
  limits: WorldLimit[];
  subscriptions: WorldSubscription[];
  receipt: WorldLine[];
  subjects: WorldSubject[];
  events: WorldEvent[];
}
