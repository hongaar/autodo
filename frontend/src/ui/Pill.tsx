import { type KeyboardEvent, useCallback, useEffect, useState } from "react";
import styles from "./Pill.module.css";
import { useHop } from "./useHop";
import { type OnPress, usePress } from "./usePress";

export interface Choice<T extends string> {
  value: T;
  label: string;
  /** A count shown after the label, as on folder tabs ("Needs you 3"). */
  count?: number;
  /** A paper stock: chosen, the pill takes that colour with ink text (the area paper in Settings). */
  tint?: "pink" | "mint" | "sky" | "butter" | "lilac";
}

interface Props<T extends string> {
  /** What is chosen, for assistive technology ("Folder", "Year"). */
  label: string;
  choices: Choice<T>[];
  value: T | null;
  /** Returns its work when it waits on the server: the pressed pill shows as chosen until the answer is in. */
  onChange: OnPress<[T]>;
  /** Pressing the chosen pill again clears the choice (the year switch in Papers). */
  clearable?: boolean;
  onClear?: () => void;
  /** `tabs` for the folders of a list (Mail, the receipt): mono tabs on an ink rule. */
  look?: "pills" | "small" | "tabs";
}

/**
 * One row of pills where one is chosen: the filter row (answers #69), folder tabs, a choice inside a
 * sentence. Every option is visible, nothing hides in a menu. Arrow keys move between pills.
 */
export function FilterRow<T extends string>({
  label,
  choices,
  value: settled,
  onChange,
  clearable,
  onClear,
  look = "pills",
}: Props<T>) {
  const [pressed, setPressed] = useState<T>();
  const [busy, press] = usePress(onChange);
  const choose = (next: T) => {
    setPressed(next);
    press(next);
  };
  const value = busy && pressed !== undefined ? pressed : settled;
  const tabs = look === "tabs";
  const row = useHop<HTMLDivElement>(tabs ? value : null);
  /** On which side the tabs go on beyond the row, for its fade. */
  const measure = useCallback(() => {
    const at = row.current;
    if (!at || !tabs) return;
    const left = at.scrollLeft > 1;
    const right = at.scrollLeft + at.clientWidth < at.scrollWidth - 1;
    if (left || right) at.dataset.more = [left && "left", right && "right"].filter(Boolean).join(" ");
    else delete at.dataset.more;
  }, [tabs, row]);
  useEffect(() => {
    measure();
    window.addEventListener("resize", measure);
    return () => window.removeEventListener("resize", measure);
  }, [measure, choices]);
  useEffect(() => {
    const at = row.current;
    const chosen = at?.querySelector<HTMLElement>('[aria-checked="true"]');
    if (!at || !tabs || !chosen) return;
    at.scrollLeft = chosen.offsetLeft - at.offsetLeft - (at.clientWidth - chosen.offsetWidth) / 2;
  }, [tabs, value, row]);
  const move = (event: KeyboardEvent<HTMLButtonElement>, index: number) => {
    const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
    if (step === undefined) return;
    event.preventDefault();
    const next = (index + step + choices.length) % choices.length;
    const found = row.current?.querySelectorAll<HTMLButtonElement>("button")[next];
    found?.focus();
    const choice = choices[next];
    if (choice) choose(choice.value);
  };
  const focusable = choices.some((c) => c.value === value) ? value : choices[0]?.value;
  return (
    <div
      role="radiogroup"
      aria-label={label}
      className={tabs ? styles.tabs : styles.row}
      ref={row}
      onScroll={tabs ? measure : undefined}
    >
      {choices.map((choice, index) => {
        const chosen = choice.value === value;
        return (
          <button
            key={choice.value}
            type="button"
            role="radio"
            aria-checked={chosen}
            tabIndex={choice.value === focusable ? 0 : -1}
            className={`${tabs ? styles.tab : styles.pill} ${look === "small" ? styles.small : ""} ${chosen ? styles.chosen : ""}`}
            onClick={() => (chosen && clearable ? onClear?.() : choose(choice.value))}
            onKeyDown={(event) => move(event, index)}
            data-tint={choice.tint}
            data-hop={tabs ? choice.value : undefined}
          >
            {choice.label}
            {choice.count !== undefined && <span className={styles.count}>{choice.count}</span>}
          </button>
        );
      })}
    </div>
  );
}

/** A label-like pill that is not a control ("On Today", "By hand"). */
export function Tag({ children, marked = false }: { children: string; marked?: boolean }) {
  return <span className={`${styles.tag} ${marked ? styles.marked : ""}`}>{children}</span>;
}
