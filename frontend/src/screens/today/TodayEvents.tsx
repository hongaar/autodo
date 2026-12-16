import { Link } from "react-router";
import { useT } from "../../app/i18n";
import { Label } from "../../ui/Type";
import { api as calendar } from "../calendar/api";
import { dayOf } from "../calendar/Week";
import type { EventLine } from "./contract";
import styles from "./Today.module.css";

/** Today's events (BRF-020): time, title and place, a Maybe's Keep and Not right, and the way to the Calendar.
 * A stay over several days reads `Day 2 of 3` where the time goes (EVT-013.d). */
export function TodayEvents({
  events,
  day,
  onChange,
}: {
  events: EventLine[];
  day: string;
  onChange: () => void;
}) {
  const t = useT();
  if (events.length === 0) return null;
  const press = (call: "calendar.keep" | "calendar.not_right", event: EventLine) =>
    void calendar
      .call(call, { params: { event: event.id }, query: {} })
      .then(onChange)
      .catch(onChange);
  const when = (event: EventLine) => {
    const of = dayOf(event, day);
    if (of) return t("calendar.day_of", of);
    return event.all_day ? t("calendar.all_day") : event.start;
  };
  return (
    <section className={styles.events} aria-label={t("today.events.title")} data-today-events>
      <div className={styles.eventsHead}>
        <Label>{t("today.events.title")}</Label>
        <Link to="/calendar" className={styles.eventsLink}>
          {t("place.calendar")}
        </Link>
      </div>
      <ul className={styles.eventList}>
        {events.map((event) => (
          <li key={event.id} data-event={event.id} data-state={event.state}>
            <Link to={`/calendar?event=${encodeURIComponent(event.id)}`} className={styles.eventRow}>
              <span className={styles.eventTime} data-event-when>
                {when(event)}
              </span>
              <span className={styles.eventText}>
                <span className={styles.eventTitle}>{event.title}</span>
                {(event.place || event.state === "proposed") && (
                  <span className={styles.eventPlace}>
                    {event.state === "proposed" && (
                      <span className={styles.maybe}>{t("calendar.maybe")}</span>
                    )}
                    {event.place}
                  </span>
                )}
              </span>
            </Link>
            {event.state === "proposed" && (
              <div className={styles.eventKeep}>
                <button
                  type="button"
                  className={styles.keepButton}
                  onClick={() => press("calendar.keep", event)}
                >
                  {t("calendar.keep")}
                </button>
                <button
                  type="button"
                  className={styles.wrongButton}
                  onClick={() => press("calendar.not_right", event)}
                >
                  {t("calendar.not_right")}
                </button>
              </div>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
