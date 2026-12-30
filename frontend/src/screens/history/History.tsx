import { type ReactNode, useContext, useState } from "react";
import { client } from "../../app/api";
import { longDay, moneyText } from "../../app/facts";
import { type Language, LanguageContext, useT } from "../../app/i18n";
import { useClock, useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { Icon } from "../../ui/Icon";
import { Press } from "../../ui/Press";
import { FootFold } from "../../ui/Side";
import { Stamp } from "../../ui/Stamp";
import type { OnPress } from "../../ui/usePress";
import { named } from "../papers/unsorted";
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
  action: "needs_you",
  fyi: "for_reading",
  document: "for_reading",
};
const ANSWERS: Record<string, string> = {
  "needs review": "review",
  action: "action",
  fyi: "fyi",
  document: "document",
  noise: "noise",
};
const CODES = new Set([
  "document.fields",
  "document.moved",
  "mail.back_in_inbox",
  "mail.left_inbox",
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
  switch (step.code) {
    case "came":
      if (f.kind === "transaction" && f.by === "file")
        return t("history.came.transaction.file", { area: f.area ?? "" });
      return f.kind === "document" && f.folder
        ? t("history.came.document.in", { area: f.area ?? "", folder: named(t, f.folder) })
        : t(`history.came.${CAME.has(f.kind ?? "") ? f.kind : "other"}`, { area: f.area ?? "" });
    case "from":
    case "made": {
      const link = LINKS.has(f.link ?? "") ? f.link : "follows_up";
      return t(`history.${step.code}.${link}`, { thing: thing(), title: f.title ?? "" });
    }
    case "triaged":
      if (f.category === "noise") return t("history.triaged.noise");
      return f.category === "needs review"
        ? t("history.triaged.review")
        : t("history.triaged", { folder: t(`mail.folder.${FOLDERS[f.category ?? ""] ?? "put_away"}`) });
    case "action": {
      const name = ACTIONS.has(f.name ?? "") ? f.name : "other";
      return f.folder || f.label
        ? t(`history.action.${name}.in`, { folder: named(t, f.folder ?? ""), label: f.label ?? "" })
        : t(`history.action.${name}`);
    }
    case "interest.counted":
      return t("history.interest", {
        bank: f.bank ?? "",
        amount: moneyText({ minor: Number(f.minor), currency: f.currency ?? "EUR" }, language),
      });
    case "document.moved":
      return t("history.code.document.moved", { path: named(t, f.path ?? "") });
    case "mail.category": {
      const answer = ANSWERS[f.category ?? ""];
      return answer ? t(`history.code.mail.category.${answer}`) : t("history.code.other");
    }
    default:
      return CODES.has(step.code)
        ? t(`history.code.${step.code}`, days(f, language))
        : t("history.code.other");
  }
}

function Row({
  step,
  time,
  again,
  onPress,
}: {
  step: Step;
  time: string;
  /** The step above has the same time, so this one's is only read aloud. */
  again: boolean;
  onPress: OnPress<["put_back" | "undo"]>;
}) {
  const t = useT();
  const language = useContext(LanguageContext);
  const me = useShell().shell?.user;
  const who = step.who === me ? t("history.you") : step.who;
  const back = step.undo === "done";
  const why = [step.reason, step.how === "asked" && t("history.asked")].filter(Boolean).join(" · ");
  return (
    <li className={styles.step} data-step={step.id} data-code={step.code} data-put-back={back || undefined}>
      <time className={styles.when} dateTime={step.at} data-again={again || undefined}>
        {time}
      </time>
      <span className={styles.text}>
        <span>
          <span className={styles.what}>
            <b>{who}</b> {stepText(t, step, language)}
          </span>{" "}
          {step.undo === "can" && (
            <Press className={styles.link} onClick={() => onPress("put_back")}>
              {t("history.put_back")}
            </Press>
          )}
          {back && (
            <span className={styles.back}>
              <Stamp word="put_back" />
              <Press className={styles.link} onClick={() => onPress("undo")}>
                {t("history.undo")}
              </Press>
            </span>
          )}
        </span>
        {why && <span className={styles.why}>{why}</span>}
        {step.learned > 0 && (
          <span className={styles.why}>{t("history.learned.why", { count: step.learned })}</span>
        )}
        {step.learned > 0 && (
          <span className={styles.learned} data-learned>
            <Icon name="graduation-cap" size={12} />
            {t("history.learned")}
          </span>
        )}
      </span>
    </li>
  );
}

/** The steps in the order given, under the day each happened on in the user's own time. */
function byDay(steps: Step[]): { day: string; steps: Step[] }[] {
  const days: { day: string; steps: Step[] }[] = [];
  for (const step of steps) {
    const day = new Date(step.at).toDateString();
    const last = days.at(-1);
    if (last?.day === day) last.steps.push(step);
    else days.push({ day, steps: [step] });
  }
  return days;
}

/** `Thursday 24 December`, with the year when it is not this one. */
function dayName(day: string, language: Language): string {
  const at = new Date(day);
  const year = at.getFullYear() === new Date().getFullYear() ? undefined : "numeric";
  return at.toLocaleDateString(language, { weekday: "long", day: "numeric", month: "long", year });
}

/**
 * What happened to an item (ACT-018): a closed row in a side sheet's foot, with fine print in it: every step, newest
 * first, under its day. `where` is a line above the steps, for what no step says. The gallery shows it as is.
 */
export function Story({
  steps,
  where,
  failed = false,
  onPress,
}: {
  steps: Step[];
  where?: ReactNode;
  failed?: boolean;
  onPress: OnPress<[Step, "put_back" | "undo"]>;
}) {
  const t = useT();
  const language = useContext(LanguageContext);
  const clock = useClock();
  if (steps.length === 0 && !where) return null;
  return (
    <FootFold icon="clock-counter-clockwise" label={t("history.title")} data-history>
      <div className={styles.fine}>
        {where && <div className={styles.where}>{where}</div>}
        {byDay(steps).map(({ day, steps }) => {
          const times = steps.map((step) => clock(new Date(step.at), language));
          return (
            <section key={day} className={styles.day} data-day>
              <h4>{dayName(day, language)}</h4>
              <ul className={styles.steps}>
                {steps.map((step, i) => (
                  <Row
                    key={step.id}
                    step={step}
                    time={times[i] ?? ""}
                    again={i > 0 && times[i] === times[i - 1]}
                    onPress={(how) => onPress(step, how)}
                  />
                ))}
              </ul>
            </section>
          );
        })}
        {failed && <p role="alert">{t("history.failed")}</p>}
      </div>
    </FootFold>
  );
}

/**
 * What happened to an item (ACT-018), the last row of every side sheet's foot. A step autodo can
 * undo has Put it back; a step it learned from you says so. `seen` is the sheet's own answer: when it changes, the
 * story is fetched again.
 */
export function WhatHappened({
  item,
  seen,
  where,
  onChange,
}: {
  item: string | number;
  seen?: unknown;
  where?: ReactNode;
  onChange?: () => unknown;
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
    await Promise.all([found.reload(), onChange?.()]);
  };
  return (
    <Story
      steps={found.data?.steps ?? []}
      where={where}
      failed={failed}
      onPress={(step, how) => press(step, how)}
    />
  );
}
