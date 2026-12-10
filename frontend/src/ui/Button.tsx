import type { ButtonHTMLAttributes, ReactNode } from "react";
import { Link } from "react-router";
import styles from "./Button.module.css";

/**
 * The three kinds of button (screens.md, rules on every screen): yellow acts right here and now, ink
 * with an arrow opens something, plain underlined text is secondary. A button says what happens.
 */
export type ButtonKind = "act" | "open" | "plain";

interface Props extends ButtonHTMLAttributes<HTMLButtonElement> {
  kind?: ButtonKind;
  children: ReactNode;
}

export function Button({ kind = "act", children, className, type = "button", ...rest }: Props) {
  return (
    <button type={type} className={`${styles.button} ${styles[kind]} ${className ?? ""}`} {...rest}>
      {children}
      {kind === "open" && <span aria-hidden="true"> →</span>}
    </button>
  );
}

/** An ink button with an arrow that goes to another address in the app. */
export function OpenLink({ to, children }: { to: string; children: ReactNode }) {
  return (
    <Link to={to} className={`${styles.button} ${styles.open}`}>
      {children}
      <span aria-hidden="true"> →</span>
    </Link>
  );
}
