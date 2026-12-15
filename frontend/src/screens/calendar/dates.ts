/** Days and ISO weeks as the Calendar's address holds them (EVT-012): `2026-W50`, days as `2026-12-09`. */

function utc(iso: string): Date {
  const [y = 1970, m = 1, d = 1] = iso.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d));
}

export function isoDay(at: Date): string {
  return at.toISOString().slice(0, 10);
}

export function plusDays(iso: string, days: number): string {
  return isoDay(new Date(utc(iso).getTime() + days * 86_400_000));
}

/** Monday of the week the day is in. */
export function mondayOf(iso: string): string {
  return plusDays(iso, -((utc(iso).getUTCDay() + 6) % 7));
}

/** The ISO week of a day: the year its Thursday falls in, and the number. */
export function weekOf(iso: string): { year: number; number: number } {
  const thursday = utc(plusDays(mondayOf(iso), 3));
  const year = thursday.getUTCFullYear();
  const day = (thursday.getTime() - Date.UTC(year, 0, 1)) / 86_400_000;
  return { year, number: Math.floor(day / 7) + 1 };
}

/** The week's key for the address: `2026-W50`. */
export function weekKey(iso: string): string {
  const { year, number } = weekOf(iso);
  return `${year}-W${String(number).padStart(2, "0")}`;
}

/** The weekday, 0 for Monday. */
export function weekday(iso: string): number {
  return (utc(iso).getUTCDay() + 6) % 7;
}

/** Minutes after midnight of `16:30`. */
export function minutes(time: string): number {
  const [h = 0, m = 0] = time.split(":").map(Number);
  return h * 60 + m;
}

/** A day as a Date at noon, for formatting in the person's language without a zone shifting it. */
export function noon(iso: string): Date {
  return new Date(`${iso}T12:00:00`);
}

/** The weeks of a month for the week picker: the Monday of each week that has a day in it. */
export function monthWeeks(year: number, month: number): string[] {
  const first = isoDay(new Date(Date.UTC(year, month, 1)));
  const rows: string[] = [];
  for (let monday = mondayOf(first); utc(monday).getTime() < Date.UTC(year, month + 1, 1); ) {
    rows.push(monday);
    monday = plusDays(monday, 7);
  }
  return rows;
}
