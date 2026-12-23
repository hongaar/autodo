import { type ReactNode, useCallback, useEffect, useRef, useState } from "react";
import { useT } from "../app/i18n";
import { BackMark } from "./Button";
import { after, CLOSE_MS } from "./motion";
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
  /** Buttons that stay at the bottom ("I've paid it", "Tomorrow"). */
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
  const [closing, setClosing] = useState(false);
  /** Slide or sink out first, then close (prototype `close`: 0.24s). */
  const close = useCallback(() => {
    setClosing(true);
    after(CLOSE_MS, onClose);
  }, [onClose]);
  useEffect(() => {
    const opener = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    headingRef.current?.focus();
    return () => {
      if (opener?.isConnected) opener.focus();
    };
  }, []);
  useEffect(() => {
    const key = (event: KeyboardEvent) => {
      if (event.key === "Escape") close();
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [close]);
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
  return (
    <section
      className={`${styles.opened} ${wide ? styles.side : styles.full} ${wide && reading ? styles.reading : ""} ${closing ? styles.closing : ""}`}
      aria-labelledby="opened-title"
      data-opened={wide ? "side" : "full"}
      data-closing={closing || undefined}
    >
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
            <button type="button" className={styles.close} onClick={close} aria-label={t("action.close")}>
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
              <button type="button" className={styles.back} onClick={close}>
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
    </section>
  );
}
