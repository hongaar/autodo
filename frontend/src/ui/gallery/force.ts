/**
 * Force a pointer or keyboard state on the component page without a pointer: every CSS rule that styles
 * `:hover`, `:focus-visible` or `:active` is copied once, scoped to `[data-force="hover"]` (and so on), with
 * the pseudo-class taken out. The kit's styles stay the only source; nothing in the kit knows about this.
 */
export type Forced = "hover" | "focus" | "pressed";

const PSEUDO: Record<Forced, string> = { hover: ":hover", focus: ":focus-visible", pressed: ":active" };
/** What a bare `:focus-visible { … }` rule applies to. */
const PRESSABLE = ':is(a, button, input, select, textarea, summary, [role="radio"], [tabindex])';

/** Split a selector list at its top-level commas (not those inside `:is(…)` or `:not(…)`). */
export function splitSelectors(list: string): string[] {
  const out: string[] = [];
  let depth = 0;
  let start = 0;
  for (let i = 0; i < list.length; i++) {
    const c = list[i];
    if (c === "(" || c === "[") depth++;
    else if (c === ")" || c === "]") depth--;
    else if (c === "," && depth === 0) {
      out.push(list.slice(start, i).trim());
      start = i + 1;
    }
  }
  out.push(list.slice(start).trim());
  return out.filter(Boolean);
}

/** One selector with its state forced under `[data-force=…]`, or null when it doesn't use the state. */
export function forceSelector(selector: string, state: Forced): string | null {
  const pseudo = PSEUDO[state];
  if (!selector.includes(pseudo)) return null;
  let bare = selector.split(pseudo).join("").trim();
  if (bare === "" || /[\s>+~]$/.test(bare)) bare = `${bare} ${PRESSABLE}`.trim();
  if (bare.startsWith(":root") || bare.startsWith("html")) return null;
  return `[data-force="${state}"] ${bare}`;
}

function rulesOf(list: CSSRuleList, into: CSSStyleRule[]): void {
  for (const rule of Array.from(list)) {
    if (rule instanceof CSSStyleRule) into.push(rule);
    else if ("cssRules" in rule) rulesOf((rule as CSSGroupingRule).cssRules, into);
  }
}

/** The forced copies of every state rule in the page's style sheets. */
export function forcedCss(sheets: Iterable<CSSStyleSheet> = Array.from(document.styleSheets)): string {
  const rules: CSSStyleRule[] = [];
  for (const sheet of sheets) {
    try {
      rulesOf(sheet.cssRules, rules);
    } catch {
      // A sheet from elsewhere can't be read; the app loads none.
    }
  }
  const out: string[] = [];
  for (const rule of rules) {
    for (const state of Object.keys(PSEUDO) as Forced[]) {
      const forced = splitSelectors(rule.selectorText)
        .map((s) => forceSelector(s, state))
        .filter((s): s is string => s !== null);
      if (forced.length > 0) out.push(`${forced.join(", ")} { ${rule.style.cssText} }`);
    }
  }
  return out.join("\n");
}
