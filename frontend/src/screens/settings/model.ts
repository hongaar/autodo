import { ApiError, client } from "../../app/api";
import type { Vars } from "../../app/i18n";
import { type Endpoints, endpoints, type Problem, type Setting } from "./contract";

/** The `detail` of a refused value (contract `Refusal`): why, and the value that was kept. */
interface Refusal {
  low: number | string | null;
  high: number | string | null;
  options: string[];
  kept: Setting["value"];
}

export const api = client<Endpoints>(endpoints);

export type Value = Setting["value"];
type T = (key: string, vars?: Vars) => string;

/** A setting's own words in the catalogue: `setting.<key>.<part>`, one entry for all areas' papers. */
function own(t: T, setting: Setting, part: "name" | "help", fallback: string): string {
  const key = `setting.${setting.key.replace(/^areas\.[^.]+\./, "areas.{area}.")}.${part}`;
  const found = t(key, { area: setting.area ?? "" });
  return found === key ? fallback : found;
}

/** A setting's name in the page's language. */
export function settingName(t: T, setting: Setting): string {
  return own(t, setting, "name", setting.name);
}

/** What a setting does, in the page's language. */
export function settingHelp(t: T, setting: Setting): string {
  return own(t, setting, "help", setting.help);
}

/** A choice's option as words: the catalogue's, else the option key itself. */
export function optionLabel(t: T, setting: Setting, option: string): string {
  const own = setting.key.startsWith("areas.")
    ? `settings.option.paper.${option}`
    : `settings.option.${setting.key}.${option}`;
  const found = t(own);
  return found === own ? option : found;
}

/** A value as the user reads it in a sentence or a row. */
export function shown(t: T, setting: Setting, value: Value): string {
  if (value === null) return t("settings.option.none");
  if (typeof value === "boolean") return t(value ? "settings.option.on" : "settings.option.off");
  if (Array.isArray(value)) return value.join(", ");
  if (setting.kind === "choice") return optionLabel(t, setting, String(value));
  return String(value);
}

/** A value as the text and the fields write it. */
export function raw(value: Value): string {
  if (value === null) return "";
  if (typeof value === "boolean") return value ? "on" : "off";
  if (Array.isArray(value)) return value.join(", ");
  return String(value);
}

interface Why {
  code: string;
  low?: number | string | null;
  high?: number | string | null;
  options?: string[];
  kind?: Setting["kind"];
}

/** Why a value is refused, in words (SET-012): the frontend writes the sentence from the code. */
export function why(t: T, found: Why): string {
  const { code, low = null, high = null, options = [] } = found;
  if (code === "out_of_range") {
    if (found.kind === "text" && high !== null) return t("settings.refused.too_long", { high });
    if (low !== null && high !== null) return t("settings.refused.out_of_range", { low, high });
    if (low !== null) return t("settings.refused.at_least", { low });
    return t("settings.refused.at_most", { high: high ?? "" });
  }
  if (code === "not_an_option") return t("settings.refused.not_an_option", { options: options.join(", ") });
  const key = `settings.refused.${code}`;
  const text = t(key);
  return text === key ? t("settings.refused.invalid") : text;
}

/** The line under a refused field: why, and what was kept ("This has to be from 2 to 30. I kept 7."). */
export function refusalLine(t: T, setting: Setting, error: unknown): string {
  if (!(error instanceof ApiError) || error.status !== 422) return t("settings.refused.failed");
  const detail = (error.detail ?? {}) as Partial<Refusal>;
  const reason = why(t, {
    code: error.code,
    low: detail.low,
    high: detail.high,
    options: detail.options,
    kind: setting.kind,
  });
  const kept = detail.kept === undefined ? setting.value : detail.kept;
  const keptLine =
    kept === null || kept === ""
      ? t("settings.kept_nothing")
      : t("settings.kept", { value: shown(t, setting, kept) });
  return `${reason} ${keptLine}`;
}

/** A wrong line of the text, in words (SET-008). */
export function problemLine(t: T, problem: Problem): string {
  if (problem.code === "unknown_key") {
    const unknown = t("settings.refused.unknown_key", { key: problem.key ?? "" });
    return problem.suggestion
      ? `${unknown} ${t("settings.refused.suggestion", { suggestion: problem.suggestion })}`
      : unknown;
  }
  if (problem.code === "duplicate") return t("settings.refused.duplicate", { other: problem.other ?? "" });
  return why(t, problem);
}

const HEADER = [
  "# autodo settings. One setting on a line: key = value",
  "# A line you leave out keeps the value it has.",
  "# The areas.<area> keys follow the area's name, so they change when an area is renamed.",
];

/** The text with its comments in the page's language (LNG-002.e). Comments are ignored when the text is
 * read back, and every line keeps its place, so problems still point at the right line. */
export function commentsIn(t: T, text: string): string {
  return text
    .split("\n")
    .map((line) => {
      const header = HEADER.indexOf(line);
      if (header >= 0) return `# ${t(`settings.text.header.${header + 1}`)}`;
      if (!line.startsWith("# ")) return line;
      const key = `settings.group.${line.slice(2)}`;
      const group = t(key);
      return group === key ? line : `# ${group}`;
    })
    .join("\n");
}
