import { type FormEvent, useState } from "react";
import { ApiError } from "../../app/api";
import { useT } from "../../app/i18n";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { Button } from "../../ui/Button";
import { Opened } from "../../ui/Opened";
import { FilterRow } from "../../ui/Pill";
import { Swatch } from "../../ui/Swatch";
import { useBusy } from "../../ui/useBusy";
import type { AreaView } from "./contract";
import styles from "./Office.module.css";
import { api, Group, Row, SectionHead, TextButton, useFormat } from "./parts";

type Stock = AreaView["stock"];

const PAPERS: Stock[] = ["mint", "sky", "butter", "lilac"];

/** Which mail becomes a todo (MTR-016). */
const TODOS: AreaView["todos"][] = ["clear", "every", "never"];

type T = ReturnType<typeof useT>;

/** Why a change was refused, as the API's code says it (SCP-002, SCP-013.b). */
function refusal(t: T, error: unknown, area?: AreaView, count: (n: number) => string = String): string {
  if (!(error instanceof ApiError)) return t("areas.refused");
  const field = Object.entries(error.fields)[0];
  if (field) return t(`areas.refused.${field[0]}.${field[1]}`);
  if (error.code === "default" && area) return t("areas.refused.default", { name: area.name });
  if (error.code === "not_empty" && area)
    return t("areas.refused.not_empty", { name: area.name, count: area.items, shown: count(area.items) });
  return t("areas.refused");
}

/** Areas (CFG-033): every area with its paper, what it is about and how much it holds; add, open and change one. */
export function Areas({ onChange }: { onChange: () => void }) {
  const t = useT();
  const f = useFormat();
  const { refresh } = useShell();
  const answer = useAnswer(() => api.call("office.areas"), []);
  const [open, setOpen] = useState<number | "add" | null>(null);
  const [stamp, setStamp] = useState<{ id: number; word: "saved" | "made" }>();
  const changed = (id?: number, word: "saved" | "made" = "saved") => {
    if (id !== undefined) setStamp({ id, word });
    answer.reload();
    refresh();
    onChange();
  };
  const areas = answer.data?.areas ?? [];
  const opened = typeof open === "number" ? areas.find((a) => a.id === open) : undefined;
  const things = (n: number) => (n ? t("areas.things", { count: n, shown: f.count(n) }) : t("areas.nothing"));
  return (
    <>
      <SectionHead title={t("office.section.areas")} intro={t("areas.intro")} load={answer} />
      {answer.data && (
        <Group name={t("areas.yours")}>
          {areas.map((a) => (
            <Row
              key={a.id}
              testId={`area-${a.id}`}
              face={<Swatch stock={a.stock} />}
              title={a.name}
              line={a.charter || t("areas.no_charter")}
              meta={`${t(`areas.paper.${a.stock}`)} · ${things(a.items)}`}
              stateText={a.default ? t("areas.default") : undefined}
              stamp={stamp?.id === a.id ? stamp.word : undefined}
              links={
                <TextButton aria-label={t("areas.open_name", { name: a.name })} onClick={() => setOpen(a.id)}>
                  {t("areas.open")}
                </TextButton>
              }
            />
          ))}
          <Row
            testId="area-add"
            title={t("areas.add")}
            line={t("areas.add_line")}
            act={
              <Button kind="open" onClick={() => setOpen("add")}>
                {t("areas.add")}
              </Button>
            }
          />
        </Group>
      )}
      {open === "add" && answer.data && (
        <AddSheet
          paper={answer.data.next_stock}
          onClose={() => setOpen(null)}
          onDone={(id) => {
            setOpen(null);
            changed(id, "made");
          }}
        />
      )}
      {opened && (
        <AreaSheet
          area={opened}
          onClose={() => setOpen(null)}
          onPicked={() => changed()}
          onDone={(id) => {
            setOpen(null);
            changed(id);
          }}
        />
      )}
    </>
  );
}

function Fields({
  name,
  charter,
  setName,
  setCharter,
}: {
  name: string;
  charter: string;
  setName: (v: string) => void;
  setCharter: (v: string) => void;
}) {
  const t = useT();
  return (
    <>
      <label>
        {t("areas.name")}
        <input className={styles.field} name="name" value={name} onChange={(e) => setName(e.target.value)} />
      </label>
      <label>
        {t("areas.about")}
        <textarea
          className={styles.area}
          name="charter"
          rows={4}
          value={charter}
          placeholder={t("areas.about_hint")}
          onChange={(e) => setCharter(e.target.value)}
        />
      </label>
    </>
  );
}

function AddSheet({
  paper,
  onClose,
  onDone,
}: {
  paper: Stock;
  onClose: () => void;
  onDone: (id: number) => void;
}) {
  const t = useT();
  const [name, setName] = useState("");
  const [charter, setCharter] = useState("");
  const [refused, setRefused] = useState<string>();
  const [saving, whileSaving] = useBusy();
  const add = async (event: FormEvent) => {
    event.preventDefault();
    try {
      const made = await api.call("office.add_area", { body: { name, charter } });
      onDone(made.id);
    } catch (error) {
      setRefused(refusal(t, error));
    }
  };
  return (
    <Opened title={t("areas.add")} onClose={onClose}>
      <form className={styles.form} onSubmit={(e) => void whileSaving(() => add(e))} data-area-sheet="add">
        <p>{t("areas.add_sheet_line", { paper: t(`areas.paper.${paper}`) })}</p>
        <Fields name={name} charter={charter} setName={setName} setCharter={setCharter} />
        {refused && <p role="alert">{refused}</p>}
        <div className={styles.links}>
          <Button type="submit" kind="act" busy={saving}>
            {t("areas.add_it")}
          </Button>
          <TextButton onClick={onClose}>{t("areas.cancel")}</TextButton>
        </div>
      </form>
    </Opened>
  );
}

function AreaSheet({
  area,
  onClose,
  onPicked,
  onDone,
}: {
  area: AreaView;
  onClose: () => void;
  onPicked: () => void;
  onDone: (id?: number) => void;
}) {
  const t = useT();
  const f = useFormat();
  const [name, setName] = useState(area.name);
  const [charter, setCharter] = useState(area.charter);
  const [refused, setRefused] = useState<string>();
  const attempt = async (call: () => Promise<unknown>, after: () => void) => {
    try {
      await call();
      setRefused(undefined);
      after();
    } catch (error) {
      setRefused(refusal(t, error, area, f.count));
    }
  };
  const params = { area: String(area.id) };
  const [saving, whileSaving] = useBusy();
  const save = (event: FormEvent) => {
    event.preventDefault();
    return attempt(
      () => api.call("office.change_area", { params, body: { name, charter } }),
      () => onDone(area.id),
    );
  };
  return (
    <Opened title={area.name} onClose={onClose}>
      <form
        className={styles.form}
        onSubmit={(event) => void whileSaving(() => save(event))}
        data-area-sheet={area.id}
      >
        <p>
          {area.items
            ? t("areas.things", { count: area.items, shown: f.count(area.items) })
            : t("areas.nothing")}
          {area.default ? ` ${t("areas.default_line")}` : ""}
        </p>
        <Fields name={name} charter={charter} setName={setName} setCharter={setCharter} />
        <Group name={t("areas.paper")}>
          {PAPERS.map((p) => (
            <Row
              key={p}
              testId={`paper-${p}`}
              face={<Swatch stock={p} />}
              title={t(`areas.paper.${p}`)}
              stateText={area.stock === p ? t("areas.in_use") : undefined}
              act={
                area.stock !== p && (
                  <Button
                    kind="act"
                    aria-label={t("areas.use_paper", { paper: t(`areas.paper.${p}`) })}
                    onClick={() =>
                      void attempt(
                        () => api.call("office.area_paper", { params, body: { stock: p } }),
                        onPicked,
                      )
                    }
                  >
                    {t("areas.use")}
                  </Button>
                )
              }
            />
          ))}
        </Group>
        <Group name={t("areas.todos")}>
          <FilterRow<AreaView["todos"]>
            label={t("areas.todos")}
            look="small"
            value={area.todos}
            onChange={(mode) =>
              void attempt(() => api.call("office.area_todos", { params, body: { mode } }), onPicked)
            }
            choices={TODOS.map((value) => ({ value, label: t(`areas.todos.${value}`) }))}
          />
        </Group>
        {area.earlier.length > 0 && (
          <Group name={t("areas.earlier")}>
            {area.earlier.map((v) => (
              <Row
                key={v.at}
                title={v.text}
                meta={t("areas.written_by", { by: v.by, day: f.day(v.at), time: f.time(v.at) })}
              />
            ))}
          </Group>
        )}
        {refused && <p role="alert">{refused}</p>}
        <div className={styles.links}>
          <Button type="submit" kind="act" busy={saving}>
            {t("areas.save")}
          </Button>
          {!area.default && (
            <TextButton
              onClick={() =>
                void attempt(
                  () => api.call("office.default_area", { params }),
                  () => onDone(area.id),
                )
              }
            >
              {t("areas.make_default")}
            </TextButton>
          )}
          <TextButton
            onClick={() =>
              void attempt(
                () => api.call("office.remove_area", { params }),
                () => onDone(),
              )
            }
          >
            {t("areas.remove")}
          </TextButton>
        </div>
      </form>
    </Opened>
  );
}
