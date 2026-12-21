/**
 * Sentences from a code and its facts (ADR 0018): the server says what happened or what autodo asks, the page
 * writes it in its language. Used by the changes on This installation (USR-009) and a proposed action's card on
 * Today (BRF-018).
 *
 * A fact is put in as it is, except: `tool` is the words of a kind of action (`kind.<code>`), a level or trust
 * setting is its words, a date is written for the language, and `count` picks the `.one`/`.other` form. A text
 * that still has an empty placeholder (a fact the server didn't know) gives way to the fallback.
 */

import type { Vars } from "./i18n";

type T = (key: string, vars?: Vars) => string;

const CODED: Record<string, string> = {
  tool: "kind",
  level: "autonomy.level",
  old_level: "autonomy.level",
  trust: "autonomy.trust",
  old_trust: "autonomy.trust",
  kind_level: "autonomy.kind_level",
};
const DAYS = new Set(["date", "due", "until"]);

export function factVars(t: T, day: (iso: string) => string, facts: Record<string, string>): Vars {
  const vars: Vars = {};
  for (const [key, value] of Object.entries(facts)) {
    const coded = CODED[key];
    if (key === "count") vars[key] = Number(value);
    else if (coded) vars[key] = t(`${coded}.${value}`);
    else if (DAYS.has(key)) vars[key] = day(value);
    else vars[key] = value;
  }
  return vars;
}

/** `t(key, vars)`, or `fallback` when the catalogue has no text or a placeholder stays empty. */
export function said(t: T, key: string, vars: Vars, fallback: () => string): string {
  const text = t(key, vars);
  return text === key || /\{\w+\}/.test(text) ? fallback() : text;
}

/** What a proposed action's card asks (BRF-018): `proposal.<code>`, or `proposal.<code>.<case>`. */
export function proposalText(
  t: T,
  day: (iso: string) => string,
  proposal: { code: string; facts: Record<string, string> },
): string {
  const { case: which, ...facts } = proposal.facts;
  const vars = factVars(t, day, facts);
  const own = `proposal.${proposal.code}`;
  return said(t, which ? `${own}.${which}` : own, vars, () => said(t, own, vars, () => t("proposal.other")));
}

/** The words on an answer to a proposed action: `proposal.<code>.<case>.<answer>` when that kind says what the
 * press does, else plain `answer.<answer>` (BRF-018.c). */
export function answerText(
  t: T,
  proposal: { code: string; facts: Record<string, string> } | null,
  answer: string,
): string {
  const plain = () => t(`answer.${answer}`);
  if (!proposal) return plain();
  const which = proposal.facts.case;
  const own = `proposal.${proposal.code}`;
  return said(t, `${which ? `${own}.${which}` : own}.${answer}`, {}, plain);
}
