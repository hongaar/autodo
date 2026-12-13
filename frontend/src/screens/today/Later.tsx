import { useRef, useState } from "react";
import { useT } from "../../app/i18n";
import styles from "./Today.module.css";

export type Until = "tomorrow" | "next_week";

const HOLD_MS = 480;
const REST_MS = 700;

/**
 * "Tomorrow", with "Next week" shown by holding it, resting the pointer on it, or keyboard focus
 * (BRF-010, guidelines §2). "Next week" follows "Tomorrow" in the page, so Tab reaches it.
 */
export function Later({
  onLater,
  title,
  outlined = false,
}: {
  onLater: (until: Until) => void;
  title: string;
  /** An outlined button, as in an opened card's bar; else a quiet link at the card's right. */
  outlined?: boolean;
}) {
  const t = useT();
  const [open, setOpen] = useState(false);
  const timer = useRef<number | undefined>(undefined);
  const held = useRef(false);
  const wait = (ms: number, then: () => void) => {
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(then, ms);
  };
  const stop = () => window.clearTimeout(timer.current);
  return (
    <span
      role="group"
      aria-label={t("today.later.label")}
      className={`${styles.later} ${outlined ? styles.laterInBar : ""}`}
      onPointerLeave={() => {
        stop();
        setOpen(false);
      }}
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget as Node | null)) setOpen(false);
      }}
    >
      <button
        type="button"
        className={outlined ? styles.outlined : styles.quiet}
        aria-expanded={open}
        aria-label={`${t("action.tomorrow")}: ${title}`}
        onFocus={() => setOpen(true)}
        onPointerEnter={(event) => {
          if (event.pointerType === "mouse") wait(REST_MS, () => setOpen(true));
        }}
        onPointerDown={() => {
          held.current = false;
          wait(HOLD_MS, () => {
            held.current = true;
            setOpen(true);
          });
        }}
        onPointerUp={stop}
        onContextMenu={(event) => event.preventDefault()}
        onClick={() => {
          if (held.current) {
            held.current = false;
            return;
          }
          onLater("tomorrow");
        }}
      >
        {t("action.tomorrow")}
      </button>
      {open && (
        <button
          type="button"
          className={styles.nextWeek}
          aria-label={`${t("action.next_week")}: ${title}`}
          onClick={() => onLater("next_week")}
        >
          {t("action.next_week")}
        </button>
      )}
    </span>
  );
}
