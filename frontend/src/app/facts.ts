/**
 * A fact's words (LNG-002): a fixed key in the page's language (`fact.<word>` in the shared catalogue),
 * a date written for the language, and "none yet" for an empty value. A key autodo read stays as it is.
 */

import type { Language, Vars } from "./i18n";

interface Fact {
  key: string;
  value: string;
  word: string | null;
  day: string | null;
}

type T = (key: string, vars?: Vars) => string;

export function factKey(t: T, fact: Fact): string {
  return fact.word ? t(`fact.${fact.word}`) : fact.key;
}

/** `2026-12-08` → `8 December 2026`, or `8 december 2026` in Dutch. */
export function longDay(day: string, language: Language): string {
  return new Date(`${day.slice(0, 10)}T12:00:00`).toLocaleDateString(language, {
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

export function factValue(t: T, fact: Fact, language: Language): string {
  if (fact.day) return longDay(fact.day, language);
  return fact.value || t("fact.none_yet");
}
