import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router";
import { ApiError } from "../../app/api";
import { useT } from "../../app/i18n";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { DoneLine } from "../../ui/Done";
import { Icon } from "../../ui/Icon";
import { Opened } from "../../ui/Opened";
import { Title } from "../../ui/Type";
import { useDeal } from "../../ui/useDeal";
import { useWide } from "../../ui/useWide";
import { Waiting } from "../../ui/Waiting";
import { api as todayApi } from "../today/api";
import type { Presses } from "../today/CardView";
import type { Card } from "../today/contract";
import { OpenedCard } from "../today/OpenedCard";
import { api } from "./api";
import styles from "./Calendar.module.css";
import type { Changed, DueLine, EventLine, Week } from "./contract";
import { DueSheet } from "./DueSheet";
import { weekKey } from "./dates";
import { EventForm, type EventValues } from "./EventForm";
import { EventSheet } from "./EventSheet";
import { FeedSheet } from "./FeedSheet";
import type { Note } from "./notes";
import { PhoneWeek, type WeekPresses, WideWeek } from "./Week";
import { WeekHead } from "./WeekHead";

/** How a due item is named in the address: a todo by its card, others by what and when. */
export function dueId(due: DueLine): string {
  return due.card ?? `${due.kind}:${due.key ?? due.subject ?? due.title}:${due.day}`;
}

function Plus() {
  return (
    <svg
      aria-hidden="true"
      width="20"
      height="20"
      viewBox="0 0 20 20"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.4"
      strokeLinecap="round"
    >
      <path d="M10 4v12M4 10h12" />
    </svg>
  );
}

/** Change: the event as it is now, in the form. */
function ChangeEvent({
  id,
  onSave,
  onClose,
}: {
  id: string;
  onSave: (event: EventLine, values: EventValues) => Promise<void>;
  onClose: () => void;
}) {
  const t = useT();
  const found = useAnswer(() => api.call("calendar.event", { params: { event: id } }), [id]);
  if (!found.data)
    return (
      <Opened title={found.error ? t("calendar.event.gone") : t("loading")} onClose={onClose}>
        {found.error ? <p>{t("calendar.event.gone_line")}</p> : <Waiting />}
      </Opened>
    );
  const event = found.data.event;
  return (
    <EventForm event={event} day={event.day} onSave={(values) => onSave(event, values)} onClose={onClose} />
  );
}

/** The Calendar (EVT-007): a week of events and what is due, moved through by week (EVT-012). */
export function Calendar() {
  const t = useT();
  const wide = useWide();
  const { area } = useShell();
  const [params, setParams] = useSearchParams();
  const weekParam = params.get("week");
  const loaded = useAnswer(
    () => api.call("calendar.week", { query: { area, week: weekParam } }),
    [area, weekParam],
  );
  const [week, setWeek] = useState<Week>();
  const dealt = useDeal<HTMLDivElement>(week?.first);
  const [notes, setNotes] = useState<Note[]>([]);
  const [version, setVersion] = useState(0);
  const [error, setError] = useState<string>();
  useEffect(() => {
    if (loaded.data) setWeek(loaded.data);
  }, [loaded.data]);

  /** Change the address: the week stays unless `week` is given, the sheet is the one named. */
  const go = useCallback(
    (sheet: Record<string, string> | null, week?: string | null) => {
      const next = new URLSearchParams();
      const shown = week === undefined ? weekParam : week;
      if (shown) next.set("week", shown);
      for (const [k, v] of Object.entries(sheet ?? {})) next.set(k, v);
      setParams(next);
    },
    [weekParam, setParams],
  );
  const close = useCallback(() => go(null), [go]);
  const query = { area, week: weekParam };

  const say = (note: Note) => setNotes((now) => [note, ...now.filter((n) => n.key !== note.key)]);
  const unsay = (key: string) => setNotes((now) => now.filter((n) => n.key !== key));

  /** Undo a change on the Calendar: the week comes back as it was. */
  const undo = (key: string, action: string) => async () => {
    try {
      const changed = await api.call("calendar.undo", { params: { action }, query });
      setWeek(changed.week);
      setVersion((v) => v + 1);
      unsay(key);
    } catch {
      setError(t("error.failed"));
    }
  };

  /** A change through the Calendar API, answered with the week as it is now (EVT-006). */
  const run = async (
    call: () => Promise<Changed>,
    line: ((changed: Changed) => Omit<Note, "key" | "undo"> & { key?: string }) | null,
    /** A form shows the fields the API refused itself. */
    form = false,
  ): Promise<Changed | undefined> => {
    setError(undefined);
    try {
      const changed = await call();
      setWeek(changed.week);
      setVersion((v) => v + 1);
      if (line) {
        const made = line(changed);
        const key = made.key ?? `${made.event}:${made.stamp}`;
        say({ ...made, key, undo: changed.action ? undo(key, changed.action) : undefined });
      }
      return changed;
    } catch (found) {
      if (form && found instanceof ApiError && found.status === 422) throw found;
      if (found instanceof ApiError && found.status === 404) {
        loaded.reload();
        setError(t("error.not_found"));
      } else setError(t("error.failed"));
      return undefined;
    }
  };

  const event = (e: EventLine) => ({ params: { event: e.id }, query });
  const acts = {
    keep: (e: EventLine) =>
      run(
        () => api.call("calendar.keep", event(e)),
        () => ({
          event: e.id,
          stamp: "noted",
          text: t("calendar.line.kept", { title: e.title }),
        }),
      ),
    notRight: (e: EventLine) => {
      const done = run(
        () => api.call("calendar.not_right", event(e)),
        () => ({
          event: e.id,
          stamp: "removed",
          text: t("calendar.line.not_right", { title: e.title }),
        }),
      );
      if (params.get("event") === e.id) close();
      return done;
    },
    cancel: (e: EventLine) =>
      run(
        () => api.call("calendar.cancel", event(e)),
        () => ({
          event: e.id,
          stamp: "cancelled",
          text: t("calendar.line.cancelled", { title: e.title }),
        }),
      ),
    remove: (e: EventLine) => {
      const done = run(
        () => api.call("calendar.remove", event(e)),
        () => ({
          event: e.id,
          stamp: "removed",
          text: t("calendar.line.removed", { title: e.title }),
        }),
      );
      close();
      return done;
    },
    change: (e: EventLine) => go({ change: e.id }),
  };
  const presses: WeekPresses = {
    event: (e) => go({ event: e.id }),
    due: (d) => go({ due: dueId(d) }),
    keep: acts.keep,
    notRight: acts.notRight,
  };

  /** Saving the form: the Calendar shows the event's own week (EVT-009). */
  const save = async (values: EventValues, changing?: EventLine) => {
    const times = values.allDay ? { start: null, end: null } : { start: values.start, end: values.end };
    const changed = await run(
      () =>
        changing
          ? api.call("calendar.change", {
              params: { event: changing.id },
              query,
              body: {
                title: values.title,
                day: values.day,
                all_day: values.allDay,
                ...times,
                place: values.place || null,
                area: values.area,
              },
            })
          : api.call("calendar.add", {
              query,
              body: {
                title: values.title,
                day: values.day,
                ...times,
                place: values.place || null,
                area: values.area,
              },
            }),
      (answer) => ({
        event: answer.event,
        stamp: changing ? "changed" : "made",
        text: t(changing ? "calendar.line.changed" : "calendar.line.made", { title: values.title }),
      }),
      true,
    );
    if (!changed) return;
    const shown = weekKey(changed.week.first);
    const thisWeek = weekKey(changed.week.today) === shown;
    go(changing && changed.event ? { event: changed.event } : null, thisWeek ? null : shown);
  };

  /** A due todo, opened as on Today (EVT-007.d): pressing it does it there, the Calendar reads its week again. */
  const todo = async (
    card: Card,
    call: () => Promise<{ done: boolean }>,
    stamp: Note["stamp"],
    text: string,
  ) => {
    setError(undefined);
    try {
      const pressed = await call();
      if (!pressed.done) return;
      close();
      loaded.reload();
      const key = `todo:${card.id}`;
      say({
        key,
        event: null,
        stamp,
        text,
        undo: async () => {
          try {
            await todayApi.call("today.undo", { params: { card: card.id }, query: { area } });
            unsay(key);
            loaded.reload();
          } catch {
            setError(t("error.failed"));
          }
        },
      });
    } catch {
      setError(t("error.failed"));
    }
  };
  const cardPresses: Presses = {
    open: () => {},
    done: (card) =>
      todo(
        card,
        () => todayApi.call("today.done", { params: { card: card.id }, query: { area } }),
        card.stamp,
        t("calendar.line.done", { title: card.title }),
      ),
    skip: (card) =>
      todo(
        card,
        () => todayApi.call("today.not_needed", { params: { card: card.id }, query: { area } }),
        "removed",
        t("calendar.line.not_needed", { title: card.title }),
      ),
    answer: (card, answer) =>
      todo(
        card,
        () => todayApi.call("today.answer", { params: { card: card.id }, query: { area }, body: { answer } }),
        "noted",
        t("calendar.line.answered", { title: card.title }),
      ),
    later: (card, until) =>
      todo(
        card,
        () => todayApi.call("today.later", { params: { card: card.id }, query: { area }, body: { until } }),
        "later",
        t("calendar.line.later", { title: card.title }),
      ),
  };
  const drop = (card: Card) =>
    todo(
      card,
      () => todayApi.call("today.not_for_me", { params: { card: card.id }, query: { area } }),
      "removed",
      t("calendar.line.dropped", { title: card.title }),
    );

  if (!week) {
    return loaded.error ? <p className={styles.prose}>{t("error.unreachable")}</p> : <Waiting />;
  }
  const openEvent = params.get("event");
  const openDue = params.get("due");
  const changing = params.get("change");
  const due = openDue ? week.days.flatMap((d) => d.due).find((d) => dueId(d) === openDue) : undefined;
  const firstDay = week.days.find((d) => d.day === week.today)?.day ?? week.first;
  const current = openEvent ?? changing;
  return (
    <div className={`${styles.calendar} ${wide ? styles.wide : styles.phone}`} data-screen="calendar">
      <div className={styles.top} data-first-line>
        <Title>{t("place.calendar")}</Title>
        {wide && <WeekHead week={week} wide onWeek={(key) => go(null, key)} />}
        <div className={styles.topActions} data-top-actions>
          {wide ? (
            <button
              type="button"
              className={styles.feedLink}
              onClick={() => go({ feed: "1" })}
              data-feed-link
            >
              <Icon name="rss" size={16} />
              {t("calendar.feed.link")}
            </button>
          ) : (
            <button
              type="button"
              className={styles.iconButton}
              aria-label={t("calendar.feed.link")}
              title={t("calendar.feed.link")}
              onClick={() => go({ feed: "1" })}
              data-feed-link
            >
              <Icon name="rss" size={22} />
            </button>
          )}
          {wide ? (
            <button type="button" className={styles.newEvent} onClick={() => go({ new: "1" })}>
              {t("calendar.new")}
            </button>
          ) : (
            <button
              type="button"
              className={`${styles.iconButton} ${styles.framed}`}
              aria-label={t("calendar.new")}
              title={t("calendar.new")}
              onClick={() => go({ new: "1" })}
            >
              <Plus />
            </button>
          )}
        </div>
      </div>
      {!wide && <WeekHead week={week} wide={false} onWeek={(key) => go(null, key)} />}
      {(notes.length > 0 || error) && (
        <div className={styles.notes}>
          {error && (
            <p role="alert" className={styles.fieldError}>
              {error}
            </p>
          )}
          {notes.map((note) => (
            <DoneLine key={note.key} stamp={note.stamp} text={note.text} onUndo={note.undo} />
          ))}
        </div>
      )}
      <div className={styles.body} ref={dealt}>
        {wide ? (
          <WideWeek key={week.first} week={week} open={current} presses={presses} />
        ) : (
          <PhoneWeek key={week.first} week={week} presses={presses} />
        )}
      </div>
      {openEvent && (
        <EventSheet
          id={openEvent}
          version={version}
          note={notes.find((n) => n.event === openEvent)}
          acts={acts}
          onPressed={loaded.reload}
          onClose={close}
        />
      )}
      {openDue?.startsWith("todo:") && (
        <OpenedCard id={openDue} onClose={close} presses={cardPresses} onDrop={drop} />
      )}
      {due && !openDue?.startsWith("todo:") && <DueSheet due={due} onClose={close} />}
      {params.has("feed") && <FeedSheet onClose={close} />}
      {params.has("new") && <EventForm day={firstDay} onSave={(values) => save(values)} onClose={close} />}
      {changing && (
        <ChangeEvent
          id={changing}
          onSave={(e, values) => save(values, e)}
          onClose={() => go({ event: changing })}
        />
      )}
    </div>
  );
}
