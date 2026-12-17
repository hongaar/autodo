import { useContext, useState } from "react";
import { Link } from "react-router";
import { LanguageContext, useT } from "../../app/i18n";
import { DoneLine } from "../../ui/Done";
import { Icon } from "../../ui/Icon";
import { Section } from "../../ui/Side";
import { api } from "./api";
import type { EventLine } from "./contract";
import { isoDay, noon, weekKey } from "./dates";
import styles from "./SheetEvents.module.css";

/** An event taken out with Not right, with the action that Undo takes back. */
interface Gone {
  event: EventLine;
  action: string | null;
}

/** `Thu 17 Dec` over `17:30–19:00`, `All day`, or a stay's last day (EVT-013). */
function useWhen(): (event: EventLine) => [string, string] {
  const t = useT();
  const language = useContext(LanguageContext);
  const day = (iso: string) =>
    noon(iso).toLocaleDateString(language, { weekday: "short", day: "numeric", month: "short" });
  return (event) => {
    if (event.last_day) return [day(event.day), t("calendar.sheet.until", { day: day(event.last_day) })];
    if (event.all_day) return [day(event.day), t("calendar.all_day")];
    const end = event.end_day ? `${day(event.end_day)} ${event.end}` : event.end;
    return [day(event.day), end ? `${event.start}–${end}` : (event.start ?? "")];
  };
}

/** The events that follow up an opened mail or paper (MTR-043.a, ARC-040.a): when, title and place, a Maybe's
 * Keep and Not right, a past one dimmed and a cancelled one struck through. Pressing one opens it in Calendar. */
export function SheetEvents({ events, onChange }: { events: EventLine[]; onChange: () => void }) {
  const t = useT();
  const when = useWhen();
  const [gone, setGone] = useState<Gone[]>([]);
  const [failed, setFailed] = useState(false);
  if (events.length === 0 && gone.length === 0) return null;
  const today = isoDay(new Date());
  const press = async (call: "calendar.keep" | "calendar.not_right", event: EventLine) => {
    setFailed(false);
    try {
      const changed = await api.call(call, { params: { event: event.id }, query: {} });
      if (call === "calendar.not_right") setGone((now) => [...now, { event, action: changed.action }]);
      onChange();
    } catch {
      setFailed(true);
    }
  };
  const undo = async (line: Gone) => {
    setFailed(false);
    try {
      if (line.action) await api.call("calendar.undo", { params: { action: line.action }, query: {} });
      setGone((now) => now.filter((g) => g.event.id !== line.event.id));
      onChange();
    } catch {
      setFailed(true);
    }
  };
  return (
    <Section icon="calendar-blank" label={t("side.in_calendar")} data-sheet-events>
      <ul className={styles.box}>
        {events.map((event) => {
          const [day, time] = when(event);
          const past = (event.last_day ?? event.end_day ?? event.day) < today;
          const to = `/calendar?week=${weekKey(event.day)}&event=${encodeURIComponent(event.id)}`;
          return (
            <li
              key={event.id}
              className={styles.event}
              data-event={event.id}
              data-state={event.state}
              data-past={past || undefined}
            >
              <Link to={to} className={styles.row}>
                <span className={styles.when} data-event-when>
                  <span>{day}</span>
                  <span>{time}</span>
                </span>
                <span className={styles.text}>
                  <span className={styles.title}>{event.title}</span>
                  {event.place && <span className={styles.place}>{event.place}</span>}
                </span>
                <Icon name="caret-right" size={18} />
              </Link>
              {event.state === "proposed" && (
                <div className={styles.keep}>
                  <span className={styles.maybe}>{t("calendar.maybe")}</span>
                  <button
                    type="button"
                    className={styles.keepButton}
                    onClick={() => void press("calendar.keep", event)}
                  >
                    {t("calendar.keep")}
                  </button>
                  <button
                    type="button"
                    className={styles.wrongButton}
                    onClick={() => void press("calendar.not_right", event)}
                  >
                    {t("calendar.not_right")}
                  </button>
                </div>
              )}
            </li>
          );
        })}
        {gone.map((line) => (
          <li key={line.event.id}>
            <DoneLine
              stamp="removed"
              text={t("calendar.line.not_right", { title: line.event.title })}
              onUndo={line.action ? () => void undo(line) : undefined}
            />
          </li>
        ))}
      </ul>
      {failed && <p role="alert">{t("error.failed")}</p>}
    </Section>
  );
}
