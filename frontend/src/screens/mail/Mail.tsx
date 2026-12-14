/**
 * Mail (screens.md 4, MTR-024): everything that came in by mail, already sorted, for looking things up.
 * One sentence with the counts, three folders, rows with autodo's line, and an opened mail with
 * "Read it, put it away" for reading mail. Nothing here sends: a reply starts in the person's own mail app.
 */

import { useCallback, useContext, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router";
import { ApiError, client } from "../../app/api";
import { type Language, LanguageContext, useT } from "../../app/i18n";
import { placePath } from "../../app/places";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { Button } from "../../ui/Button";
import { DoneLine } from "../../ui/Done";
import { Opened } from "../../ui/Opened";
import { FilterRow, Tag } from "../../ui/Pill";
import { Card } from "../../ui/Sheet";
import { InShort, MailText, Related, type RelatedItem, Section } from "../../ui/Side";
import type { StampWord } from "../../ui/Stamp";
import { Title } from "../../ui/Type";
import { Waiting } from "../../ui/Waiting";
import { api as today } from "../today/api";
import { CardView, type Presses, useTitle } from "../today/CardView";
import type { Card as TodayCard } from "../today/contract";
import type { Until } from "../today/Later";
import { OpenedCard } from "../today/OpenedCard";
import { type Endpoints, endpoints, type MailRow } from "./contract";
import styles from "./Mail.module.css";

const api = client<Endpoints>(endpoints);

type Folder = "needs_you" | "for_reading" | "put_away";
const FOLDERS: Folder[] = ["needs_you", "for_reading", "put_away"];

interface Note {
  id: string;
  text: string;
}

function isFolder(value: string | null): value is Folder {
  return value !== null && (FOLDERS as string[]).includes(value);
}

function day(at: string, language: Language): string {
  return new Intl.DateTimeFormat(language, { day: "numeric", month: "short" }).format(new Date(at));
}

function State({ needs, reading }: { needs: number; reading: number }) {
  const t = useT();
  return (
    <p className={styles.state} data-mail-state>
      {needs ? t("mail.state.needs", { count: needs }) : t("mail.state.needs.none")}{" "}
      {reading ? t("mail.state.reading", { count: reading }) : t("mail.state.reading.none")}{" "}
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
  return (
    <li>
      <Card area={row.area} current={current} className={styles.row}>
        <Link to={open} className={styles.rowLink} data-mail-row={row.id}>
          <span className={styles.top}>
            <span className={styles.sender}>{row.sender}</span>
            <time className={styles.date} dateTime={row.at}>
              {day(row.at, language)}
            </time>
          </span>
          <span className={styles.summary}>{row.summary}</span>
          {((row.on_today && folder === "needs_you") || area) && (
            <span className={styles.meta}>
              {row.on_today && folder === "needs_you" && <Tag>{t("mail.on_today")}</Tag>}
              {area && <span className={styles.area}>{area}</span>}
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
                {a.name}
              </Button>
            ))}
            <Button kind="plain" onClick={() => setMoving(false)}>
              {t("action.cancel")}
            </Button>
          </div>
        </div>
      ) : (
        <Button kind="plain" className={styles.outline} onClick={() => setMoving(true)} data-move-start>
          {t("mail.move")}
        </Button>
      )}
    </div>
  );
}

type Kind = "action" | "fyi" | "noise";
const KINDS: Kind[] = ["action", "fyi", "noise"];

interface TodoLine {
  card: TodayCard;
  stamp: StampWord;
  text: string;
}

/** A mail's todos (MTR-030.a): each a card with `Show me how`, its done words and `Tomorrow`, as on
 * Today; a press leaves a line with Undo. */
function useTodoPresses(reload: () => void, openTodo: (card: TodayCard) => void) {
  const t = useT();
  const titleOf = useTitle();
  const [lines, setLines] = useState<TodoLine[]>([]);
  const [failed, setFailed] = useState(false);
  const press = async (card: TodayCard, call: () => Promise<unknown>, stamp: StampWord, text: string) => {
    setFailed(false);
    try {
      await call();
      setLines((now) => [...now.filter((l) => l.card.id !== card.id), { card, stamp, text }]);
      reload();
    } catch {
      setFailed(true);
    }
  };
  const presses: Presses = {
    open: openTodo,
    done: (card) =>
      void press(
        card,
        () => today.call("today.done", { params: { card: card.id } }),
        card.stamp,
        t("today.line.done", { title: titleOf(card) }),
      ),
    answer: () => {},
    later: (card, until: Until) =>
      void press(
        card,
        () => today.call("today.later", { params: { card: card.id }, body: { until } }),
        "later",
        t(`later.${until}`, { title: titleOf(card).toLowerCase() }),
      ),
  };
  const drop = (card: TodayCard) =>
    void press(
      card,
      () => today.call("today.not_for_me", { params: { card: card.id } }),
      "done",
      t("today.line.dropped"),
    );
  const undo = async (line: TodoLine) => {
    await today.call("today.undo", { params: { card: line.card.id } });
    setLines((now) => now.filter((l) => l !== line));
    reload();
  };
  return { presses, drop, lines, undo, failed };
}

function OpenedMail({
  id,
  onClose,
  onPutAway,
  onMoved,
}: {
  id: string;
  onClose: () => void;
  onPutAway: (row: MailRow, subject: string) => void;
  onMoved: () => void;
}) {
  const t = useT();
  const language = useContext(LanguageContext);
  const shell = useShell();
  const { data, error, reload } = useAnswer(() => api.call("mail.get", { params: { mail: id } }), [id]);
  const [refused, setRefused] = useState<string>();
  const [todo, setTodo] = useState<string>();
  const [answered, setAnswered] = useState<Kind>();
  const changed = () => {
    reload();
    onMoved();
  };
  const todos = useTodoPresses(changed, (card) => setTodo(card.id));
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
  if (todo) {
    const back = () => setTodo(undefined);
    const after = (act: (card: TodayCard) => void) => (card: TodayCard) => {
      act(card);
      back();
    };
    return (
      <OpenedCard
        id={todo}
        onClose={onClose}
        back={{ label: subject, onBack: back }}
        presses={{
          ...todos.presses,
          done: after(todos.presses.done),
          later: (card, until) => {
            todos.presses.later(card, until);
            back();
          },
        }}
        onDrop={after(todos.drop)}
      />
    );
  }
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
  const answer = async (kind: Kind) => {
    try {
      await api.call("mail.kind", { params: { mail: id }, body: { kind } });
      setAnswered(kind);
      changed();
    } catch (found) {
      setRefused(found instanceof ApiError ? found.code : "failed");
    }
  };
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
  const today = new Date().toISOString().slice(0, 10);
  return (
    <Opened
      title={subject}
      meta={meta}
      onClose={onClose}
      reading
      actions={
        data.can_put_away ? (
          <Button kind="act" onClick={putAway}>
            {t("mail.put_away")}
          </Button>
        ) : data.todos.length > 0 ? (
          <span className={styles.stays}>{t("mail.stays")}</span>
        ) : data.asks_kind ? (
          <span className={styles.stays}>{t("mail.stays.question")}</span>
        ) : undefined
      }
    >
      {refused && <p role="alert">{t(`error.${refused}`)}</p>}
      {data.in_short && <InShort>{data.in_short}</InShort>}
      {(data.todos.length > 0 || todos.lines.length > 0) && (
        <Section
          icon="check-circle"
          label={data.todos.length > 1 ? t("side.todos", { count: data.todos.length }) : t("side.todo")}
          data-mail-todos
        >
          {data.todos.map((card) => (
            <CardView
              key={card.id}
              card={card}
              today={today}
              current={false}
              leaving={undefined}
              stillFails={false}
              presses={todos.presses}
            />
          ))}
          {todos.lines.map((line) => (
            <DoneLine
              key={line.card.id}
              stamp={line.stamp}
              text={line.text}
              onUndo={() => void todos.undo(line)}
            />
          ))}
          {todos.failed && <p role="alert">{t("error.failed")}</p>}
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
      {data.body.length > 0 && (
        <Section icon="article" label={t("side.the_mail")}>
          <MailText blocks={data.body} />
        </Section>
      )}
      <Related items={related} />
      <Section icon="folder-simple" label={t("side.where")} data-mail-where>
        {data.where && (
          <p className={styles.where}>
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
      </Section>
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
  const putAway = (row: MailRow, subject: string) => {
    setNotes((found) => [
      { id: row.id, text: t("mail.put_away.line", { sender: row.sender, subject }) },
      ...found.filter((n) => n.id !== row.id),
    ]);
    navigate(here);
    list.reload();
  };
  const undo = async (id: string) => {
    await api.call("mail.undo", { params: { mail: id } });
    setNotes((found) => found.filter((n) => n.id !== id));
    list.reload();
  };
  const data = list.data;
  const counts = data?.counts;
  return (
    <section className={styles.mail}>
      <Title>{t("place.mail")}</Title>
      {counts && <State needs={counts.needs_you} reading={counts.for_reading} />}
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
            <DoneLine key={n.id} stamp="put_away" text={n.text} onUndo={() => void undo(n.id)} />
          ))}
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
