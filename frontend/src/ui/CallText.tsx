import { Fragment } from "react";
import { useT } from "../app/i18n";
import styles from "./CallText.module.css";

export interface HiddenWord {
  placeholder: string;
  value: string;
}

const readable = (text: string) => {
  try {
    // Laid out to read: indented, and the line breaks of a mail as line breaks.
    return JSON.stringify(JSON.parse(text), null, 2).replace(/\\(.)/g, (pair, c) =>
      c === "n" ? "\n" : pair,
    );
  } catch {
    return text;
  }
};

/**
 * The text of a recorded AI call (CFG-047). Every placeholder is marked; pressing one puts what it stands for in
 * its place, everywhere in the call, and pressing again puts the placeholder back.
 */
export function CallText({
  text,
  hidden,
  shown,
  onFlip,
}: {
  text: string;
  hidden: HiddenWord[];
  /** The placeholders that show their value. */
  shown: ReadonlySet<string>;
  onFlip: (placeholder: string) => void;
}) {
  const t = useT();
  const words = new Map(hidden.map((h) => [h.placeholder, h.value]));
  const parts = readable(text).split(/(\[[A-Z][A-Z0-9]*_\d+\])/);
  return (
    <pre className={styles.text} data-call-text>
      {parts.map((part, i) => {
        const value = words.get(part);
        if (value === undefined) return <Fragment key={i}>{part}</Fragment>;
        const on = shown.has(part);
        return (
          <button
            key={i}
            type="button"
            className={styles.mark}
            aria-pressed={on}
            title={on ? t("call.mark.again", { name: part }) : t("call.mark.show", { name: part })}
            data-placeholder={part}
            onClick={() => onFlip(part)}
          >
            {on ? value : part}
          </button>
        );
      })}
    </pre>
  );
}
