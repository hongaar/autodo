import { useState } from "react";
import { useT } from "../../app/i18n";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { Button } from "../../ui/Button";
import { FilterRow } from "../../ui/Pill";
import type { KnownItem } from "./contract";
import styles from "./Office.module.css";
import { api, Group, Row, SectionHead, TextButton, useFormat } from "./parts";

type List = "subjects" | "rules" | "facts";

/** What I know (CFG-010): three lists, where each item comes from, Forget this with Undo. */
export function Know({ onChange }: { onChange: () => void }) {
  const t = useT();
  const f = useFormat();
  const shell = useShell();
  const [picked, setList] = useState<List>();
  const [text, setText] = useState("");
  const [gone, setGone] = useState<Set<string>>(new Set());
  const [fresh, setFresh] = useState<KnownItem[]>([]);
  const answer = useAnswer(() => api.call("office.know", { query: { area: shell.area } }), [shell.area]);

  // With All areas chosen, the API puts it in the default area.
  const remember = async () => {
    const said = text.trim();
    if (!said) return;
    const made = await api.call("office.remember", { body: { text: said, area: shell.area } });
    setFresh((x) => [made, ...x]);
    setText("");
    setList("facts");
    onChange();
  };
  const forget = async (item: KnownItem) => {
    await api.call("office.forget", { params: { item: item.id } });
    setGone((g) => new Set(g).add(item.id));
  };
  const undo = async (item: KnownItem) => {
    await api.call("office.unforget", { params: { item: item.id } });
    setGone((g) => {
      const next = new Set(g);
      next.delete(item.id);
      return next;
    });
  };
  const source = (item: KnownItem) => {
    const s = item.source;
    if (fresh.some((x) => x.id === item.id)) return t("know.source.just_now");
    if (s.kind === "paper") return `${t("know.source.paper")} “${s.title ?? ""}”`;
    if (s.kind === "learned") return t("know.source.learned");
    if (s.kind === "came_like_this") return t("know.source.came_like_this");
    return t("know.source.you", { day: f.day(s.at) });
  };

  const data = answer.data;
  const freshIds = new Set(fresh.map((x) => x.id));
  const facts = data ? [...fresh, ...data.facts.filter((x) => !freshIds.has(x.id))] : fresh;
  const counts = {
    subjects: data?.subjects.length ?? 0,
    rules: data?.rules.length ?? 0,
    facts: facts.length,
  };
  // Until a list is picked, the first one with something in it (an empty Facts list is no way in).
  const list: List =
    picked ?? (["subjects", "rules", "facts"] as const).find((v) => counts[v] > 0) ?? "subjects";
  const items = list === "rules" ? (data?.rules ?? []) : facts;
  const empty = data && (list === "subjects" ? counts.subjects === 0 : items.length === 0);
  return (
    <>
      <SectionHead title={t("office.section.know")} intro={t("know.intro")} load={answer} />
      <form
        className={styles.tell}
        onSubmit={(event) => {
          event.preventDefault();
          void remember();
        }}
      >
        <label className="visually-hidden" htmlFor="tell">
          {t("know.tell")}
        </label>
        <input
          id="tell"
          className={styles.field}
          value={text}
          placeholder={t("know.tell")}
          onChange={(e) => setText(e.target.value)}
        />
        <Button type="submit" kind="act" disabled={!text.trim()}>
          {t("know.remember")}
        </Button>
      </form>
      <div className={styles.filters}>
        <FilterRow<List>
          label={t("know.what")}
          value={list}
          onChange={setList}
          choices={(["subjects", "rules", "facts"] as const).map((v) => ({
            value: v,
            label: t(`know.${v}`),
            count: counts[v],
          }))}
        />
      </div>
      {empty && <p className={styles.intro}>{t(`know.none.${list}`)}</p>}
      <Group>
        {list === "subjects"
          ? (data?.subjects ?? []).map((s) => (
              <Row key={s.id} testId={s.id} title={s.name} line={s.facts.join(" · ")} />
            ))
          : items.map((item) => {
              const isGone = gone.has(item.id);
              return (
                <Row
                  key={item.id}
                  testId={item.id}
                  title={item.text}
                  meta={source(item)}
                  struck={isGone}
                  stamp={isGone ? "forgotten" : freshIds.has(item.id) ? "remembered" : undefined}
                  links={
                    isGone ? (
                      <TextButton onClick={() => undo(item)}>{t("action.undo")}</TextButton>
                    ) : (
                      <TextButton onClick={() => forget(item)}>{t("know.forget")}</TextButton>
                    )
                  }
                />
              );
            })}
      </Group>
    </>
  );
}
