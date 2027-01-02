import type { Mocks } from "../../app/mocks";
import { world } from "../../world";
import { areaId, inArea } from "../../world/answers";
import type { Endpoints, Line } from "./contract";

type WorldLine = (typeof world.receipt)[number];

/** What was put back in this session of the mocks, by line id. */
const back = new Set<string>();

function line(l: WorldLine): Line {
  const putBack = back.has(l.id);
  return {
    id: l.id,
    area: areaId(l.area),
    place: l.place,
    at: l.at,
    how: l.how,
    code: l.code,
    titles: l.titles,
    count: l.count,
    payments: null,
    reason: l.reason,
    stamp: putBack ? "put_back" : l.stamp,
    undo: l.undo === "never" ? "never" : putBack ? "done" : "can",
    error: null,
  };
}

export const mock: Mocks<Endpoints> = {
  "receipt.list": ({ query }) => {
    const lines = world.receipt.filter(
      (l) => inArea(l.area, query?.area) && (!query?.how || l.how === query.how),
    );
    const count = (place: string, since = "") =>
      lines
        .filter((l) => l.place === place && l.at >= since && !back.has(l.id))
        .reduce((n, l) => n + l.count, 0);
    const counted = (since?: string) => {
      const counts = {
        mail: count("mail", since),
        papers: count("papers", since),
        money: count("money", since),
      };
      return { all: counts.mail + counts.papers + counts.money, ...counts };
    };
    const shown = lines.filter((l) => !query?.place || l.place === query.place);
    const days = [...new Set(shown.map((l) => l.at.slice(0, 10)))];
    return {
      counts: counted(),
      since_yesterday: counted("2026-12-08"),
      days: days.map((day) => ({ day, lines: shown.filter((l) => l.at.startsWith(day)).map(line) })),
    };
  },
  "receipt.members": ({ params }) => {
    const found = world.receipt.find((l) => l.id === params.line);
    if (!found) return { lines: [] };
    return {
      lines: found.members.map((title, n) => ({
        ...line(found),
        id: `${found.id}-${n}`,
        titles: [title],
        count: 1,
      })),
    };
  },
  "receipt.put_back": ({ params }) => {
    back.add(String(params.line));
    return { ok: true };
  },
  "receipt.undo": ({ params }) => {
    back.delete(String(params.line));
    return { ok: true };
  },
};
