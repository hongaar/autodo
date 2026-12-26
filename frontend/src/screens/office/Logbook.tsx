import { useState } from "react";
import { useT } from "../../app/i18n";
import { useAnswer } from "../../app/useAnswer";
import { OpenLink } from "../../ui/Button";
import { FilterRow } from "../../ui/Pill";
import { useBusy } from "../../ui/useBusy";
import { changeText } from "./changes";
import type { LogbookDays, LogbookLine } from "./contract";
import styles from "./Office.module.css";
import { api, daysAgo, Group, Row, SectionHead, TextButton, useFormat, wallClock } from "./parts";

const KINDS = ["all", "settings", "connections", "logins", "backups", "items"] as const;
type Shown = (typeof KINDS)[number];

/** The Logbook (CFG-049): what changed in autodo itself and what people did, in whole days, newest first. What autodo
 * did with mail, papers and money is on the receipt, never here. */
export function Logbook() {
  const t = useT();
  const f = useFormat();
  const [kind, setKind] = useState<Shown>("all");
  const [older, setOlder] = useState<{ after: string; pages: LogbookDays[] }>();
  const [loading, whileLoading] = useBusy();
  const ask = (before: string | null) => {
    const query: { kind: LogbookLine["kind"] | null; before: string | null } = {
      kind: kind === "all" ? null : kind,
      before,
    };
    return api.call("office.logbook", { query });
  };
  const answer = useAnswer(() => ask(null), [kind]);
  // The older days go on from the first answer; when that one ends on another day now, they start over.
  const after = `${kind} ${answer.data?.older}`;
  const pages = answer.data ? [answer.data, ...(older?.after === after ? older.pages : [])] : [];
  const next = pages.at(-1)?.older ?? null;
  const showOlder = () =>
    whileLoading(async () => {
      const page = await ask(next);
      setOlder({ after, pages: [...pages.slice(1), page] });
    });
  const days = pages.flatMap((page) => page.days);
  const dayName = (day: string) => {
    const ago = daysAgo(day);
    return ago === 0 ? t("logbook.today") : ago === 1 ? t("logbook.yesterday") : f.weekday(day);
  };
  return (
    <>
      <SectionHead title={t("office.section.logbook")} intro={t("logbook.intro")} load={answer} />
      <div className={styles.filters}>
        <FilterRow<Shown>
          label={t("logbook.what")}
          value={kind}
          onChange={setKind}
          choices={KINDS.map((k) => ({ value: k, label: t(`logbook.kind.${k}`) }))}
        />
      </div>
      {answer.data && days.length === 0 && <p>{t("logbook.none")}</p>}
      {days.map((day) => (
        <Group key={day.day} name={dayName(day.day)}>
          {day.lines.map((line) => {
            const time = f.time(wallClock(line.at));
            return (
              <Row
                key={line.id}
                testId={line.id}
                title={changeText(t, f.day, time, line)}
                meta={kind === "all" ? `${time} · ${t(`logbook.kind.${line.kind}`)}` : time}
              />
            );
          })}
        </Group>
      ))}
      {next && (
        <p className={styles.foot}>
          <TextButton busy={loading} onClick={() => void showOlder()}>
            {t("logbook.older")}
          </TextButton>
        </p>
      )}
      <p className={styles.foot}>
        {t("logbook.put_away")} <OpenLink to="/receipt">{t("logbook.put_away.open")}</OpenLink>
      </p>
    </>
  );
}
