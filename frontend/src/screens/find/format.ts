/** How Find writes amounts and days, as the screens do. */

/** `-14210` → `− € 142,10`, as the screens write amounts. */
export function money(amount: { minor: number; currency: string }): string {
  const sign = amount.minor < 0 ? "− " : "";
  const number = new Intl.NumberFormat("nl-NL", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Math.abs(amount.minor) / 100);
  return `${sign}${amount.currency === "EUR" ? "€" : amount.currency} ${number}`;
}

/** `2026-12-08` → `8 Dec`. */
export function shortDay(day: string): string {
  return new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", timeZone: "UTC" }).format(
    new Date(`${day.slice(0, 10)}T00:00:00Z`),
  );
}
