import { Fragment, type ReactNode, useId, useState } from "react";
import { useT } from "../../app/i18n";
import { Label } from "../../ui/Type";
import { Control } from "./Control";
import type { Setting } from "./contract";
import { settingName } from "./model";
import styles from "./settings.module.css";
import type { Store } from "./useSettings";

/** A part of a sentence: words from the catalogue, or a setting's control. */
type Part = { words: string; vars?: Record<string, string> } | { setting: string };
/** A sentence, shown when every setting in it is registered (CFG-016.c); `needs` for words alone. */
interface Sentence {
  parts: Part[];
  needs?: string;
}

const w = (words: string, vars?: Record<string, string>): Part => ({
  words: `settings.short.${words}`,
  vars,
});
const s = (setting: string): Part => ({ setting });

/** The short list (screens.md 9): which sentences, in which group. A catalogue decision, not a spec. */
function sentences(all: Setting[]): { group: string; lines: Sentence[] }[] {
  const papers = all.filter((x) => x.scope === "area" && x.key.endsWith(".paper"));
  return [
    { group: "You", lines: [{ parts: [w("you.call"), s("you.name"), w("you.write"), s("you.language")] }] },
    {
      group: "Areas",
      lines: papers.map((p) => ({
        parts: [w("areas.paper", { area: p.area ?? "" }), s(p.key), w("areas.paper_end")],
      })),
    },
    {
      group: "Trust",
      lines: [
        { parts: [w("trust.level"), s("trust.level")] },
        { parts: [w("trust.always_ask")], needs: "trust.level" },
        { parts: [w("trust.undo"), s("trust.undo_days"), w("trust.undo_end")] },
      ],
    },
    {
      group: "Today",
      lines: [
        { parts: [w("today.soon"), s("today.soon_days"), w("today.soon_end")] },
        { parts: [w("today.tomorrow"), s("today.tomorrow_hour"), w("today.tomorrow_end")] },
      ],
    },
    {
      group: "Look",
      lines: [
        { parts: [w("look.night"), s("look.night_shift")] },
        { parts: [w("look.text"), s("look.text_size")] },
        { parts: [w("look.motion"), s("look.motion")] },
      ],
    },
    { group: "Cost", lines: [{ parts: [w("cost.limit"), s("ai.monthly_limit"), w("cost.limit_end")] }] },
  ];
}

function shows(sentence: Sentence, store: Store): boolean {
  const keys = sentence.parts.flatMap((p) => ("setting" in p ? [p.setting] : []));
  if (sentence.needs) keys.push(sentence.needs);
  return keys.every((k) => store.byKey(k) !== undefined);
}

function Line({ sentence, store }: { sentence: Sentence; store: Store }) {
  const t = useT();
  const [refusals, setRefusals] = useState<Record<string, string | null>>({});
  const id = useId();
  const lines = Object.values(refusals).filter((x): x is string => !!x);
  const parts: ReactNode[] = sentence.parts.map((part, i) => {
    if ("words" in part) return <Fragment key={i}>{t(part.words, part.vars)} </Fragment>;
    const setting = store.byKey(part.setting) as Setting;
    return (
      <Fragment key={i}>
        <Control
          setting={setting}
          inline
          label={settingName(t, setting)}
          describedBy={lines.length ? id : undefined}
          onSet={(value) => store.set(setting.key, value)}
          onRefusal={(line) => setRefusals((all) => ({ ...all, [setting.key]: line }))}
        />{" "}
      </Fragment>
    );
  });
  return (
    <div className={styles.sentence}>
      {/* A div: the inline controls inside the sentence are blocks (a row of pills). */}
      <div className={styles.words}>{parts}</div>
      {lines.length > 0 && (
        <p id={id} className={styles.refusal} role="alert" data-refusal>
          {lines.join(" ")}
        </p>
      )}
    </div>
  );
}

/** The short list: about a dozen sentences with the control inside (CFG-016). */
export function Short({ store }: { store: Store }) {
  const t = useT();
  const all = store.settings ?? [];
  return (
    <div className={styles.groups}>
      {sentences(all).map(({ group, lines }) => {
        const shown = lines.filter((line) => shows(line, store));
        if (shown.length === 0) return null;
        return (
          <section key={group} className={styles.group} aria-label={t(`settings.group.${group}`)}>
            <Label>{t(`settings.group.${group}`)}</Label>
            {shown.map((sentence, i) => (
              <Line key={i} sentence={sentence} store={store} />
            ))}
          </section>
        );
      })}
    </div>
  );
}
