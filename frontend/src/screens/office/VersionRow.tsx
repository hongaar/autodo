import { useState } from "react";
import { useSearchParams } from "react-router";
import { DOCS } from "../../app/docs";
import { useT } from "../../app/i18n";
import { Button } from "../../ui/Button";
import type { Update } from "./contract";
import styles from "./Office.module.css";
import { Row, TextButton } from "./parts";
import { updateTonight, useLauncher } from "./update";

/** The version while a newer one is out, with the update that fits this page (REL-022, REL-025, REL-026). */
export function NewerVersion({
  running,
  update,
  changed,
}: {
  running: string;
  update: Update;
  changed: () => void;
}) {
  const t = useT();
  const [search] = useSearchParams();
  const [how, setHow] = useState(search.has("how"));
  const [failed, setFailed] = useState(false);
  const launcher = useLauncher();
  const { version, way } = update;
  const title = t("installation.version.title", { version: running });
  const news = update.changelog && (
    <a className={styles.pageLink} href={update.changelog} target="_blank" rel="noopener noreferrer">
      {t("update.whats_new")}
    </a>
  );
  const tonight = async (on: boolean) => {
    setFailed(false);
    try {
      await updateTonight(on);
      changed();
    } catch {
      setFailed(true);
    }
  };
  const problem = failed && <p role="alert">{t("error.failed")}</p>;

  if (update.wanted)
    return (
      <Row
        testId="version"
        title={title}
        line={t("update.wanted", { version })}
        stateText={t("update.state.tonight")}
        links={
          <>
            <TextButton onClick={() => void tonight(false)}>{t("update.dont")}</TextButton>
            {news}
          </>
        }
      >
        {problem}
      </Row>
    );
  if (way === "link" && launcher.waiting)
    return (
      <Row
        testId="version"
        title={title}
        line={t("update.waiting")}
        stateText={t("update.state.waiting")}
        links={
          <>
            <TextButton onClick={launcher.start}>{t("action.try_again")}</TextButton>
            <TextButton onClick={launcher.stop}>{t("update.stop")}</TextButton>
          </>
        }
      />
    );
  const back = update.went_back;
  return (
    <Row
      testId="version"
      title={title}
      line={back ? t("update.went_back", { version, running }) : t(`update.out.${way}`, { version })}
      state={back ? "needs_you" : undefined}
      stateText={back ? t("update.state.not_updated") : undefined}
      act={
        way === "link" ? (
          <Button kind="act" onClick={launcher.start}>
            {t("update.now")}
          </Button>
        ) : way === "tonight" ? (
          <Button kind="act" onClick={() => void tonight(true)}>
            {t(back ? "update.tonight_again" : "update.tonight")}
          </Button>
        ) : undefined
      }
      links={
        <>
          {way === "steps" && (
            <TextButton aria-expanded={how} onClick={() => setHow(!how)}>
              {t(how ? "action.close" : "reply.show_me_how")}
            </TextButton>
          )}
          {news}
        </>
      }
    >
      {way === "steps" && how && (
        <div className={styles.detail} data-update-steps>
          <p>{t("update.step.launcher")}</p>
          <p>{t("update.step.nas")}</p>
          <a className={styles.pageLink} href={DOCS.nasUpdates} target="_blank" rel="noopener noreferrer">
            {t("update.step.nightly")}
          </a>
        </div>
      )}
      {problem}
    </Row>
  );
}
