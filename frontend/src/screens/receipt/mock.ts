import type { Mocks } from "../../app/mocks";
import { world } from "../../world";
import { areaId, inArea } from "../../world/answers";
import type { Endpoints, Line } from "./contract";

function line(l: (typeof world.receipt)[number]): Line {
  return {
    id: l.id,
    area: areaId(l.area),
    place: l.place,
    at: l.at,
    text: l.text,
    count: l.count,
    stamp: l.stamp,
    undo: l.undo,
  };
}

export const mock: Mocks<Endpoints> = {
  "receipt.list": ({ query }) => {
    const lines = world.receipt.filter((l) => inArea(l.area, query?.area));
    const count = (place: string) => lines.filter((l) => l.place === place).length;
    const shown = lines.filter((l) => !query?.place || l.place === query.place);
    const days = [...new Set(shown.map((l) => l.at.slice(0, 10)))];
    return {
      counts: { all: lines.length, mail: count("mail"), papers: count("papers"), money: count("money") },
      days: days.map((day) => ({ day, lines: shown.filter((l) => l.at.startsWith(day)).map(line) })),
    };
  },
  "receipt.members": ({ params }) => {
    const found = world.receipt.find((l) => l.id === params.line);
    return {
      lines: (found?.members ?? []).map((text, n) => ({
        ...line({ ...(found as (typeof world.receipt)[number]), id: `${params.line}-${n}`, text, count: 1 }),
      })),
    };
  },
  "receipt.put_back": () => ({ ok: true }),
  "receipt.undo": () => ({ ok: true }),
};
