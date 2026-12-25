import { type ReactNode, useContext, useState } from "react";
import { client } from "../../app/api";
import { longDay } from "../../app/facts";
import { type Language, LanguageContext, useT } from "../../app/i18n";
import { useClock, useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { Icon } from "../../ui/Icon";
import { Section } from "../../ui/Side";
import { Stamp } from "../../ui/Stamp";
import { type Endpoints, endpoints, type Step } from "./contract";
import styles from "./History.module.css";

const api = client<Endpoints>(endpoints);
const ACTIONS = new Set([
  "file_paper",
  "file_inbox",
  "move_paper",
  "mail_move",
  "mail_label",
  "mail_mark_read",
  "make_card",
  "match_payment",
  "dismiss_match",
  "import_statement",
  "set_vat",
]);
const THINGS = new Set(["mail", "document", "inbox_file", "todo", "event", "transaction", "subscription"]);
const CAME = new Set(["mail", "document", "todo", "event", "transaction", "subscription"]);
const LINKS = new Set(["follows_up", "filed_from", "pays"]);
const FOLDERS: Record<string, string> = {
  "needs review": "needs_you",
  action: "needs_you",
  fyi: "for_reading",
  document: "for_reading",
};
const CODES = new Set([
  "document.fields",
  "document.moved",
  "mail.category",
  "mail.put_away",
  "mail.taken_back",
  "mail.wait_taken_back",
  "todo.added",
  "todo.changed",
  "todo.dismissed",
  "todo.done",
  "todo.later",
  "todo.later_undone",
  "todo.next",
  "todo.next_undone",
  "todo.open",
  "todo.steps",
  "item.moved",
]);

const DAY = /^\d{4}-\d{2}-\d{2}/;

/** A step's facts with its days (a todo put off until, the next one due) written as a person writes them. */
function days(facts: Step["facts"], language: Language): Record<string, string> {
  return Object.fromEntries(
    Object.entries(facts).map(([k, v]) => [k, DAY.test(v) ? longDay(v, language) : v]),
  );
}

/** What a step says after its who, from its code and facts (ADR 0018: the frontend writes the sentences). */
export function stepText(
  t: ReturnType<typeof useT>,
  step: Pick<Step, "code" | "facts">,
  language: Language,
): string {
  const f = step.facts;
  const thing = () => t(`history.thing.${THINGS.has(f.kind ?? "") ? f.kind : "other"}`);
  const folder = (category: string | undefined) => t(`mail.folder.${FOLDERS[category ?? ""] ?? "put_away"}`);
  switch (step.code) {
    case "came":
      return t(`history.came.${CAME.has(f.kind ?? "") ? f.kind : "other"}`, { area: f.area ?? "" });
    case "from":
    case "made": {
      const link = LINKS.has(f.link ?? "") ? f.link : "follows_up";
      return t(`history.${step.code}.${link}`, { thing: thing(), title: f.title ?? "" });
    }
    case "triaged":
      return f.category === "noise"
        ? t("history.triaged.noise")
        : t("history.triaged", { folder: folder(f.category) });
    case "action":
      return t(`history.action.${ACTIONS.has(f.name ?? "") ? f.name : "other"}`);
    case "mail.category":
      return f.category === "noise"
        ? t("history.code.mail.category.noise")
        : t("history.code.mail.category", { folder: folder(f.category) });
    default:
      return CODES.has(step.code)
        ? t(`history.code.${step.code}`, days(f, language))
        : t("history.code.other");
  }
}

function Row({
  step,
  shown,
  onPress,
}: {
  step: Step;
  shown: string;
  onPress: (how: "put_back" | "undo") => void;
}) {
  const t = useT();
  const language = useContext(LanguageContext);
  const clock = useClock();
  const me = useShell().shell?.user;
  const at = new Date(step.at);
  const who = step.who === me ? t("history.you") : step.who;
  const back = step.undo === "done";
  const reason = step.reason && !shown.includes(step.reason) ? step.reason : "";
  const why = [reason, step.how === "asked" && t("history.asked")].filter(Boolean).join(" · ");
  return (
    <li className={styles.step} data-step={step.id} data-code={step.code} data-put-back={back || undefined}>
      <span className={styles.when}>
        <span>{at.toLocaleDateString(language, { weekday: "short", day: "numeric", month: "short" })}</span>
        <span>{clock(at, language)}</span>
      </span>
      <span className={styles.text}>
        <span className={styles.what}>
          <b>{who}</b> {stepText(t, step, language)}
        </span>
        {why && <span className={styles.why}>{why}</span>}
        {step.learned > 0 && (
          <span className={styles.why}>{t("history.learned.why", { count: step.learned })}</span>
        )}
        {(step.learned > 0 || step.undo !== "never") && (
          <span className={styles.marks}>
            {step.learned > 0 && (
              <span className={styles.learned} data-learned>
                <Icon name="graduation-cap" size={12} />
                {t("history.learned")}
              </span>
            )}
            {step.undo === "can" && (
              <button type="button" className={styles.link} onClick={() => onPress("put_back")}>
                {t("history.put_back")}
              </button>
            )}
            {back && (
              <>
                <Stamp word="put_back" />
                <button type="button" className={styles.link} onClick={() => onPress("undo")}>
                  {t("history.undo")}
                </button>
              </>
            )}
          </span>
        )}
      </span>
    </li>
  );
}

/** The class of a quiet link in What happened, for the place's own Move or Remove (#461). */
export const fineLink = styles.link;

/**
 * Where an item is and what happened to it (ACT-018.a): the fine print at the end of a side sheet, under a hairline
 * in smaller, softer ink. `where` is the place line and the ways to move it; a step's reason that `shown` (the place
 * line's words) already gives is left out. The steps are folded to the newest until Show all. The gallery shows it
 * as is.
 */
export function Story({
  steps,
  where,
  shown = "",
  failed = false,
  onPress,
}: {
  steps: Step[];
  where?: ReactNode;
  shown?: string;
  failed?: boolean;
  onPress: (step: Step, how: "put_back" | "undo") => void;
}) {
  const t = useT();
  const [open, setOpen] = useState(false);
  if (steps.length === 0 && !where) return null;
  const listed = open ? steps : steps.slice(0, 1);
  return (
    <Section icon="clock-counter-clockwise" label={t("history.title")} data-history>
      <div className={styles.fine}>
        {where && <div className={styles.where}>{where}</div>}
        {steps.length > 0 && (
          <div className={styles.story}>
            <ul className={styles.steps}>
              {listed.map((step) => (
                <Row key={step.id} step={step} shown={shown} onPress={(how) => onPress(step, how)} />
              ))}
            </ul>
            {steps.length > 1 && (
              <button
                type="button"
                className={styles.link}
                aria-expanded={open}
                onClick={() => setOpen(!open)}
              >
                {open ? t("history.show_less") : t("history.show_all", { count: steps.length })}
              </button>
            )}
          </div>
        )}
        {failed && <p role="alert">{t("history.failed")}</p>}
      </div>
    </Section>
  );
}

/**
 * Where an item is and what happened to it (ACT-018.a), at the end of every side sheet: the place line and its ways
 * to move it, then its newest step, and every step, newest first, after Show all. A step autodo can undo has Put it
 * back; a step it learned from you says so. `seen` is the sheet's own answer: when it changes, the story is fetched
 * again.
 */
export function WhatHappened({
  item,
  seen,
  where,
  shown,
  onChange,
}: {
  item: string | number;
  seen?: unknown;
  where?: ReactNode;
  shown?: string;
  onChange?: () => void;
}) {
  const [failed, setFailed] = useState(false);
  const found = useAnswer(() => api.call("history.get", { params: { item } }), [item, seen]);
  const press = async (step: Step, how: "put_back" | "undo") => {
    if (step.action === null) return;
    setFailed(false);
    try {
      await api.call(how === "put_back" ? "history.put_back" : "history.undo", {
        params: { item, action: step.action },
      });
    } catch {
      setFailed(true);
    }
    found.reload();
    onChange?.();
  };
  return (
    <Story
      steps={found.data?.steps ?? []}
      where={where}
      shown={shown}
      failed={failed}
      onPress={(step, how) => void press(step, how)}
    />
  );
}
