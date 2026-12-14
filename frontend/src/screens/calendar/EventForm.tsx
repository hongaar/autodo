import { type FormEvent, useState } from "react";
import { ApiError } from "../../app/api";
import { useT } from "../../app/i18n";
import { useShell } from "../../app/shell-state";
import { Button } from "../../ui/Button";
import { Opened } from "../../ui/Opened";
import styles from "./Calendar.module.css";
import type { EventLine } from "./contract";

export interface EventValues {
  title: string;
  day: string;
  allDay: boolean;
  start: string;
  end: string;
  place: string;
  area: number | null;
}

/** New event, or Change of one (EVT-009, EVT-008): title, date, all day or a start and end, place and area. */
export function EventForm({
  event,
  day,
  onSave,
  onClose,
}: {
  /** The event to change; a new one without it. */
  event?: EventLine;
  /** The day a new event starts on. */
  day: string;
  onSave: (values: EventValues) => Promise<void>;
  onClose: () => void;
}) {
  const t = useT();
  const { shell, area, several } = useShell();
  const [values, setValues] = useState<EventValues>({
    title: event?.title ?? "",
    day: event?.day ?? day,
    allDay: event?.all_day ?? false,
    start: event?.start ?? "09:00",
    end: event?.end ?? "10:00",
    place: event?.place ?? "",
    area: event?.area ?? area ?? shell?.areas[0]?.id ?? null,
  });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const set = <K extends keyof EventValues>(key: K, value: EventValues[K]) =>
    setValues((now) => ({ ...now, [key]: value }));
  const save = async (submitted: FormEvent) => {
    submitted.preventDefault();
    setErrors({});
    setFailed(false);
    if (!values.title.trim()) {
      setErrors({ title: "missing" });
      return;
    }
    setBusy(true);
    try {
      await onSave(values);
    } catch (found) {
      if (found instanceof ApiError && Object.keys(found.fields).length > 0) setErrors(found.fields);
      else setFailed(true);
    } finally {
      setBusy(false);
    }
  };
  const error = (field: string) =>
    errors[field] ? (
      <span className={styles.fieldError} role="alert">
        {t(`calendar.form.error.${errors[field]}`)}
      </span>
    ) : null;
  return (
    <Opened title={event ? t("calendar.form.change_title") : t("calendar.form.new_title")} onClose={onClose}>
      <form className={styles.form} onSubmit={(e) => void save(e)} data-event-form noValidate>
        <label>
          {t("calendar.form.title")}
          <input
            className={styles.field}
            name="title"
            value={values.title}
            maxLength={120}
            onChange={(e) => set("title", e.target.value)}
          />
          {error("title")}
        </label>
        <label>
          {t("calendar.form.day")}
          <input
            className={styles.field}
            type="date"
            name="day"
            value={values.day}
            onChange={(e) => set("day", e.target.value)}
          />
          {error("day")}
        </label>
        <label className={styles.check}>
          <input
            type="checkbox"
            name="all_day"
            checked={values.allDay}
            onChange={(e) => set("allDay", e.target.checked)}
          />
          {t("calendar.form.all_day")}
        </label>
        {!values.allDay && (
          <div className={styles.times}>
            <label>
              {t("calendar.form.start")}
              <input
                className={styles.field}
                type="time"
                name="start"
                value={values.start}
                onChange={(e) => set("start", e.target.value)}
              />
              {error("start")}
            </label>
            <label>
              {t("calendar.form.end")}
              <input
                className={styles.field}
                type="time"
                name="end"
                value={values.end}
                onChange={(e) => set("end", e.target.value)}
              />
              {error("end")}
            </label>
          </div>
        )}
        <label>
          {t("calendar.form.place")}
          <input
            className={styles.field}
            name="place"
            value={values.place}
            maxLength={200}
            onChange={(e) => set("place", e.target.value)}
          />
          {error("place")}
        </label>
        {several && shell && (
          <label>
            {t("calendar.form.area")}
            <select
              className={styles.field}
              name="area"
              value={values.area ?? ""}
              onChange={(e) => set("area", Number(e.target.value))}
            >
              {shell.areas.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.name}
                </option>
              ))}
            </select>
          </label>
        )}
        {error("event")}
        {failed && (
          <p role="alert" className={styles.fieldError}>
            {t("error.failed")}
          </p>
        )}
        <div className={styles.formButtons}>
          <Button type="submit" busy={busy}>
            {t("action.save")}
          </Button>
          <Button kind="plain" onClick={onClose}>
            {t("action.cancel")}
          </Button>
        </div>
      </form>
    </Opened>
  );
}
