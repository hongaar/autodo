import { useState } from "react";
import { useT } from "../../app/i18n";
import { useAnswer } from "../../app/useAnswer";
import styles from "./Office.module.css";
import { api, Group, Row, SectionHead, TextButton, useFormat } from "./parts";

/** Privacy (CFG-012): the cost against the limit, the masking switch, what was sent, without its text. */
export function Privacy({ onChange }: { onChange: () => void }) {
  const t = useT();
  const f = useFormat();
  const answer = useAnswer(() => api.call("office.privacy"), []);
  const [open, setOpen] = useState<string | null>(null);
  const p = answer.data;
  const switchNames = async (on: boolean) => {
    await api.call("office.hide_names", { body: { on } });
    answer.reload();
    onChange();
  };
  const task = (code: string) => {
    const key = `workload.${code}`;
    const said = t(key);
    return said === key ? code : said;
  };
  return (
    <>
      <SectionHead title={t("office.section.privacy")} intro={t("privacy.intro")} load={answer} />
      {p && (
        <>
          <Group name={t("privacy.month")}>
            <Row
              testId="cost"
              title={
                p.limit
                  ? t("privacy.cost", { spent: f.money(p.spent), limit: f.money(p.limit) })
                  : t("privacy.cost.no_limit", { spent: f.money(p.spent) })
              }
              line={p.limit ? t("privacy.cost.line", { limit: f.money(p.limit) }) : undefined}
            />
          </Group>
          <Group name={t("privacy.before")}>
            <Row
              testId="hide-names"
              title={t("privacy.hide.title")}
              line={t(p.hide_names ? "privacy.hide.on" : "privacy.hide.off")}
              state={p.hide_names ? "fine" : "needs_you"}
              stateText={t(p.hide_names ? "privacy.on" : "privacy.off")}
              links={
                <TextButton
                  role="switch"
                  aria-checked={p.hide_names}
                  onClick={() => switchNames(!p.hide_names)}
                >
                  {t(p.hide_names ? "privacy.hide.turn_off" : "privacy.hide.turn_on")}
                </TextButton>
              }
            />
          </Group>
          <Group name={t("privacy.sent")}>
            {p.sent.length === 0 && <Row title={t("privacy.sent.none")} />}
            {p.sent.map((s) => (
              <Row
                key={s.id}
                testId={s.id}
                title={task(s.workload)}
                meta={`${f.day(s.at)} ${f.time(s.at)}`}
                links={
                  <TextButton
                    aria-expanded={open === s.id}
                    onClick={() => setOpen(open === s.id ? null : s.id)}
                  >
                    {open === s.id ? t("did.close") : t("privacy.sent.show")}
                  </TextButton>
                }
              >
                {open === s.id && (
                  <p className={styles.detail}>
                    {t("privacy.sent.detail", {
                      time: f.time(s.at),
                      fields: s.fields.join(", "),
                      masked: s.masked,
                    })}
                  </p>
                )}
              </Row>
            ))}
          </Group>
          <Group name={t("privacy.never")}>
            <Row title={t("privacy.never.keys")} />
            <Row title={t("privacy.never.papers")} line={t("privacy.never.papers.line")} />
            <Row title={t("privacy.never.bank")} line={t("privacy.never.bank.line")} />
          </Group>
        </>
      )}
    </>
  );
}
