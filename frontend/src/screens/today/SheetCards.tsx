/** Today cards inside another place's side sheet: the question about the opened item, right under In short,
 * and then its todos (BRF-025, MTR-030.a, ARC-030, LED-023, EVT-008.d). Each is the Today card itself; a press goes through Today and leaves a
 * line with Undo, and a todo opens inside the same sheet with a way back. */
import { type ReactNode, useState } from "react";
import { useT } from "../../app/i18n";
import { DoneLine } from "../../ui/Done";
import type { IconName } from "../../ui/Icon";
import { Section } from "../../ui/Side";
import type { StampWord } from "../../ui/Stamp";
import type { OnPress } from "../../ui/usePress";
import { api as today } from "./api";
import { CardView, type Presses, useTitle } from "./CardView";
import type { Card } from "./contract";
import type { Until } from "./Later";
import { OpenedCard } from "./OpenedCard";

/** What a todo was opened from, for the words of its way back. */
type From = "mail" | "paper" | "event" | "payment" | "subscription";

interface Line {
  card: Card;
  stamp: StampWord;
  text: string;
}

/** The presses for cards in a sheet; ``reload`` runs after each one, ``open`` opens a todo. */
export function useSheetCards(reload: () => unknown) {
  const t = useT();
  const titleOf = useTitle();
  const [lines, setLines] = useState<Line[]>([]);
  const [failed, setFailed] = useState(false);
  const [opened, setOpened] = useState<string>();
  const press = async (card: Card, call: () => Promise<unknown>, stamp: StampWord, text: string) => {
    setFailed(false);
    try {
      await call();
      setLines((now) => [...now.filter((l) => l.card.id !== card.id), { card, stamp, text }]);
      await reload();
    } catch {
      setFailed(true);
    }
  };
  const presses: Presses = {
    open: (card) => setOpened(card.id),
    done: (card) =>
      press(
        card,
        () => today.call("today.done", { params: { card: card.id } }),
        card.stamp,
        t("today.line.done", { title: titleOf(card) }),
      ),
    skip: (card) =>
      press(
        card,
        () => today.call("today.not_needed", { params: { card: card.id } }),
        "removed",
        t("today.line.not_needed", { title: titleOf(card) }),
      ),
    answer: (card, answer) => {
      const label = card.answers.find((a) => a.id === answer);
      press(
        card,
        () => today.call("today.answer", { params: { card: card.id }, body: { answer } }),
        "noted",
        t("today.line.answered", { answer: label?.label ?? t(`answer.${answer}`) }),
      );
    },
    later: (card, until: Until) =>
      press(
        card,
        () => today.call("today.later", { params: { card: card.id }, body: { until } }),
        "later",
        t(`later.${until}`, { title: titleOf(card).toLowerCase() }),
      ),
  };
  const drop = (card: Card, fromMail: boolean) =>
    press(
      card,
      () => today.call("today.not_for_me", { params: { card: card.id } }),
      "removed",
      t(fromMail ? "today.line.dropped.mail" : "today.line.dropped"),
    );
  const undo = async (line: Line) => {
    await today.call("today.undo", { params: { card: line.card.id } });
    await reload();
    setLines((now) => now.filter((l) => l !== line));
  };
  /** The opened todo, in place of the sheet, or null. ``from`` is what it returns to. */
  const openedCard = (from: From, onClose: () => void): ReactNode => {
    if (!opened) return null;
    const goBack = () => setOpened(undefined);
    /** It goes back once the press is done, so the pressed button shows it until then. */
    const after =
      <A extends unknown[]>(act: OnPress<A>): OnPress<A> =>
      async (...args) => {
        await act(...args);
        goBack();
      };
    return (
      <OpenedCard
        id={opened}
        onClose={onClose}
        back={{ label: t(`today.back_to.${from}`), onBack: goBack }}
        presses={{
          open: presses.open,
          done: after(presses.done),
          skip: after(presses.skip),
          answer: after(presses.answer),
          later: after(presses.later),
        }}
        onDrop={after(drop)}
      />
    );
  };
  return { presses, lines, undo, failed, openedCard };
}

/** The question Today asks about the opened item (BRF-025). */
export function SheetQuestions({
  cards,
  sheet,
  mail,
}: {
  cards: Card[];
  sheet: ReturnType<typeof useSheetCards>;
  /** The opened mail, when the sheet is a mail. */
  mail?: string;
}) {
  const t = useT();
  return (
    <SheetCards
      cards={cards}
      here={mail ? { place: "mail", id: mail } : undefined}
      sheet={sheet}
      icon="question"
      label={t("side.question")}
      data-item-question
    />
  );
}

/** A section of cards with the lines left by presses; nothing when both are empty. A question's link to
 * the item that is open (``here``) is left out. */
export function SheetCards({
  cards,
  here,
  sheet,
  icon,
  label,
  ...rest
}: {
  cards: Card[];
  here?: NonNullable<Card["goes_to"]>;
  sheet: ReturnType<typeof useSheetCards>;
  icon: IconName;
  label: string;
  [data: `data-${string}`]: boolean | string | undefined;
}) {
  const t = useT();
  if (cards.length === 0 && sheet.lines.length === 0) return null;
  const isHere = (card: Card) =>
    card.kind === "question" && card.goes_to?.place === here?.place && card.goes_to?.id === here?.id;
  const day = new Date().toISOString().slice(0, 10);
  return (
    <Section icon={icon} label={label} {...rest}>
      {cards.map((card) => (
        <CardView
          key={card.id}
          card={isHere(card) ? { ...card, goes_to: null } : card}
          today={day}
          current={false}
          leaving={undefined}
          stillFails={false}
          presses={sheet.presses}
        />
      ))}
      {sheet.lines.map((line) => (
        <DoneLine key={line.card.id} stamp={line.stamp} text={line.text} onUndo={() => sheet.undo(line)} />
      ))}
      {sheet.failed && <p role="alert">{t("error.failed")}</p>}
    </Section>
  );
}
