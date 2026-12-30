import { useContext } from "react";
import { moneyText } from "../../app/facts";
import { type Language, LanguageContext, useT } from "../../app/i18n";
import { placePath } from "../../app/places";
import { answerText, proposalText } from "../../app/sentence";
import { useClock, useShell } from "../../app/shell-state";
import { AreaMark } from "../../ui/AreaMark";
import { Button, OpenLink } from "../../ui/Button";
import { Icon } from "../../ui/Icon";
import { Tag } from "../../ui/Pill";
import { Press } from "../../ui/Press";
import { Opener, Card as Sheet } from "../../ui/Sheet";
import { Stamp, type StampWord } from "../../ui/Stamp";
import type { OnPress } from "../../ui/usePress";
import type { Card } from "./contract";
import { Later, type Until } from "./Later";
import styles from "./Today.module.css";

export interface Presses {
  open: (card: Card) => void;
  done: OnPress<[Card]>;
  /** Not needed: closed without being done, and nothing is learned from it (BRF-030). */
  skip: OnPress<[Card]>;
  answer: OnPress<[Card, string]>;
  later: OnPress<[Card, Until]>;
}

export function day(iso: string, language: string): string {
  return new Date(`${iso}T12:00:00`).toLocaleDateString(language, {
    weekday: "long",
    day: "numeric",
    month: "long",
  });
}

/** "3 Jan": the short day of a todo not on Today yet (MTR-045). */
function shortDay(iso: string, language: string): string {
  return new Date(`${iso}T12:00:00`).toLocaleDateString(language, {
    day: "numeric",
    month: "short",
  });
}

type T = (key: string, vars?: Record<string, string | number>) => string;

/** A problem's own words for its job or check, else the words of its kind that name it (BRF-015). */
function problemText(t: T, prefix: string, card: Card, language: string): string | undefined {
  if (!card.cause) return undefined;
  const { kind, name, until } = card.cause;
  const own = `${prefix}.${kind}.${name}`;
  const found = t(own);
  const vars = { name, until: until ? day(until, language) : "" };
  return found === own ? t(`${prefix}.${kind}`, vars) : found;
}

/** A change in the papers copy autodo could not follow: seen, nothing to fix (ARC-035, ARC-037). */
function seenOnly(card: Card): boolean {
  return card.cause?.kind === "kept" || card.cause?.kind === "folder";
}

/** A card's title; a problem's, a proposed action's or a question's about two things in the page's
 * language (BRF-015, BRF-018, LNG-002.e). */
export function useTitle(): (card: Card) => string {
  const t = useT();
  const language = useContext(LanguageContext);
  return (card) =>
    problemText(t, "today.problem", card, language) ??
    (card.proposal
      ? proposalText(t, (iso) => day(iso, language), card.proposal)
      : card.asks
        ? t(`today.ask.${card.asks.kind}`, {
            one: card.asks.one,
            other: card.asks.other,
          })
        : card.title);
}

/** The words on an answer: the person's own, or what the kind of question says it does. */
export function answerLabel(t: T, card: Card, answer: Card["answers"][number]): string {
  if (answer.label) return answer.label;
  if (card.asks?.kind === "interest" && answer.id === "yes") return t("answer.interest.yes");
  return answerText(t, card.proposal, answer.id);
}

/** The stamp and line an answer leaves; Not now (BRF-031) is no answer to remember. */
export function answerLine(
  t: ReturnType<typeof useT>,
  card: Card,
  answer: string,
): { stamp: StampWord; text: string } {
  if (answer === "not_now") return { stamp: "removed", text: t("today.line.not_now") };
  if (card.asks?.kind === "interest")
    return { stamp: "noted", text: t(`today.line.interest.${answer}`, { one: card.asks.one }) };
  const label = card.answers.find((a) => a.id === answer)?.label;
  return { stamp: "noted", text: t("today.line.answered", { answer: label ?? t(`answer.${answer}`) }) };
}

/** What came in, or went off, without a payment (LED-041). */
function interestWhy(t: T, asks: NonNullable<Card["asks"]>, language: Language): string {
  if (!asks.amount) return "";
  const { minor } = asks.amount;
  return t(minor < 0 ? "today.why.interest.less" : "today.why.interest.more", {
    one: asks.one,
    amount: moneyText({ ...asks.amount, minor: Math.abs(minor) }, language),
  });
}

/** The line under a card's title: autodo's own, since when and what to do for a problem, or one from its date (BRF-008, BRF-015). */
export function useWhy(): (card: Card, today: string) => string {
  const t = useT();
  const language = useContext(LanguageContext);
  const clock = useClock();
  return (card, today) => {
    if (card.why) return card.why;
    if (card.asks?.kind === "interest") return interestWhy(t, card.asks, language);
    if (card.since) {
      const time = clock(new Date(card.since), language);
      const next = problemText(t, "today.problem.next", card, language);
      return next ? `${t("today.why.since", { time })} ${next}` : t("today.why.since", { time });
    }
    if (!card.due) return "";
    if (card.due === today) return t("today.why.due_today");
    if (card.due < today) return t("today.why.overdue", { date: day(card.due, language) });
    return t("today.why.due", { date: day(card.due, language) });
  };
}

/** One card with one next step (BRF-010): answers act here; anything else opens with a press anywhere on the card,
 * and has its done words beside Later, plain with an icon (#323). Buttons with a fill or an edge come first. */
export function CardView({
  card,
  today,
  current,
  leaving,
  stillFails,
  busy = false,
  presses,
  mailAt,
}: {
  card: Card;
  today: string;
  current: boolean;
  leaving: StampWord | undefined;
  stillFails: boolean;
  /** A press of this card is on its way: its buttons take no second press. */
  busy?: boolean;
  presses: Presses;
  /** Where a mail opens from this card: over the screen it is on, not in Mail (BRF-023.b). */
  mailAt?: (id: string) => string;
}) {
  const t = useT();
  const language = useContext(LanguageContext);
  const to = (link: NonNullable<Card["goes_to"]>) =>
    link.place === "mail" && mailAt ? mailAt(link.id) : placePath(link.place, link.id);
  const why = useWhy()(card, today);
  const title = useTitle()(card);
  const late = !card.problem && card.due !== null && card.due <= today;
  const shell = useShell();
  /** Which area a mail is for (MTR-034): each answer is an area, with its colour. */
  const markOf = (answer: string) =>
    card.asks?.kind === "area" ? shell.areaById(Number(answer))?.stock : undefined;
  let step: React.ReactNode;
  if (card.kind === "question" && card.answers.length > 0) {
    step = card.answers.map((a) => {
      const mark = markOf(a.id);
      return (
        <Button key={a.id} kind="act" disabled={busy} onClick={() => presses.answer(card, a.id)}>
          {mark && <AreaMark stock={mark} />}
          {answerLabel(t, card, a)}
        </Button>
      );
    });
  } else if (card.kind === "question") {
    step = <OpenLink to="/find">{t("today.ask")}</OpenLink>;
  } else if (card.problem && seenOnly(card)) {
    step = (
      <Button kind="plain" busy={busy} onClick={() => presses.done(card)}>
        {t("today.got_it")}
      </Button>
    );
  } else if (card.problem) {
    step = (
      <>
        <OpenLink to={`/office/${card.fix ?? "connections"}`}>
          {t(`today.fix.${card.fix ?? "connections"}`)}
        </OpenLink>
        <Button kind="plain" busy={busy} onClick={() => presses.done(card)}>
          {t(busy ? "today.checking" : "today.check_again")}
        </Button>
      </>
    );
  } else if (card.goes_to) {
    step = (
      <OpenLink to={to(card.goes_to)}>{card.open_label ?? t(`today.open.${card.goes_to.place}`)}</OpenLink>
    );
  }
  /** A proposal that came from a mail links to it beside its answers (BRF-023), a todo that asks for a
   * choice to what it is about (BRF-028). */
  const look = card.kind === "question" && card.answers.length > 0 && card.goes_to && (
    <OpenLink to={to(card.goes_to)}>{card.open_label ?? t(`today.open.${card.goes_to.place}`)}</OpenLink>
  );
  /** A thing to do without a place of its own: the card opens it, and its done words close it. */
  const opens = !card.problem && !card.goes_to && card.kind === "do";
  return (
    <Sheet
      area={card.area}
      current={current}
      className={`${styles.card} ${leaving ? styles.leaving : ""}`}
      data-card={card.id}
      data-kind={card.problem ? "problem" : card.kind}
    >
      <div className={styles.head}>
        <h2 className={styles.cardTitle}>
          {opens ? <Opener onClick={() => presses.open(card)}>{title}</Opener> : title}
        </h2>
        {why && <p className={`${styles.why} ${late ? styles.late : ""}`}>{why}</p>}
        {card.later && <Tag marked>{t("today.later_from", { date: shortDay(card.later, language) })}</Tag>}
      </div>
      {stillFails && (
        <p className={styles.late} role="status">
          {t("today.still_fails")}
        </p>
      )}
      <div className={styles.steps} data-over>
        {step}
        {look}
        {opens && (
          <Press className={styles.cardAction} data-closes onClick={() => presses.done(card)}>
            <Icon name="check-circle" size={17} />
            {card.done_label ?? t("today.done")}
          </Press>
        )}
        {card.can_later && !card.later && (
          <Later title={title} onLater={(until) => presses.later(card, until)} />
        )}
      </div>
      {leaving && (
        <span className={styles.stamp}>
          <Stamp word={leaving} landing big />
        </span>
      )}
    </Sheet>
  );
}
