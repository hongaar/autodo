import { useContext, useState } from "react";
import { ApiError } from "../../app/api";
import { type Language, LanguageContext, useT } from "../../app/i18n";
import { placePath } from "../../app/places";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { AreaMark } from "../../ui/AreaMark";
import { Button } from "../../ui/Button";
import { DoneLine } from "../../ui/Done";
import { Opened } from "../../ui/Opened";
import { Press } from "../../ui/Press";
import {
  Correction,
  Improve,
  InShort,
  MailText,
  Related,
  type RelatedItem,
  Section,
  SheetFoot,
} from "../../ui/Side";
import { Waiting } from "../../ui/Waiting";
import { SheetEvents } from "../calendar/SheetEvents";
import { WhatHappened } from "../history/History";
import { SheetCards, SheetQuestions, useSheetCards } from "../today/SheetCards";
import { api } from "./api";
import type { AlwaysAway, EndWait, MadeTodo, MailRow, Waits } from "./contract";
import styles from "./Mail.module.css";

export function day(at: string, language: Language): string {
  return new Intl.DateTimeFormat(language, { day: "numeric", month: "short" }).format(new Date(at));
}

/**
 * Move to another area (MTR-029): one press on an area moves the mail, with its papers and its todo
 * (SCP-016), and leaves a done line with Undo.
 */
function MoveArea({
  id,
  area,
  papers,
  todo,
  onMoved,
}: {
  id: string;
  area: number;
  papers: number;
  todo: boolean;
  onMoved: () => unknown;
}) {
  const t = useT();
  const shell = useShell();
  const [moving, setMoving] = useState(false);
  const [moved, setMoved] = useState<{ from: number; to: number }>();
  const others = (shell.shell?.areas ?? []).filter((a) => a.id !== area);
  const along = [
    papers === 1 ? t("mail.move.its_paper") : papers > 1 ? t("mail.move.its_papers") : "",
    todo ? t("mail.move.its_todo") : "",
  ].filter(Boolean);
  const move = async (to: number, back: boolean) => {
    const done = await api.call("mail.move", { params: { mail: id }, body: { area: to, back } });
    setMoving(false);
    setMoved(back ? undefined : { from: done.came_from_area, to });
    await onMoved();
  };
  return (
    <div data-move-area>
      {moved && (
        <DoneLine
          stamp="moved"
          text={t(along.length ? "mail.moved.with" : "mail.moved", {
            area: shell.areaById(moved.to)?.name ?? "",
            along: along.join(t("mail.move.and")),
          })}
          onUndo={() => move(moved.from, true)}
        />
      )}
      {moving ? (
        <div role="group" aria-label={t("mail.move.to")} className={styles.move}>
          <p className={styles.moveHead}>{t("mail.move.to")}</p>
          <p className={styles.moveAlong}>
            {along.length > 0 && `${t("mail.move.along", { along: along.join(t("mail.move.and")) })} `}
            {t("mail.move.learn")}
          </p>
          <div className={styles.moveActions}>
            {others.map((a) => (
              <Button key={a.id} kind="act" onClick={() => move(a.id, false)} data-move-to={a.name}>
                <AreaMark stock={a.stock} />
                {a.name}
              </Button>
            ))}
            <Button kind="plain" onClick={() => setMoving(false)}>
              {t("action.cancel")}
            </Button>
          </div>
        </div>
      ) : (
        <Correction
          label={t("mail.move")}
          line={t("mail.move.learn")}
          onClick={() => setMoving(true)}
          data-move-start
        />
      )}
    </div>
  );
}

type Kind = "action" | "fyi" | "noise";
const KINDS: Kind[] = ["action", "fyi", "noise"];

type Ended = EndWait["ended"];
const ENDINGS: Ended[] = ["answered", "not_needed"];

/** The day a follow-up todo comes when no answer came (MTR-038). */
function followUpDay(waits: Waits, language: Language): string | undefined {
  if (waits.follow_up_days === null) return undefined;
  const by = new Date(waits.since);
  by.setDate(by.getDate() + waits.follow_up_days);
  return day(by.toISOString(), language);
}

/**
 * A mail, opened (screens.md 4): In short, its question and todos, the mail itself, Related, where it is, and
 * "Put it away" with "Always put mail like this away" (MTR-044) for reading mail. It opens over Mail, and over
 * Today from a card's link to its mail (BRF-023.b).
 */
export function OpenedMail({
  id,
  onClose,
  onPutAway,
  onMoved,
}: {
  id: string;
  onClose: () => void;
  /** The mail was put away, so its sheet closes. ``always`` is what undoes ``Always put mail like this
   * away`` (MTR-044) or the answer that it is nothing (MTR-047). */
  onPutAway: (row: MailRow, subject: string, always?: AlwaysAway) => void;
  onMoved: () => unknown;
}) {
  const t = useT();
  const language = useContext(LanguageContext);
  const shell = useShell();
  const { data, error, reload } = useAnswer(() => api.call("mail.get", { params: { mail: id } }), [id]);
  const [refused, setRefused] = useState<string>();
  const [answered, setAnswered] = useState<Exclude<Kind, "noise">>();
  const [made, setMade] = useState<MadeTodo>();
  const [ended, setEnded] = useState<Ended>();
  const [making, setMaking] = useState(false);
  const changed = () => Promise.all([reload(), onMoved()]);
  const todos = useSheetCards(changed);
  const questions = useSheetCards(changed);
  if (error) {
    return (
      <Opened title={t("place.mail")} onClose={onClose}>
        <p role="alert">{t(`error.${error.code}`)}</p>
      </Opened>
    );
  }
  if (!data) {
    return (
      <Opened title={t("loading")} onClose={onClose} reading>
        <Waiting />
      </Opened>
    );
  }
  const subject = data.subject.replace(/^Re: /, "");
  const opened = todos.openedCard("mail", onClose);
  if (opened) return opened;
  const area = shell.several ? shell.areaById(data.row.area)?.name : undefined;
  const meta = [data.row.sender, day(data.row.at, language), area].filter(Boolean).join(" · ");
  const reply = `mailto:${data.address}?subject=${encodeURIComponent(data.subject)}`;
  const putAway = async () => {
    try {
      await api.call("mail.put_away", { params: { mail: id } });
      onPutAway(data.row, subject);
    } catch (found) {
      setRefused(found instanceof ApiError ? found.code : "failed");
    }
  };
  /** Always put mail like this away (MTR-044): it becomes noise, and autodo learns it. */
  const alwaysAway = async () => {
    try {
      const always = await api.call("mail.always_away", { params: { mail: id } });
      onPutAway(data.row, subject, always);
    } catch (found) {
      setRefused(found instanceof ApiError ? found.code : "failed");
    }
  };
  const answer = async (kind: Kind) => {
    try {
      const { undo } = await api.call("mail.kind", { params: { mail: id }, body: { kind } });
      // Noise is in no folder (MTR-021), so there is no mail left to show here.
      if (kind === "noise") {
        onPutAway(data.row, subject, undo ?? undefined);
        return;
      }
      setAnswered(kind);
      await changed();
    } catch (found) {
      setRefused(found instanceof ApiError ? found.code : "failed");
    }
  };
  /** Make a todo from this (MTR-033): autodo writes it, the mail learns, Undo takes both back. */
  const makeTodo = async () => {
    setRefused(undefined);
    setMaking(true);
    try {
      setMade(await api.call("mail.make_todo", { params: { mail: id } }));
      await changed();
    } catch (found) {
      setRefused(found instanceof ApiError ? found.code : "failed");
    } finally {
      setMaking(false);
    }
  };
  const unmakeTodo = async (undo: MadeTodo) => {
    setRefused(undefined);
    try {
      await api.call("mail.unmake_todo", { params: { mail: id }, body: undo });
      setMade(undefined);
      await changed();
    } catch (found) {
      setRefused(found instanceof ApiError ? found.code : "failed");
    }
  };
  /** They answered, or no answer needed (MTR-039): the wait ends and the mail is put away; Undo takes it back. */
  const endWait = async (how: Ended) => {
    setRefused(undefined);
    try {
      await api.call("mail.end_wait", { params: { mail: id }, body: { ended: how } });
      setEnded(how);
      onMoved();
    } catch (found) {
      setRefused(found instanceof ApiError ? found.code : "failed");
    }
  };
  const undoWait = async () => {
    setRefused(undefined);
    try {
      await api.call("mail.wait_undo", { params: { mail: id } });
      setEnded(undefined);
      await changed();
    } catch (found) {
      setRefused(found instanceof ApiError ? found.code : "failed");
    }
  };
  const by = data.waits ? followUpDay(data.waits, language) : undefined;
  const related: RelatedItem[] = [
    ...data.attachments.map((a) => ({
      key: `paper:${a.name}`,
      icon: "file-text" as const,
      label: a.name,
      where: a.paper ? t("place.papers") : undefined,
      to: a.paper ? placePath("papers", a.paper) : undefined,
    })),
    ...(data.webmail
      ? [
          {
            key: "webmail",
            icon: "envelope-simple" as const,
            label: t("side.webmail", { name: data.webmail.name }),
            href: data.webmail.url,
          },
        ]
      : []),
    { key: "answer", icon: "arrow-bend-up-left", label: t("side.answer"), href: reply },
  ];
  return (
    <Opened
      title={subject}
      meta={meta}
      onClose={onClose}
      reading
      actions={
        data.can_put_away ? (
          <div className={styles.away} data-mail-away>
            <Button kind="act" onClick={putAway}>
              {t("mail.put_away")}
            </Button>
            <Press className={styles.always} onClick={() => alwaysAway()}>
              {t("mail.always_away")}
            </Press>
          </div>
        ) : data.todos.length > 0 ? (
          <span className={styles.stays}>{t("mail.stays")}</span>
        ) : data.asks_kind ? (
          <span className={styles.stays}>{t("mail.stays.question")}</span>
        ) : undefined
      }
    >
      {refused && <p role="alert">{t(`error.${refused}`)}</p>}
      {data.in_short && <InShort>{data.in_short}</InShort>}
      <SheetQuestions cards={data.questions} sheet={questions} mail={id} />
      {(data.asks_kind || answered) && (
        <Section icon="question" label={t("side.question")} data-mail-question>
          {answered ? (
            <DoneLine stamp="noted" text={t(`mail.kind.line.${answered}`)} />
          ) : (
            <div className={styles.question}>
              <p className={styles.questionText}>{t("mail.kind.question")}</p>
              <p className={styles.questionWhy}>{t("mail.kind.why")}</p>
              <div className={styles.answers}>
                {KINDS.map((kind) => (
                  <Button key={kind} kind="act" onClick={() => answer(kind)}>
                    {t(`mail.kind.${kind}`)}
                  </Button>
                ))}
              </div>
            </div>
          )}
        </Section>
      )}
      <SheetCards
        cards={data.todos}
        sheet={todos}
        icon="check-circle"
        label={data.todos.length > 1 ? t("side.todos", { count: data.todos.length }) : t("side.todo")}
        data-mail-todos
      />
      {made && (
        <DoneLine
          stamp="noted"
          text={t(made.was === "action" ? "mail.make.line" : "mail.make.line.moved")}
          onUndo={() => unmakeTodo(made)}
        />
      )}
      {data.can_make_todo && !made && todos.lines.length === 0 && (
        <Section icon="check-circle" label={t("side.todo")} data-make-todo>
          {making ? (
            <p className={styles.make} aria-busy="true">
              {t("mail.make.busy")}
            </p>
          ) : (
            <p className={styles.make}>
              <span>{t(data.folder === "needs_you" ? "mail.make.why.needs_you" : "mail.make.why")}</span>
              <Press className={styles.makeLink} onClick={() => makeTodo()}>
                {t("mail.make")}
              </Press>
            </p>
          )}
        </Section>
      )}
      {(data.waits || ended) && (
        <Section icon="question" label={t("side.question")} data-mail-wait>
          {ended ? (
            <DoneLine stamp="put_away" text={t(`mail.wait.line.${ended}`)} onUndo={() => undoWait()} />
          ) : (
            data.waits && (
              <div className={styles.question}>
                <p className={styles.questionText}>{t("mail.wait.question")}</p>
                <p className={styles.questionWhy}>
                  {data.waits.ask && `${t("mail.wait.asked", { ask: data.waits.ask })} `}
                  {t("mail.wait.self")}
                  {by && ` ${t("mail.wait.by", { by })}`}
                </p>
                <div className={styles.answers}>
                  {ENDINGS.map((how) => (
                    <Button key={how} kind="act" onClick={() => endWait(how)} data-wait-end={how}>
                      {t(`mail.wait.${how}`)}
                    </Button>
                  ))}
                </div>
              </div>
            )
          )}
        </Section>
      )}
      <SheetEvents events={data.events} onChange={reload} />
      {data.body.length > 0 && (
        <Section icon="article" label={t("side.the_mail")}>
          <MailText blocks={data.body} />
        </Section>
      )}
      <Related items={related} />
      <SheetFoot>
        {shell.several && data.row.area !== null && (
          <Improve>
            <MoveArea
              id={id}
              area={data.row.area}
              papers={data.attachments.filter((a) => a.paper).length}
              todo={data.todos.length > 0}
              onMoved={changed}
            />
          </Improve>
        )}
        <WhatHappened
          item={id}
          seen={data}
          onChange={reload}
          shown={data.where?.why}
          where={
            data.where && (
              <p data-mail-where>
                {[
                  data.where.where,
                  data.where.labels.length > 0 &&
                    t("mail.where.labelled", { labels: data.where.labels.join(", ") }),
                  data.where.moved_to && t("mail.where.moved", { folder: data.where.moved_to }),
                ]
                  .filter(Boolean)
                  .join(", ")}
                . {data.where.why}
              </p>
            )
          }
        />
      </SheetFoot>
    </Opened>
  );
}
