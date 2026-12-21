/** The changes on This installation (USR-009): each in the page's language, from its code and facts. */

import type { Vars } from "../../app/i18n";
import { factVars, said } from "../../app/sentence";
import type { Change } from "./contract";

type T = (key: string, vars?: Vars) => string;

/** Who made a change: a login by name, or the words for autodo itself or the recovery key. */
export function who(t: T, actor: string): string {
  if (actor.startsWith("user:")) return actor.slice("user:".length);
  return t(actor === "recovery" ? "change.who.recovery" : "change.who.autodo");
}

/** How a mail was sorted, before and after, in the Mail page's names (LNG-013). */
function sorts(t: T, change: Change): Vars {
  const { old, category } = change.facts;
  if (change.code !== "mail.category" || !old || !category) return {};
  const name = (sort: string) => t(`sort.${sort === "needs review" ? "review" : sort}`);
  return { old: name(old), category: name(category) };
}

export function changeText(t: T, day: (iso: string) => string, change: Change): string {
  const vars = { ...factVars(t, day, change.facts), ...sorts(t, change), who: who(t, change.actor) };
  return said(t, `change.${change.code}`, vars, () => t("change.other", vars));
}
