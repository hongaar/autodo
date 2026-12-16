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
  | "made"
  | "fetched"
  | "removed"
  | "changed"
  | "moved"
  | "put_together"
  | "not_added"
  | "check"
  | "waiting"
  | "cancelled";

/** The reward: a rotated, outlined, uppercase word in stamp red when something is finished. */
export function Stamp({
  word,
  landing = false,
  late = false,
  big = false,
}: {
  word: StampWord;
  landing?: boolean;
  late?: boolean;
  big?: boolean;
}) {
  const t = useT();
  const classes = [
    styles.stamp,
    big && styles.big,
    landing && styles.landing,
    landing && late && styles.late,
  ];
  return (
    <span className={classes.filter(Boolean).join(" ")} data-stamp={word}>
      {t(`stamp.${word}`)}
    </span>
  );
}
