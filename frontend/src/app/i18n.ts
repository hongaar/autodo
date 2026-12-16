/**
 * Texts (ADR 0018: texts live in the frontend). Catalogues are flat JSON, found by folder:
 * `texts/<lang>.json` for shared words and `screens/<name>/texts/<lang>.json` for a screen's words.
 * `{name}` is a placeholder; keys ending in `.one` and `.other` are chosen by `count`. Both languages hold the
 * same keys (LNG-008); a key missing in either falls back to English, then to the key itself. A counted key without
 * `.one` and `.other` forms is the same text for every count, in the chosen language first.
 */

import { createContext, useContext } from "react";

export type Language = "en" | "nl";
type Catalogue = Record<string, string>;

const files = import.meta.glob<Catalogue>(["../texts/*.json", "../screens/*/texts/*.json"], {
  eager: true,
  import: "default",
});

const catalogues: Record<Language, Catalogue> = { en: {}, nl: {} };
for (const [path, texts] of Object.entries(files)) {
  const lang = path.match(/(\w+)\.json$/)?.[1];
  if (lang === "en" || lang === "nl") Object.assign(catalogues[lang], texts);
}

export type Vars = Record<string, string | number>;

export function translate(language: Language, key: string, vars: Vars = {}): string {
  let found = key;
  if (typeof vars.count === "number") {
    const form = new Intl.PluralRules(language).select(vars.count) === "one" ? "one" : "other";
    found = `${key}.${form}`;
  }
  const own = catalogues[language];
  const text = own[found] ?? own[key] ?? catalogues.en[found] ?? catalogues.en[key] ?? key;
  return text.replace(/\{(\w+)\}/g, (whole, name: string) => (name in vars ? String(vars[name]) : whole));
}

export const LanguageContext = createContext<Language>("en");

/** The language the server put on the entry page: the instance's, or before setup the browser's (LNG-001). */
export function pageLanguage(): Language {
  return typeof document !== "undefined" && document.documentElement.lang === "nl" ? "nl" : "en";
}

/** `const t = useT(); t("place.mail")` */
export function useT(): (key: string, vars?: Vars) => string {
  const language = useContext(LanguageContext);
  return (key, vars) => translate(language, key, vars);
}
