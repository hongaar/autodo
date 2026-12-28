import { type ReactNode, useEffect, useLayoutEffect, useRef } from "react";
import { createPortal } from "react-dom";
import { useT } from "../app/i18n";
import { BackMark } from "./Button";
import { close, open, pressedRow } from "./grow";
import styles from "./Opened.module.css";
import { useWide } from "./useWide";

interface Props {
  /** The opened thing's heading, which gets focus when it opens. */
  title: string;
  /** A small mono line above the title ("TO DO · HOUSEHOLD"). */
  meta?: string;
  onClose: () => void;
  /** Opened from another opened thing: the way back to it, in place of the meta line (and of Back on a phone). */
  back?: { label: string; onBack: () => void };
  /** Buttons that stay at the bottom ("I've paid it", "Later"). */
  actions?: ReactNode;
  /** Something to read (a mail, a paper): on a wide screen the sheet grows with the window (UIX-031). */
  reading?: boolean;
  children: ReactNode;
}

/**
 * An opened item (UIX-028): the whole screen on a phone with "Back", a floating sheet on the right on a
 * wide screen, wider for something to read, its meta and title at the top beside the close button (#323). Its address is in the URL, so the caller renders it for an address and closes it by
 * going back. Escape closes it; focus returns to the element that opened it.
 */
export function Opened({ title, meta, onClose, back, actions, reading = false, children }: Props) {
  const t = useT();
  const wide = useWide();
  const headingRef = useRef<HTMLHeadingElement>(null);
  const sheet = useRef<HTMLElement>(null);
  // It grows out of the row that was pressed; opened from its address, it slides in. However it closes, by its
  // button or by the browser's Back, it goes the same way.
  useLayoutEffect(() => {
    const at = sheet.current;
    if (!at) return;
    const row = pressedRow();
    open(at, row);
    return () => close(at, row);
  }, []);
  useEffect(() => {
    const opener = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    headingRef.current?.focus({ preventScroll: true });
    return () => {
      // Another row that was pressed keeps the focus. The page stays where it is either way.
      const lost = document.activeElement === null || document.activeElement === document.body;
      if (lost && opener?.isConnected) opener.focus({ preventScroll: true });
    };
  }, []);
  useEffect(() => {
    const key = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [onClose]);
  const wayBack = back && (
    <button type="button" className={styles.back} onClick={back.onBack} data-back>
      <BackMark />
      {back.label}
    </button>
  );
  const heading = (
    <h2 id="opened-title" className={styles.title} tabIndex={-1} ref={headingRef}>
      {title}
    </h2>
  );
  // Beside the page and not in it, so it keeps its place on the screen while the page moves.
  return createPortal(
    <section
      ref={sheet}
      className={`${styles.opened} ${wide ? styles.side : styles.full} ${wide && reading ? styles.reading : ""}`}
      aria-labelledby="opened-title"
      data-opened={wide ? "side" : "full"}
    >
      <div className={styles.inside}>
        <div className={styles.top}>
          {wide ? (
            <>
              <div className={styles.head}>
                {wayBack ??
                  (meta && (
                    <p className={styles.meta} data-opened-meta>
                      {meta}
                    </p>
                  ))}
                {heading}
              </div>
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
            </>
          ) : (
            (wayBack ?? (
              <>
                {meta && (
                  <p className={styles.meta} data-opened-meta>
                    {meta}
                  </p>
                )}
                <button type="button" className={styles.back} onClick={onClose}>
                  <BackMark />
                  {t("action.back")}
                </button>
              </>
            ))
          )}
        </div>
        <div className={styles.body}>
          {!wide && heading}
          {children}
        </div>
        {actions && <div className={styles.actions}>{actions}</div>}
      </div>
    </section>,
    document.body,
  );
}
