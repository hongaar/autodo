import type { ReactNode } from "react";
import styles from "./Type.module.css";

/** The state headline, under the highlighter: one per screen (guidelines §4, Colour). */
export function Headline({ children, sweep = false }: { children: ReactNode; sweep?: boolean }) {
  return (
    <h1 className={styles.headline}>
      <mark className={`${styles.mark} ${sweep ? styles.sweep : ""}`}>{children}</mark>
    </h1>
  );
}

/** A page title, 38px on a phone and 56px wide. `first`: it is the page's first line, beside your picture (Shell). */
export function Title({ children, first = false }: { children: ReactNode; first?: boolean }) {
  return (
    <h1 className={styles.title} data-first-line={first || undefined}>
      {children}
    </h1>
  );
}

/** An uppercase mono section label, 12px. */
export function Label({ children, as = "h2" }: { children: ReactNode; as?: "h2" | "h3" | "span" }) {
  const Tag = as;
  return <Tag className={styles.label}>{children}</Tag>;
}

/** Prose, 16 to 17px. */
export function Prose({ children }: { children: ReactNode }) {
  return <p className={styles.prose}>{children}</p>;
}
