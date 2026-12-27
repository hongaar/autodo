import { type CSSProperties, useContext } from "react";
import { LanguageContext, useT } from "../../app/i18n";
import { useShell } from "../../app/shell-state";
import { Icon } from "../../ui/Icon";
import { Press } from "../../ui/Press";
import type { OnPress } from "../../ui/usePress";
import styles from "./Calendar.module.css";
import type { Day, DueLine, EventLine, Week } from "./contract";
import { minutes, noon } from "./dates";

export interface WeekPresses {
  event: (event: EventLine) => void;
  due: (due: DueLine) => void;
  keep: OnPress<[EventLine]>;
  notRight: OnPress<[EventLine]>;
}

/** What is due, in words: a todo's title, a deadline's label and what it is for, a VAT period's end. */
export function useDueTitle(): (due: DueLine) => string {
  const t = useT();
  return (due) => {
    if (due.kind === "vat") return t("calendar.due.vat", { title: due.title });
    if (due.kind === "deadline" && due.what)
      return t("calendar.due.deadline", { what: due.what, title: due.title });
    return due.title;
  };
}

/** The edge colour of an item's area, when every area is in view (UIX-026). */
function useEdge(): (area: number | null) => string | undefined {
  const { area: inView, several, areaById } = useShell();
  return (area) => {
    if (!several || inView !== null) return undefined;
    const stock = areaById(area)?.stock;
    return stock ? `var(--edge-${stock})` : undefined;
  };
}

/** The small mark of where an event came from: a mail or a paper. */
function From({ event }: { event: EventLine }) {
  if (!event.link || event.link.place === "money") return null;
  return <Icon name={event.link.place === "mail" ? "envelope-simple" : "file-text"} size={13} />;
}

function Maybe() {
  const t = useT();
  return (
    <span className={styles.maybe} data-maybe>
      {t("calendar.maybe")}
    </span>
  );
}

/** Something due, without a tick box: it opens in the side sheet (EVT-011, EVT-007.d). */
export function DueChip({ due, onOpen, big = false }: { due: DueLine; onOpen: () => void; big?: boolean }) {
  const title = useDueTitle()(due);
  const edge = useEdge()(due.area);
  return (
    <button
      type="button"
      className={`${styles.due} ${big ? styles.big : ""}`}
      style={edge ? ({ "--edge": edge } as CSSProperties) : undefined}
      data-due={due.kind}
      onClick={onOpen}
    >
      <Icon name="alarm" size={13} />
      <span className={styles.dueTitle}>{title}</span>
    </button>
  );
}

function when(event: EventLine, allDay: string): string {
  return event.all_day ? allDay : `${event.start}–${event.end}`;
}

/** The least height of a block, in minutes of the smallest grid: one line of words. */
const LINE_MINUTES = 45;

const DAY_MS = 24 * 60 * 60 * 1000;

/** Which day of a stay over several days ``day`` is, and how many days it has (EVT-013). */
export function dayOf(event: EventLine, day: string): { n: number; of: number } | null {
  if (!event.last_day) return null;
  const n = Math.round((noon(day).getTime() - noon(event.day).getTime()) / DAY_MS) + 1;
  const of = Math.round((noon(event.last_day).getTime() - noon(event.day).getTime()) / DAY_MS) + 1;
  return { n, of };
}

/** Stays over several days first, so their bars line up across the days. */
function allDayFirst(events: EventLine[]): EventLine[] {
  const all = events.filter((e) => e.all_day);
  return [...all.filter((e) => e.last_day), ...all.filter((e) => !e.last_day)];
}

/** An event in the band of a day: all day. A stay over several days is one bar across its days of
 * the week: its title on the first, joined on the others (EVT-013.e). */
function AllDay({
  event,
  day,
  week,
  onOpen,
}: {
  event: EventLine;
  day: string;
  week: Week;
  onOpen: () => void;
}) {
  const edge = useEdge()(event.area);
  const several = Boolean(event.last_day);
  const first = !several || day === event.day || day === week.first;
  const last = !several || day === event.last_day || day === week.last;
  return (
    <button
      type="button"
      className={styles.allDay}
      data-event={event.id}
      data-state={event.state}
      data-span={several ? `${first ? "first" : ""}${last ? " last" : ""}`.trim() || "middle" : undefined}
      aria-label={several && !first ? event.title : undefined}
      style={edge ? ({ "--edge": edge } as CSSProperties) : undefined}
      onClick={onOpen}
    >
      <span className={styles.eventTitle}>{first ? event.title : ""}</span>
      {first && event.state === "proposed" && <Maybe />}
      {last && <From event={event} />}
    </button>
  );
}

interface Placed {
  event: EventLine;
  lane: number;
  from: number;
  to: number;
}

/** Timed events of a day, side by side where they overlap. */
function lanes(events: EventLine[]): Placed[] {
  const ends: number[] = [];
  return events
    .filter((e) => !e.all_day && e.start)
    .map((event) => {
      const from = minutes(event.start ?? "00:00");
      const to = event.end_day || !event.end ? 24 * 60 : Math.max(minutes(event.end), from + 15);
      let lane = ends.findIndex((end) => end <= from);
      if (lane < 0) {
        lane = ends.length;
        ends.push(0);
      }
      ends[lane] = Math.max(to, from + LINE_MINUTES);
      return { event, lane, from, to };
    });
}

/** The hours shown: 08:00 to 20:00, wider when an event of the week needs it. */
function hours(days: Day[]): [number, number] {
  const placed = days.flatMap((d) => lanes(d.events));
  const first = Math.min(8, ...placed.map((p) => Math.floor(p.from / 60)));
  const last = Math.max(20, ...placed.map((p) => Math.ceil(p.to / 60)));
  return [first, Math.min(24, last)];
}

function DayHead({ day, today }: { day: string; today: string }) {
  const language = useContext(LanguageContext);
  const t = useT();
  const at = noon(day);
  const name = at.toLocaleDateString(language, { weekday: "short" });
  return (
    <div className={styles.dayHead} data-day-head={day} aria-current={day === today ? "date" : undefined}>
      <span className={styles.dayName}>{name}</span>
      <span className={styles.dayNum}>{at.getDate()}</span>
      {day === today && <span className="visually-hidden">{t("calendar.today")}</span>}
    </div>
  );
}

/** Wide: seven day columns, a band for what is due and all-day events, then the hours (EVT-007.a). */
export function WideWeek({ week, open, presses }: { week: Week; open: string | null; presses: WeekPresses }) {
  const t = useT();
  const edge = useEdge();
  const [h0, h1] = hours(week.days);
  const span = (h1 - h0) * 60;
  const step = `${100 / (h1 - h0)}%`;
  return (
    <div className={styles.grid} data-week={`${week.year}-W${week.number}`} data-view="grid">
      <div className={styles.columns}>
        <span />
        {week.days.map((d) => (
          <DayHead key={d.day} day={d.day} today={week.today} />
        ))}
        <span className={styles.bandLabel}>
          {t("calendar.band")
            .split(" · ")
            .map((part) => (
              <span key={part}>{part}</span>
            ))}
        </span>
        {week.days.map((d) => (
          <div key={d.day} className={styles.band} data-band={d.day}>
            {allDayFirst(d.events)
              .filter((e) => e.last_day)
              .map((e) => (
                <AllDay key={e.id} event={e} day={d.day} week={week} onOpen={() => presses.event(e)} />
              ))}
            {d.due.map((due) => (
              <DueChip
                key={`${due.kind}:${due.card ?? due.key ?? due.title}`}
                due={due}
                onOpen={() => presses.due(due)}
              />
            ))}
            {allDayFirst(d.events)
              .filter((e) => !e.last_day)
              .map((e) => (
                <AllDay key={e.id} event={e} day={d.day} week={week} onOpen={() => presses.event(e)} />
              ))}
          </div>
        ))}
      </div>
      <div className={`${styles.columns} ${styles.hours}`}>
        <div className={styles.clock}>
          {Array.from({ length: h1 - h0 }, (_, i) => (
            <span key={i} style={{ top: `${(i * 100) / (h1 - h0)}%` }}>
              {`${String(h0 + i).padStart(2, "0")}:00`}
            </span>
          ))}
        </div>
        {week.days.map((d) => (
          <div
            key={d.day}
            className={styles.dayColumn}
            data-column={d.day}
            data-today={d.day === week.today || undefined}
            style={{ "--step": step } as CSSProperties}
          >
            {lanes(d.events).map(({ event, lane, from, to }, _, placed) => {
              const indent = lane * Math.min(30, 60 / Math.max(1, ...placed.map((p) => p.lane)));
              const short = to - from < 70;
              const colour = edge(event.area);
              return (
                <button
                  key={event.id}
                  type="button"
                  className={styles.block}
                  data-event={event.id}
                  data-state={event.state}
                  data-current={open === event.id || undefined}
                  data-short={short || undefined}
                  style={
                    {
                      top: `${((from - h0 * 60) / span) * 100}%`,
                      height: `calc(${((to - from) / span) * 100}% - 3px)`,
                      left: `${indent}%`,
                      width: `${100 - indent}%`,
                      zIndex: lane + 1,
                      ...(colour ? { "--edge": colour } : {}),
                    } as CSSProperties
                  }
                  onClick={() => presses.event(event)}
                >
                  {short ? (
                    <span className={styles.oneLine}>
                      <span className={styles.time}>
                        {event.start}
                        <span className="visually-hidden">–{event.end}</span>
                      </span>
                      <span className={styles.eventTitle}>{event.title}</span>
                    </span>
                  ) : (
                    <>
                      <span className={styles.time}>
                        <span className={styles.clockTime}>{event.start}</span>
                        <span className="visually-hidden">–{event.end}</span>
                        {event.state === "proposed" && <Maybe />}
                      </span>
                      <span className={styles.blockTitle}>
                        <span className={styles.eventTitle}>{event.title}</span>
                        <From event={event} />
                      </span>
                    </>
                  )}
                </button>
              );
            })}
          </div>
        ))}
      </div>
    </div>
  );
}

interface PhoneDay {
  day: Day;
  /** The last day of a folded run of empty days. */
  until: string | null;
}

/** A run of empty days (not today) folds into one quiet line. */
function fold(week: Week): PhoneDay[] {
  const out: PhoneDay[] = [];
  for (const day of week.days) {
    const empty = day.events.length === 0 && day.due.length === 0 && day.day !== week.today;
    const last = out.at(-1);
    const lastEmpty =
      last && last.day.events.length === 0 && last.day.due.length === 0 && last.day.day !== week.today;
    if (empty && last && lastEmpty) last.until = day.day;
    else out.push({ day, until: null });
  }
  return out;
}

/** Phone: the days stacked as a list, empty days folded (EVT-007.b). */
export function PhoneWeek({ week, presses }: { week: Week; presses: WeekPresses }) {
  const t = useT();
  const language = useContext(LanguageContext);
  const edge = useEdge();
  const label = (iso: string) =>
    `${noon(iso).toLocaleDateString(language, { weekday: "short" })} ${noon(iso).getDate()}`;
  return (
    <div className={styles.list} data-week={`${week.year}-W${week.number}`} data-view="list">
      {fold(week).map(({ day, until }) => {
        const empty = day.events.length === 0 && day.due.length === 0;
        return (
          <section
            key={day.day}
            className={styles.listDay}
            aria-label={label(day.day)}
            data-list-day={day.day}
          >
            <div className={styles.listHead}>
              <span className={styles.listDate} data-today={day.day === week.today || undefined}>
                {until ? `${label(day.day)}–${label(until)}` : label(day.day)}
                {day.day === week.today && ` · ${t("calendar.today")}`}
              </span>
              {empty && <span className={styles.nothing}>{t("calendar.nothing")}</span>}
            </div>
            {day.due.map((due) => (
              <DueChip
                key={`${due.kind}:${due.card ?? due.key ?? due.title}`}
                due={due}
                big
                onOpen={() => presses.due(due)}
              />
            ))}
            {[...allDayFirst(day.events), ...day.events.filter((e) => !e.all_day)].map((event) => {
              const colour = edge(event.area);
              const span = dayOf(event, day.day);
              const where = [span ? t("calendar.day_of", { n: span.n, of: span.of }) : null, event.place]
                .filter(Boolean)
                .join(" · ");
              return (
                <div
                  key={event.id}
                  className={styles.row}
                  data-event={event.id}
                  data-state={event.state}
                  style={colour ? ({ "--edge": colour } as CSSProperties) : undefined}
                >
                  <button type="button" className={styles.rowOpen} onClick={() => presses.event(event)}>
                    <span className={styles.rowTime}>
                      {event.all_day ? t("calendar.all_day") : event.start}
                    </span>
                    <span className={styles.rowText}>
                      <span className={styles.eventTitle}>{event.title}</span>
                      {(where || event.state === "proposed") && (
                        <span className={styles.rowPlace}>
                          {event.state === "proposed" && <Maybe />}
                          {where}
                        </span>
                      )}
                    </span>
                    <From event={event} />
                    <Icon name="caret-right" size={16} />
                  </button>
                  {event.state === "proposed" && <KeepOrNot event={event} presses={presses} />}
                </div>
              );
            })}
          </section>
        );
      })}
    </div>
  );
}

/** A Maybe's question: Keep it or Not right (EVT-004). */
export function KeepOrNot({
  event,
  presses,
}: {
  event: EventLine;
  presses: Pick<WeekPresses, "keep" | "notRight">;
}) {
  const t = useT();
  return (
    <div className={styles.keep}>
      <Press className={styles.keepButton} onClick={() => presses.keep(event)}>
        {t("calendar.keep")}
      </Press>
      <Press className={styles.wrongButton} onClick={() => presses.notRight(event)}>
        {t("calendar.not_right")}
      </Press>
    </div>
  );
}

export { when };
