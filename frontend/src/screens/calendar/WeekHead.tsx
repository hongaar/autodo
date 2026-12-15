import { useContext, useEffect, useState } from "react";
import { LanguageContext, useT } from "../../app/i18n";
import styles from "./Calendar.module.css";
import type { Week } from "./contract";
import { monthWeeks, noon, plusDays, weekKey, weekOf } from "./dates";

function Chevron({ left = false }: { left?: boolean }) {
  return (
    <svg
      aria-hidden="true"
      width="18"
      height="18"
      viewBox="0 0 18 18"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.4"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d={left ? "M11 3L5 9l6 6" : "M7 3l6 6-6 6"} />
    </svg>
  );
}

/** `7–13 December`, or `28 December – 3 January` across months. */
export function useRange(): (first: string, last: string) => string {
  const language = useContext(LanguageContext);
  return (first, last) => {
    const a = noon(first);
    const b = noon(last);
    const month = (d: Date) => d.toLocaleDateString(language, { month: "long" });
    if (a.getMonth() === b.getMonth()) return `${a.getDate()}–${b.getDate()} ${month(b)}`;
    return `${a.getDate()} ${month(a)} – ${b.getDate()} ${month(b)}`;
  };
}

/** A small month calendar with week numbers: pressing a row shows that week (EVT-012). */
function Picker({
  week,
  onPick,
  onClose,
}: {
  week: Week;
  onPick: (key: string) => void;
  onClose: () => void;
}) {
  const t = useT();
  const language = useContext(LanguageContext);
  const start = noon(week.first);
  const [month, setMonth] = useState({ year: start.getFullYear(), month: start.getMonth() });
  useEffect(() => {
    const away = (event: MouseEvent) => {
      if (!(event.target instanceof Element && event.target.closest("[data-week-head]"))) onClose();
    };
    const key = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("mousedown", away);
    window.addEventListener("keydown", key);
    return () => {
      document.removeEventListener("mousedown", away);
      window.removeEventListener("keydown", key);
    };
  }, [onClose]);
  const shift = (by: number) =>
    setMonth(({ year, month: m }) => {
      const at = new Date(year, m + by, 1);
      return { year: at.getFullYear(), month: at.getMonth() };
    });
  const title = new Date(month.year, month.month, 15).toLocaleDateString(language, {
    month: "long",
    year: "numeric",
  });
  const names = Array.from({ length: 7 }, (_, i) =>
    noon(plusDays("2026-12-07", i)).toLocaleDateString(language, { weekday: "narrow" }),
  );
  return (
    <div role="dialog" aria-label={t("calendar.pick_week")} className={styles.picker} data-picker>
      <div className={styles.pickerHead}>
        <button
          type="button"
          className={styles.iconButton}
          aria-label={t("calendar.previous_month")}
          onClick={() => shift(-1)}
        >
          <Chevron left />
        </button>
        <span className={styles.pickerMonth}>{title}</span>
        <button
          type="button"
          className={styles.iconButton}
          aria-label={t("calendar.next_month")}
          onClick={() => shift(1)}
        >
          <Chevron />
        </button>
      </div>
      <div className={`${styles.pickerRow} ${styles.pickerNames}`} aria-hidden="true">
        <span>{t("calendar.week_short")}</span>
        {names.map((n, i) => (
          <span key={i}>{n}</span>
        ))}
      </div>
      {monthWeeks(month.year, month.month).map((monday) => {
        const key = weekKey(monday);
        const on = monday === week.first;
        return (
          <button
            key={monday}
            type="button"
            className={`${styles.pickerRow} ${on ? styles.pickerOn : ""}`}
            aria-pressed={on}
            aria-label={t("calendar.week", { number: weekOf(monday).number })}
            data-pick={key}
            onClick={() => onPick(key)}
          >
            <span className={styles.pickerNo}>{weekOf(monday).number}</span>
            {Array.from({ length: 7 }, (_, i) => {
              const day = plusDays(monday, i);
              const at = noon(day);
              return (
                <span
                  key={day}
                  className={`${at.getMonth() !== month.month ? styles.pickerOut : ""} ${day === week.today ? styles.pickerToday : ""}`}
                >
                  {at.getDate()}
                </span>
              );
            })}
          </button>
        );
      })}
    </div>
  );
}

/** Previous week, the week as a picker, next week, and This week when another week is shown (EVT-012). */
export function WeekHead({
  week,
  wide,
  onWeek,
}: {
  week: Week;
  wide: boolean;
  onWeek: (key: string | null) => void;
}) {
  const t = useT();
  const range = useRange();
  const [picking, setPicking] = useState(false);
  const thisWeek = weekKey(week.today) === weekKey(week.first);
  const go = (key: string | null) => {
    setPicking(false);
    onWeek(key);
  };
  return (
    <div className={styles.weekHeadWrap}>
      <div className={`${styles.weekHead} ${wide ? "" : styles.weekHeadPhone}`} data-week-head>
        <button
          type="button"
          className={styles.iconButton}
          aria-label={t("calendar.previous_week")}
          onClick={() => go(weekKey(plusDays(week.first, -7)))}
        >
          <Chevron left />
        </button>
        <button
          type="button"
          className={styles.weekButton}
          aria-haspopup="dialog"
          aria-expanded={picking}
          onClick={() => setPicking((now) => !now)}
          data-week-title
        >
          <span className={styles.weekNo}>{t("calendar.week", { number: week.number })}</span>
          <span className={styles.weekRange}>{range(week.first, week.last)}</span>
        </button>
        <button
          type="button"
          className={styles.iconButton}
          aria-label={t("calendar.next_week")}
          onClick={() => go(weekKey(plusDays(week.first, 7)))}
        >
          <Chevron />
        </button>
        {wide && !thisWeek && (
          <button type="button" className={styles.thisWeek} onClick={() => go(null)}>
            {t("calendar.this_week")}
          </button>
        )}
        {picking && <Picker week={week} onPick={go} onClose={() => setPicking(false)} />}
      </div>
      {!wide && !thisWeek && (
        <button type="button" className={styles.backToWeek} onClick={() => go(null)}>
          {t("calendar.back_to_this_week")}
        </button>
      )}
    </div>
  );
}
