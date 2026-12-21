import type { Mocks } from "../../app/mocks";
import { world } from "../../world";
import { areaId, inArea } from "../../world/answers";
import { eventsFollowing } from "../calendar/mock";
import { worldCard, worldQuestions } from "../today/mock";
import type {
  Added,
  Endpoints,
  FolderChoice,
  FolderTile,
  InboxLook,
  PaperDetail,
  PaperRow,
} from "./contract";

type Paper = (typeof world.papers)[number];
type Year = "2026" | "2025" | "older";

const key = (name: string) => name.toLowerCase();

function fact(p: Paper): string | null {
  const found = p.facts.find(([k]) => k === "Amount") ?? p.facts[1];
  return found ? found[1] : null;
}

/** Where a paper was moved to in this session, by id (ARC-025, ARC-027). */
const moved: Record<string, string> = {};
const movedArea: Record<string, number> = {};
const removed = new Set<string>();
/** The world's business records: kept seven years, so no Remove (ARC-012). */
const KEPT = new Set(["Bills", "Receipts", "Invoices", "Tax"]);

function row(p: Paper): PaperRow {
  return {
    id: p.id,
    area: movedArea[p.id] ?? areaId(p.area),
    title: p.title,
    day: p.day,
    folder: moved[p.id] ?? `${p.folder} / ${p.sub}`,
    fact: fact(p),
  };
}

const choices: FolderChoice[] = world.areas.flatMap((a, side) =>
  world.folders
    .filter((f) => f.counts["2026"][side] || f.counts["2025"][side])
    .flatMap((f) => [
      { area: a.id, path: f.name, name: f.name, parent: null, roomy: true },
      ...f.subs.map((sub) => ({
        area: a.id,
        path: `${f.name} / ${sub}`,
        name: sub,
        parent: f.name,
        roomy: true,
      })),
    ]),
);

function inYear(p: Paper, year: string | null | undefined): boolean {
  if (!year) return true;
  if (year === "older") return Number(p.year) < 2025;
  return p.year === year;
}

/** The world's counts per folder: the prototype's numbers, split over the subfolders. */
function count(
  folder: (typeof world.folders)[number],
  year: string | null | undefined,
  area?: number | null,
) {
  const years: Year[] =
    year === "2026" || year === "2025" || year === "older" ? [year] : ["2026", "2025", "older"];
  const sides = area === 1 ? [0] : area === 2 ? [1] : [0, 1];
  return years.reduce((sum, y) => sum + sides.reduce((s, i) => s + (folder.counts[y][i] ?? 0), 0), 0);
}

/** The world's fact names as the API's read keys, and a folder's papers as a kind. */
const READ_KEY: Record<string, string> = { Who: "who", Amount: "amount", Dated: "date", Ends: "end_date" };
const KIND_OF: Record<string, string> = {
  Bills: "invoice",
  Receipts: "receipt",
  Contracts: "contract",
  Invoices: "invoice",
  Letters: "letter",
};

function detail(p: Paper): PaperDetail {
  const kind = KIND_OF[p.folder];
  const read = [
    ...(kind ? [{ key: "type", value: kind, word: null, day: null }] : []),
    ...p.facts
      .filter(([k]) => k in READ_KEY)
      .map(([k, value]) => ({ key: READ_KEY[k] ?? k, value, word: null, day: null })),
  ];
  return {
    row: row(p),
    file: `/api/papers/${p.id}/file`,
    kind: "pdf",
    read,
    corrected: [],
    linked: p.links,
    questions: worldQuestions("papers", p.id),
    todos: p.card ? [worldCard(p.card)].filter((c) => c !== null) : [],
    events: eventsFollowing("papers", p.id),
    where: { where: p.where, why: p.why, labels: [], moved_to: null },
    keep_until: KEPT.has(p.folder) ? "2033-12-31" : null,
    warranty: null,
    folders: choices,
  };
}

function paperOf(id: unknown): Paper {
  const p = world.papers.find((x) => x.id === id) ?? world.papers[0];
  if (!p) throw new Error("the world has no papers");
  return p;
}

/** Files from the Inbox folder that need a look (ARC-026), newest first; answered ones by id. */
function looks(): InboxLook[] {
  return [...world.inbox]
    .sort((a, b) => b.at.localeCompare(a.at))
    .filter((x) => !answered.has(x.id))
    .map((x) => {
      const paper = world.papers.find((p) => p.id === x.paper);
      return {
        id: x.id,
        name: x.name,
        area: areaId(x.area),
        kind: x.kind,
        statement: x.statement,
        paper: paper?.id ?? null,
        folder: paper ? `${paper.folder} / ${paper.sub}` : null,
      };
    });
}
const answered = new Set<string>();

let added: Added | null = null;
const corrections: Record<string, Record<string, string>> = {};

export const mock: Mocks<Endpoints> = {
  "papers.home": ({ query }) => ({
    years: ["2026", "2025", "older"],
    folders: world.folders.map((f) => ({
      id: key(f.name),
      name: f.name,
      count: count(f, query?.year, query?.area),
    })),
    just_in: world.papers
      .filter((p) => p.fresh && !removed.has(p.id) && inArea(p.area, query?.area))
      .map(row),
    inbox: looks().filter((x) => query?.area === undefined || query.area === null || x.area === query.area),
  }),
  "papers.inbox_area": ({ params, body }) => {
    const id = String(params.file);
    if (body.undo) answered.delete(id);
    else answered.add(id);
    return { came_from: areaId("household") ?? 0, mark: "low confidence" };
  },
  "papers.folder": ({ params, query }) => {
    const [top, sub] = String(params.folder).split("/");
    const folder = world.folders.find((f) => key(f.name) === top);
    const total = folder ? count(folder, query?.year, query?.area) : 0;
    const papers = world.papers
      .filter((p) => folder && p.folder === folder.name && (!sub || key(p.sub) === sub))
      .filter((p) => inArea(p.area, query?.area) && inYear(p, query?.year));
    const subs: FolderTile[] = (folder?.subs ?? []).map((name, i, all) => ({
      id: `${top}/${key(name)}`,
      name,
      count: i === all.length - 1 ? Math.ceil(total / all.length) : Math.floor(total / all.length),
    }));
    const name = sub ? (folder?.subs.find((s) => key(s) === sub) ?? sub) : (folder?.name ?? top ?? "");
    return {
      id: String(params.folder),
      name,
      parent: sub && folder ? { id: top ?? "", name: folder.name } : null,
      subfolders: sub ? [] : subs,
      papers: papers.map(row),
      more: Math.max(
        0,
        (sub ? (subs.find((s) => s.id === params.folder)?.count ?? 0) : total) - papers.length,
      ),
    };
  },
  "papers.get": ({ params }) => {
    const p = world.papers.find((x) => x.id === params.paper) ?? world.papers[0];
    if (!p) throw new Error("the world has no papers");
    const found = detail(p);
    const fixed = corrections[p.id] ?? {};
    return {
      ...found,
      read: found.read.map((f) => ({ ...f, value: fixed[f.key] ?? f.value })),
      corrected: Object.keys(fixed) as PaperDetail["corrected"],
    };
  },
  "papers.correct": ({ params, body }) => {
    const id = String(params.paper);
    corrections[id] = { ...corrections[id], [String(params.key)]: body.value };
    const p = world.papers.find((x) => x.id === id) ?? world.papers[0];
    if (!p) throw new Error("the world has no papers");
    const found = detail(p);
    const fixed = corrections[id] ?? {};
    return {
      ...found,
      read: found.read.map((f) => ({ ...f, value: fixed[f.key] ?? f.value })),
      corrected: Object.keys(fixed) as PaperDetail["corrected"],
    };
  },
  "papers.move": ({ params, body }) => {
    const p = paperOf(params.paper);
    const before = row(p);
    moved[p.id] = body.folder ?? before.folder;
    if (body.area !== null && body.area !== undefined) movedArea[p.id] = body.area;
    return { came_from: before.folder, came_from_area: before.area ?? 0, paper: detail(p) };
  },
  "papers.remove": ({ params }) => {
    removed.add(String(params.paper));
    return { action: String(params.paper) };
  },
  "papers.undo_remove": ({ params }) => {
    removed.delete(String(params.action));
    return { ok: true as const };
  },
  "papers.add": ({ query }) => {
    added = { id: "new", state: "reading", area: query?.area ?? 1, folder: null, paper: null, error: null };
    return added;
  },
  "papers.added": () => {
    const eneco = world.papers.find((p) => p.id === "eneco");
    added = {
      id: "new",
      state: "filed",
      area: added?.area ?? 1,
      folder: "Bills / Energy",
      paper: eneco?.id ?? null,
      error: null,
    };
    return added;
  },
};
