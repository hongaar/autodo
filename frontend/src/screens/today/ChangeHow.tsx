import { useState } from "react";
import { useT } from "../../app/i18n";
import { DoneLine } from "../../ui/Done";
import { Correction, Improve } from "../../ui/Side";
import { api } from "./api";
import type { Change } from "./contract";

/**
 * "Improve this" on the card of a todo made from mail (BRF-029): dropping it, which autodo learns from, and no
 * more todos from its sender, noted on a line with Undo.
 */
export function ChangeHow({
  card,
  sender,
  onDrop,
}: {
  card: string;
  /** The address of the mail the todo was made from. */
  sender: string;
  /** Drops the todo, and learns from it (BRF-011.e). */
  onDrop?: () => void;
}) {
  const t = useT();
  const [undo, setUndo] = useState<Change>();
  const [failed, setFailed] = useState(false);

  const change = async (body: Change) => {
    setFailed(false);
    try {
      const done = await api.call("today.change", { params: { card }, body });
      setUndo(body.what === "mute" ? done.undo : undefined);
    } catch {
      setFailed(true);
    }
  };

  return (
    <Improve>
      {onDrop && (
        <Correction
          label={t("reply.no_todos_like_this")}
          line={t("today.change.drop.line")}
          onClick={onDrop}
        />
      )}
      {undo ? (
        <DoneLine
          stamp="noted"
          text={t("today.change.line.mute", { sender })}
          onUndo={() => void change(undo)}
        />
      ) : (
        <Correction
          label={t("today.change.mute")}
          line={sender}
          onClick={() => void change({ what: "mute", value: "" })}
        />
      )}
      {failed && <p role="alert">{t("today.change.failed")}</p>}
    </Improve>
  );
}
