import type { Mocks } from "../../app/mocks";
import { type WorldEvent, world } from "../../world";
import { areaId, eur, inArea } from "../../world/answers";
import { worldCard, worldQuestions } from "../today/mock";
import type { Changed, Day, DueLine, Endpoints, EventLine, Feed, Link, Week } from "./contract";
import { mondayOf, plusDays, weekKey, weekOf } from "./dates";

type State = EventLine["state"] | "gone";

/** The feed as the mock starts: on at home, fetched by Thunderbird, not public. */
const FEED: Feed = {
  on: true,
  last_fetch_at: "2026-12-09T07:12:00Z",
  last_fetch_client: "Thunderbird",
  areas: null,
  public: false,
  plain_titles: false,
  has_key: false,
  public_host: null,
  public_problem: null,
};

/** The made-up name Tailscale gives autodo once the public feed is up (CAL-009). */
const HOST = "autodo.example-tailnet.ts.net:8443";
/** The app on the tailnet, while "Open on your tailnet" is on (WEB-006). */
export const TAILNET = "https://autodo.example-tailnet.ts.net";

/** What was pressed in the mock: events changed, added or taken out, and actions to undo. */
const state = {
  events: new Map<string, EventLine>(),
  actions: new Map<string, { id: string; before: EventLine | null }>(),
  next: 1,
  feed: FEED,
};

function link(e: WorldEvent): Link | null {
  const mail = e.mail ? world.mail.find((m) => m.id === e.mail) : undefined;
  if (mail) return { place: "mail", id: mail.id, title: `${mail.from}, ${mail.subject}` };
  const paper = e.paper ? world.papers.find((p) => p.id === e.paper) : undefined;
  return paper ? { place: "papers", id: paper.id, title: paper.title } : null;
}

function line(e: WorldEvent): EventLine {
  return {
    id: e.id,
    title: e.title,
    day: e.day,
    all_day: e.start === null,
    start: e.start,
    end: e.end,
    end_day: null,
    last_day: e.last_day ?? null,
    place: e.place,
    state: e.state,
    area: areaId(e.area),
    link: link(e),
  };
}

/** Start again from the world. */
export function resetCalendarMock(): void {
  state.events = new Map(world.events.map((e) => [e.id, line(e)]));
  state.actions.clear();
  state.next = 1;
  state.feed = FEED;
}
resetCalendarMock();

const gone = new Set<string>();

function shown(): EventLine[] {
  return [...state.events.values()].filter((e) => !gone.has(e.id));
}

/** The events that follow up a mail or paper of the world, as an opened mail or paper shows them (MTR-043.a). */
export function eventsFollowing(place: "mail" | "papers", id: string): EventLine[] {
  return shown()
    .filter((e) => e.link?.place === place && e.link.id === id)
    .sort(order);
}

/** What is due from the world: its todos with a due date, a deadline and the end of a VAT period. */
function dues(area: number | null | undefined): DueLine[] {
  const todos: DueLine[] = world.cards
    .filter((c) => c.kind === "task" && c.due && inArea(c.area, area) && worldCard(c.id))
    .map((c) => ({
      day: c.due ?? "",
      kind: "todo",
      title: c.title,
      what: null,
      key: null,
      area: areaId(c.area),
      card: c.id,
      subject: null,
      vat: null,
      link: null,
    }));
  const rest: DueLine[] = [
    {
      day: "2026-12-15",
      kind: "deadline",
      title: "Family car",
      what: "Inspection due",
      key: null,
      area: areaId("household"),
      card: null,
      subject: "car",
      vat: null,
      link: null,
    },
    {
      day: "2026-12-31",
      kind: "vat",
      title: "Business",
      what: "2026-Q4",
      key: "2026-Q4",
      area: areaId("business"),
      card: null,
      subject: null,
      vat: eur(128400),
      link: { place: "money", id: "vat", title: "VAT this quarter" },
    },
  ];
  return [...todos, ...rest.filter((d) => area === null || area === undefined || d.area === area)];
}

/** Whether an event is on a day: its first, or any day up to its last (EVT-013). */
function spans(e: EventLine, day: string): boolean {
  return e.day === day || (e.last_day !== null && e.day <= day && day <= e.last_day);
}

function order(a: EventLine, b: EventLine): number {
  return Number(b.all_day) - Number(a.all_day) || (a.start ?? "").localeCompare(b.start ?? "");
}

function week(query: { area?: number | null; week?: string | null } | undefined): Week {
  const area = query?.area;
  const key = query?.week;
  const match = key?.match(/^(\d{4})-W(\d{2})$/);
  let first = mondayOf(world.today);
  if (match) {
    // The Monday of that ISO week: the week of 4 January, moved on.
    const jan4 = `${match[1]}-01-04`;
    first = plusDays(mondayOf(jan4), (Number(match[2]) - 1) * 7);
  }
  const all = dues(area);
  const days: Day[] = Array.from({ length: 7 }, (_, i) => {
    const day = plusDays(first, i);
    return {
      day,
      events: shown()
        .filter((e) => spans(e, day) && (area === null || area === undefined || e.area === area))
        .sort(order),
      due: all.filter((d) => d.day === day),
    };
  });
  const { year, number } = weekOf(first);
  return {
    year,
    number,
    first,
    last: plusDays(first, 6),
    today: world.today,
    time_zone: "Europe/Amsterdam",
    days,
  };
}

function find(id: string): EventLine {
  const found = state.events.get(id);
  if (!found || gone.has(id)) throw new Error(`the world has no event ${id}`);
  return found;
}

/** Change an event and keep what it was, for Undo. */
function change(
  id: string,
  next: EventLine | null,
  query: { area?: number | null; week?: string | null } | undefined,
  to: State = next?.state ?? "gone",
): Changed {
  const before = state.events.get(id) ?? null;
  const action = `a${state.next++}`;
  state.actions.set(action, { id, before: before && !gone.has(id) ? before : null });
  if (to === "gone" || next === null) gone.add(id);
  else {
    gone.delete(id);
    state.events.set(id, next);
  }
  return { week: week(query), action, event: id };
}

export const mock: Mocks<Endpoints> = {
  "calendar.week": ({ query }) => week(query),
  "calendar.event": ({ params }) => {
    const event = find(String(params.event));
    const source = world.events.find((e) => e.id === event.id);
    const mail = source?.mail ? world.mail.find((m) => m.id === source.mail) : undefined;
    return {
      event,
      at_hand: source?.at_hand ?? { note: null, copy_values: [], link: null, link_label: null },
      time_zone: "Europe/Amsterdam",
      sources: event.link ? [event.link] : [],
      mail: mail
        ? {
            id: mail.id,
            sender: mail.from,
            address: mail.address,
            at: mail.at,
            subject: mail.subject,
            body: mail.body.map((text) => ({
              kind: "paragraph" as const,
              runs: [{ text, href: null }],
              label: "",
            })),
            webmail: null,
          }
        : null,
      questions: worldQuestions("calendar", event.id),
      todos: [source?.card ? worldCard(source.card) : null].filter((c) => c !== null),
    };
  },
  "calendar.add": ({ query, body }) => {
    const id = `new${state.next}`;
    const made: EventLine = {
      id,
      title: body.title,
      day: body.day,
      all_day: !body.start,
      start: body.start ?? null,
      end: body.end ?? null,
      end_day: null,
      last_day: body.last_day ?? null,
      place: body.place ?? null,
      state: "planned",
      area: body.area ?? areaId("household"),
      link: null,
    };
    return { ...change(id, made, query), week: week({ ...query, week: weekKey(body.day) }) };
  },
  "calendar.change": ({ params, query, body }) => {
    const was = find(String(params.event));
    const allDay = body.all_day ?? was.all_day;
    const next: EventLine = {
      ...was,
      title: body.title ?? was.title,
      day: body.day ?? was.day,
      all_day: allDay,
      start: allDay ? null : (body.start ?? was.start),
      end: allDay ? null : (body.end ?? was.end),
      place: body.place === undefined ? was.place : body.place,
      area: body.area ?? was.area,
    };
    const changed = change(was.id, next, query);
    return { ...changed, week: week({ ...query, week: weekKey(next.day) }) };
  },
  "calendar.keep": ({ params, query }) => {
    const was = find(String(params.event));
    return change(was.id, { ...was, state: "planned" }, query);
  },
  "calendar.cancel": ({ params, query }) => {
    const was = find(String(params.event));
    return change(was.id, { ...was, state: "cancelled" }, query);
  },
  "calendar.not_right": ({ params, query }) => change(String(params.event), null, query),
  "calendar.remove": ({ params, query }) => change(String(params.event), null, query),
  "calendar.undo": ({ params, query }) => {
    const done = state.actions.get(String(params.action));
    if (done) {
      if (done.before) {
        gone.delete(done.id);
        state.events.set(done.id, done.before);
      } else gone.add(done.id);
      state.actions.delete(String(params.action));
    }
    return { week: week(query), action: null, event: done?.id ?? null };
  },
  "calendar.feed": () => state.feed,
  "calendar.feed_new": () => {
    state.feed = { ...state.feed, on: true, last_fetch_at: null, last_fetch_client: null };
    return { ...feedUrls(), feed: state.feed };
  },
  "calendar.feed_off": () => {
    state.feed = { ...state.feed, on: false, public: false, public_host: null };
    return state.feed;
  },
  "calendar.feed_public": ({ body }) => {
    const hasKey = state.feed.has_key || !!body.tailscale_key;
    const turnedOn = body.public && !state.feed.public;
    state.feed = {
      ...state.feed,
      on: true,
      has_key: hasKey,
      public: body.public,
      plain_titles: body.plain_titles ?? false,
      public_host: body.public && !feedPaused ? HOST : null,
      public_problem: body.public && feedPaused ? "paused" : null,
    };
    if (turnedOn) return { ...feedUrls(), feed: state.feed };
    return { url: "", public_path: null, feed: state.feed };
  },
};

/** Whether the public feed is paused from Connections (CAL-013). */
let feedPaused = false;

/** The Tailscale key on Connections (CAL-010): kept with the feed, so both screens agree. */
export function tailscaleMock(key?: string | null): {
  set: boolean;
  host: string | null;
  paused: boolean;
  feed: boolean;
} {
  if (key !== undefined) {
    const has = !!key?.trim();
    const live = has && state.feed.public && !feedPaused;
    state.feed = { ...state.feed, has_key: has, public_host: live ? HOST : null };
  }
  return {
    set: state.feed.has_key,
    host: state.feed.public_host,
    paused: feedPaused,
    feed: state.feed.public,
  };
}

/** Pause the public feed for everyone from Connections, or turn it on again (CAL-013). */
export function pauseMock(paused: boolean): void {
  feedPaused = paused;
  const live = state.feed.has_key && state.feed.public && !paused;
  state.feed = {
    ...state.feed,
    public_host: live ? HOST : null,
    public_problem: paused && state.feed.public ? "paused" : null,
  };
}

/** A new link, at home and, with the public feed on, for Proton or Google Calendar (CAL-005). */
function feedUrls(): { url: string; public_path: string | null } {
  const token = "k3Vx8NpTb4q7Rw2LmXc9";
  return {
    url: `https://autodo.home.example/calendar/${token}.ics`,
    public_path: state.feed.public ? `/feed/${token}.ics` : null,
  };
}

/** The events of a day in view that are planned or a Maybe, for Today's block (BRF-020). */
export function eventsOn(day: string, area: number | null | undefined): EventLine[] {
  return shown()
    .filter(
      (e) =>
        spans(e, day) && e.state !== "cancelled" && (area === null || area === undefined || e.area === area),
    )
    .sort(order);
}
