import { useState } from "react";
import { Link } from "react-router";
import { useT } from "../../app/i18n";
import { Button } from "../../ui/Button";
import { DoneLine } from "../../ui/Done";
import { FilterRow } from "../../ui/Pill";
import { Label } from "../../ui/Type";
import { useBusy } from "../../ui/useBusy";
import { api } from "./api";
import type { Change, Choices } from "./contract";
import styles from "./Today.module.css";

type TodoMode = Choices["mode"];
const MODES: TodoMode[] = ["clear", "every", "never"];

interface Line {
  key: "mode" | "mute" | "how";
  text: string;
  undo: Change;
}

/** The settings behind a todo, for All settings filtered to them (CFG-019). */
function settingsPath(choices: Choices): string {
  const keys = choices.from_mail ? ["trust.level", "mail.check_minutes"] : ["trust.level"];
  return `/settings/all?only=${keys.join(",")}`;
}

/**
 * "Change how this works" on a card (BRF-017): the choices right on the card, each made through the
 * Today API and noted on a line with Undo. `This isn't for me` comes first (BRF-017.d).
 */
export function ChangeHow({
  card,
  area,
  start,
  onDrop,
}: {
  card: string;
  area: string | undefined;
  /** The choices of a todo; ``null`` for a card that has only ``This isn't for me``. */
  start: Choices | null;
  /** Drops the card (BRF-011.d), when it can be dropped. */
  onDrop?: () => void;
}) {
  const t = useT();
  const [choices, setChoices] = useState(start);
  const [lines, setLines] = useState<Line[]>([]);
  const [how, setHow] = useState("");
  const [failed, setFailed] = useState(false);
  const sender = choices?.sender ?? "";
  const where = area ?? "";

  const make = async (key: Line["key"], change: Change, text: string) => {
    setFailed(false);
    try {
      const done = await api.call("today.change", { params: { card }, body: change });
      setChoices(done.choices);
      setLines((now) => [...now.filter((l) => l.key !== key), { key, text, undo: done.undo }]);
      return true;
    } catch {
      setFailed(true);
      return false;
    }
  };
  const undo = async (line: Line) => {
    setFailed(false);
    try {
      const done = await api.call("today.change", { params: { card }, body: line.undo });
      setChoices(done.choices);
      setLines((now) => now.filter((l) => l !== line));
    } catch {
      setFailed(true);
    }
  };
  const [saving, whileSaving] = useBusy();
  const remember = async () => {
    const said = how.trim();
    if (!said) return;
    if (await make("how", { what: "how", value: said }, t("today.change.line.how", { text: said }))) {
      setHow("");
    }
  };

  return (
    <div className={styles.change} data-change>
      {onDrop && (
        <section>
          <Label>{t("side.this_todo")}</Label>
          <Button kind="plain" onClick={onDrop}>
            {t("reply.not_for_me")}
          </Button>
        </section>
      )}
      {choices?.from_mail && (
        <>
          <section>
            <Label>{t("today.change.mode", { area: where })}</Label>
            <FilterRow<TodoMode>
              label={t("today.change.mode", { area: where })}
              look="small"
              value={choices.mode}
              onChange={(mode) =>
                void make(
                  "mode",
                  { what: "mode", value: mode },
                  t("today.change.line.mode", {
                    area: where,
                    mode: t(`today.change.mode.${mode}`).toLowerCase(),
                  }),
                )
              }
              choices={MODES.map((value) => ({ value, label: t(`today.change.mode.${value}`) }))}
            />
          </section>
          <section>
            <Label>{t("today.change.sender", { sender })}</Label>
            <Button
              kind="plain"
              disabled={lines.some((l) => l.key === "mute")}
              onClick={() =>
                void make("mute", { what: "mute", value: "" }, t("today.change.line.mute", { sender }))
              }
            >
              {t("today.change.mute", { sender })}
            </Button>
          </section>
        </>
      )}
      {choices && (
        <section>
          <Label>
            <label htmlFor={`how-${card}`}>{t("today.change.how")}</label>
          </Label>
          <form
            className={styles.tell}
            onSubmit={(event) => {
              event.preventDefault();
              void whileSaving(() => remember());
            }}
          >
            <input
              id={`how-${card}`}
              className={styles.field}
              value={how}
              placeholder={t("today.change.how.placeholder")}
              onChange={(event) => setHow(event.target.value)}
            />
            <Button type="submit" kind="act" disabled={!how.trim()} busy={saving}>
              {t("today.change.remember")}
            </Button>
          </form>
        </section>
      )}
      {failed && <p role="alert">{t("today.change.failed")}</p>}
      {lines.map((line) => (
        <DoneLine key={line.key} stamp="noted" text={line.text} onUndo={() => void undo(line)} />
      ))}
      <Link to={choices ? settingsPath(choices) : "/office"}>{t("today.change.settings")}</Link>
    </div>
  );
}
