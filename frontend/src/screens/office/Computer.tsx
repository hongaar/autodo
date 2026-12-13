import { useState } from "react";
import { useT } from "../../app/i18n";
import { useAnswer } from "../../app/useAnswer";
import { Button } from "../../ui/Button";
import { changeText } from "./changes";
import type { Version } from "./contract";
import { healthLines } from "./health";
import { api, Group, Row, SectionHead, TextButton, useFormat } from "./parts";

/** This computer (CFG-013): where autodo lives, its version with Check now, health and who can log in. */
export function Computer({ onChange }: { onChange: () => void }) {
  const t = useT();
  const f = useFormat();
  const answer = useAnswer(() => api.call("office.computer"), []);
  // The checks run afresh and can take a while; the rest of the page shows at once (HLT-012).
  const checks = useAnswer(() => api.call("office.health"), []);
  const [looking, setLooking] = useState(false);
  const [checked, setChecked] = useState<Version | null>(null);
  const [changes, setChanges] = useState(false);
  const history = useAnswer(
    () => (changes ? api.call("office.changes") : Promise.resolve({ changes: [] })),
    [changes],
  );
  const c = answer.data;
  const checkNow = async () => {
    setLooking(true);
    try {
      setChecked(await api.call("office.check_release"));
      onChange();
    } finally {
      setLooking(false);
    }
  };
  const turnOn = async () => {
    await api.call("office.release_check", { body: { on: true } });
    answer.reload();
  };
  const version = checked ?? c?.version;
  const versionLine = (v: Version) => {
    if (!v.check) return t("computer.version.off");
    if (v.failed) return t("computer.version.failed");
    if (v.newer) return t("computer.version.newer", { newer: v.newer });
    if (v.checked_at)
      return t("computer.version.checked", { when: `${f.day(v.checked_at)} ${f.time(v.checked_at)}` });
    return t("computer.version.never");
  };
  return (
    <>
      <SectionHead title={t("office.section.computer")} intro={t("computer.intro")} load={answer} />
      {c && version && (
        <>
          <Group name={t("computer.where")}>
            <Row testId="name" title={c.name} line={t("computer.name.line")} />
            <Row
              testId="address"
              title={c.address}
              line={`${t("computer.address.line")} ${t(c.lan ? "computer.address.lan" : "computer.address.here")}`}
              stateText={t("computer.address.home")}
            />
            <Row
              testId="certificate"
              title={t("computer.certificate")}
              line={
                c.certificate.until
                  ? t("computer.certificate.until", { day: f.day(c.certificate.until) })
                  : t("computer.certificate.none")
              }
              state="fine"
              stateText={t("connections.fine")}
            />
          </Group>
          <Group name={t("computer.version")}>
            <Row
              testId="version"
              title={t("computer.version.title", { version: version.running })}
              line={versionLine(version)}
              stateText={looking ? t("computer.looking") : undefined}
              stamp={checked && !checked.newer && !checked.failed ? "up_to_date" : undefined}
              act={
                version.check ? (
                  !checked && (
                    <Button kind="act" onClick={checkNow} disabled={looking}>
                      {t("computer.check_now")}
                    </Button>
                  )
                ) : (
                  <TextButton onClick={turnOn}>{t("computer.version.turn_on")}</TextButton>
                )
              }
            />
          </Group>
          <Group name={t("computer.health")}>
            {checks.data ? (
              checks.data.health.map((h) => {
                const { title, line } = healthLines(t, f, h);
                return (
                  <Row
                    key={h.check}
                    testId={`health-${h.check}`}
                    title={title}
                    line={line || undefined}
                    state={h.state}
                    stateText={t(`connections.${h.state}`)}
                  />
                );
              })
            ) : checks.error ? (
              <Row
                testId="health-failed"
                title={t("error.load")}
                links={<TextButton onClick={checks.reload}>{t("action.try_again")}</TextButton>}
              />
            ) : (
              <Row
                testId="health-checking"
                title={<span role="status">{t("computer.health.checking")}</span>}
              />
            )}
          </Group>
          <Group name={t("computer.logins")}>
            {c.logins.map((l) => (
              <Row
                key={l.name}
                testId={`login-${l.name}`}
                title={l.name}
                meta={l.you ? t("computer.logins.you") : undefined}
              />
            ))}
          </Group>
          <Group name={t("computer.changes")}>
            {!changes ? (
              <Row
                title={<TextButton onClick={() => setChanges(true)}>{t("computer.changes.show")}</TextButton>}
              />
            ) : (
              (history.data?.changes ?? []).map((x, n) => (
                <Row
                  key={`${x.at}-${n}`}
                  title={changeText(t, f.day, x)}
                  meta={`${f.day(x.at)} ${f.time(x.at)}`}
                />
              ))
            )}
          </Group>
          <p>{t("computer.remove")}</p>
        </>
      )}
    </>
  );
}
