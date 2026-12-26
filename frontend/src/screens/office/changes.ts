/** The Logbook's lines (USR-015): each in the page's language, from its code, count and facts. */

import type { Vars } from "../../app/i18n";
import { factVars, said } from "../../app/sentence";
import type { LogbookLine } from "./contract";

type T = (key: string, vars?: Vars) => string;

/** Who made a change: a login by name, or the words for autodo itself or the recovery key. */
export function who(t: T, actor: string): string {
  if (actor.startsWith("user:")) return actor.slice("user:".length);
  return t(actor === "recovery" ? "change.who.recovery" : "change.who.autodo");
}

/** How a mail was sorted, before and after, in the Mail page's names (LNG-013). */
function sorts(t: T, line: LogbookLine): Vars {
  const { old, category } = line.facts;
  if (line.code !== "mail.category" || !old || !category) return {};
  const name = (sort: string) => t(`sort.${sort === "needs review" ? "review" : sort}`);
  return { old: name(old), category: name(category) };
}

/** `time` is the line's own time in words: for what is counted per day, when the last one was (USR-016). */
export function changeText(t: T, day: (iso: string) => string, time: string, line: LogbookLine): string {
  const vars = {
    ...factVars(t, day, line.facts),
    ...sorts(t, line),
    who: who(t, line.actor),
    count: line.count,
    time,
  };
  return said(t, `change.${line.code}`, vars, () => t("change.other", vars));
}
