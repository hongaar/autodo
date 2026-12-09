import type { Mocks } from "../../app/mocks";
import { world } from "../../world";
import { areaId, inArea } from "../../world/answers";
import type { Card, Endpoints } from "./contract";

function card(c: (typeof world.cards)[number]): Card {
  return {
    id: c.id,
    area: areaId(c.area),
    kind: c.kind,
    title: c.title,
    why: c.why,
    due: c.due,
    detailed: c.detailed,
    detail_label: c.detailLabel,
    done_label: c.doneLabel,
    answers: c.answers.map((label) => ({ id: label.toLowerCase(), label })),
    stamp: c.stamp,
    can_later: c.kind !== "failure",
  };
}

const ok = { ok: true } as const;

export const mock: Mocks<Endpoints> = {
  "today.get": ({ query }) => {
    const cards = world.cards.filter((c) => inArea(c.area, query?.area));
    const dueToday = cards.some((c) => c.due === world.today);
    return {
      weather: dueToday ? "rain" : cards.length >= 3 ? "cloudy" : cards.length ? "mostly_clear" : "clear",
      cards: cards.map(card),
      outlook: [],
      put_away: { mail: 19, papers: 4, money: 6 },
    };
  },
  "today.card": ({ params }) => {
    const c = world.cards.find((x) => x.id === params.card) ?? world.cards[0];
    if (!c) throw new Error("the world has no cards");
    return {
      card: card(c),
      meta: c.meta,
      body: c.body,
      facts: c.facts.map(([key, value]) => ({ key, value })),
      steps: c.steps,
      go: c.go,
      copy_values: c.copy.map(([key, value]) => ({ key, value })),
      sources: c.sources,
    };
  },
  "today.done": () => ok,
  "today.answer": () => ok,
  "today.later": () => ok,
  "today.not_for_me": () => ok,
  "today.undo": () => ok,
};
