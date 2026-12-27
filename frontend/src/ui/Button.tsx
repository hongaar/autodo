import type { ReactNode } from "react";
import { Link } from "react-router";
import styles from "./Button.module.css";
import { Press, type PressProps } from "./Press";

/**
 * The kinds of button (screens.md, rules on every screen): solid ink acts right here and now, an ink edge with
 * an arrow opens something, plain underlined text is secondary. A step forward in a flow (Log in, Go on, Next) is
 * solid ink with an arrow. A button says what happens.
 */
export type ButtonKind = "act" | "go" | "open" | "plain";

interface Props extends Omit<PressProps, "end"> {
  kind?: ButtonKind;
  children: ReactNode;
}

/** The pen-drawn arrow on an edged button (prototype `ARROW`). */
export function Arrow() {
  return (
    <svg
      aria-hidden="true"
      className={styles.arrow}
      width="16"
      height="16"
      viewBox="0 0 16 16"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.4"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M3 8h10M9 4l4 4-4 4" />
    </svg>
  );
}

/** The arrow that leaves the app, on a link to another site (prototype `OUT`). */
export function Out() {
  return (
    <svg
      aria-hidden="true"
      className={styles.arrow}
      width="16"
      height="16"
      viewBox="0 0 16 16"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M5 11l6-6M6 5h5v5" />
    </svg>
  );
}

/** The pen-drawn chevron of a way back (prototype `BACK`). */
export function BackMark() {
  return (
    <svg
      aria-hidden="true"
      className={styles.arrow}
      width="16"
      height="16"
      viewBox="0 0 18 18"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.4"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M11 3L5 9l6 6" />
    </svg>
  );
}

/** A step back in a flow: the chevron, then its words underlined. */
export function Back({ children, ...rest }: PressProps & { children: ReactNode }) {
  return (
    <Press className={`${styles.button} ${styles.back}`} {...rest}>
      <BackMark />
      <span className={styles.backLabel}>{children}</span>
    </Press>
  );
}

export function Button({ kind = "act", className, ...rest }: Props) {
  return (
    <Press
      className={`${styles.button} ${styles[kind]} ${className ?? ""}`}
      end={(kind === "open" || kind === "go") && <Arrow />}
      {...rest}
    />
  );
}

/** An edged button with an arrow that goes to another address in the app. */
export function OpenLink({ to, children }: { to: string; children: ReactNode }) {
  return (
    <Link to={to} className={`${styles.button} ${styles.open}`}>
      {children}
      <Arrow />
    </Link>
  );
}
