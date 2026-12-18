/**
 * Mail (screens.md 4, MTR-024): everything that came in by mail, already sorted, for looking things up.
 * One sentence with the counts, four folders (a mail you sent that waits for an answer in Waiting, MTR-039), rows with autodo's line, and an opened mail with
 * "Put it away" and "Always put mail like this away" (MTR-044) for reading mail, and "Put all away" for the whole For reading list (MTR-042). Nothing here sends: a reply starts in the person's own mail app.
 */

import { useCallback, useContext, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router";
import { ApiError, client } from "../../app/api";
import { type Language, LanguageContext, useT } from "../../app/i18n";
import { placePath } from "../../app/places";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { AreaMark } from "../../ui/AreaMark";
import { Button } from "../../ui/Button";
import { DoneLine } from "../../ui/Done";
import { Icon } from "../../ui/Icon";
import { Opened } from "../../ui/Opened";
import { FilterRow, Tag } from "../../ui/Pill";
import { Card } from "../../ui/Sheet";
import { InShort, MailText, Related, type RelatedItem, Section } from "../../ui/Side";
import { Title } from "../../ui/Type";
import { useBusy } from "../../ui/useBusy";
import { BusyMark, Waiting } from "../../ui/Waiting";
import { SheetEvents } from "../calendar/SheetEvents";
import { fineLink, WhatHappened } from "../history/History";
import { SheetCards, useSheetCards } from "../today/SheetCards";
import {
  type AlwaysAway,
  type Endpoints,
  type EndWait,
  endpoints,
  type MadeTodo,
  type MailRow,
  type Waits,
} from "./contract";
import styles from "./Mail.module.css";

const api = client<Endpoints>(endpoints);

type Folder = "needs_you" | "for_reading" | "waiting" | "put_away";
const FOLDERS: Folder[] = ["needs_you", "for_reading", "waiting", "put_away"];

interface Note {
  id: string;
  text: string;
  /** Put all away (MTR-042): the mails one Undo brings back. */
  mails?: string[];
  /** Always put mail like this away (MTR-044): what its Undo sends back. */
  always?: AlwaysAway;
}

function isFolder(value: string | null): value is Folder {
  return value !== null && (FOLDERS as string[]).includes(value);
}

function day(at: string, language: Language): string {
  return new Intl.DateTimeFormat(language, { day: "numeric", month: "short" }).format(new Date(at));
}

/** Whole days since a mail was sent, by the calendar. */
function daysSince(at: string): number {
  const start = new Date(at);
  const now = new Date();
  const day0 = Date.UTC(start.getFullYear(), start.getMonth(), start.getDate());
  const day1 = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
  return Math.max(0, Math.round((day1 - day0) / 86_400_000));
}

function State({ needs, reading, waiting }: { needs: number; reading: number; waiting: number }) {
  const t = useT();
  return (
    <p className={styles.state} data-mail-state>
      {needs ? t("mail.state.needs", { count: needs }) : t("mail.state.needs.none")}{" "}
      {reading ? t("mail.state.reading", { count: reading }) : t("mail.state.reading.none")}{" "}
      {waiting > 0 && `${t("mail.state.waiting", { count: waiting })} `}
      {t("mail.state.rest")}
    </p>
  );
}

function Row({
  row,
  folder,
  open,
  current,
}: {
  row: MailRow;
  folder: Folder;
  open: string;
  current: boolean;
}) {
  const t = useT();
  const language = useContext(LanguageContext);
  const shell = useShell();
  const area = shell.several ? shell.areaById(row.area)?.name : undefined;
  const waits = folder === "waiting" ? daysSince(row.at) : undefined;
  return (
    <li>
      <Card area={row.area} current={current} className={styles.row}>
        <Link to={open} className={styles.rowLink} data-mail-row={row.id}>
          <span className={styles.top}>
            <span className={styles.sender}>
              {row.sent ? t("mail.sent.to", { who: row.sender }) : row.sender}
            </span>
            <time className={styles.date} dateTime={row.at}>
              {day(row.at, language)}
            </time>
          </span>
          <span className={styles.summary}>{row.summary}</span>
          {((row.on_today && folder === "needs_you") || area || waits !== undefined) && (
            <span className={styles.meta}>
              {row.on_today && folder === "needs_you" && <Tag>{t("mail.on_today")}</Tag>}
              {area && <span className={styles.area}>{area}</span>}
              {waits !== undefined && (
                <span className={styles.area} data-mail-waits>
                  {waits ? t("mail.waiting.days", { count: waits }) : t("mail.waiting.today")}
                </span>
              )}
            </span>
          )}
        </Link>
      </Card>
    </li>
  );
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
  area: number | null;
  papers: number;
  todo: boolean;
  onMoved: () => void;
}) {
  const t = useT();
  const shell = useShell();
  const [moving, setMoving] = useState(false);
  const [moved, setMoved] = useState<{ from: number; to: number }>();
  const others = (shell.shell?.areas ?? []).filter((a) => a.id !== area);
  if (!shell.several || area === null) return null;
  const along = [
    papers === 1 ? t("mail.move.its_paper") : papers > 1 ? t("mail.move.its_papers") : "",
    todo ? t("mail.move.its_todo") : "",
  ].filter(Boolean);
  const move = async (to: number, back: boolean) => {
    const done = await api.call("mail.move", { params: { mail: id }, body: { area: to, back } });
    setMoving(false);
    setMoved(back ? undefined : { from: done.came_from_area, to });
    onMoved();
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
          onUndo={() => void move(moved.from, true)}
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
              <Button key={a.id} kind="act" onClick={() => void move(a.id, false)} data-move-to={a.name}>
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
        <button type="button" className={fineLink} onClick={() => setMoving(true)} data-move-start>
          {t("mail.move")}
        </button>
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

function OpenedMail({
  id,
  onClose,
  onPutAway,
  onMoved,
}: {
  id: string;
  onClose: () => void;
  onPutAway: (row: MailRow, subject: string, always?: AlwaysAway) => void;
  onMoved: () => void;
}) {
  const t = useT();
  const language = useContext(LanguageContext);
  const shell = useShell();
  const { data, error, reload } = useAnswer(() => api.call("mail.get", { params: { mail: id } }), [id]);
  const [refused, setRefused] = useState<string>();
  const [answered, setAnswered] = useState<Kind>();
  const [made, setMade] = useState<MadeTodo>();
  const [ended, setEnded] = useState<Ended>();
  const [making, setMaking] = useState(false);
  const changed = () => {
    reload();
    onMoved();
  };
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
      <Opened title={t("loading")} onClose={onClose}>
        <Waiting />
      </Opened>
    );
  }
  const subject = data.subject.replace(/^Re: /, "");
  const opened = todos.openedCard(subject, onClose);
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
      await api.call("mail.kind", { params: { mail: id }, body: { kind } });
      setAnswered(kind);
      changed();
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
      changed();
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
      changed();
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
      changed();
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
            <button type="button" className={styles.always} onClick={() => void alwaysAway()}>
              {t("mail.always_away")}
            </button>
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
      <SheetCards
        cards={data.todos}
        sheet={todos}
        icon="check-circle"
        label={data.todos.length > 1 ? t("side.todos", { count: data.todos.length }) : t("side.todo")}
        data-mail-todos
      />
      <SheetCards
        cards={data.questions}
        sheet={questions}
        icon="question"
        label={t("side.question")}
        data-mail-area-question
      />
      {made && (
        <DoneLine
          stamp="noted"
          text={t(made.was === "action" ? "mail.make.line" : "mail.make.line.moved")}
          onUndo={() => void unmakeTodo(made)}
        />
      )}
      {data.can_make_todo && !made && (
        <Section icon="check-circle" label={t("side.todo")} data-make-todo>
          {making ? (
            <p className={styles.make} aria-busy="true">
              {t("mail.make.busy")}
            </p>
          ) : (
            <p className={styles.make}>
              <span>{t(data.folder === "needs_you" ? "mail.make.why.needs_you" : "mail.make.why")}</span>
              <button type="button" className={styles.makeLink} onClick={() => void makeTodo()}>
                {t("mail.make")}
              </button>
            </p>
          )}
        </Section>
      )}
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
                  <Button key={kind} kind="act" onClick={() => void answer(kind)}>
                    {t(`mail.kind.${kind}`)}
                  </Button>
                ))}
              </div>
            </div>
          )}
        </Section>
      )}
      {(data.waits || ended) && (
        <Section icon="question" label={t("side.question")} data-mail-wait>
          {ended ? (
            <DoneLine stamp="put_away" text={t(`mail.wait.line.${ended}`)} onUndo={() => void undoWait()} />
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
                    <Button key={how} kind="act" onClick={() => void endWait(how)} data-wait-end={how}>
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
      <WhatHappened
        item={id}
        seen={data}
        onChange={reload}
        shown={data.where?.why}
        where={
          <>
            {data.where && (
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
            )}
            <MoveArea
              id={id}
              area={data.row.area}
              papers={data.attachments.filter((a) => a.paper).length}
              todo={data.todos.length > 0}
              onMoved={changed}
            />
          </>
        }
      />
    </Opened>
  );
}

export function Mail() {
  const t = useT();
  const shell = useShell();
  const navigate = useNavigate();
  const { mail: opened } = useParams();
  const [search] = useSearchParams();
  const asked = search.get("folder");
  const folder: Folder = isFolder(asked) ? asked : "needs_you";
  const [notes, setNotes] = useState<Note[]>([]);
  const list = useAnswer(
    () => api.call("mail.list", { query: { folder, area: shell.area } }),
    [folder, shell.area],
  );
  const here = `/mail${folder === "needs_you" ? "" : `?folder=${folder}`}`;
  const pick = (next: Folder) => navigate(`/mail${next === "needs_you" ? "" : `?folder=${next}`}`);
  const close = useCallback(() => navigate(here), [navigate, here]);
  const putAway = (row: MailRow, subject: string, always?: AlwaysAway) => {
    const text = always
      ? t("mail.always_away.line")
      : t("mail.put_away.line", { sender: row.sender, subject });
    setNotes((found) => [{ id: row.id, text, always }, ...found.filter((n) => n.id !== row.id)]);
    navigate(here);
    list.reload();
  };
  const undo = async (note: Note) => {
    if (note.mails) await api.call("mail.take_all_back", { body: { mails: note.mails } });
    else if (note.always)
      await api.call("mail.always_away_undo", { params: { mail: note.id }, body: note.always });
    else await api.call("mail.undo", { params: { mail: note.id } });
    setNotes((found) => found.filter((n) => n.id !== note.id));
    list.reload();
  };
  const [putting, busy] = useBusy();
  /** Put all away (MTR-042): every mail the list shows, with one Undo for all of them. */
  const putAllAway = (rows: MailRow[]) =>
    busy(async () => {
      const done = await api.call("mail.put_all_away", { body: { mails: rows.map((r) => r.id) } });
      if (done.put_away.length > 0) {
        const id = `all:${done.put_away.join(",")}`;
        const count = done.put_away.length;
        setNotes((found) => [
          { id, text: t("mail.put_all.line", { count }), mails: done.put_away },
          ...found,
        ]);
      }
      navigate(here);
      list.reload();
    });
  const data = list.data;
  const counts = data?.counts;
  return (
    <section className={styles.mail}>
      <Title>{t("place.mail")}</Title>
      {counts && <State needs={counts.needs_you} reading={counts.for_reading} waiting={counts.waiting} />}
      <div className={styles.tabs}>
        <FilterRow<Folder>
          label={t("mail.folders")}
          look="tabs"
          value={folder}
          onChange={pick}
          choices={FOLDERS.map((f) => ({
            value: f,
            label: t(`mail.folder.${f}`),
            count: counts && f !== "put_away" ? counts[f] : undefined,
          }))}
        />
      </div>
      {notes.length > 0 && (
        <div className={styles.notes}>
          {notes.map((n) => (
            <DoneLine key={n.id} stamp="put_away" text={n.text} onUndo={() => void undo(n)} />
          ))}
        </div>
      )}
      {data && folder === "for_reading" && data.rows.length > 0 && (
        <div className={styles.putAll}>
          <button
            type="button"
            className={styles.putAllButton}
            disabled={putting}
            aria-busy={putting || undefined}
            onClick={() => void putAllAway(data.rows)}
            data-put-all
          >
            <Icon name="check-circle" size={17} />
            {t("mail.put_all", { count: data.rows.length })}
            {putting && <BusyMark />}
          </button>
        </div>
      )}
      {list.error && <p role="alert">{t(`error.${list.error.code}`)}</p>}
      {data && data.rows.length === 0 && <p className={styles.empty}>{t(`mail.empty.${folder}`)}</p>}
      {data && data.rows.length > 0 && (
        <ul className={styles.rows} aria-label={t(`mail.folder.${folder}`)}>
          {data.rows.map((row) => (
            <Row
              key={row.id}
              row={row}
              folder={folder}
              current={row.id === opened}
              open={`/mail/${row.id}${folder === "needs_you" ? "" : `?folder=${folder}`}`}
            />
          ))}
        </ul>
      )}
      {data && folder === "put_away" && data.noise > 0 && (
        <p className={styles.noise} data-mail-noise>
          {t("mail.noise", { count: data.noise })}{" "}
          <Link to="/receipt?place=mail">{t("mail.noise.link")}</Link>.
        </p>
      )}
      {opened && (
        <OpenedMail key={opened} id={opened} onClose={close} onPutAway={putAway} onMoved={list.reload} />
      )}
    </section>
  );
}
