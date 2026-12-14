import type { Mocks } from "../../app/mocks";
import { world } from "../../world";
import { areaId } from "../../world/answers";
import { worldCard } from "../today/mock";
import type { Endpoints, MailRow } from "./contract";

type WorldMail = (typeof world.mail)[number];

/** Mail put away in this session, as the instance keeps it (MTR-023). */
const away = new Set<string>();
/** Mail that asks which kind of mail it is, and the answers given (MTR-030.b). */
const asking = new Set<string>();
export const kinds: Record<string, string> = {};

/** Let a mail of the world ask which kind of mail it is, for a test. */
export function askKind(id: string): void {
  asking.add(id);
}

/** Mail moved to another area in this session, by id (MTR-028). */
const areas: Record<string, number> = {};

export function resetMailMock(): void {
  away.clear();
  asking.clear();
  for (const id of Object.keys(kinds)) delete kinds[id];
  for (const id of Object.keys(areas)) delete areas[id];
}

function areaOf(m: WorldMail): number | null {
  return areas[m.id] ?? areaId(m.area);
}

function folderOf(m: WorldMail): WorldMail["folder"] {
  return m.folder === "for_reading" && away.has(m.id) ? "put_away" : m.folder;
}

function row(m: WorldMail): MailRow {
  return {
    id: m.id,
    area: areaOf(m),
    sender: m.from,
    at: m.at,
    summary: m.short,
    on_today: m.card !== null,
  };
}

function find(id: string | number): WorldMail {
  const m = world.mail.find((x) => x.id === String(id));
  if (!m) throw new Error(`the world has no mail ${id}`);
  return m;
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
        put_away: count("put_away"),
      },
      rows: mail.filter((m) => folderOf(m) === folder).map(row),
      noise: 14,
    };
  },
  "mail.get": ({ params }) => {
    const m = find(params.mail);
    const folder = folderOf(m);
    return {
      row: row(m),
      folder,
      address: m.address,
      subject: `Re: ${m.subject}`,
      in_short: m.short,
      todos: m.card === null ? [] : [worldCard(m.card)].filter((c) => c !== null),
      asks_kind: asking.has(m.id),
      body: m.body.map((text) => ({ kind: "paragraph" as const, runs: [{ text, href: null }], label: "" })),
      webmail: { name: "Proton Mail" as const, url: `https://mail.proton.me/u/0/all-mail/${m.id}` },
      attachments: m.attachments,
      where: { where: m.where, why: m.why, labels: [], moved_to: null },
      can_put_away: folder === "for_reading",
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
    return { ok: true };
  },
  "mail.undo": ({ params }) => {
    away.delete(String(params.mail));
    return { ok: true };
  },
};
