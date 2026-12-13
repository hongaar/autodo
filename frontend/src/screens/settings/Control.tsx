import { useEffect, useId, useState } from "react";
import { useT } from "../../app/i18n";
import { FilterRow } from "../../ui/Pill";
import type { Setting } from "./contract";
import { optionLabel, raw, type Value } from "./model";
import styles from "./settings.module.css";

type Stock = "pink" | "mint" | "sky" | "butter" | "lilac";
const STOCKS = new Set<string>(["pink", "mint", "sky", "butter", "lilac"]);

interface Props {
  setting: Setting;
  /** Store a value; resolves with the refusal line, or `null` when it was stored. */
  onSet: (value: Value) => Promise<string | null>;
  /** Called with the refusal line of a field, or `null` once it is fine again. */
  onRefusal: (line: string | null) => void;
  /** Inside a sentence: the field is as wide as its value. */
  inline?: boolean;
  /** The name for assistive technology when no label is next to the control. */
  label: string;
  describedBy?: string;
}

/** The control of one setting, by its kind: pills for a choice or a switch, a field otherwise. */
export function Control({ setting, onSet, onRefusal, inline, label, describedBy }: Props) {
  const t = useT();
  if (setting.kind === "choice" || setting.kind === "switch") {
    const choices =
      setting.kind === "switch"
        ? [
            { value: "on", label: t("settings.option.on") },
            { value: "off", label: t("settings.option.off") },
          ]
        : [
            ...(setting.optional ? [{ value: "", label: t("settings.option.none") }] : []),
            ...setting.options.map((o) => ({
              value: o,
              label: optionLabel(t, setting, o),
              tint: setting.key.endsWith(".paper") && STOCKS.has(o) ? (o as Stock) : undefined,
            })),
          ];
    const value = setting.kind === "switch" ? (setting.value ? "on" : "off") : raw(setting.value);
    return (
      <span className={styles.pills} data-setting={setting.key}>
        <FilterRow
          label={label}
          choices={choices}
          value={value}
          onChange={(chosen) => {
            const next: Value = setting.kind === "switch" ? chosen === "on" : chosen === "" ? null : chosen;
            void onSet(next).then(onRefusal);
          }}
        />
      </span>
    );
  }
  return (
    <Field
      setting={setting}
      onSet={onSet}
      onRefusal={onRefusal}
      inline={inline}
      label={label}
      describedBy={describedBy}
    />
  );
}

function Field({ setting, onSet, onRefusal, inline, label, describedBy }: Props) {
  const [draft, setDraft] = useState(raw(setting.value));
  const [bad, setBad] = useState(false);
  const id = useId();
  useEffect(() => setDraft(raw(setting.value)), [setting.value]);
  const commit = async () => {
    if (draft.trim() === raw(setting.value)) {
      setBad(false);
      onRefusal(null);
      return;
    }
    const value: Value =
      setting.kind === "list"
        ? draft
            .split(",")
            .map((s) => s.trim())
            .filter(Boolean)
        : draft;
    const refused = await onSet(value);
    setBad(refused !== null);
    if (refused !== null) setDraft(raw(setting.value));
    onRefusal(refused);
  };
  const width = setting.kind === "number" ? 4 : Math.min(Math.max(draft.length + 2, 6), 24);
  return (
    <input
      id={id}
      className={`${styles.field} ${bad ? styles.bad : ""}`}
      style={inline ? { width: `${width}ch` } : undefined}
      value={draft}
      inputMode={setting.kind === "number" ? "numeric" : setting.kind === "amount" ? "decimal" : "text"}
      aria-label={label}
      aria-invalid={bad}
      aria-describedby={describedBy}
      data-setting={setting.key}
      onChange={(event) => setDraft(event.target.value)}
      onBlur={() => void commit()}
      onKeyDown={(event) => {
        if (event.key === "Enter") {
          event.preventDefault();
          void commit();
        }
      }}
    />
  );
}
