import { useEffect, useState } from "react";
import { useT } from "../app/i18n";
import styles from "./Waiting.module.css";

/** How long a load may take before the mark shows, so a quick one never flickers (guidelines §4 Motion). */
export const WAITING_MS = 400;

/** The scribble: a row of pen loops, drawn and wiped in turn. */
const LOOPS =
  "M2 30 C 12 30, 24 18, 20 10 C 17 4, 8 8, 10 18 C 12 28, 22 31, 28 30 C 36 30, 48 18, 44 10 C 41 4, 32 8, 34 18 C 36 28, 46 31, 52 30 C 60 30, 72 18, 68 10 C 65 4, 56 8, 58 18 C 60 28, 70 31, 76 30 C 84 30, 96 18, 92 10 C 89 4, 80 8, 82 18 C 84 28, 94 31, 100 30 C 108 30, 120 18, 116 10 C 113 4, 104 8, 106 18 C 108 28, 118 31, 124 30 C 128 29, 132 26, 134 22";

/**
 * The waiting mark (guidelines §4 Motion): while something loads, a pen scribbles a row of loops, wipes them and
 * starts again. It is the one thing that loops, and only until the page is there. When the page keeps still the
 * loops are drawn and stay. Without a line of its own it says "One moment." to screen readers only; a screen's
 * own line ("I'm adding it up.") stands next to the mark.
 */
export function Waiting({ line }: { line?: string }) {
  const t = useT();
  const [shown, setShown] = useState(false);
  useEffect(() => {
    const timer = window.setTimeout(() => setShown(true), WAITING_MS);
    return () => window.clearTimeout(timer);
  }, []);
  return (
    <div className={styles.waiting} role="status" data-waiting>
      {shown && (
        <>
          <svg className={styles.mark} width="136" height="40" viewBox="0 0 136 40" aria-hidden="true">
            <path pathLength={1} d={LOOPS} />
          </svg>
          <span className={line ? styles.line : "visually-hidden"}>{line ?? t("loading")}</span>
        </>
      )}
    </div>
  );
}
