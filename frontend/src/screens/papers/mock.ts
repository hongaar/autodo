import type { Mocks } from "../../app/mocks";
import { world } from "../../world";
import { areaId, inArea } from "../../world/answers";
import type { Endpoints, PaperRow } from "./contract";

function row(p: (typeof world.papers)[number]): PaperRow {
  return { id: p.id, area: areaId(p.area), title: p.title, day: p.day, folder: p.folder };
}

type Year = "2026" | "2025" | "older";

function count(
  folder: (typeof world.folders)[number],
  year: string | null | undefined,
  area: number | null | undefined,
) {
  const years: Year[] =
    year === "2026" || year === "2025" || year === "older" ? [year] : ["2026", "2025", "older"];
  const sides = area === 1 ? [0] : area === 2 ? [1] : [0, 1];
  return years.reduce((sum, y) => sum + sides.reduce((s, i) => s + (folder.counts[y][i] ?? 0), 0), 0);
}

export const mock: Mocks<Endpoints> = {
  "papers.home": ({ query }) => ({
    years: ["2026", "2025", "older"],
    folders: world.folders
      .map((f) => ({ id: f.name.toLowerCase(), name: f.name, count: count(f, query?.year, query?.area) }))
      .filter((f) => f.count > 0),
    just_in: world.papers.filter((p) => p.fresh && inArea(p.area, query?.area)).map(row),
  }),
  "papers.folder": ({ params, query }) => {
    const folder = world.folders.find((f) => f.name.toLowerCase() === String(params.folder));
    return {
      id: String(params.folder),
      name: folder?.name ?? String(params.folder),
      parent: null,
      subfolders: (folder?.subs ?? []).map((name) => ({ id: name.toLowerCase(), name, count: 0 })),
      papers: world.papers
        .filter((p) => p.folder === folder?.name && inArea(p.area, query?.area))
        .filter((p) => !query?.year || p.year === query.year)
        .map(row),
    };
  },
  "papers.get": ({ params }) => {
    const p = world.papers.find((x) => x.id === params.paper) ?? world.papers[0];
    if (!p) throw new Error("the world has no papers");
    return {
      row: row(p),
      file: `/api/papers/${p.id}/file`,
      kind: "pdf",
      read: p.facts.map(([key, value]) => ({ key, value })),
      linked: p.links,
      where: { where: p.where, why: p.why },
    };
  },
};
