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

/** Minor units as decimal text, without floats (P10): `-14210` in EUR is `"-142.10"`. */
export function decimal(minor: number, digits: number): string {
  const sign = minor < 0 ? "-" : "";
  const text = String(Math.abs(minor)).padStart(digits + 1, "0");
  return digits ? `${sign}${text.slice(0, -digits)}.${text.slice(-digits)}` : `${sign}${text}`;
}

/** An amount as a person writes it in that language, `€ 0,35`; `signed` puts a plus before what came in. */
export function moneyText(
  m: { minor: number; currency: string },
  language: Language,
  signed = false,
): string {
  const format = new Intl.NumberFormat(language, {
    style: "currency",
    currency: m.currency,
    signDisplay: signed ? "exceptZero" : "auto",
  });
  const digits = format.resolvedOptions().maximumFractionDigits ?? 2;
  // A decimal string keeps every cent exact; Intl formats strings as decimals.
  return format.format(decimal(m.minor, digits) as unknown as number);
}
