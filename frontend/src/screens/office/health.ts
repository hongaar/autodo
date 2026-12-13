import type { Vars } from "../../app/i18n";
import type { Health, Said } from "./contract";

type T = (key: string, vars?: Vars) => string;
type Format = { day: (iso: string) => string; time: (iso: string) => string; locale: string };

const GIB = 1024 ** 3;

/** One finding of a check in the page's language, from its code and facts (LNG-002.e). */
export function said(t: T, f: Format, s: Said): string {
  const vars: Vars = { ...s.facts };
  if (s.at) {
    vars.day = f.day(s.at);
    vars.time = f.time(s.at);
  }
  if (typeof s.facts.free === "number") {
    const gib = new Intl.NumberFormat(f.locale, { minimumFractionDigits: 1, maximumFractionDigits: 1 });
    vars.free = `${gib.format(s.facts.free / GIB)} GiB`;
  }
  if (typeof s.facts.state === "string") {
    const key = `health.mail.state.${s.facts.state.replaceAll(" ", "_")}`;
    const word = t(key);
    vars.state = word === key ? s.facts.state : word;
  }
  const key = `health.said.${s.code}`;
  return typeof s.facts.count === "number" ? t(key, { ...vars, count: s.facts.count }) : t(key, vars);
}

/** A check's title and the line under it: what it found, then what to do. */
export function healthLines(t: T, f: Format, h: Health): { title: string; line: string } {
  return {
    title: h.says.map((s) => said(t, f, s)).join(" "),
    line: h.fixes.map((code) => t(`health.fix.${code}`)).join(" "),
  };
}
