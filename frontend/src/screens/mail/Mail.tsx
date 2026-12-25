/**
 * Mail (screens.md 4, MTR-024): everything that came in by mail, already sorted, for looking things up.
 * One sentence with the counts, four folders (a mail you sent that waits for an answer in Waiting, MTR-039), rows with autodo's line, and an opened mail with
 * "Put it away" and "Always put mail like this away" (MTR-044) for reading mail, and "Put all away" for the whole For reading list (MTR-042). Nothing here sends: a reply starts in the person's own mail app.
 */
import { useCallback, useContext, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router";
import { LanguageContext, useT } from "../../app/i18n";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { DoneLine } from "../../ui/Done";
import { Icon } from "../../ui/Icon";
import { FilterRow, Tag } from "../../ui/Pill";
import { Card } from "../../ui/Sheet";
import { Title } from "../../ui/Type";
import { useBusy } from "../../ui/useBusy";
import { BusyMark } from "../../ui/Waiting";
import { api } from "./api";
import type { AlwaysAway, MailRow } from "./contract";
import styles from "./Mail.module.css";
import { day, OpenedMail } from "./OpenedMail";

type Folder = "needs_you" | "for_reading" | "waiting" | "put_away";
const FOLDERS: Folder[] = ["needs_you", "for_reading", "waiting", "put_away"];

interface Note {
  id: string;
  text: string;
  /** Put all away (MTR-042): the mails one Undo brings back. */
  mails?: string[];
  /** Always put mail like this away (MTR-044): what its Undo sends back. */
  always?: AlwaysAway;
  /** Put away by the answer to its question (MTR-030), which has no Undo. */
  answered?: boolean;
}

function isFolder(value: string | null): value is Folder {
  return value !== null && (FOLDERS as string[]).includes(value);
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
          {(((row.on_today || row.on_today_from) && folder === "needs_you") ||
            area ||
            waits !== undefined) && (
            <span className={styles.meta}>
              {row.on_today && folder === "needs_you" && <Tag marked>{t("mail.on_today")}</Tag>}
              {row.on_today_from && folder === "needs_you" && (
                <Tag marked>
                  {t("mail.on_today_from", {
                    date: day(`${row.on_today_from}T12:00:00`, language),
                  })}
                </Tag>
              )}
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
  const putAway = (row: MailRow, subject: string, how?: AlwaysAway | "answered") => {
    const text = how ? t("mail.always_away.line") : t("mail.put_away.line", { sender: row.sender, subject });
    setNotes((found) => [
      { id: row.id, text, answered: how === "answered", always: how === "answered" ? undefined : how },
      ...found.filter((n) => n.id !== row.id),
    ]);
    navigate(here);
    list.reload();
  };
  const undo = async (note: Note) => {
    if (note.mails) await api.call("mail.take_all_back", { body: { mails: note.mails } });
    else if (note.always)
      await api.call("mail.always_away_undo", {
        params: { mail: note.id },
        body: note.always,
      });
    else await api.call("mail.undo", { params: { mail: note.id } });
    setNotes((found) => found.filter((n) => n.id !== note.id));
    list.reload();
  };
  const [putting, busy] = useBusy();
  /** Put all away (MTR-042): every mail the list shows, with one Undo for all of them. */
  const putAllAway = (rows: MailRow[]) =>
    busy(async () => {
      const done = await api.call("mail.put_all_away", {
        body: { mails: rows.map((r) => r.id) },
      });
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
      <Title first>{t("place.mail")}</Title>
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
            <DoneLine
              key={n.id}
              stamp="put_away"
              text={n.text}
              onUndo={n.answered ? undefined : () => void undo(n)}
            />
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
