import { ApiError } from "../../app/api";
import type { Mocks } from "../../app/mocks";
import { world } from "../../world";
import { areaId } from "../../world/answers";
import { eventsFollowing } from "../calendar/mock";
import type { Card } from "../today/contract";
import { worldCard, worldQuestions } from "../today/mock";
import type { Endpoints, MailRow } from "./contract";

type WorldMail = (typeof world.mail)[number];

/** Mail put away in this session, as the instance keeps it (MTR-023). */
const away = new Set<string>();
/** Mail that asks which kind of mail it is, and the answers given (MTR-030.b). */
const asking = new Set<string>();
export const kinds: Record<string, string> = {};
/** Mail a todo was made from in this session (MTR-033). */
const made = new Set<string>();

/** Let a mail of the world ask which kind of mail it is, for a test. */
export function askKind(id: string): void {
  asking.add(id);
}

/** Mail always put away as noise in this session (MTR-044): in no folder, only counted. */
const noise = new Set<string>();

/** Sent mail whose wait ended in this session (MTR-039). */
const ended = new Set<string>();

/** Mail moved to another area in this session, by id (MTR-028). */
const areas: Record<string, number> = {};

export function resetMailMock(): void {
  away.clear();
  asking.clear();
  made.clear();
  ended.clear();
  noise.clear();
  for (const id of Object.keys(kinds)) delete kinds[id];
  for (const id of Object.keys(areas)) delete areas[id];
}

function areaOf(m: WorldMail): number | null {
  return areas[m.id] ?? areaId(m.area);
}

function folderOf(m: WorldMail): WorldMail["folder"] | null {
  if (noise.has(m.id)) return null;
  if (made.has(m.id)) return "needs_you";
  if (m.folder === "waiting" && ended.has(m.id)) return "put_away";
  return m.folder === "for_reading" && away.has(m.id) ? "put_away" : m.folder;
}

/** The day a mail's todo comes on Today, when it is not there yet (MTR-045). */
function laterOf(m: WorldMail): string | null {
  return world.cards.find((c) => c.id === m.card)?.later ?? null;
}

function row(m: WorldMail): MailRow {
  return {
    id: m.id,
    area: areaOf(m),
    sender: m.from,
    at: m.at,
    subject: m.subject,
    summary: m.short,
    on_today: m.card !== null && !laterOf(m),
    on_today_from: laterOf(m),
    sent: m.folder === "waiting",
  };
}

function find(id: string | number): WorldMail {
  const m = world.mail.find((x) => x.id === String(id));
  if (!m) throw new Error(`the world has no mail ${id}`);
  return m;
}

/** The todo autodo writes from a mail on request, in the mock: the subject as its title. */
function madeCard(m: WorldMail): Card {
  return {
    id: `todo:made-${m.id}`,
    area: areaOf(m),
    kind: "do",
    problem: false,
    title: m.subject,
    why: null,
    due: null,
    since: null,
    open_label: null,
    done_label: null,
    answers: [],
    stamp: "done",
    can_later: true,
    can_drop: true,
    can_skip: true,
    goes_to: null,
    fix: null,
    cause: null,
    proposal: null,
    asks: null,
    later: null,
  };
}

export const mock: Mocks<Endpoints> = {
  "mail.list": ({ query }) => {
    const mail = world.mail.filter(
      (m) => query?.area === null || query?.area === undefined || areaOf(m) === query.area,
    );
    const folder = query?.folder ?? "needs_you";
    const count = (f: string) => mail.filter((m) => folderOf(m) === f).length;
    return {
      counts: {
        needs_you: count("needs_you"),
        for_reading: count("for_reading"),
        waiting: count("waiting"),
        put_away: count("put_away"),
      },
      rows: mail.filter((m) => folderOf(m) === folder).map(row),
      noise: 14,
    };
  },
  "mail.get": ({ params }) => {
    const m = find(params.mail);
    const folder = folderOf(m);
    // Noise is in no folder, and the instance does not open it (MTR-021).
    if (folder === null) throw new ApiError(404, "not_found");
    return {
      row: row(m),
      folder,
      address: m.address,
      subject: `Re: ${m.subject}`,
      in_short: m.short,
      todos: made.has(m.id)
        ? [madeCard(m)]
        : m.card === null
          ? []
          : [worldCard(m.card)].filter((c) => c !== null),
      events: eventsFollowing("mail", m.id),
      questions: worldQuestions("mail", m.id),
      asks_kind: asking.has(m.id),
      body: m.body.map((text) => ({ kind: "paragraph" as const, runs: [{ text, href: null }], label: "" })),
      webmail: {
        name: "Proton Mail" as const,
        url: `https://mail.proton.me/u/0/all-mail#begin=${Date.parse(m.at) / 1000 - 1}&end=${Date.parse(m.at) / 1000 + 1}`,
      },
      attachments: m.attachments,
      where: { where: m.where, why: m.why, labels: [], moved_to: null },
      can_put_away: folder === "for_reading",
      can_make_todo: m.card === null && !asking.has(m.id) && !made.has(m.id) && m.folder !== "waiting",
      no_todo: m.folder === "needs_you" ? "not_found" : "nothing",
      waits: folder === "waiting" ? { since: m.at, ask: m.ask ?? null, follow_up_days: 5 } : null,
    };
  },
  "mail.put_away": ({ params }) => {
    away.add(String(params.mail));
    return { ok: true };
  },
  "mail.move": ({ params, body }) => {
    const m = find(params.mail);
    const from = areaOf(m) ?? body.area;
    areas[m.id] = body.area;
    return { came_from_area: from };
  },
  "mail.kind": ({ params, body }) => {
    asking.delete(String(params.mail));
    kinds[String(params.mail)] = body.kind;
    if (body.kind === "noise") noise.add(String(params.mail));
    const undo = { was: null, before: [], had_example: false, review: "low confidence", reason: null };
    return { undo: body.kind === "noise" ? undo : null };
  },
  "mail.make_todo": ({ params }) => {
    const m = find(params.mail);
    made.add(m.id);
    return { action: 1, was: m.folder === "needs_you" ? "action" : "fyi", events: [] };
  },
  "mail.unmake_todo": ({ params }) => {
    made.delete(String(params.mail));
    return { ok: true };
  },
  "mail.end_wait": ({ params }) => {
    ended.add(String(params.mail));
    return { ok: true };
  },
  "mail.wait_undo": ({ params }) => {
    ended.delete(String(params.mail));
    return { ok: true };
  },
  "mail.always_away": ({ params }) => {
    noise.add(String(params.mail));
    return { was: "fyi", before: [], had_example: false, review: null, reason: null };
  },
  "mail.always_away_undo": ({ params, body }) => {
    noise.delete(String(params.mail));
    if (body.was === null) asking.add(String(params.mail));
    return { ok: true };
  },
  "mail.undo": ({ params }) => {
    away.delete(String(params.mail));
    return { ok: true };
  },
  "mail.put_all_away": ({ body }) => {
    const done = body.mails.filter((id) => {
      const m = world.mail.find((w) => w.id === id);
      return m !== undefined && folderOf(m) === "for_reading";
    });
    for (const id of done) away.add(id);
    return { put_away: done };
  },
  "mail.take_all_back": ({ body }) => {
    for (const id of body.mails) away.delete(id);
    return { ok: true };
  },
};
