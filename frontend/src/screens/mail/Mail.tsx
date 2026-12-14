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
import { Arrow, Button, Out } from "../../ui/Button";
import { DoneLine } from "../../ui/Done";
import { Opened } from "../../ui/Opened";
import { FilterRow, Tag } from "../../ui/Pill";
import { Card } from "../../ui/Sheet";
import { Label, Title } from "../../ui/Type";
import { Waiting } from "../../ui/Waiting";
import { type Block, type Endpoints, endpoints, type MailRow, type Run } from "./contract";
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

function site(href: string): string {
  if (href.startsWith("mailto:")) return href.slice("mailto:".length).split("?")[0] ?? href;
  try {
    return new URL(href).hostname.replace(/^www\./, "");
  } catch {
    return href;
  }
}

function Runs({ runs }: { runs: Run[] }) {
  return (
    <>
      {runs.map((r, i) =>
        r.href ? (
          <a key={i} href={r.href} title={site(r.href)} target="_blank" rel="noopener noreferrer">
            {r.text}
            <Out />
          </a>
        ) : (
          <span key={i}>{r.text}</span>
        ),
      )}
    </>
  );
}

/** A mail for reading (MIN-014, MTR-027): built from words and links, never from the mail's HTML. */
function Reading({ blocks }: { blocks: Block[] }) {
  return (
    <div className={styles.body} data-mail-body>
      {blocks.map((b, i) => {
        switch (b.kind) {
          case "heading":
            return (
              <h3 key={i}>
                <Runs runs={b.runs} />
              </h3>
            );
          case "item":
            return (
              <p key={i} className={styles.item}>
                <span aria-hidden="true">•</span>
                <span>
                  <Runs runs={b.runs} />
                </span>
              </p>
            );
          case "quote":
            return (
              <blockquote key={i}>
                <Runs runs={b.runs} />
              </blockquote>
            );
          case "pair":
            return (
              <p key={i} className={styles.pair} data-mail-pair>
                <span className={styles.pairLabel}>{b.label}</span>
                <span>
                  <Runs runs={b.runs} />
                </span>
              </p>
            );
          default:
            return (
              <p key={i}>
                <Runs runs={b.runs} />
              </p>
            );
        }
      })}
    </div>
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
  const area = shell.several ? shell.areaById(data.row.area)?.name : undefined;
  const reply = `mailto:${data.address}?subject=${encodeURIComponent(data.subject)}`;
  const putAway = async () => {
    try {
      await api.call("mail.put_away", { params: { mail: id } });
      onPutAway(data.row, subject);
    } catch (found) {
      setRefused(found instanceof ApiError ? found.code : "failed");
    }
  };
  return (
    <Opened
      title={subject}
      onClose={onClose}
      reading
      actions={
        <>
          {data.can_put_away && (
            <Button kind="act" onClick={putAway}>
              {t("mail.put_away")}
            </Button>
          )}
          {data.card && <span className={styles.stays}>{t("mail.stays")}</span>}
        </>
      }
    >
      <p className={styles.from}>
        {data.row.sender} · <time dateTime={data.row.at}>{day(data.row.at, language)}</time>
        {area && <> · {area}</>}
      </p>
      {refused && <p role="alert">{t(`error.${refused}`)}</p>}
      {(data.in_short || data.card) && (
        <div className={styles.short}>
          {data.in_short && (
            <>
              <span className={styles.highlight}>{t("mail.in_short")}</span>
              <p>{data.in_short}</p>
            </>
          )}
          {data.card_id ? (
            <Link to={`/card/${encodeURIComponent(data.card_id)}`} className={styles.card}>
              {t("mail.go_to_todo")}
              <Arrow />
            </Link>
          ) : (
            data.card && <p className={styles.cardLine}>{t("mail.card", { title: data.card })}</p>
          )}
        </div>
      )}
      {data.body.length > 0 && (
        <section className={styles.mailText}>
          <Label>{t("mail.text")}</Label>
          <Reading blocks={data.body} />
        </section>
      )}
      {data.attachments.length > 0 && (
        <section>
          <Label>{t("mail.attachments")}</Label>
          <ul className={styles.attachments}>
            {data.attachments.map((a) => (
              <li key={a.name}>
                {a.paper ? (
                  <Link to={placePath("papers", a.paper)}>
                    {t("mail.attachment.paper", { name: a.name })}
                  </Link>
                ) : (
                  a.name
                )}
              </li>
            ))}
          </ul>
        </section>
      )}
      <section>
        {data.where && (
          <>
            <Label>{t("mail.where")}</Label>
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
          </>
        )}
        <div className={styles.links}>
          {data.webmail && (
            <a href={data.webmail.url} target="_blank" rel="noopener noreferrer" data-webmail>
              {t("mail.webmail", { name: data.webmail.name })}
              <Out />
            </a>
          )}
          <a href={reply} target="_blank" rel="noopener noreferrer">
            {t("mail.answer")}
            <Out />
          </a>
        </div>
        <MoveArea
          id={id}
          area={data.row.area}
          papers={data.attachments.filter((a) => a.paper).length}
          todo={!!data.card}
          onMoved={() => {
            reload();
            onMoved();
          }}
        />
      </section>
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
