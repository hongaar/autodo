import type { ReactNode } from "react";
import styles from "./Fold.module.css";

/**
 * Something that folds open or shut at its real height (guidelines §4 Motion), as the prototype's `.fold`:
 * `shut` after the stamp has landed, `shutNow` at once, `open` at once and `openLate` once the stamp is down.
 */
export type FoldState = "shut" | "shutNow" | "open" | "openLate";

/**
 * Something that folds open or shut at its real height (guidelines §4 Motion), as the prototype's `.fold`:
 * `shut` after the stamp has landed, `shutNow` at once, `open` at once and `openLate` once the stamp is down.
 */

export function Fold({ state, children }: { state?: FoldState; children: ReactNode }) {
  return (
    <div className={`${styles.fold} ${state ? styles[state] : ""}`} data-fold={state}>
      <div>{children}</div>
    </div>
  );
}
