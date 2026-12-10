import { useT } from "../app/i18n";
import styles from "./Done.module.css";
import { Stamp, type StampWord } from "./Stamp";

/**
 * A done thing (screens.md, rules on every screen): it folds away and leaves a stamped line with Undo.
 * One press undoes it; a line with nothing to undo (a problem that is fixed) has no Undo.
 */
export function DoneLine({ stamp, text, onUndo }: { stamp: StampWord; text: string; onUndo?: () => void }) {
  const t = useT();
  return (
    <div className={styles.line} role="status">
      <Stamp word={stamp} landing />
      <span className={styles.text}>{text}</span>
      {onUndo && (
        <button type="button" className={styles.undo} onClick={onUndo}>
          {t("action.undo")}
        </button>
      )}
    </div>
  );
}
