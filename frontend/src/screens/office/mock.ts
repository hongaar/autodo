import { ApiError } from "../../app/api";
import { type MockArea, mockAreas, mockPicture, setMockAreas, setMockPicture } from "../../app/mock";
import type { Mocks } from "../../app/mocks";
import { world } from "../../world";
import { areaId, eur } from "../../world/answers";
import { pauseMock, TAILNET, tailscaleMock } from "../calendar/mock";
import { mockSetting } from "../settings/mock";
import { updateAsked } from "../today/mock";
import type {
  AiChoice,
  BankConnectionRow,
  Editable,
  Endpoints,
  Health,
  HiddenValue,
  Kind,
  KnownItem,
  LogbookLine,
  May,
  ModelPrice,
  PasskeyView,
  PhoneView,
  RecordedCallView,
  ServiceModels,
  Sharing,
  Subject,
  Summary,
  Update,
  Warranty,
} from "./contract";

/**
 * The Back office's mock answers, ported from docs/design/prototype/office.js. Alex's world as on every
 * other screen: Household and Business, alex@example.com, studio@example.com and home@example.com behind Proton
 * Bridge, Eneco, Studio Vos.
 */

const at = (day: string, time: string) => `${day}T${time}:00Z`;
const today = world.today;
const yesterday = "2026-12-08";

const ALEX = "user:alex";

function log(
  id: string,
  day: string,
  time: string,
  kind: LogbookLine["kind"],
  code: string,
  facts: Record<string, string>,
  actor = ALEX,
  count = 1,
): LogbookLine {
  return { id, at: `${day}T${time}:00+01:00`, actor, kind, code, facts, count };
}

/** The logbook of the world, newest first (USR-015): as docs/design/prototype/office.js has it. */
const logbook: LogbookLine[] = [
  log("l1", today, "11:36", "items", "todo.done", { title: "Sign the museum trip form" }),
  log("l2", today, "11:00", "backups", "backup.made", {}, "job:sync", 4),
  log(
    "l3",
    today,
    "10:42",
    "connections",
    "calendar.fetched",
    { name: "alex", client: "Google Calendar" },
    ALEX,
    11,
  ),
  log("l4", today, "10:20", "settings", "autonomy.trust", { old_trust: "ask_first", trust: "when_sure" }),
  log("l5", today, "08:01", "logins", "login.passkey", { label: "Phone" }),
  log("l6", yesterday, "21:00", "backups", "backup.made", {}, "job:sync", 9),
  log("l7", yesterday, "20:14", "connections", "bank.connected", { bank: "Fakebank" }, "user:sam"),
  log("l8", yesterday, "20:02", "logins", "login", {}, "user:sam"),
  log("l9", yesterday, "14:00", "backups", "backup.failed", {}, "job:sync"),
  log("l10", yesterday, "09:31", "items", "document.moved", { title: "Parking permit", path: "Car" }),
  log(
    "l11",
    yesterday,
    "09:12",
    "settings",
    "autonomy.stepped_down_area",
    { tool: "match_payment", area: "Business", undos: "3" },
    "assistant",
  ),
  log("l12", "2026-12-07", "19:40", "logins", "user.added", { name: "sam" }),
  log("l13", "2026-12-07", "19:22", "connections", "mailbox.added", { name: "alex@example.com" }),
  log("l14", "2026-12-07", "19:05", "settings", "area.created", { area: "Business" }),
];

function kind(id: string, place: Kind["place"], level: Kind["level"], lock: Kind["lock"] = null): Kind {
  const reason = lock === "never" ? "no_money" : lock ? "cannot_undo" : null;
  return {
    id,
    code: id,
    place,
    level,
    by_hand: false,
    stepped_down: false,
    offered: false,
    lock,
    reason,
    overrides: [],
  };
}

const kinds: Kind[] = [
  kind("mail.file", "mail", "do"),
  kind("mail.read", "mail", "do"),
  kind("mail.card", "mail", "ask"),
  kind("mail.unsubscribe", "mail", "ask", "always_ask"),
  kind("mail.send", "mail", "ask", "always_ask"),
  kind("papers.file", "papers", "do"),
  kind("papers.read", "papers", "do"),
  kind("papers.name", "papers", "ask"),
  kind("papers.remove_double", "papers", "ask", "always_ask"),
  kind("money.match", "money", "do"),
  kind("money.category", "money", "do"),
  kind("money.area", "money", "ask"),
  kind("money.pay", "money", "never", "never"),
];
const lessSure = new Set(["mail.card", "papers.name", "money.area"]);

const remembered: KnownItem[] = [];
const forgotten = new Set<string>();

const state = {
  failedJob: false,
  trust: "when_sure" as May["trust"],
  byHand: new Map<string, "ask" | "do">(),
  hideNames: true,
  checked: null as string | null,
  check: true,
  banks: true,
  cloud: true,
  model: "ai:1/haiku" as string | null,
  search: "ai:2/embed" as string | null,
  services: ["ai:1", "ai:2"],
  called: "Alex",
  passkeys: [] as PasskeyView[],
  phones: [] as PhoneView[],
  logins: ["alex", "sam"],
  /** home@example.com sits behind Proton Bridge, whose certificate no public authority signed. */
  certTrusted: false,
  tidy: new Map<string, Editable["tidy"]>(),
  bringingIn: new Map<string, number>(),
  recorder: null as { by: string; calls: RecordedCallView[] } | null,
  running: "0.9.2",
  update: null as Update | null,
};

type Recorded = Pick<
  RecordedCallView,
  "id" | "workload" | "sure" | "problem" | "input" | "answer" | "hidden"
> & {
  time: string;
  instructions: string;
  numbers: [ms: number, tokensIn: number, tokensOut: number, costMicro: number];
};

/** A made-up account number, built when the mock loads rather than written out (privacy rule). */
const madeUpIban = ["NL", "02", "FAKE", "0123456789"].join("");

/** Three calls as they were sent, ported from the prototype (`calls` in office.js). */
const recordedCalls: Recorded[] = [
  {
    id: "c1",
    time: "09:52",
    workload: "mail.triage",
    sure: 94,
    problem: null,
    numbers: [1300, 812, 64, 900],
    instructions:
      "Decide in which folder this mail belongs. Answer with one category from the list and how sure you are.",
    input: JSON.stringify({
      sender: "[NAME_1]",
      subject: "Your bill for November",
      body: "Dear [NAME_2],\n\nThe amount of [AMOUNT_1] will be taken from [IBAN_1].",
    }),
    answer: JSON.stringify({ category: "bill", reason: "A bill of [NAME_1].", confidence: 0.94 }),
    hidden: [
      { placeholder: "[NAME_1]", value: "Eneco", by: "finder" },
      { placeholder: "[NAME_2]", value: "Alex Jansen", by: "finder" },
      { placeholder: "[AMOUNT_1]", value: "€ 142,10", by: "finder" },
      { placeholder: "[IBAN_1]", value: madeUpIban, by: "rule" },
    ],
  },
  {
    id: "c2",
    time: "09:49",
    workload: "document.extract_fields",
    sure: null,
    problem: "cut_off",
    numbers: [4800, 1904, 1024, 5700],
    instructions: "Read the date, the sender, the amount and what the paper is about.",
    input: JSON.stringify({
      text: "Garage Example. Service for [CAR_1] on 3 December. Ask Noor at the desk.",
    }),
    answer: '{"sender": "Garage Example", "about": "Service, with a list of every part that was',
    hidden: [{ placeholder: "[CAR_1]", value: "XX-99-ZZ", by: "known" }],
  },
  {
    id: "c3",
    time: "09:45",
    workload: "chat.respond",
    sure: 88,
    problem: null,
    numbers: [2100, 2310, 120, 2900],
    instructions: "Answer the question with what is in the context.",
    input: JSON.stringify({ question: "When does the passport of [PERSON_1] run out?" }),
    answer: JSON.stringify({ reply: "On 14 March 2027.", confidence: 0.88 }),
    hidden: [{ placeholder: "[PERSON_1]", value: "Sam Jansen", by: "known" }],
  },
];

const unhide = (text: string, hidden: HiddenValue[]) =>
  hidden.reduce((found, h) => found.split(h.placeholder).join(h.value), text);

/** The recorded calls with the model in use: as they are for one on this computer, hidden for one online. */
function callViews(): RecordedCallView[] {
  const model = choice(state.model, 0);
  return recordedCalls.map(({ time, numbers: [ms, tokensIn, tokensOut, cost], ...c }) => ({
    ...c,
    at: at(today, time),
    service: model?.service_name ?? "",
    model: model?.name ?? "",
    online: !model?.here,
    duration_ms: ms,
    tokens_in: tokensIn,
    tokens_out: tokensOut,
    cost_micro: model?.here ? 0 : cost,
    currency: "EUR",
    thinking: c.id === "c3" ? "The passport is in Papers, so its date answers this." : "",
    input: model?.here ? unhide(c.input, c.hidden) : c.input,
    answer: model?.here ? unhide(c.answer, c.hidden) : c.answer,
    hidden: model?.here ? [] : c.hidden,
    left_out: false,
  }));
}

/** For tests and pictures: the recorder on, with three calls, or `more` older ones after them. */
export function recording(more = 0): void {
  const calls = callViews();
  const last = calls[calls.length - 1];
  if (last) for (let i = 0; i < more; i++) calls.push({ ...last, id: `older-${i}` });
  state.recorder = { by: "Alex", calls };
}

function recordedCall(id: string): RecordedCallView {
  const found = state.recorder?.calls.find((c) => c.id === id);
  if (!found) throw new ApiError(404, "not_found");
  return found;
}

const FINGERPRINT = "4f9a31c27e05d8b60a11935ce247bf682d90c47a13e8560bf13da96284ce075b";
const MAILBOXES: Record<string, { name: string; host: string; port: number; folder: string }> = {
  "mail:1": { name: "alex@example.com", host: "imap.gmail.com", port: 993, folder: "\\All" },
  "mail:2": { name: "studio@example.com", host: "imap.example.com", port: 993, folder: "\\Archive" },
  "mail:3": { name: "home@example.com", host: "127.0.0.1", port: 1143, folder: "\\Archive" },
};

const STUDIO = { name: "studio@example.com", host: "imap.example.com", port: 993, folder: "\\Archive" };

function mailbox(id: string): Editable {
  const box = MAILBOXES[id] ?? STUDIO;
  const tidy = state.tidy.get(id) ?? {
    on: false,
    label_mode: id === "mail:2" ? ("keywords" as const) : ("label mailboxes" as const),
    label_prefix: id === "mail:3" ? "Labels/" : "",
    completed_folder: box.folder,
  };
  return {
    id,
    name: box.name,
    host: box.host,
    port: box.port,
    username: box.name,
    certificate:
      id === "mail:3"
        ? { state: state.certTrusted ? "trusted" : "not_trusted", fingerprint: FINGERPRINT }
        : null,
    tidy,
    older: { since: at("2026-12-03", "09:00"), bringing_in: state.bringingIn.get(id) ?? null },
  };
}

/** Alex's passkeys as the mocks start: two in use, one for an address no longer used (USR-010.g). */
function startingPasskeys(): PasskeyView[] {
  return [
    {
      id: "pk1",
      label: "MacBook · iCloud Keychain",
      host: "localhost",
      added: at("2026-12-02", "09:00"),
      last_used: at(today, "07:40"),
      in_use: true,
    },
    {
      id: "pk2",
      label: "Pixel 9 · Google Password Manager",
      host: "localhost",
      added: at("2026-12-05", "18:10"),
      last_used: at(yesterday, "21:05"),
      in_use: true,
    },
    {
      id: "pk3",
      label: "Old laptop · Windows Hello",
      host: "autodo.local",
      added: at("2026-11-01", "10:00"),
      last_used: at("2026-11-20", "08:00"),
      in_use: false,
    },
  ];
}
state.passkeys = startingPasskeys();

function startingPhones(): PhoneView[] {
  return [
    { id: "ph1", name: "Pixel 8", added: at("2026-12-02", "09:10"), last_asked: at(today, "09:45") },
    { id: "ph2", name: "Fairphone 5", added: at("2026-12-05", "18:20"), last_asked: null },
  ];
}
state.phones = startingPhones();

const listed = (input: number, output: number): ModelPrice => ({
  input: eur(input),
  output: eur(output),
  source: "list",
  checked: "2026-12-01",
});
const free: ModelPrice = { input: eur(0), output: eur(0), source: "free", checked: null };

/** The AI services Alex connected, ported from the prototype: Anthropic with a key, LM Studio here. */
const SERVICES = {
  "ai:1": {
    name: "Anthropic",
    how: "key" as const,
    here: false,
    work: [
      { id: "haiku", name: "Claude Haiku 5.5", price: listed(95, 475) },
      { id: "sonnet", name: "Claude Sonnet 5.5", price: listed(285, 1425) },
    ],
    search: [],
  },
  "ai:2": {
    name: "LM Studio",
    how: "this_computer" as const,
    here: true,
    work: [{ id: "qwen", name: "Qwen 3.5", price: free }],
    search: [{ id: "embed", name: "nomic-embed", price: free }],
  },
  "ai:3": {
    name: "OpenRouter",
    how: "sign_in" as const,
    here: false,
    work: [
      {
        id: "llama",
        name: "Llama 4 Maverick",
        price: { ...listed(20, 60), source: "service" as const, checked: null },
      },
    ],
    search: [],
  },
};
type MockService = keyof typeof SERVICES;

function serviceModels(id: MockService): ServiceModels {
  const s = SERVICES[id];
  const used = (m: string) => state.model === `${id}/${m}` || state.search === `${id}/${m}`;
  return {
    service: id,
    name: s.name,
    how: s.how,
    here: s.here,
    work: s.work.map((m) => ({ ...m, in_use: used(m.id) })),
    search: s.search.map((m) => ({ ...m, in_use: used(m.id) })),
    suggested: s.work.some((m) => m.id === "haiku") ? "haiku" : null,
  };
}

function choice(key: string | null, used: number): AiChoice | null {
  if (!key) return null;
  const [id, model] = key.split("/") as [MockService, string];
  if (!state.services.includes(id)) return null;
  const s = SERVICES[id];
  const m = [...s.work, ...s.search].find((x) => x.id === model);
  if (!m) return null;
  return {
    service: id,
    model: m.id,
    name: m.name,
    service_name: s.name,
    here: s.here,
    price: m.price,
    used_this_month: used,
  };
}

const pick = (key: "model" | "search", service: string, model: string) => {
  state[key] = `${service}/${model}`;
  return { ok: true } as const;
};

/** Bank connections (CON-023): Fakebank through a sign-in, with two accounts in Household, and Revolut Business
 * through a key, in Business. */
function bankStart(): BankConnectionRow[] {
  return [
    {
      id: 1,
      bank: "Fakebank",
      how: "sign_in",
      accounts: [
        { id: 11, name: "Current account", last4: "4821", currency: "EUR", area: 1, business: false },
        { id: 12, name: "Savings account", last4: "0937", currency: "EUR", area: 1, business: false },
      ],
      last_fetch: at(today, "03:10"),
      until: "2027-06-14T00:00:00Z",
      state: "fine",
      reason: null,
      other: null,
    },
    {
      id: 2,
      bank: "Revolut Business",
      how: "key",
      accounts: [
        { id: 21, name: "Main", last4: "7702", currency: "EUR", area: areaId("business"), business: true },
      ],
      last_fetch: at(today, "03:12"),
      until: null,
      state: "fine",
      reason: null,
      other: null,
    },
  ];
}

const bank = { ready: true, connections: bankStart(), next: 3 };

/** A new connection at ``name`` whose accounts have no area yet (SEB-002.a, SRB-001.a). */
function newBank(name: string, how: "sign_in" | "key"): BankConnectionRow {
  const id = bank.next++;
  const made: BankConnectionRow = {
    id,
    bank: name,
    how,
    accounts:
      how === "key"
        ? name === "Trading 212"
          ? [{ id: id * 10 + 1, name, last4: "0468", currency: "EUR", area: null, business: false }]
          : [{ id: id * 10 + 1, name: "Main", last4: "7702", currency: "EUR", area: null, business: true }]
        : [
            {
              id: id * 10 + 1,
              name: "Joint account",
              last4: "5512",
              currency: "EUR",
              area: null,
              business: false,
            },
            {
              id: id * 10 + 2,
              name: "Business account",
              last4: "5520",
              currency: "EUR",
              area: null,
              business: true,
            },
          ],
    last_fetch: null,
    until: how === "key" ? null : "2027-06-14T00:00:00Z",
    state: "fine",
    reason: null,
    other: null,
  };
  bank.connections.push(made);
  return made;
}

function bankById(id: string): BankConnectionRow {
  const found = bank.connections.find((c) => String(c.id) === id);
  if (!found) throw new ApiError(404, "not_found", { bank: "not_found" });
  return found;
}

/** Enable Banking is not set up yet, and no bank is connected (CON-025, SEB-001). */
export function noBankYet(): void {
  bank.ready = false;
  bank.connections = [];
}

/** Fakebank refused its last fetch (CON-024.a). */
export function bankRefused(): void {
  const first = bank.connections[0];
  if (first) Object.assign(first, { state: "needs_you", reason: "refused" });
}

/** A newer version is out, with the update that fits the install (REL-025, REL-026). */
export function newerOut(update: Partial<Update> = {}): void {
  state.update = {
    version: "0.9.3",
    changelog: "https://autodo.now/changelog/#v0.9.3",
    way: "steps",
    wanted: false,
    went_back: false,
    ...update,
  };
}

/** The update is done: autodo answers as the new version (REL-025.b). */
export function updated(): void {
  if (state.update) state.running = state.update.version;
  state.update = null;
}

export function resetOfficeMock(): void {
  tailnetOn = false;
  bank.ready = true;
  bank.connections = bankStart();
  bank.next = 3;
  state.failedJob = false;
  state.trust = "when_sure";
  state.byHand.clear();
  state.hideNames = true;
  state.recorder = null;
  state.running = "0.9.2";
  state.update = null;
  state.model = "ai:1/haiku";
  state.search = "ai:2/embed";
  state.services = ["ai:1", "ai:2"];
  state.checked = null;
  state.check = true;
  state.banks = true;
  state.cloud = true;
  DRIVE.papers_folder = "autodo papers";
  DRIVE.backup_folder = "autodo-0f959b9a";
  byPath = false;
  sharing = null;
  state.called = "Alex";
  setMockPicture(true);
  state.passkeys = startingPasskeys();
  state.phones = startingPhones();
  state.logins = ["alex", "sam"];
  state.certTrusted = false;
  state.tidy.clear();
  state.bringingIn.clear();
  remembered.length = 0;
  forgotten.clear();
  const start = structuredClone(knowStart);
  rules.splice(0, rules.length, ...start.rules);
  facts.splice(0, facts.length, ...start.facts);
  subjects.splice(0, subjects.length, ...start.subjects);
  subjectActions.clear();
  idPapers = idStart();
  warranties = warrantyStart();
}

/** Alex has no passkey yet, for the offer of CFG-031.a. */
export function noPasskeys(): void {
  state.passkeys = [];
}

const FAILED_JOB: Health = {
  check: "jobs",
  state: "needs_you",
  says: [
    {
      code: "jobs.failed",
      facts: { name: "bank-fetch", message: "Example Bank: the bank could not be reached" },
      at: at(today, "03:10"),
    },
  ],
  fixes: ["jobs.fix"],
};

/** The bank fetch failed the last time (HLT-015). */
export function bankFetchFailed(): void {
  state.failedJob = true;
}

/** The release check is off, for CFG-013.b. */
export function releaseCheckOff(): void {
  state.check = false;
}

/** The cloud storage service of the examples (STO-019). */
const DRIVE = {
  id: "google_drive",
  label: "Google Drive",
  account: "alex@example.com",
  papers_folder: "autodo papers",
  backup_folder: "autodo-0f959b9a",
  inbox: false,
};

/** Whether `Use other data` also takes a folder's path, as Proton Drive's does (STO-024). */
let byPath = false;

/** The service finds other data only by its folder's path, for STO-024. */
export function findsByPath(): void {
  byPath = true;
}

/** Refuse a folder path as the API does (STO-022.b): a part left empty, or a taken example path. */
function folderRefusal(name: string): string | null {
  const parts = name.split("/").map((p) => p.trim());
  if (parts.length > 5 || parts.some((p) => !p || p.startsWith("."))) return "invalid";
  if (name.toLowerCase() === "documents/scans") return "taken";
  return null;
}

/** Where papers are kept: in the drive when there is one, else only in the app (STO-021). */
function papersRow() {
  return state.cloud
    ? { place: DRIVE.id, folder: DRIVE.papers_folder, inbox: null, here: false, choices: [DRIVE.id] }
    : { place: "nowhere", folder: null, inbox: null, here: false, choices: [] };
}

/** No ledger account yet, and no cloud storage: the empty Bank group and `Keep a copy in the cloud`. */
let sharing: Sharing | null = null;

/** Another computer uses the data (SHR-012, SHR-013): the sharing row in a given state. */
export function shared(state: Sharing["state"]): void {
  const version = (machine: string, user: string, papers: number) => ({
    stem: `stem-${machine}`,
    machine,
    user,
    at: at(today, "09:40"),
    papers,
    mails: 210,
    payments: 96,
  });
  sharing = {
    state,
    who: state === "asked" ? "sam" : "alex",
    machine: state === "asked" ? "sam-laptop" : "alex-laptop",
    since: at(today, "08:00"),
    seen: at(today, "09:12"),
    versions:
      state === "two_versions" ? [version("alex-laptop", "alex", 41), version("sam-laptop", "sam", 43)] : [],
    set_aside: [],
  };
}

export function nothingConnected(): void {
  state.banks = false;
  state.cloud = false;
  bank.connections = [];
}

function follows(kind: Kind): "ask" | "do" {
  if (state.trust === "ask_first") return "ask";
  if (state.trust === "whenever_can") return "do";
  return lessSure.has(kind.id) ? "ask" : "do";
}

function may(): May {
  return {
    trust: state.trust,
    kinds: kinds.map((k) => {
      if (k.lock) return k;
      const hand = state.byHand.get(k.id);
      return { ...k, level: hand ?? follows(k), by_hand: hand !== undefined };
    }),
  };
}

const source = (
  kind: KnownItem["source"]["kind"],
  day: string,
  ref: string | null = null,
  title: string | null = null,
) => ({
  kind,
  ref,
  title,
  at: at(day, "09:00"),
});

const rules: KnownItem[] = [
  {
    id: "k4",
    area: 1,
    text: "Mail from Eneco with a bill goes to Bills, Energy.",
    source: source("you", "2026-11-03"),
    forgotten: false,
    kind: "rule",
    example: null,
  },
  {
    id: "k5",
    area: 1,
    text: "Mail from the school gets a card on Today when it asks for a reply.",
    source: source("learned", "2026-11-20", "a12"),
    forgotten: false,
    kind: "rule",
    example: null,
  },
  {
    id: "k6",
    area: 2,
    text: "Payments from Studio Vos are Business.",
    source: source("you", "2026-10-12"),
    forgotten: false,
    kind: "rule",
    example: null,
  },
  {
    id: "k7",
    area: 1,
    text: "Newsletters you have not opened in three months are put away unread.",
    source: source("came_like_this", "2026-09-01"),
    forgotten: false,
    kind: "rule",
    example: null,
  },
  {
    id: "example:1",
    area: 1,
    text: "Sale ends tonight",
    source: source("did", "2026-12-03", "m7"),
    forgotten: false,
    kind: "example",
    example: {
      workload: "mail.extract_actions",
      sender: "news@shop.example",
      subject: "Sale ends tonight",
      value: "None",
    },
  },
];
/** An area's summary, used when everything I know doesn't fit (CFG-044). */
const summaries: Summary[] = [
  {
    area: 1,
    text: "A family of four. Energy comes from Eneco until the end of 2026 and is paid by direct debit. The parking permit is renewed every December, and a neighbour keeps a key.",
    facts: 3,
    rules: 1,
    items: [
      { kind: "fact", text: "The energy contract ends on 31 December 2026." },
      { kind: "fact", text: "The parking permit has to be renewed every December." },
      { kind: "fact", text: "The spare key is with the neighbours at number 12." },
      { kind: "rule", text: "Mail from Eneco with a bill goes to Bills, Energy." },
    ],
  },
];

const facts: KnownItem[] = [
  {
    id: "k8",
    area: 1,
    text: "The energy contract ends on 31 December 2026.",
    source: source("paper", "2026-11-02", "eneco-contract", "Eneco, contract 2026"),
    forgotten: false,
    kind: "fact",
    example: null,
  },
  {
    id: "k9",
    area: 2,
    text: "VAT is due at the end of January, April, July and October.",
    source: source("you", "2026-10-12"),
    forgotten: false,
    kind: "fact",
    example: null,
  },
  {
    id: "k10",
    area: 1,
    text: "The parking permit has to be renewed every December.",
    source: source("paper", "2026-12-07", "permit", "Parking permit"),
    forgotten: false,
    kind: "fact",
    example: null,
  },
  {
    id: "k13",
    area: 1,
    text: "The spare key is with the neighbours.",
    source: source("you", "2026-11-02"),
    forgotten: false,
    kind: "fact",
    example: null,
  },
];
const subjects: Subject[] = [
  {
    id: "eneco",
    area: 1,
    name: "Eneco",
    kind: "organisation",
    facts: ["Sends a bill around the 1st of each month."],
    maybe_same: null,
    warranty: null,
  },
  {
    id: "noor",
    area: 1,
    name: "Noor",
    kind: "person",
    facts: ["Goes to De Regenboog, group 6."],
    maybe_same: null,
    warranty: null,
  },
  {
    id: "noor-2",
    area: 1,
    name: "Noor",
    kind: "person",
    facts: ["Named in a mail from the swimming club."],
    maybe_same: { id: "noor", name: "Noor" },
    warranty: null,
  },
  {
    id: "vos",
    area: 2,
    name: "Studio Vos",
    kind: "organisation",
    facts: ["Pays invoices within about 20 days."],
    maybe_same: null,
    warranty: null,
  },
  {
    id: "dishwasher",
    area: 1,
    name: "Bosch dishwasher",
    kind: "thing",
    facts: ["Bought at Coolblue for € 649,00."],
    maybe_same: null,
    warranty: { until: "2028-11-02", ended: false },
  },
];
/** Same as and moves done in the mock, by their action id, for Undo. */
const subjectActions = new Map<string, () => void>();
const knowStart = structuredClone({ rules, facts, subjects });

type PaperKind = "passport" | "id_card" | "driving_licence";
/** A made-up document number, built when the mock loads rather than written out (privacy rule). */
const madeUpNumber = (seed: number) =>
  ["N", "X", String.fromCharCode(70 + seed), String.fromCharCode(80 + seed)].join("") +
  String(1234 + seed * 1111);
/** ID papers known per subject: the date each runs out and its number (CFG-040). */
const idStart = (): Record<
  string,
  Partial<Record<PaperKind, { expiry: string; number: string | null }>>
> => ({
  noor: {
    passport: { expiry: "2027-04-02", number: madeUpNumber(1) },
    id_card: { expiry: "2031-06-09", number: madeUpNumber(2) },
  },
});
let idPapers = idStart();
/** Warranties known per subject (CFG-042): the dishwasher's came from its receipt, 2 years by law. */
const warrantyStart = (): Record<string, Warranty> => ({
  dishwasher: {
    bought_on: "2026-11-02",
    until: "2028-11-02",
    by_law: true,
    paper: null,
    shop: "Coolblue",
    amount: "€ 649,00",
  },
});
let warranties = warrantyStart();
/** Two years after a day, the 29th of February landing on the 28th (WRT-005). */
const byLaw = (day: string) => {
  const [y, m, d] = day.split("-");
  const end = m === "02" && d === "29" ? "28" : d;
  return `${Number(y) + 2}-${m}-${end}`;
};

const ok = { ok: true } as const;

/** How many things each area holds in Alex's world; a new area holds none. */
const ITEMS: Record<number, number> = { 1: 1284, 2: 214 };
const PAPERS = ["mint", "sky", "butter", "lilac"] as const;

const nextStock = (areas: MockArea[]) => PAPERS.find((p) => !areas.some((a) => a.stock === p)) ?? "mint";

function areaView(a: MockArea) {
  return { ...a, todos: a.todos ?? "clear", items: ITEMS[a.id] ?? 0 };
}

/** A name as the backend checks it (SCP-013.b): not empty, at most 80 characters, not in use. */
function checkName(name: string, except?: number): string {
  const clean = name.split(/\s+/).filter(Boolean).join(" ");
  if (!clean) throw new ApiError(422, "invalid", { name: "empty" });
  if (clean.length > 80) throw new ApiError(422, "invalid", { name: "too_long" });
  if (mockAreas().some((a) => a.id !== except && a.name.toLowerCase() === clean.toLowerCase()))
    throw new ApiError(422, "invalid", { name: "taken" });
  return clean;
}

function checkCharter(text: string): string {
  if (text.trim().length > 8000) throw new ApiError(422, "invalid", { charter: "too_long" });
  return text.trim();
}

function areaOf(id: string | number): MockArea {
  const found = mockAreas().find((a) => a.id === Number(id));
  if (!found) throw new ApiError(404, "not_found");
  return found;
}

const changeArea = (id: number, change: Partial<MockArea>) =>
  setMockAreas(mockAreas().map((a) => (a.id === id ? { ...a, ...change } : a)));

/** The monthly AI limit from the settings mock, so a change in the cost sheet shows (CFG-038). */
function mockLimit() {
  const limit = mockSetting("ai.monthly_limit");
  return limit === null || limit === undefined || limit === "" ? null : eur(Math.round(Number(limit) * 100));
}

/** "Open on your tailnet" (WEB-006): off until a user turns it on with a key kept. */
let tailnetOn = false;

/** The Tailscale group on Connections: open from anywhere, the calendar feed and the key. */
function tailscaleRow() {
  const { set, host, paused, feed } = tailscaleMock();
  if (!set) tailnetOn = false;
  return {
    set_at: set ? at("2026-12-14", "20:15") : null,
    host,
    state: "fine" as const,
    paused,
    feed,
    tailnet: tailnetOn,
    tailnet_url: tailnetOn ? TAILNET : null,
    tailnet_state: "fine" as const,
  };
}

export const mock: Mocks<Endpoints> = {
  "office.home": () => ({
    know: { facts: 212, rules: 18, learned_this_week: 2 },
    connections: {
      mailboxes: 2,
      services: state.services.length,
      needs_you: 1,
      backup_at: at(today, "03:00"),
    },
    privacy: { spent: eur(312), hide_names: state.hideNames, recording: state.recorder !== null },
    installation: { name: "autodo-home", version: "0.9.2", newer: null, needs_you: 0 },
    areas: {
      names: mockAreas().map((a) => a.name),
      default: mockAreas().find((a) => a.default)?.name ?? "",
    },
    logbook: { since_yesterday: 11, last: logbook[0]?.at ?? null },
  }),
  // The mocks answer two days at a time, so Show older has something to show (USR-017).
  "office.logbook": ({ query }) => {
    const found = logbook.filter(
      (l) => (!query?.kind || l.kind === query.kind) && (!query?.before || l.at.slice(0, 10) < query.before),
    );
    const days = [...new Set(found.map((l) => l.at.slice(0, 10)))];
    const shown = days.slice(0, 2);
    return {
      days: shown.map((day) => ({ day, lines: found.filter((l) => l.at.startsWith(day)) })),
      older: days.length > 2 ? (shown.at(-1) ?? null) : null,
    };
  },
  "office.may": () => may(),
  "office.trust": ({ body }) => {
    state.trust = body.trust;
    return ok;
  },
  "office.level": ({ params, body }) => {
    const kind = kinds.find((k) => k.id === params.kind);
    if (!kind || kind.lock) {
      throw new ApiError(409, "locked");
    }
    if (body.level === null || body.level === follows(kind)) state.byHand.delete(kind.id);
    else state.byHand.set(kind.id, body.level);
    return ok;
  },
  "office.know": ({ query }) => {
    const keep = (x: KnownItem) => !forgotten.has(x.id) && (query?.area == null || x.area === query.area);
    return {
      subjects: subjects.filter((s) => query?.area == null || s.area === query.area),
      rules: rules.filter(keep),
      facts: [...remembered, ...facts].filter(keep),
      summaries: summaries.filter((x) => query?.area == null || x.area === query.area),
    };
  },
  "office.change_known": ({ params, body }) => {
    const found = [...remembered, ...facts, ...rules].find((x) => x.id === params.item);
    if (!found || found.kind === "example") throw new ApiError(404, "not_found");
    found.text = body.text.trim();
    found.area = body.area;
    return found;
  },
  "office.same_as": ({ params, body }) => {
    const at = subjects.findIndex((x) => x.id === params.subject);
    const into = subjects.find((x) => x.id === body.into);
    if (at < 0 || !into) throw new ApiError(422, "invalid");
    const [gone] = subjects.splice(at, 1);
    if (!gone) throw new ApiError(422, "invalid");
    const had = into.facts;
    into.facts = [...had, ...gone.facts];
    const action = `a${subjectActions.size + 1}`;
    subjectActions.set(action, () => {
      into.facts = had;
      subjects.splice(at, 0, gone);
    });
    return { action };
  },
  "office.move_subject": ({ params, body }) => {
    const found = subjects.find((x) => x.id === params.subject);
    if (!found) throw new ApiError(422, "invalid");
    const was = found.area;
    found.area = body.area;
    const action = `a${subjectActions.size + 1}`;
    subjectActions.set(action, () => {
      found.area = was;
    });
    return { action };
  },
  "office.undo_subject_change": ({ params }) => {
    subjectActions.get(String(params.action))?.();
    subjectActions.delete(String(params.action));
    return ok;
  },
  "office.id_papers": ({ params }) => {
    const known = idPapers[String(params.subject)] ?? {};
    const kinds: PaperKind[] = ["passport", "id_card", "driving_licence"];
    if (Object.keys(known).length === 0) return { papers: [] };
    const papers = kinds.map((paper) => {
      const got = known[paper];
      return { paper, expiry: got?.expiry ?? null, last: got?.number?.slice(-2) ?? null };
    });
    return { papers };
  },
  "office.paper_number": ({ params }) => {
    const got = idPapers[String(params.subject)]?.[params.paper as PaperKind];
    if (!got?.number) throw new ApiError(404, "not_found");
    return { number: got.number };
  },
  "office.change_paper": ({ params, body }) => {
    const id = String(params.subject);
    idPapers[id] = idPapers[id] ?? {};
    const known = idPapers[id];
    const paper = params.paper as PaperKind;
    const was = known[paper];
    known[paper] = { expiry: body.expiry, number: body.number ?? was?.number ?? null };
    const action = `a${subjectActions.size + 1}`;
    subjectActions.set(action, () => {
      if (was) known[paper] = was;
      else delete known[paper];
    });
    return { action };
  },
  "office.warranty": ({ params }) => ({ warranty: warranties[String(params.subject)] ?? null }),
  "office.change_warranty": ({ params, body }) => {
    const id = String(params.subject);
    const was = warranties[id];
    const until = body.until || byLaw(body.bought_on);
    warranties[id] = {
      bought_on: body.bought_on,
      until,
      by_law: !body.until,
      paper: was?.paper ?? null,
      shop: was?.shop ?? null,
      amount: was?.amount ?? null,
    };
    const found = subjects.find((x) => x.id === id);
    const line = found?.warranty;
    if (found) found.warranty = { until, ended: until < new Date().toISOString().slice(0, 10) };
    const action = `a${subjectActions.size + 1}`;
    subjectActions.set(action, () => {
      if (was) warranties[id] = was;
      else delete warranties[id];
      if (found) found.warranty = line ?? null;
    });
    return { action };
  },
  "office.not_same": ({ params }) => {
    const found = subjects.find((x) => x.id === params.subject);
    if (!found?.maybe_same) throw new ApiError(422, "invalid");
    const other = found.maybe_same.id;
    found.maybe_same = null;
    return { other };
  },
  "office.same_again": ({ params, body }) => {
    const found = subjects.find((x) => x.id === params.subject);
    const other = subjects.find((x) => x.id === body.into);
    if (found && other) found.maybe_same = { id: other.id, name: other.name };
    return ok;
  },
  "office.remember": ({ body }) => {
    const made: KnownItem = {
      id: `t${remembered.length + 1}`,
      area: body.area ?? 1,
      text: body.text.trim(),
      source: source("you", today),
      forgotten: false,
      kind: "fact",
      example: null,
    };
    remembered.unshift(made);
    return made;
  },
  "office.forget": ({ params }) => {
    forgotten.add(String(params.item));
    return ok;
  },
  "office.unforget": ({ params }) => {
    forgotten.delete(String(params.item));
    return ok;
  },
  "office.connections": () => ({
    mailboxes: [
      {
        id: "mail:1",
        name: "alex@example.com",
        area: 1,
        state: "fine",
        action: null,
        last_read: at(today, "08:56"),
      },
      {
        id: "mail:2",
        name: "studio@example.com",
        area: 2,
        state: "needs_you",
        action: "sign_in",
        last_read: at("2026-12-07", "18:00"),
      },
      {
        id: "mail:3",
        name: "home@example.com",
        area: 1,
        state: state.certTrusted ? "fine" : "needs_you",
        action: state.certTrusted ? null : "check_certificate",
        last_read: state.certTrusted ? at(today, "09:01") : null,
      },
    ],
    bank_connections: structuredClone(bank.connections),
    banks: state.banks ? [{ id: "bank:1", last4: "4321", area: 1, last_statement: "2026-12-08" }] : [],
    ai: {
      model: choice(state.model, 280),
      search: choice(state.search, 0),
      hide_names: state.hideNames,
      spent: eur(312),
      limit: mockLimit(),
    },
    services: state.services.map((id) => {
      const s = SERVICES[id as MockService];
      return {
        id,
        name: s.name,
        how: s.how,
        models: s.work.length + s.search.length,
        state: "fine" as const,
        action: null,
        checked_at: at(today, "08:00"),
      };
    }),
    storage: state.cloud
      ? {
          where: "cloud",
          cloud: "Google Drive",
          backup_at: at(today, "03:00"),
          state: "fine",
          action: "make_backup",
          services: [DRIVE],
          backup: DRIVE.id,
          papers: papersRow(),
          sharing,
        }
      : {
          where: "this_computer",
          cloud: null,
          backup_at: null,
          state: "needs_you",
          action: "connect",
          services: [],
          backup: null,
          papers: papersRow(),
          sharing: null,
        },
    tailscale: tailscaleRow(),
  }),
  "office.presets": () => ({
    mailboxes: [
      {
        id: "proton-bridge",
        kind: "imap",
        host: "",
        port: 1143,
        security: "starttls",
      },
      {
        id: "gmail",
        kind: "imap",
        host: "imap.gmail.com",
        port: 993,
        security: "tls",
      },
      { id: "other", kind: "imap", host: "", port: 993, security: "tls" },
    ],
  }),
  "office.add_mailbox": () => ({ id: "mail:3", state: "fine" }),
  "office.connection": ({ params }) => mailbox(String(params.connection)),
  "office.change": () => ({ state: "fine" }),
  "office.trust_certificate": ({ body }) => {
    if (body.fingerprint !== FINGERPRINT) throw new ApiError(409, "conflict");
    state.certTrusted = true;
    return { state: "fine" };
  },
  // studio@example.com has no folder marked for done mail (CON-012.b).
  "office.tidy": ({ params, body }) => {
    const id = String(params.connection);
    if (body.on && id === "mail:2" && body.completed_folder === "\\Archive")
      throw new ApiError(422, "refused");
    state.tidy.set(id, { label_prefix: "", ...body });
    return ok;
  },
  "office.count_older": ({ body }) => {
    if (body.days < 1 || body.days > 365) throw new ApiError(422, "refused");
    return { days: body.days, count: 312, size: 48 * 1024 * 1024 };
  },
  "office.bring_in_older": ({ params, body }) => {
    state.bringingIn.set(String(params.connection), body.days);
    return ok;
  },
  "office.ai_models": () => ({
    services: state.services.map((id) => serviceModels(id as MockService)),
  }),
  "office.choose_model": ({ body }) => pick("model", body.service, body.model),
  "office.choose_search": ({ body }) => {
    if (!body.service) {
      state.search = null;
      return ok;
    }
    return pick("search", body.service, body.model ?? "");
  },
  "office.add_service": ({ body }) => {
    const id = body.service === "anthropic" ? "ai:1" : body.service === "lm_studio" ? "ai:2" : null;
    if (!id) throw new ApiError(422, "invalid");
    if (!state.services.includes(id)) state.services.push(id);
    return { id, state: "fine" };
  },
  "office.bank_choices": () => ({
    banks: [
      { name: "Fakebank", country: "NL", how: "sign_in" },
      { name: "Revolut Business", country: "", how: "key" },
      { name: "Testbank", country: "NL", how: "sign_in" },
      { name: "Trading 212", country: "", how: "key" },
    ],
    ready: bank.ready,
  }),
  "office.bank_setup": () => ({
    public_key: "-----BEGIN PUBLIC KEY-----\nMOCKKEY\n-----END PUBLIC KEY-----\n",
    back: "https://autodo.example.com/api/office/connections/bank/back",
    app_id: bank.ready ? "1a2b3c4d-0000-4000-8000-000000000001" : null,
  }),
  "office.bank_app_id": ({ body }) => {
    if (!/^[0-9a-f-]{36}$/i.test(body.app_id.trim()))
      throw new ApiError(422, "invalid", { app_id: "app_id" });
    bank.ready = true;
    return {
      public_key: "-----BEGIN PUBLIC KEY-----\nMOCKKEY\n-----END PUBLIC KEY-----\n",
      back: "https://autodo.example.com/api/office/connections/bank/back",
      app_id: body.app_id.trim(),
    };
  },
  "office.bank_start": () => ({ url: "https://bank.example.net/sign-in" }),
  "office.bank_address": ({ body }) => {
    if (!body.address.includes("state=")) throw new ApiError(422, "refused", { bank: "state" });
    if (body.address.includes("code=unlinked")) throw new ApiError(422, "refused", { bank: "no_accounts" });
    return newBank("Testbank", "sign_in");
  },
  "office.bank_key": ({ body }) => {
    if (body.key.trim() === "wrong-key") throw new ApiError(422, "invalid", { key: "key_refused" });
    if (body.key.trim() === "half-key") throw new ApiError(422, "invalid", { key: "key_dividends" });
    if (body.connection) return structuredClone(bankById(String(body.connection)));
    return newBank(body.bank, "key");
  },
  "office.bank_areas": ({ params, body }) => {
    const found = bankById(String(params.connection));
    for (const a of found.accounts) a.area = body.areas[String(a.id)] ?? null;
    found.last_fetch = found.last_fetch ?? at(today, "09:30");
    return structuredClone(found);
  },
  "office.bank_fetch": ({ params }) => {
    const found = bankById(String(params.connection));
    found.last_fetch = at(today, "09:30");
    return structuredClone(found);
  },
  "office.bank_remove": ({ params }) => {
    const found = bankById(String(params.connection));
    bank.connections = bank.connections.filter((c) => c.id !== found.id);
    return ok;
  },
  "office.sign_in": () => {
    if (!state.services.includes("ai:3")) state.services.push("ai:3");
    return { url: "https://openrouter.example.com/auth" };
  },
  "office.sign_in_code": () => {
    if (!state.services.includes("ai:3")) state.services.push("ai:3");
    return { id: "ai:3", state: "fine" };
  },
  "office.service": ({ params }) => serviceModels(String(params.service) as MockService),
  "office.service_key": () => ({ state: "fine" }),
  "office.check_service": () => ({ state: "fine" }),
  "office.price": () => ok,
  "office.mark_embedding": () => ok,
  "office.remove_service": ({ params }) => {
    state.services = state.services.filter((id) => id !== String(params.service));
    return ok;
  },
  "office.storage": () => ({
    connected: state.cloud,
    drivers: [
      { id: "google_drive", label: "Google Drive" },
      { id: "proton_drive", label: "Proton Drive" },
    ],
    services: state.cloud ? [DRIVE] : [],
    backup: state.cloud ? DRIVE.id : null,
    pending: state.cloud ? null : { url: "https://www.example.com/device", code: "ABCD-EFGH" },
    connecting: false,
    failed: false,
  }),
  "office.connect_storage": () => ok,
  "office.backup_target": () => ok,
  "office.papers_place": () => ok,
  "office.papers_folder": ({ body }) => {
    const refused = folderRefusal(body.name);
    if (refused) throw new ApiError(422, refused);
    DRIVE.papers_folder = body.name;
    return ok;
  },
  "office.backup_folder": ({ body }) => {
    const refused = sharing ? "shared" : folderRefusal(body.name);
    if (refused) throw new ApiError(422, refused);
    DRIVE.backup_folder = body.name;
    return ok;
  },
  "office.ask_lease": () => {
    if (sharing) sharing = { ...sharing, state: "asking" };
    return ok;
  },
  "office.withdraw_ask": () => {
    if (sharing) sharing = { ...sharing, state: "reader" };
    return ok;
  },
  "office.hand_over": () => {
    if (sharing) sharing = { ...sharing, state: "reader", who: "sam", machine: "sam-laptop" };
    return ok;
  },
  "office.take_over": () => {
    if (sharing) sharing = { ...sharing, state: "claiming" };
    return ok;
  },
  "office.choose_version": ({ body }) => {
    if (sharing) {
      const other = sharing.versions.filter((v) => v.stem !== body.stem);
      sharing = { ...sharing, state: "here", versions: [], set_aside: other };
    }
    return ok;
  },
  "office.delete_set_aside": () => {
    if (sharing) sharing = { ...sharing, set_aside: [] };
    return ok;
  },
  "office.other_data": () => ({
    vaults: [{ id: "vault-kim", users: ["kim"] }],
    by_path: byPath,
    unsaved: true,
    synced_at: at(today, "07:30"),
  }),
  "office.look_for_data": ({ body }) => {
    if (body.name !== "Backups/autodo") throw new ApiError(422, "not_found");
    return { id: "vault-moved", users: ["kim"] };
  },
  "office.replace_data": ({ body }) => {
    if (body.password !== "synthetic-password") throw new ApiError(422, "refused");
    return ok;
  },
  "office.disconnect_storage": () => {
    state.cloud = false;
    return ok;
  },
  "office.check": () => ({ state: "fine" }),
  "office.remove": () => ok,
  "office.backup": () => ok,
  "office.tailscale_key": ({ body }) => {
    tailscaleMock(body.key);
    return ok;
  },
  "office.tailscale_tailnet": ({ body }) => {
    if (body.on && !tailscaleMock().set) throw new ApiError(422, "no_tailscale_key");
    tailnetOn = body.on;
    return ok;
  },
  "office.tailscale_paused": ({ body }) => {
    pauseMock(body.paused);
    return ok;
  },
  "office.privacy": () => ({
    spent: eur(312),
    limit: mockLimit(),
    hide_names: state.hideNames,
    online: Boolean(choice(state.model, 0) && !choice(state.model, 0)?.here),
    model: choice(state.model, 0)?.name ?? null,
    sent: [
      {
        id: "p1",
        at: at(today, "08:12"),
        workload: "memory.update",
        fields: ["subject", "body"],
        masked: 8,
      },
      { id: "p2", at: at(today, "08:12"), workload: "todo.how", fields: ["text"], masked: 4 },
      { id: "p3", at: at(today, "07:40"), workload: "mail.triage", fields: ["subject", "body"], masked: 3 },
    ],
    recorder: state.recorder && {
      by: state.recorder.by,
      until: at("2026-12-10", "09:40"),
      calls: state.recorder.calls.map(({ id, at, workload, sure, problem }) => ({
        id,
        at,
        workload,
        sure,
        problem,
      })),
    },
    tasks: state.model
      ? [
          {
            workload: "mail.triage",
            answers: 412,
            unusable: 2,
            unsure: 31,
            median_ms: 1300,
            cost_micro: 370_000,
          },
          {
            workload: "document.extract_fields",
            answers: 58,
            unusable: 7,
            unsure: 9,
            median_ms: 4600,
            cost_micro: 310_000,
          },
          {
            workload: "chat.respond",
            answers: 24,
            unusable: 0,
            unsure: 2,
            median_ms: 2200,
            cost_micro: 70_000,
          },
        ]
      : [],
  }),
  "office.record": () => {
    recording();
    return ok;
  },
  "office.stop_recording": () => {
    state.recorder = null;
    return ok;
  },
  "office.recorded": ({ params }) => recordedCall(String(params.call)),
  "office.try_hiding": ({ params }) => {
    const asked = recordedCall(String(params.call));
    const found = recordedCalls.find((c) => c.id === asked.id);
    if (!found || asked.online) throw new ApiError(404, "not_found");
    return { instructions: found.instructions, input: found.input, hidden: found.hidden };
  },
  "office.hide_names": ({ body }) => {
    state.hideNames = body.on;
    return ok;
  },
  "office.installation": () => ({
    name: "autodo-home",
    address: "https://autodo-home.local",
    lan: true,
    hostnames: ["autodo-home.local"],
    tailnet: tailnetOn ? TAILNET : null,
    certificate: { until: "2027-03-14T00:00:00Z", fingerprint: "AB:CD" },
    version: {
      running: state.running,
      check: state.check,
      checked_at: state.checked ?? at(today, "06:00"),
      newer: state.update?.version ?? null,
      failed: false,
      update: state.update,
    },
    logins: state.logins.map((name) =>
      name === "alex"
        ? { name, you: true, called: state.called, picture: mockPicture(), passkeys: state.passkeys.length }
        : {
            name,
            you: false,
            called: name === "sam" ? "Sam" : name,
            picture: false,
            passkeys: 0,
          },
    ),
  }),
  "office.health": () => ({
    health: [
      ...(state.failedJob ? [FAILED_JOB] : []),
      {
        check: "storage",
        state: "fine",
        says: [
          { code: "storage.where", facts: { where: "/state/storage", driver: "local_dir" }, at: null },
          { code: "lease.single", facts: {} as Record<string, string>, at: null },
        ],
        fixes: [],
      },
      {
        check: "mail",
        state: "fine",
        says: [{ code: "mail.fine", facts: { count: 2 }, at: null }],
        fixes: [],
      },
      {
        check: "disk-space",
        state: "fine",
        says: [
          { code: "space.free", facts: { path: "/state", free: 41 * 1024 ** 3, percent: 34 }, at: null },
        ],
        fixes: [],
      },
    ],
  }),
  "office.check_release": () => {
    state.checked = at(today, "09:30");
    return {
      running: state.running,
      check: true,
      checked_at: state.checked,
      newer: null,
      failed: false,
      update: null,
    };
  },
  "office.release_check": ({ body }) => {
    state.check = body.on;
    return ok;
  },
  "office.update": ({ body }) => {
    if (state.update) state.update = { ...state.update, wanted: body.on, went_back: false };
    updateAsked(body.on);
    return ok;
  },
  "office.rename": () => ok,
  "office.network": () => ok,
  "office.add_login": ({ body }) => {
    if (body.password.length < 12 || body.password !== body.password2 || state.logins.includes(body.name))
      throw new ApiError(422, "refused");
    state.logins.push(body.name);
    return ok;
  },
  "office.password": ({ body }) => {
    if (body.password.length < 12 || body.password !== body.password2) throw new ApiError(422, "refused");
    return ok;
  },
  "office.remove_login": ({ params }) => {
    state.logins = state.logins.filter((n) => n !== params.name);
    return ok;
  },
  "office.areas": () => ({ areas: mockAreas().map(areaView), next_stock: nextStock(mockAreas()) }),
  "office.add_area": ({ body }) => {
    const charter = checkCharter(body.charter);
    const name = checkName(body.name);
    const made: MockArea = {
      id: Math.max(0, ...mockAreas().map((a) => a.id)) + 1,
      name,
      stock: nextStock(mockAreas()),
      default: false,
      charter,
      earlier: [],
    };
    setMockAreas([...mockAreas(), made]);
    return areaView(made);
  },
  "office.change_area": ({ params, body }) => {
    const area = areaOf(params.area);
    const name = checkName(body.name, area.id);
    const charter = checkCharter(body.charter);
    const earlier =
      charter !== area.charter && area.charter
        ? [{ text: area.charter, by: state.called, at: new Date().toISOString() }, ...area.earlier]
        : area.earlier;
    changeArea(area.id, { name, charter, earlier });
    return ok;
  },
  "office.area_paper": ({ params, body }) => {
    changeArea(areaOf(params.area).id, { stock: body.stock });
    return ok;
  },
  "office.area_todos": ({ params, body }) => {
    changeArea(areaOf(params.area).id, { todos: body.mode });
    return ok;
  },
  "office.default_area": ({ params }) => {
    const area = areaOf(params.area);
    setMockAreas(mockAreas().map((a) => ({ ...a, default: a.id === area.id })));
    return ok;
  },
  "office.remove_area": ({ params }) => {
    const area = areaOf(params.area);
    if (area.default) throw new ApiError(422, "default");
    if (ITEMS[area.id]) throw new ApiError(422, "not_empty");
    setMockAreas(mockAreas().filter((a) => a.id !== area.id));
    return ok;
  },
  "office.profile": () => ({
    user: "alex",
    called: state.called,
    picture: mockPicture(),
    passkeys: state.passkeys,
    passkey_here: true,
    phones: state.phones,
  }),
  "office.call_me": ({ body }) => {
    if (!body.name.trim() || body.name.length > 64) throw new ApiError(422, "invalid", { name: "invalid" });
    state.called = body.name.trim();
    return ok;
  },
  "office.own_password": ({ body }) => {
    if (body.password.length < 12 || body.password !== body.password2)
      throw new ApiError(422, "invalid", { password: "invalid" });
    return ok;
  },
  "office.set_picture": () => {
    setMockPicture(true);
    return ok;
  },
  "office.remove_picture": () => {
    setMockPicture(false);
    return ok;
  },
  "office.passkey_options": () => ({
    options: {
      challenge: "c3ludGhldGlj",
      rp: { id: "localhost", name: "autodo" },
      user: { id: "YWxleA", name: "alex", displayName: state.called },
      pubKeyCredParams: [{ type: "public-key", alg: -7 }],
      extensions: { prf: { eval: { first: "c2FsdA" } } },
    },
  }),
  "office.add_passkey": ({ body }) => {
    if (!body.prf) throw new ApiError(422, "no_prf");
    const added: PasskeyView = {
      id: `pk${state.passkeys.length + 10}`,
      label: body.label,
      host: "localhost",
      added: at(today, "09:30"),
      last_used: null,
      in_use: true,
    };
    state.passkeys.push(added);
    return added;
  },
  "office.remove_passkey": ({ params }) => {
    state.passkeys = state.passkeys.filter((k) => k.id !== params.passkey);
    return ok;
  },
  "office.add_phone": ({ body }) => {
    const id = `ph${state.phones.length + 10}`;
    state.phones.push({ id, name: body.name, added: at(today, "09:30"), last_asked: null });
    return { id, key: "synthetic" };
  },
  "office.remove_phone": ({ params }) => {
    state.phones = state.phones.filter((x) => x.id !== params.phone);
    return ok;
  },
  "office.add_a_phone": () => ({
    address: "https://autodo.example-tailnet.ts.net",
    fingerprint: null,
    code: "autodo://connect?u=https://autodo.example-tailnet.ts.net",
  }),
};
