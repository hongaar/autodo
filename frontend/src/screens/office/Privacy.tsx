import { useState } from "react";
import { useNavigate } from "react-router";
import { useT } from "../../app/i18n";
import { useAnswer } from "../../app/useAnswer";
import styles from "./Office.module.css";
import { api, Group, Row, SectionHead, TextButton, useFormat } from "./parts";
import { Recorder, useTask } from "./Recorder";

/** Privacy (CFG-012): the cost against the limit, the chosen model and whether names are hidden (both
 * changed in Connections), the recorder (CFG-046), how the model does (CFG-048) and what was sent, without its text. */
export function Privacy() {
  const t = useT();
  const f = useFormat();
  const navigate = useNavigate();
  const answer = useAnswer(() => api.call("office.privacy"), []);
  const [open, setOpen] = useState<string | null>(null);
  const p = answer.data;
  const toConnections = () => navigate("/office/connections");
  const task = useTask();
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
              links={<TextButton onClick={toConnections}>{t("privacy.cost.change")}</TextButton>}
            />
          </Group>
          <Group name={t("privacy.before")}>
            <Row
              testId="model"
              title={
                p.model
                  ? t(p.online ? "privacy.model.online" : "privacy.model.here", { model: p.model })
                  : t("privacy.model.none")
              }
              line={t(
                !p.model
                  ? "privacy.model.none.line"
                  : p.online
                    ? "privacy.model.online.line"
                    : "privacy.model.here.line",
              )}
              links={<TextButton onClick={toConnections}>{t("ai.choose_another")}</TextButton>}
            />
            <Row
              testId="hide-names"
              title={t("ai.hide")}
              line={t(p.hide_names ? "privacy.hide.on" : "privacy.hide.off")}
              state={!p.hide_names && p.online ? "needs_you" : "fine"}
              stateText={t(p.hide_names ? "privacy.on" : "privacy.off")}
              links={<TextButton onClick={toConnections}>{t("privacy.hide.change")}</TextButton>}
            />
          </Group>
          <Recorder recorder={p.recorder} reload={answer.reload} />
          {p.model && (
            <Group name={t("privacy.does", { model: p.model })}>
              {p.tasks.length === 0 && <Row testId="no-tasks" title={t("privacy.does.none")} />}
              {p.tasks.map((n) => (
                <Row
                  key={n.workload}
                  testId={`task-${n.workload}`}
                  title={task(n.workload)}
                  line={[
                    t("privacy.does.answers", { count: n.answers, shown: f.count(n.answers) }),
                    n.unusable
                      ? t("privacy.does.unusable", { shown: f.count(n.unusable) })
                      : t("privacy.does.usable"),
                    t("privacy.does.unsure", { shown: f.count(n.unsure) }),
                  ].join(", ")}
                  meta={[
                    t("privacy.does.usually", { time: f.seconds(n.median_ms) }),
                    p.online ? f.smallMoney(n.cost_micro, p.spent.currency) : "",
                  ]
                    .filter(Boolean)
                    .join(" · ")}
                />
              ))}
            </Group>
          )}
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
                    {open === s.id ? t("office.close") : t("privacy.sent.show")}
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
                    {!p.recorder && ` ${t("privacy.sent.no_copy")}`}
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
