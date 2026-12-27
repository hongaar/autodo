import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { useT } from "../../app/i18n";
import { Icon } from "../../ui/Icon";
import { Press } from "../../ui/Press";
import { type OnPress, usePress } from "../../ui/usePress";
import styles from "./Today.module.css";

export type Until = "tomorrow" | "three_days" | "next_week";

const EDGE_PX = 8;
const CHOICES: Until[] = ["tomorrow", "three_days", "next_week"];

/**
 * "Later": a press shows "Tomorrow", "In three days" and "Next week", and only a press on one of those puts
 * the card off (BRF-010, guidelines §2). The choices follow "Later" in the page, so Tab reaches them. A second
 * press, Escape, or a press or focus elsewhere closes them.
 */
export function Later({
  onLater,
  title,
  inBar = false,
}: {
  /** Returns its work: "Later" itself is busy until it is done, since the choices close at once. */
  onLater: OnPress<[Until]>;
  title: string;
  /** In a sheet's bar: a filled button like Done, its choices opening upwards; else a plain one on a card. */
  inBar?: boolean;
}) {
  const t = useT();
  const [open, setOpen] = useState(false);
  const [busy, later] = usePress(onLater);
  const group = useRef<HTMLSpanElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  const menu = useRef<HTMLSpanElement>(null);
  useLayoutEffect(() => {
    const choices = menu.current;
    if (!open || !choices) return;
    // Near the right edge of a phone the choices move left, so they stay on the screen.
    const over = choices.getBoundingClientRect().right + EDGE_PX - document.documentElement.clientWidth;
    if (over > 0) choices.style.translate = `${-over}px 0`;
    choices.scrollIntoView?.({ block: "nearest" });
  }, [open]);
  useEffect(() => {
    if (!open) return;
    const outside = (event: PointerEvent) => {
      if (!group.current?.contains(event.target as Node)) setOpen(false);
    };
    window.addEventListener("pointerdown", outside);
    return () => window.removeEventListener("pointerdown", outside);
  }, [open]);
  return (
    <span
      ref={group}
      role="group"
      aria-label={t("today.later.label")}
      className={`${styles.later} ${inBar ? styles.laterInBar : ""}`}
      onKeyDown={(event) => {
        if (event.key !== "Escape" || !open) return;
        // Only the choices close, not the sheet they are in.
        event.stopPropagation();
        setOpen(false);
        button.current?.focus();
      }}
      onBlur={(event) => {
        // Safari gives a pressed button no focus, so a blur to nowhere can be a press on a choice.
        const to = event.relatedTarget as Node | null;
        if (to && !event.currentTarget.contains(to)) setOpen(false);
      }}
    >
      <Press
        ref={button}
        busy={busy}
        className={inBar ? styles.barButton : styles.cardAction}
        aria-expanded={open}
        aria-label={`${t("action.later")}: ${title}`}
        onClick={() => setOpen(!open)}
      >
        <Icon name="alarm" size={inBar ? 18 : 17} />
        {t("action.later")}
      </Press>
      {open && (
        <span ref={menu} className={styles.laterMenu} data-pop>
          {CHOICES.map((until) => (
            <button
              key={until}
              type="button"
              className={styles.laterChoice}
              aria-label={`${t(`action.${until}`)}: ${title}`}
              onClick={() => {
                setOpen(false);
                later(until);
              }}
            >
              {t(`action.${until}`)}
            </button>
          ))}
        </span>
      )}
    </span>
  );
}
