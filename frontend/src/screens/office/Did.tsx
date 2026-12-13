import { useState } from "react";
import { useT } from "../../app/i18n";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { OpenLink } from "../../ui/Button";
import { FilterRow } from "../../ui/Pill";
import { sentence } from "../receipt/route";
import type { DidLine, DidQuery } from "./contract";
import styles from "./Office.module.css";
import { api, Group, Row, SectionHead, TextButton, useFormat } from "./parts";

type Where = "all" | "mail" | "papers" | "money";
type How = "either" | "on_my_own" | "after_asking";

/** What I did (CFG-008): every action, newest first by day, with Why? and Put it back. */
export function Did() {
  const t = useT();
  const f = useFormat();
  const { area } = useShell();
  const [where, setWhere] = useState<Where>("all");
  const [how, setHow] = useState<How>("either");
  const [open, setOpen] = useState<Set<string>>(new Set());
  const [back, setBack] = useState<Map<string, boolean>>(new Map());
  const query: DidQuery = {
    area,
    place: where === "all" ? null : where,
    how: how === "either" ? null : how,
  };
  const answer = useAnswer(() => api.call("office.did", { query }), [area, where, how]);
  const toggle = (set: Set<string>, id: string, on: boolean) => {
    const next = new Set(set);
    if (on) next.add(id);
    else next.delete(id);
    return next;
  };
  const putBack = async (line: DidLine) => {
    await api.call("office.put_back", { params: { line: line.id } });
    setBack((b) => new Map(b).set(line.id, true));
  };
  const undo = async (line: DidLine) => {
    await api.call("office.undo_put_back", { params: { line: line.id } });
    setBack((b) => new Map(b).set(line.id, false));
  };
  const days = answer.data?.days ?? [];
  return (
    <>
      <SectionHead title={t("office.section.did")} intro={t("did.intro")} load={answer} />
      <div className={styles.filters}>
        <FilterRow<Where>
          label={t("did.where")}
          value={where}
          onChange={setWhere}
          choices={[
            { value: "all", label: t("did.everything") },
            { value: "mail", label: t("place.mail") },
            { value: "papers", label: t("place.papers") },
            { value: "money", label: t("place.money") },
          ]}
        />
        <FilterRow<How>
          label={t("did.how")}
          value={how}
          onChange={setHow}
          choices={[
            { value: "either", label: t("did.either") },
            { value: "on_my_own", label: t("did.on_my_own") },
            { value: "after_asking", label: t("did.after_asking") },
          ]}
        />
      </div>
      {answer.data && days.length === 0 && <p>{t("did.none")}</p>}
      {days.map((day) => (
        <Group key={day.day} name={f.day(day.day)}>
          {day.lines.map((line) => {
            const isBack = back.get(line.id) ?? line.undo === "done";
            const unfolded = open.has(line.id);
            return (
              <Row
                key={line.id}
                testId={line.id}
                title={sentence(t, { code: line.code, titles: line.titles, count: 1 })}
                meta={t("did.meta", {
                  time: f.time(line.at),
                  place: line.place ? t(`place.${line.place}`) : "",
                  how: t(`did.how.${line.how}`),
                })}
                struck={isBack}
                stamp={isBack ? "put_back" : undefined}
                links={
                  <>
                    {line.why && (
                      <TextButton
                        aria-expanded={unfolded}
                        onClick={() => setOpen((o) => toggle(o, line.id, !unfolded))}
                      >
                        {unfolded ? t("did.close") : t("did.why")}
                      </TextButton>
                    )}
                    {line.undo === "never" ? (
                      <span>{t("did.never")}</span>
                    ) : isBack ? (
                      <TextButton onClick={() => undo(line)}>{t("action.undo")}</TextButton>
                    ) : (
                      <TextButton onClick={() => putBack(line)}>{t("action.put_back")}</TextButton>
                    )}
                  </>
                }
              >
                {unfolded && <p className={styles.detail}>{line.why}</p>}
              </Row>
            );
          })}
        </Group>
      ))}
      <p className={styles.foot}>
        <OpenLink to="/receipt">{t("did.receipt")}</OpenLink>
      </p>
    </>
  );
}
