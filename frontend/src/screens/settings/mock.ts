import { ApiError } from "../../app/api";
import type { Mocks } from "../../app/mocks";
import { world } from "../../world";
import type { Endpoints, Problem, Setting } from "./contract";

/**
 * The settings store as the frontend sees it with every slice's settings registered (the backend's
 * registry plus the ones Trust and Today add), built from the synthetic world. Values change in memory.
 */
type Value = Setting["value"];
type Def = Omit<Setting, "value" | "changed"> & { value?: Value };

function def(d: Partial<Def> & Pick<Def, "key" | "group" | "kind" | "name" | "help" | "default">): Def {
  return {
    scope: "instance",
    restart: false,
    options: [],
    low: null,
    high: null,
    unit: null,
    optional: false,
    ...d,
  };
}

function definitions(): Def[] {
  return [
    def({
      key: "you.name",
      group: "You",
      kind: "text",
      scope: "user",
      name: "What I call you",
      help: "Used in the report and in drafts.",
      default: world.user.name,
      low: 1,
      high: 64,
    }),
    def({
      key: "region.language",
      group: "Regional settings",
      kind: "choice",
      name: "Language",
      help: "The screens, and what I write and ask the AI in, for everyone on this computer.",
      default: "en",
      options: ["en", "nl"],
    }),
    def({
      key: "region.time_format",
      group: "Regional settings",
      kind: "choice",
      name: "Time format",
      help: "13:30 or 1:30 PM, on every screen.",
      default: "24h",
      options: ["24h", "12h"],
    }),
    def({
      key: "trust.level",
      group: "Trust",
      kind: "choice",
      name: "How much I do on my own",
      help: "Sets every kind of action that can be undone. For the rest I always ask.",
      default: "when_sure",
      options: ["ask_first", "when_sure", "whenever_can"],
    }),
    def({
      key: "trust.undo_days",
      group: "Trust",
      kind: "number",
      name: "How long you can put things back",
      help: "After this, a line under Put away can no longer be undone.",
      default: 30,
      low: 7,
      high: 365,
      unit: "days",
    }),
    def({
      key: "trust.raise_after",
      group: "Trust",
      kind: "number",
      name: "Propose more after this many kept actions",
      help: "How many actions you kept before I ask to do more on my own.",
      default: 10,
      low: 1,
      high: 1000,
      unit: "actions",
    }),
    def({
      key: "mail.check_minutes",
      group: "Mail",
      kind: "number",
      name: "How often I look for new mail",
      help: "Shorter is quicker, and costs a little more.",
      default: 15,
      low: 5,
      high: 1440,
      unit: "minutes",
    }),
    def({
      key: "mail.follow_up_days",
      group: "Mail",
      kind: "choice",
      name: "Follow up on mail you sent",
      help: "When a mail you sent asks something and no answer comes in this many days, I put a todo on Today. Off: I don't wait for answers.",
      default: "5",
      options: ["off", "3", "5", "7", "14"],
      unit: "days",
    }),
    def({
      key: "mail.noise_folder",
      group: "Mail",
      kind: "text",
      name: "Folder for newsletters",
      help: "Where mail that asks nothing of you goes.",
      default: "Newsletters",
      value: "Reading",
    }),
    def({
      key: "papers.inbox_area",
      group: "Papers",
      kind: "choice",
      name: "Area for files in the inbox",
      help: "Where a file goes when I cannot tell its area.",
      default: null,
      optional: true,
      options: world.areas.map((a) => a.key),
    }),
    def({
      key: "backup.every_minutes",
      group: "Papers",
      kind: "number",
      name: "How often I make a backup",
      help: "I upload a copy only when something changed since the last one.",
      default: 60,
      low: 15,
      high: 1440,
      unit: "minutes",
    }),
    def({
      key: "money.exchange_rates",
      group: "Money",
      kind: "switch",
      name: "Fetch exchange rates",
      help: "Daily rates from the ECB, to show amounts in other currencies.",
      default: false,
    }),
    def({
      key: "ai.monthly_limit",
      group: "AI and privacy",
      kind: "amount",
      name: "Most I may spend on AI in a month",
      help: "When it is reached I stop and tell you. Empty is no limit.",
      default: null,
      value: "10.00",
      low: "0.00",
      optional: true,
    }),
    def({
      key: "ai.currency",
      group: "AI and privacy",
      kind: "text",
      name: "Currency of AI costs",
      help: "The three letters of the currency your AI services bill in.",
      default: "USD",
    }),
    def({
      key: "ai.hide_names",
      group: "AI and privacy",
      kind: "switch",
      name: "Hide names first",
      help: "Before anything goes to an AI service, I hide names as well as numbers.",
      default: true,
    }),
    def({
      key: "computer.name",
      group: "This installation",
      kind: "text",
      name: "Name of this computer",
      help: "Shown in the audit log and when you share with another computer.",
      default: "autodo",
      value: "alex-laptop",
      low: 1,
      high: 64,
    }),
    def({
      key: "computer.lan",
      group: "This installation",
      kind: "switch",
      name: "Open on the home network",
      help: "Off: only this computer can open autodo.",
      default: false,
    }),
    def({
      key: "computer.tailnet",
      group: "This installation",
      kind: "switch",
      name: "Open on your tailnet",
      help: "On: your devices on your Tailscale network open autodo from anywhere, with your login. Needs the Tailscale key in Connections.",
      default: false,
    }),
    def({
      key: "computer.hostnames",
      group: "This installation",
      kind: "list",
      name: "Names on the certificate",
      help: "Host names or addresses other devices use to reach autodo. Use local names, such as laptop.local: any other name makes a new certificate, which each device must trust again.",
      default: [],
      restart: true,
    }),
    def({
      key: "look.night_shift",
      group: "Look",
      kind: "choice",
      scope: "user",
      name: "Night shift",
      help: "The dark version of the page.",
      default: "follow_device",
      options: ["follow_device", "always", "never"],
    }),
    def({
      key: "look.text_size",
      group: "Look",
      kind: "choice",
      scope: "user",
      name: "Text size",
      help: "Large makes everything a step bigger.",
      default: "normal",
      options: ["normal", "large"],
    }),
    def({
      key: "look.motion",
      group: "Look",
      kind: "switch",
      scope: "user",
      name: "Things move when they change",
      help: "Off keeps the page still.",
      default: true,
    }),
  ];
}

const state = { defs: definitions(), values: new Map<string, Value>(), revision: 0 };

export function resetSettingsMock(): void {
  state.defs = definitions();
  state.values = new Map(
    state.defs.filter((d) => d.value !== undefined).map((d) => [d.key, d.value as Value]),
  );
  state.revision = 0;
}
resetSettingsMock();

/** A setting's value in the mock store, for other screens' mocks that show it (CFG-038). */
export function mockSetting(key: string): Value | undefined {
  const d = state.defs.find((x) => x.key === key);
  if (!d) return undefined;
  return state.values.has(key) ? (state.values.get(key) as Value) : d.default;
}

function current(d: Def): Setting {
  const value = state.values.has(d.key) ? (state.values.get(d.key) as Value) : d.default;
  const { value: _seed, ...rest } = d;
  return { ...rest, value, changed: JSON.stringify(value) !== JSON.stringify(d.default) };
}

function show(value: Value): string {
  if (value === null) return "";
  if (typeof value === "boolean") return value ? "on" : "off";
  if (Array.isArray(value)) return value.join(", ");
  return String(value);
}

class Refused {
  constructor(
    readonly code: string,
    readonly low: number | string | null = null,
    readonly high: number | string | null = null,
    readonly options: string[] = [],
  ) {}
}

function parse(d: Def, raw: string): Value {
  const text = raw.trim();
  if (!text && d.kind !== "list") {
    if (d.optional) return null;
    throw new Refused("empty");
  }
  const range = (n: number) => {
    if ((typeof d.low === "number" && n < d.low) || (typeof d.high === "number" && n > d.high))
      throw new Refused("out_of_range", d.low, d.high);
    if (
      (typeof d.low === "string" && n < Number(d.low)) ||
      (typeof d.high === "string" && n > Number(d.high))
    )
      throw new Refused("out_of_range", d.low, d.high);
  };
  switch (d.kind) {
    case "number": {
      if (!/^-?\d+$/.test(text)) throw new Refused("not_a_number");
      range(Number(text));
      return Number(text);
    }
    case "amount": {
      if (!/^-?\d+(\.\d+)?$/.test(text)) throw new Refused("not_a_number");
      if ((text.split(".")[1] ?? "").length > 2) throw new Refused("invalid");
      range(Number(text));
      return Number(text).toFixed(2);
    }
    case "choice": {
      const found = d.options.find((o) => o.toLowerCase() === text.toLowerCase());
      if (!found) throw new Refused("not_an_option", null, null, d.options);
      return found;
    }
    case "switch": {
      if (!/^(on|off)$/i.test(text)) throw new Refused("not_on_or_off");
      return text.toLowerCase() === "on";
    }
    case "list":
      return [
        ...new Set(
          text
            .split(",")
            .map((s) => s.trim())
            .filter(Boolean),
        ),
      ];
    default: {
      if (typeof d.high === "number" && text.length > d.high)
        throw new Refused("out_of_range", d.low, d.high);
      return text;
    }
  }
}

function accept(d: Def, value: Value): Value {
  if (value === null) {
    if (d.optional) return null;
    throw new Refused("empty");
  }
  if (typeof value === "boolean") {
    if (d.kind === "switch") return value;
    throw new Refused("invalid");
  }
  return parse(d, Array.isArray(value) ? value.join(", ") : String(value));
}

function put(key: string, value: Value): Setting {
  const d = state.defs.find((x) => x.key === key);
  if (!d) throw new ApiError(404, "not_found");
  const before = current(d);
  try {
    const next = accept(d, value);
    if (JSON.stringify(next) !== JSON.stringify(before.value)) {
      if (JSON.stringify(next) === JSON.stringify(d.default)) state.values.delete(key);
      else state.values.set(key, next);
      state.revision += 1;
    }
  } catch (found) {
    if (!(found instanceof Refused)) throw found;
    throw new ApiError(
      422,
      found.code,
      {},
      { low: found.low, high: found.high, options: found.options, kept: before.value },
    );
  }
  return current(d);
}

function writeText(): string {
  const lines = [
    "# autodo settings. One setting on a line: key = value",
    "# A line you leave out keeps the value it has.",
  ];
  let group = "";
  for (const d of state.defs) {
    if (d.group !== group) {
      group = d.group;
      lines.push("", `# ${group}`);
    }
    lines.push(`${d.key} = ${show(current(d).value)}`.trimEnd());
  }
  return `${lines.join("\n")}\n`;
}

function nearest(key: string): string | null {
  const keys = state.defs.map((d) => d.key);
  const score = (a: string, b: string) => {
    let same = 0;
    for (let i = 0; i < Math.min(a.length, b.length); i++) if (a[i] === b[i]) same++;
    return same / Math.max(a.length, b.length);
  };
  const best = keys.map((k) => [k, score(key, k)] as const).sort((a, b) => b[1] - a[1])[0];
  return best && best[1] >= 0.75 ? best[0] : null;
}

function checkText(text: string): { problems: Problem[]; changes: Map<string, Value> } {
  const problems: Problem[] = [];
  const changes = new Map<string, Value>();
  const seen = new Map<string, number>();
  const blank = { key: null, suggestion: null, other: null, low: null, high: null, options: [] };
  for (const [i, raw] of text.split("\n").entries()) {
    const line = raw.trim();
    const n = i + 1;
    if (!line || line.startsWith("#")) continue;
    const m = line.match(/^([^=\s]+)\s*=\s*(.*)$/);
    if (!m) {
      problems.push({ ...blank, line: n, code: "unreadable" });
      continue;
    }
    const key = m[1] ?? "";
    const d = state.defs.find((x) => x.key === key);
    if (!d) {
      problems.push({ ...blank, line: n, code: "unknown_key", key, suggestion: nearest(key) });
      continue;
    }
    const other = seen.get(key);
    if (other) {
      problems.push({ ...blank, line: n, code: "duplicate", key, other });
      continue;
    }
    seen.set(key, n);
    try {
      const value = parse(d, m[2] ?? "");
      if (JSON.stringify(value) !== JSON.stringify(current(d).value)) changes.set(key, value);
    } catch (found) {
      if (!(found instanceof Refused)) throw found;
      problems.push({
        ...blank,
        line: n,
        code: found.code as Problem["code"],
        key,
        low: found.low,
        high: found.high,
        options: found.options,
      });
    }
  }
  return { problems, changes: problems.length ? new Map() : changes };
}

export const mock: Mocks<Endpoints> = {
  "settings.list": () => ({ settings: state.defs.map(current), revision: state.revision }),
  "settings.set": ({ params, body }) => put(String(params.key), body.value),
  "settings.reset": ({ params }) => {
    const d = state.defs.find((x) => x.key === String(params.key));
    if (!d) throw new ApiError(404, "not_found");
    return put(d.key, d.default);
  },
  "settings.text": () => ({ text: writeText(), revision: state.revision }),
  "settings.check": ({ body }) => {
    const found = checkText(body.text);
    return { problems: found.problems, changes: found.changes.size };
  },
  "settings.save": ({ body }) => {
    if (body.revision !== state.revision) throw new ApiError(409, "stale");
    const found = checkText(body.text);
    if (found.problems.length) throw new ApiError(422, "wrong_lines", {}, { problems: found.problems });
    for (const [key, value] of found.changes) {
      const d = state.defs.find((x) => x.key === key);
      if (!d) continue;
      if (JSON.stringify(value) === JSON.stringify(d.default)) state.values.delete(key);
      else state.values.set(key, value);
    }
    if (found.changes.size) state.revision += 1;
    return { changes: found.changes.size, revision: state.revision };
  },
};
