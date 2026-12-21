import { fact, type Mocks } from "../../app/mocks";
import { type AreaKey, world } from "../../world";
import { areaId, eur, inArea } from "../../world/answers";
import { worldQuestions } from "../today/mock";
import type { Answered, Asked, Endpoints, Group, Link, Match, Step, Turn } from "./contract";

/**
 * Find's mock answers, from the world and the prototype's find board. A match's id is
 * `<kind>:<world id>`, since the world reuses ids across places (`eneco` is a mail, a paper and a
 * payment); links carry the world id, as the other screens know it.
 */

type Kind = Match["kind"];

interface Item {
  match: Match;
  areaKey: AreaKey | null;
  hay: string;
}

const items: Item[] = [
  ...world.subjects.map((s) => ({
    match: {
      id: `subject:${s.key}`,
      area: areaId(s.area),
      kind: "subject" as Kind,
      title: s.name,
      line: s.kind,
      day: null,
      amount: null,
    },
    areaKey: s.area,
    hay: `${s.name} ${s.kind} ${s.facts
      .filter((f) => !f.sensitive)
      .map((f) => f.text)
      .join(" ")}`,
  })),
  ...world.mail.map((m) => ({
    match: {
      id: `mail:${m.id}`,
      area: areaId(m.area),
      kind: "mail" as Kind,
      title: `${m.from}: ${m.subject}`,
      line: m.from,
      day: m.at.slice(0, 10),
      amount: null,
    },
    areaKey: m.area,
    hay: `${m.from} ${m.subject} ${m.short}`,
  })),
  ...world.papers.map((p) => ({
    match: {
      id: `papers:${p.id}`,
      area: areaId(p.area),
      kind: "papers" as Kind,
      title: p.title,
      line: `${p.folder}, ${p.sub}`,
      day: p.day,
      amount: null,
    },
    areaKey: p.area,
    hay: `${p.title} ${p.folder} ${p.sub} ${p.facts.map((f) => f.join(" ")).join(" ")}`,
  })),
  ...world.payments.map((p) => ({
    match: {
      id: `money:${p.id}`,
      area: areaId(p.area),
      kind: "money" as Kind,
      title: p.who,
      line: p.says,
      day: p.day,
      amount: eur(p.amount),
    },
    areaKey: p.area,
    hay: `${p.who} ${p.says} ${p.matched ?? ""}`,
  })),
];

const searched = (about: string, count: number): Step => ({
  tool: "search.find",
  about,
  summary: `${count} found`,
  failed: false,
});

/** The prototype's answers; a question sharing two or more words with one gets it. */
const ANSWERS: { question: string; text: string; sources: Link[]; steps: Step[] }[] = [
  {
    question: "How much did I spend on energy this year?",
    text: "€ 1.612,40 so far in 2026, over 11 Eneco bills. That is about € 147 a month, roughly € 9 a month more than last year.",
    sources: [
      { place: "papers", id: "papers:eneco", title: "Eneco, bill for November" },
      { place: "money", id: "money:eneco", title: "Direct debit of € 142,10 to Eneco" },
    ],
    steps: [searched("energy bill 2026", 11), searched("Eneco", 11)],
  },
  {
    question: "When does Noor's passport run out?",
    text: "18 April 2027. Renewing takes about a week at the municipality, and you need a new photo.",
    sources: [],
    steps: [searched("passport", 1)],
  },
  {
    question: "Did Studio Vos pay the last invoice?",
    text: "Not yet. Invoice 2026-031 for € 2.420,00 was sent on 1 December and is due on 31 December. The one before it, 2026-029, was paid on 9 December.",
    sources: [
      { place: "money", id: "money:vos", title: "Payment of € 1.210,00 from Studio Vos" },
      { place: "mail", id: "mail:vos", title: "Mail from Studio Vos, 7 Dec" },
    ],
    steps: [searched("Studio Vos invoice", 2), searched("Studio Vos", 1)],
  },
];

/** Follow-ups the prototype knows, asked on after an answer (CHT-025). */
const FOLLOW_UPS: { question: string; text: string; steps: Step[] }[] = [
  {
    question: "And last year?",
    text: "€ 1.648,90 in 2025, over 12 Eneco bills. December was the highest, € 171,20.",
    steps: [searched("energy bill 2025", 12)],
  },
];

const words = (text: string) =>
  text
    .toLowerCase()
    .replace(/[?'.,]/g, "")
    .split(/\s+/)
    .filter(Boolean);

function turnTo(question: string): Turn {
  const follow = FOLLOW_UPS.find((f) => words(f.question).join(" ") === words(question).join(" "));
  if (follow)
    return { question, state: "answered", text: follow.text, known: true, sources: [], steps: follow.steps };
  const asked = words(question).filter((w) => w.length > 2);
  let best: (typeof ANSWERS)[number] | undefined;
  let score = 1;
  for (const a of ANSWERS) {
    const shared = asked.filter((w) => words(a.question).includes(w)).length;
    if (shared > score) {
      score = shared;
      best = a;
    }
  }
  return {
    question,
    state: "answered",
    text: best ? best.text : "I looked, and I can't answer that from what I have.",
    known: best !== undefined,
    sources: best ? best.sources : [],
    steps: best ? best.steps : [searched(question, 0)],
  };
}

function conversation(id: string, area: number | null): Answered {
  const questions = state.questions[id] ?? [];
  return { id, area: area ?? 1, question: questions[0] ?? "", turns: questions.map(turnTo) };
}

/** The world's earlier chats, newest first: the three the prototype answers, then older ones for Show all. */
const OLDER = [
  "When does the car need its inspection?",
  "What did daycare cost in November?",
  "Which bills are still open?",
  "How much VAT do I owe this quarter?",
  "When did we last pay the water board?",
];

const firstAsked = (): Asked[] =>
  [...ANSWERS.map((a) => a.question), ...OLDER].map((question, n) => ({
    id: `q${n + 1}`,
    question,
    at: `2026-12-0${8 - n}T09:00:00`,
  }));

const state = {
  asked: firstAsked(),
  questions: Object.fromEntries(firstAsked().map((a) => [a.id, [a.question]])) as Record<string, string[]>,
};

function group(found: Item[], kind: Kind, shown: number): Group {
  const all = found.filter((i) => i.match.kind === kind);
  return { matches: all.slice(0, shown).map((i) => i.match), more: Math.max(0, all.length - shown) };
}

function worldId(id: string): string {
  return id.slice(id.indexOf(":") + 1);
}

export const mock: Mocks<Endpoints> = {
  "find.search": ({ query }) => {
    const q = words(query?.q ?? "");
    const found = q.length
      ? items.filter(
          (i) =>
            inArea(i.areaKey, query?.area) &&
            q.every((w) => `${i.match.title} ${i.hay}`.toLowerCase().includes(w)),
        )
      : [];
    const place = query?.place ?? null;
    const empty: Group = { matches: [], more: 0 };
    const answer = {
      subjects: empty,
      mail: empty,
      papers: empty,
      money: empty,
      can_ask: q.length >= 2,
    };
    if (place) return { ...answer, [place]: group(found, place, 20) };
    return {
      ...answer,
      subjects: group(found, "subject", 3),
      mail: group(found, "mail", 3),
      papers: group(found, "papers", 3),
      money: group(found, "money", 3),
    };
  },
  "find.item": ({ params }) => {
    const id = String(params.item);
    const kind = id.slice(0, id.indexOf(":")) as Kind;
    const key = worldId(id);
    if (kind === "mail") {
      const m = world.mail.find((x) => x.id === key);
      if (m) {
        return {
          id,
          area: areaId(m.area),
          place: "mail",
          questions: worldQuestions("mail", key),
          title: `${m.from}: ${m.subject}`,
          short: m.short,
          facts: [fact("From", m.from), fact("Date", m.at.slice(0, 10))],
          link: { place: "mail", id: m.id, title: m.subject },
        };
      }
    }
    if (kind === "papers") {
      const p = world.papers.find((x) => x.id === key);
      if (p) {
        return {
          id,
          area: areaId(p.area),
          place: "papers",
          questions: worldQuestions("papers", key),
          title: p.title,
          short: null,
          facts: [...p.facts.map(([k, v]) => fact(k, v)), fact("Folder", `${p.folder}, ${p.sub}`)],
          link: { place: "papers", id: p.id, title: p.title },
        };
      }
    }
    const p = world.payments.find((x) => x.id === key) ?? world.payments[0];
    if (!p) throw new Error("the world has no payments");
    return {
      id,
      area: areaId(p.area),
      place: "money",
      questions: worldQuestions("money", key),
      title: p.who,
      short: null,
      facts: [
        fact("Date", p.day),
        fact("Says", p.says),
        p.matched ? fact("Matched to", p.matched) : fact("Paper", ""),
      ],
      link: { place: "money", id: p.id, title: p.who },
    };
  },
  "find.subject": ({ params }) => {
    const key = worldId(String(params.subject));
    const s = world.subjects.find((x) => x.key === key) ?? world.subjects[0];
    if (!s) throw new Error("the world has no subjects");
    const about = (text: string) => text.toLowerCase().includes(s.name.toLowerCase());
    return {
      id: `subject:${s.key}`,
      area: areaId(s.area),
      name: s.name,
      kind: s.kind,
      knows: s.facts.map((f, n) => ({
        id: `${s.key}-${n}`,
        label: null,
        text: f.text,
        sensitive: f.sensitive,
      })),
      mail: world.mail.filter((m) => about(`${m.from} ${m.subject}`)).length,
      papers: world.papers.filter((p) => about(p.title)).length,
      money: world.payments.filter((p) => about(p.who)).length,
    };
  },
  "find.ask": ({ body }) => {
    const id = `q${state.asked.length + 1}`;
    state.asked.unshift({ id, question: body.question, at: `${world.today}T12:00:00` });
    state.questions[id] = [body.question];
    return conversation(id, body.area ?? null);
  },
  "find.answer": ({ params }) => {
    const id = String(params.conversation);
    if (!state.questions[id]) throw new Error("no such question");
    return conversation(id, null);
  },
  "find.ask_on": ({ params, body }) => {
    const id = String(params.conversation);
    state.questions[id] = [...(state.questions[id] ?? []), body.question];
    return conversation(id, null);
  },
  "find.stop": ({ params }) => conversation(String(params.conversation), null),
  "find.asked": ({ query }) => {
    const asked = query?.all ? state.asked : state.asked.slice(0, 5);
    return { asked, more: state.asked.length - asked.length, tries: ["eneco", "noor", "studio vos"] };
  },
};

/** Back to the world's three questions, between component tests. */
export function resetFindMock(): void {
  state.asked = firstAsked();
  state.questions = Object.fromEntries(firstAsked().map((a) => [a.id, [a.question]]));
}
