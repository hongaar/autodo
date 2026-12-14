import { useContext } from "react";
import { LanguageContext, useT } from "../../app/i18n";
import { placePath } from "../../app/places";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { DoneLine } from "../../ui/Done";
import { Opened } from "../../ui/Opened";
import { InShort, PLACE_ICON, Related, Section } from "../../ui/Side";
import { Waiting } from "../../ui/Waiting";
import { api } from "./api";
import styles from "./Calendar.module.css";
import type { EventLine } from "./contract";
import { noon } from "./dates";
import type { Note } from "./notes";
import { KeepOrNot } from "./Week";

export interface EventActs {
  keep: (event: EventLine) => void;
  notRight: (event: EventLine) => void;
  cancel: (event: EventLine) => void;
  remove: (event: EventLine) => void;
  change: (event: EventLine) => void;
}

/** `Wed 9 Dec · 16:00–16:30`, or all day. */
export function useWhen(): (event: EventLine, long?: boolean) => string {
  const t = useT();
  const language = useContext(LanguageContext);
  return (event, long = false) => {
    const day = (iso: string) =>
      noon(iso).toLocaleDateString(language, {
        weekday: long ? "long" : "short",
        day: "numeric",
        month: long ? "long" : "short",
      });
    if (event.all_day) {
      const until = event.end_day ? ` – ${day(event.end_day)}` : "";
      return `${day(event.day)}${until} · ${t("calendar.all_day")}`;
    }
    const end = event.end_day ? `${day(event.end_day)} ${event.end}` : event.end;
    return `${day(event.day)} · ${event.start}–${end}`;
  };
}

/** An event, opened in the side sheet (EVT-008). */
export function EventSheet({
  id,
  version,
  note,
  acts,
  onClose,
}: {
  id: string;
  /** Counts the changes, so the sheet reads the event again after one. */
  version: number;
  /** The done line of the last change to this event, with its Undo. */
  note: Note | undefined;
  acts: EventActs;
  onClose: () => void;
}) {
  const t = useT();
  const when = useWhen();
  const { areaById, several } = useShell();
  const found = useAnswer(() => api.call("calendar.event", { params: { event: id } }), [id, version]);
  const opened = found.data;
  if (!opened) {
    return (
      <Opened title={found.error ? t("calendar.event.gone") : t("loading")} onClose={onClose}>
        {found.error ? <p>{t("calendar.event.gone_line")}</p> : <Waiting />}
      </Opened>
    );
  }
  const event = opened.event;
  const area = areaById(event.area);
  const meta = [when(event), several && area ? area.name : null].filter(Boolean).join(" · ");
  const source = opened.sources[0];
  const inShort =
    event.state === "proposed"
      ? t("calendar.event.in_short.maybe")
      : event.state === "cancelled"
        ? t("calendar.event.in_short.cancelled")
        : source
          ? t(`calendar.event.in_short.${source.place === "mail" ? "mail" : "paper"}`, {
              title: source.title,
            })
          : t("calendar.event.in_short.by_hand");
  return (
    <Opened title={event.title} meta={meta} onClose={onClose}>
      <div className={styles.sheet} data-event-sheet={event.id} data-state={event.state}>
        <InShort>{inShort}</InShort>
        {event.state === "proposed" && (
          <Section icon="question" label={t("calendar.event.is_it_right")}>
            <KeepOrNot event={event} presses={acts} />
          </Section>
        )}
        <Section icon="calendar-blank" label={t("calendar.event.when_where")}>
          <dl className={styles.facts}>
            <dt>{t("calendar.event.when")}</dt>
            <dd data-when className={event.state === "cancelled" ? styles.struck : undefined}>
              {when(event, true)}
            </dd>
            {event.place && (
              <>
                <dt>{t("calendar.event.where")}</dt>
                <dd data-place>{event.place}</dd>
              </>
            )}
            {several && area && (
              <>
                <dt>{t("calendar.event.area")}</dt>
                <dd>{area.name}</dd>
              </>
            )}
          </dl>
        </Section>
        <Related
          label={t("calendar.event.came_from")}
          items={opened.sources.map((s) => ({
            key: `${s.place}:${s.id}`,
            icon: PLACE_ICON[s.place],
            label: s.title,
            where: t(`place.${s.place}`),
            to: placePath(s.place, s.id),
          }))}
        />
        {note && <DoneLine stamp={note.stamp} text={note.text} onUndo={note.undo} />}
        <div className={styles.quiet}>
          <button type="button" onClick={() => acts.change(event)}>
            {t("calendar.event.change")}
          </button>
          {event.state !== "cancelled" && (
            <button type="button" onClick={() => acts.cancel(event)}>
              {t("calendar.event.cancel")}
            </button>
          )}
          <button type="button" onClick={() => acts.remove(event)}>
            {t("calendar.event.remove")}
          </button>
        </div>
      </div>
    </Opened>
  );
}
