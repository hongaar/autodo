import { useRef, useState } from "react";
import { useT } from "../../app/i18n";
import { Icon } from "../../ui/Icon";
import styles from "./Today.module.css";

export type Until = "tomorrow" | "three_days" | "next_week";

const HOLD_MS = 480;
const REST_MS = 700;

/**
 * "Tomorrow", with "In three days" and "Next week" shown by holding it, resting the pointer on it, or
 * keyboard focus (BRF-010, guidelines §2). They follow "Tomorrow" in the page, so Tab reaches them.
 */
export function Later({
  onLater,
  title,
  inBar = false,
}: {
  onLater: (until: Until) => void;
  title: string;
  /** In a sheet's bar: a filled button like Done, its choices opening upwards; else a plain one on a card. */
  inBar?: boolean;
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
      className={`${styles.later} ${inBar ? styles.laterInBar : ""}`}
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
        className={inBar ? styles.barButton : styles.cardAction}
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
        <Icon name="alarm" size={inBar ? 18 : 17} />
        {t("action.tomorrow")}
      </button>
      {open && (
        <span className={styles.laterMenu} data-pop>
          <button
            type="button"
            className={styles.laterChoice}
            aria-label={`${t("action.three_days")}: ${title}`}
            onClick={() => onLater("three_days")}
          >
            {t("action.three_days")}
          </button>
          <button
            type="button"
            className={styles.laterChoice}
            aria-label={`${t("action.next_week")}: ${title}`}
            onClick={() => onLater("next_week")}
          >
            {t("action.next_week")}
          </button>
        </span>
      )}
    </span>
  );
}
