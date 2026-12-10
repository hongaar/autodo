import { useT } from "../app/i18n";
import styles from "./Stamp.module.css";

export type StampWord =
  | "done"
  | "paid"
  | "filed"
  | "put_away"
  | "put_back"
  | "later"
  | "noted"
  | "fixed"
  | "connected"
  | "saved"
  | "forgotten"
  | "remembered"
  | "up_to_date"
  | "made";

/** The reward: a rotated, outlined, uppercase word in stamp red when something is finished. */
export function Stamp({ word, landing = false }: { word: StampWord; landing?: boolean }) {
  const t = useT();
  return (
    <span className={`${styles.stamp} ${landing ? styles.landing : ""}`} data-stamp={word}>
      {t(`stamp.${word}`)}
    </span>
  );
}
