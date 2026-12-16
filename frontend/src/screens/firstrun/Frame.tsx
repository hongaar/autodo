import type { ReactNode } from "react";
import { useT } from "../../app/i18n";
import { useWide } from "../../ui/useWide";
import styles from "./firstrun.module.css";

export type StepMark = "done" | "skipped" | "now" | "later";

export interface ProgressStep {
  key: string;
  mark: StepMark;
}

/** One dash per question on a phone; the list of steps in the blue panel on a wide screen. */
function Progress({ steps, wide }: { steps: ProgressStep[]; wide: boolean }) {
  const t = useT();
  if (wide) {
    return (
      <ol className={styles.steps} aria-label={t("firstrun.progress")}>
        {steps.map((s, i) => (
          <li
            key={s.key}
            data-step={s.key}
            data-mark={s.mark}
            aria-current={s.mark === "now" ? "step" : undefined}
            className={styles.step}
          >
            <span className={styles.stepMark} aria-hidden="true">
              {s.mark === "done" ? "✓" : s.mark === "skipped" ? "–" : String(i + 1)}
            </span>
            {t(`firstrun.step.${s.key}`)}
            {(s.mark === "done" || s.mark === "skipped") && (
              <span className="visually-hidden">, {t(`firstrun.step.${s.mark}`)}</span>
            )}
          </li>
        ))}
      </ol>
    );
  }
  return (
    <ol className={styles.dashes} aria-label={t("firstrun.progress")}>
      {steps.map((s) => (
        <li
          key={s.key}
          data-step={s.key}
          data-mark={s.mark}
          aria-current={s.mark === "now" ? "step" : undefined}
          className={styles.dash}
        >
          <span className="visually-hidden">
            {t(`firstrun.step.${s.key}`)}
            {s.mark !== "later" ? `, ${t(`firstrun.step.${s.mark}`)}` : ""}
          </span>
        </li>
      ))}
    </ol>
  );
}

/** First run's page: pink paper at full strength, without the bar or the rail (screens.md §10). */
export function Frame({ steps, children }: { steps?: ProgressStep[]; children: ReactNode }) {
  const t = useT();
  const wide = useWide();
  if (wide) {
    return (
      <div className={styles.wide} data-firstrun>
        <aside className={styles.panel}>
          <p className={styles.wordmark}>{t("app.name")}</p>
          {steps && <Progress steps={steps} wide />}
        </aside>
        <main className={styles.main}>
          <div className={styles.column}>{children}</div>
        </main>
      </div>
    );
  }
  return (
    <div className={styles.phone} data-firstrun>
      <header className={styles.top}>
        <p className={styles.wordmark}>{t("app.name")}</p>
        {steps && <Progress steps={steps} wide={false} />}
      </header>
      <main className={styles.main}>{children}</main>
    </div>
  );
}

/** A labelled text field in First run's look. */
export function Field({
  label,
  value,
  onChange,
  type = "text",
  error,
  name,
  autoComplete,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  type?: string;
  error?: string;
  name: string;
  autoComplete?: string;
}) {
  const id = `field-${name}`;
  return (
    <div className={styles.field}>
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        name={name}
        type={type}
        value={value}
        autoComplete={autoComplete}
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? `${id}-error` : undefined}
        onChange={(event) => onChange(event.target.value)}
      />
      {error && (
        <p id={`${id}-error`} className={styles.error} role="alert">
          {error}
        </p>
      )}
    </div>
  );
}

/** A big choice: a title, an optional line, and an optional tag ("A good start"). */
export function Option({
  title,
  line,
  tag,
  chosen,
  onPick,
  name,
}: {
  title: string;
  line?: string;
  tag?: string;
  chosen: boolean;
  onPick: () => void;
  name: string;
}) {
  return (
    <button
      type="button"
      role="radio"
      aria-checked={chosen}
      data-option={name}
      className={`${styles.option} ${chosen ? styles.chosen : ""}`}
      onClick={onPick}
    >
      <span className={styles.optionTitle}>
        {title}
        {tag && <span className={styles.tag}>{tag}</span>}
      </span>
      {line && <span className={styles.optionLine}>{line}</span>}
    </button>
  );
}
