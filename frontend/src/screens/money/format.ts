import { useContext, useMemo } from "react";
import { client } from "../../app/api";
import { LanguageContext } from "../../app/i18n";
import { type Money as Amount, type Endpoints, endpoints } from "./contract";

export const api = client<Endpoints>(endpoints);

/** Minor units as decimal text, without floats (P10): `-14210` in EUR is `"-142.10"`. */
export function decimal(minor: number, digits: number): string {
  const sign = minor < 0 ? "-" : "";
  const text = String(Math.abs(minor)).padStart(digits + 1, "0");
  return digits ? `${sign}${text.slice(0, -digits)}.${text.slice(-digits)}` : `${sign}${text}`;
}

export function useFormat() {
  const language = useContext(LanguageContext);
  return useMemo(() => {
    const amount = (m: Amount, signed = false) => {
      const format = new Intl.NumberFormat(language, {
        style: "currency",
        currency: m.currency,
        signDisplay: signed ? "exceptZero" : "auto",
      });
      const digits = format.resolvedOptions().maximumFractionDigits ?? 2;
      // A decimal string keeps every cent exact; Intl formats strings as decimals.
      return format.format(decimal(m.minor, digits) as unknown as number);
    };
    const day = (iso: string, long = false) =>
      new Intl.DateTimeFormat(language, {
        day: "numeric",
        month: long ? "long" : "short",
        year: long ? "numeric" : undefined,
        timeZone: "UTC",
      }).format(new Date(`${iso}T00:00:00Z`));
    /** The day of a moment, such as the last fetch, in the reader's own time zone. */
    const dayOf = (moment: string) =>
      new Intl.DateTimeFormat(language, { day: "numeric", month: "short" }).format(new Date(moment));
    /** A rounded figure without cents, for what is usual and for limits. */
    const whole = (m: Amount) => {
      const format = new Intl.NumberFormat(language, {
        style: "currency",
        currency: m.currency,
        maximumFractionDigits: 0,
        minimumFractionDigits: 0,
      });
      const digits =
        new Intl.NumberFormat(language, { style: "currency", currency: m.currency }).resolvedOptions()
          .maximumFractionDigits ?? 2;
      const unit = 10 ** digits;
      return format.format(Math.round(m.minor / unit));
    };
    /** The day alone ("3 January"), or the month alone ("January"). */
    const date = (iso: string, only?: "month") =>
      new Intl.DateTimeFormat(language, {
        day: only ? undefined : "numeric",
        month: "long",
        timeZone: "UTC",
      }).format(new Date(`${iso}T00:00:00Z`));
    /** An amount as someone would type it, without its currency. */
    const plain = (m: Amount) => {
      const format = new Intl.NumberFormat(language, { style: "currency", currency: m.currency });
      const digits = format.resolvedOptions().maximumFractionDigits ?? 2;
      return new Intl.NumberFormat(language, {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      }).format(decimal(m.minor, digits) as unknown as number);
    };
    /** A currency's own sign, such as €. */
    const sign = (currency: string) =>
      new Intl.NumberFormat(language, { style: "currency", currency })
        .formatToParts(0)
        .find((p) => p.type === "currency")?.value ?? currency;
    return { amount, day, dayOf, whole, date, plain, sign };
  }, [language]);
}

/** Minor units from what was typed: `450`, `450,50` or `450.5`, with thousands apart as in `2.500,00` or
 * `2,500`; `undefined` when it is not an amount. */
export function typedMinor(text: string, digits = 2): number | undefined {
  const grouped = /^\s*\d{1,3}(?:([.,\s])\d{3})(?:\1\d{3})*(?:(?!\1)[.,]\d{1,2})?\s*$/.exec(text);
  const plain = grouped
    ? text
        .trim()
        .split(grouped[1] ?? "")
        .join("")
    : text;
  const found = /^\s*(\d{1,9})(?:[.,](\d{1,2}))?\s*$/.exec(plain);
  if (!found) return undefined;
  const cents = (found[2] ?? "").padEnd(digits, "0").slice(0, digits);
  return Number(found[1]) * 10 ** digits + (cents ? Number(cents) : 0);
}
