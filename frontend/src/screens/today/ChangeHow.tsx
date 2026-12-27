import { useState } from "react";
import { useT } from "../../app/i18n";
import { Button } from "../../ui/Button";
import { DoneLine } from "../../ui/Done";
import { Asking, Correction, Improve } from "../../ui/Side";
import { useBusy } from "../../ui/useBusy";
import { api } from "./api";
import type { Change, Choices } from "./contract";
import styles from "./Today.module.css";

interface Line {
  key: "mute" | "how";
  text: string;
  undo: Change;
}

/**
 * "Improve this" on a todo's card (BRF-027): the choices right on the card, each made through the
 * Today API and noted on a line with Undo. A todo from a mail is dropped here too, since autodo learns
 * from it (BRF-027.c).
 */
export function ChangeHow({
  card,
  start,
  onDrop,
}: {
  card: string;
  /** The choices of a todo. */
  start: Choices;
  /** Drops a todo from a mail, and learns from it (BRF-011.e). */
  onDrop?: () => void;
}) {
  const t = useT();
  const [choices, setChoices] = useState<Choices>(start);
  const [lines, setLines] = useState<Line[]>([]);
  const [how, setHow] = useState("");
  const [telling, setTelling] = useState(false);
  const [failed, setFailed] = useState(false);
  const sender = choices.sender ?? "";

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
      setTelling(false);
    }
  };

  const muted = lines.some((l) => l.key === "mute");
  return (
    <Improve>
      {onDrop && (
        <Correction
          label={t("reply.no_todos_like_this")}
          line={t("today.change.drop.line")}
          onClick={onDrop}
        />
      )}
      {choices.from_mail && !muted && (
        <Correction
          label={t("today.change.mute")}
          line={sender}
          onClick={() =>
            void make("mute", { what: "mute", value: "" }, t("today.change.line.mute", { sender }))
          }
        />
      )}
      {telling ? (
        <form
          onSubmit={(event) => {
            event.preventDefault();
            void whileSaving(() => remember());
          }}
        >
          <Asking
            label={t("today.change.how")}
            line={t("today.change.how.line")}
            onCancel={() => setTelling(false)}
          >
            <textarea
              className={styles.field}
              rows={3}
              aria-label={t("today.change.how")}
              value={how}
              placeholder={t("today.change.how.placeholder")}
              onChange={(event) => setHow(event.target.value)}
            />
            <Button type="submit" kind="act" busy={saving} disabled={!how.trim()}>
              {t("today.change.remember")}
            </Button>
          </Asking>
        </form>
      ) : (
        <Correction
          label={t("today.change.how")}
          line={t("today.change.how.line")}
          onClick={() => setTelling(true)}
        />
      )}
      {failed && <p role="alert">{t("today.change.failed")}</p>}
      {lines.map((line) => (
        <DoneLine key={line.key} stamp="noted" text={line.text} onUndo={() => void undo(line)} />
      ))}
    </Improve>
  );
}
