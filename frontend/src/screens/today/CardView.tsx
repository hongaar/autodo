import { useContext } from "react";
import { LanguageContext, useT } from "../../app/i18n";
import { Button, OpenLink } from "../../ui/Button";
import { Card as Sheet } from "../../ui/Sheet";
import { Stamp, type StampWord } from "../../ui/Stamp";
import type { Card } from "./contract";
import { Later, type Until } from "./Later";
import styles from "./Today.module.css";

export interface Presses {
  open: (card: Card) => void;
  done: (card: Card) => void;
  answer: (card: Card, answer: string) => void;
  later: (card: Card, until: Until) => void;
}

export function day(iso: string, language: string): string {
  return new Date(`${iso}T12:00:00`).toLocaleDateString(language, {
    weekday: "long",
    day: "numeric",
    month: "long",
  });
}

/** The line under a card's title: autodo's own, or one from its date (BRF-008). */
export function useWhy(): (card: Card, today: string) => string {
  const t = useT();
  const language = useContext(LanguageContext);
  return (card, today) => {
    if (card.why) return card.why;
    if (card.since) {
      const time = new Date(card.since).toLocaleTimeString(language, { hour: "2-digit", minute: "2-digit" });
      return t("today.why.since", { time });
    }
    if (!card.due) return "";
    if (card.due === today) return t("today.why.due_today");
    if (card.due < today) return t("today.why.overdue", { date: day(card.due, language) });
    return t("today.why.due", { date: day(card.due, language) });
  };
}

export function placePath(place: string, id: string): string {
  return `/${place}/${encodeURIComponent(id)}`;
}

/** One card with one next step (BRF-010): answers act here, anything else opens. */
export function CardView({
  card,
  today,
  current,
  leaving,
  stillFails,
  presses,
}: {
  card: Card;
  today: string;
  current: boolean;
  leaving: StampWord | undefined;
  stillFails: boolean;
  presses: Presses;
}) {
  const t = useT();
  const why = useWhy()(card, today);
  const late = !card.problem && card.due !== null && card.due <= today;
  let step: React.ReactNode;
  if (card.kind === "question" && card.answers.length > 0) {
    step = card.answers.map((a) => (
      <Button key={a.id} kind="act" onClick={() => presses.answer(card, a.id)}>
        {a.label ?? t(`answer.${a.id}`)}
      </Button>
    ));
  } else if (card.kind === "question") {
    step = <OpenLink to="/find">{t("today.ask")}</OpenLink>;
  } else if (card.problem) {
    step = (
      <>
        <OpenLink to={`/office/${card.fix ?? "connections"}`}>
          {t(`today.fix.${card.fix ?? "connections"}`)}
        </OpenLink>
        <Button kind="plain" onClick={() => presses.done(card)}>
          {t("today.check_again")}
        </Button>
      </>
    );
  } else if (card.goes_to) {
    step = (
      <OpenLink to={placePath(card.goes_to.place, card.goes_to.id)}>
        {card.open_label ?? t(`today.open.${card.goes_to.place}`)}
      </OpenLink>
    );
  } else if (card.light) {
    step = (
      <>
        <Button kind="act" onClick={() => presses.done(card)}>
          {card.done_label ?? t("today.done")}
        </Button>
        <Button kind="plain" onClick={() => presses.open(card)}>
          {t("action.how")}
        </Button>
      </>
    );
  } else {
    step = (
      <Button kind="open" onClick={() => presses.open(card)}>
        {card.open_label ?? t("today.open")}
      </Button>
    );
  }
  return (
    <Sheet
      area={card.area}
      current={current}
      className={`${styles.card} ${leaving ? styles.leaving : ""}`}
      data-card={card.id}
      data-kind={card.problem ? "problem" : card.kind}
    >
      <h3 className={styles.cardTitle}>{card.title}</h3>
      {why && <p className={`${styles.why} ${late ? styles.late : ""}`}>{why}</p>}
      {stillFails && (
        <p className={styles.late} role="status">
          {t("today.still_fails")}
        </p>
      )}
      <div className={styles.steps}>
        {step}
        {card.can_later && <Later title={card.title} onLater={(until) => presses.later(card, until)} />}
      </div>
      {leaving && (
        <span className={styles.stamp}>
          <Stamp word={leaving} landing />
        </span>
      )}
    </Sheet>
  );
}
