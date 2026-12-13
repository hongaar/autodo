import { type ReactNode, useEffect, useRef } from "react";
import { useT } from "../app/i18n";
import styles from "./Opened.module.css";
import { useWide } from "./useWide";

interface Props {
  /** The opened thing's heading, which gets focus when it opens. */
  title: string;
  onClose: () => void;
  /** Buttons that stay at the bottom ("I've paid it", "Tomorrow"). */
  actions?: ReactNode;
  /** Something to read (a mail, a paper): on a wide screen the sheet grows with the window (UIX-031). */
  reading?: boolean;
  children: ReactNode;
}

/**
 * An opened item (UIX-028): the whole screen on a phone with "‹ Back", a floating sheet on the right on a
 * wide screen, wider for something to read. Its address is in the URL, so the caller renders it for an address and closes it by
 * going back. Escape closes it; focus returns to the element that opened it.
 */
export function Opened({ title, onClose, actions, reading = false, children }: Props) {
  const t = useT();
  const wide = useWide();
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    const opener = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    heading.current?.focus();
    return () => {
      if (opener?.isConnected) opener.focus();
    };
  }, []);
  useEffect(() => {
    const key = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [onClose]);
  return (
    <section
      className={`${styles.opened} ${wide ? styles.side : styles.full} ${wide && reading ? styles.reading : ""}`}
      aria-labelledby="opened-title"
      data-opened={wide ? "side" : "full"}
    >
      <div className={styles.top}>
        {wide ? (
          <button type="button" className={styles.close} onClick={onClose} aria-label={t("action.close")}>
            <svg
              aria-hidden="true"
              width="18"
              height="18"
              viewBox="0 0 18 18"
              fill="none"
              stroke="currentColor"
              strokeWidth="2.4"
              strokeLinecap="round"
            >
              <path d="M4 4l10 10M14 4L4 14" />
            </svg>
          </button>
        ) : (
          <button type="button" className={styles.back} onClick={onClose}>
            <span aria-hidden="true">‹ </span>
            {t("action.back")}
          </button>
        )}
      </div>
      <div className={styles.body}>
        <h2 id="opened-title" className={styles.title} tabIndex={-1} ref={heading}>
          {title}
        </h2>
        {children}
      </div>
      {actions && <div className={styles.actions}>{actions}</div>}
    </section>
  );
}
