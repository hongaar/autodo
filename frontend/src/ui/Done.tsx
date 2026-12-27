import { useT } from "../app/i18n";
import styles from "./Done.module.css";
import { Press } from "./Press";
import { Stamp, type StampWord } from "./Stamp";
import type { OnPress } from "./usePress";

/**
 * A done thing (screens.md, rules on every screen): it folds away and leaves a stamped line with Undo.
 * One press undoes it; a line with nothing to undo (a problem that is fixed) has no Undo.
 */
export function DoneLine({
  stamp,
  text,
  late = false,
  onUndo,
}: {
  stamp: StampWord;
  text: string;
  /** Opened under a leaving card: the stamp lands once the line is open. */
  late?: boolean;
  /** Returns its work, so Undo shows it is on its way. */
  onUndo?: OnPress;
}) {
  const t = useT();
  return (
    <div className={styles.line} role="status">
      <Stamp word={stamp} landing late={late} />
      <span className={styles.text}>{text}</span>
      {onUndo && (
        <Press className={styles.undo} onClick={() => onUndo()}>
          {t("action.undo")}
        </Press>
      )}
    </div>
  );
}
