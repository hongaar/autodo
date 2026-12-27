import { useT } from "../../app/i18n";
import { Button, OpenLink } from "../../ui/Button";
import { Sheet } from "../../ui/Sheet";
import type { OnPress } from "../../ui/usePress";
import { useLauncher } from "../office/update";
import type { Update } from "./contract";
import styles from "./Today.module.css";

/** A newer version of autodo, under the cards and never one of them (REL-024): it changes no headline and no count. */
export function UpdateNotice({
  update,
  onTonight,
  onNotNow,
}: {
  update: Update;
  onTonight: OnPress;
  onNotNow: OnPress;
}) {
  const t = useT();
  const launcher = useLauncher();
  const { version, way } = update;
  const waiting = way === "link" && launcher.waiting;
  return (
    <Sheet className={`${styles.card} ${styles.notice}`} data-update={way}>
      <div className={styles.head}>
        <h2 className={styles.cardTitle}>
          {t(waiting ? "today.update.waiting" : "today.update", { version })}
        </h2>
        <p className={styles.why}>
          {waiting
            ? t("update.waiting")
            : update.went_back
              ? t("today.update.went_back", { version })
              : t(`today.update.${way}`)}
        </p>
      </div>
      <div className={styles.steps}>
        {waiting ? (
          <>
            <Button kind="act" onClick={launcher.start}>
              {t("action.try_again")}
            </Button>
            <Button kind="plain" onClick={launcher.stop}>
              {t("update.stop")}
            </Button>
          </>
        ) : (
          <>
            {way === "link" && (
              <Button kind="act" onClick={launcher.start}>
                {t("update.now")}
              </Button>
            )}
            {way === "tonight" && (
              <Button kind="act" onClick={onTonight}>
                {t(update.went_back ? "update.tonight_again" : "update.tonight")}
              </Button>
            )}
            {way === "steps" && <OpenLink to="/office/installation?how">{t("reply.show_me_how")}</OpenLink>}
            <Button kind="plain" onClick={onNotNow}>
              {t("action.not_now")}
            </Button>
          </>
        )}
      </div>
    </Sheet>
  );
}
