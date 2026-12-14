import { useId, useState } from "react";
import { useT } from "../app/i18n";
import styles from "./Steps.module.css";

/** One line of what autodo did while it answered: a search, a read, or why one failed. */
export interface StepLine {
  key: string;
  text: string;
  failed?: boolean;
}

/**
 * The steps of an answer as they happen (CHT-022): a thin ink rule with one mono line per step, the
 * step that runs now blinking, and the model's thinking folded under them (CHT-023).
 */
export function Steps({ lines, now, thinking }: { lines: StepLine[]; now?: string; thinking?: string }) {
  const t = useT();
  const [open, setOpen] = useState(false);
  const id = useId();
  return (
    <div className={styles.steps} role="status" aria-live="polite" data-steps>
      {lines.map((line) => (
        <p key={line.key} className={styles.line} data-step data-failed={line.failed || undefined}>
          {line.text}
        </p>
      ))}
      {now && (
        <p className={`${styles.line} ${styles.now}`} data-step-now>
          {now}
        </p>
      )}
      {thinking && (
        <>
          <button
            type="button"
            className={styles.toggle}
            aria-expanded={open}
            aria-controls={id}
            onClick={() => setOpen(!open)}
          >
            {open ? t("steps.thinking.hide") : t("steps.thinking.show")}
          </button>
          <p id={id} hidden={!open} className={styles.thinking} data-thinking>
            {thinking}
          </p>
        </>
      )}
    </div>
  );
}
