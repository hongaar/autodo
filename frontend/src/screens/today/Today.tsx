import { Fragment, type ReactNode, useCallback, useContext, useEffect, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router";
import { ApiError } from "../../app/api";
import { LanguageContext, useT } from "../../app/i18n";
import { placePath } from "../../app/places";
import { TopNote } from "../../app/Shell";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { Button } from "../../ui/Button";
import { DoneLine } from "../../ui/Done";
import { Fold } from "../../ui/Fold";
import { after, FRESH_MS, LEAVE_MS, UNDO_MS } from "../../ui/motion";
import type { StampWord } from "../../ui/Stamp";
import { Headline, Label } from "../../ui/Type";
import { useWide } from "../../ui/useWide";
import { Waiting } from "../../ui/Waiting";
import { api as mailApi } from "../mail/api";
import type { AlwaysAway } from "../mail/contract";
import { OpenedMail } from "../mail/OpenedMail";
import { updateTonight } from "../office/update";
import { api } from "./api";
import { CardView, type Presses, useTitle } from "./CardView";
import type { Card, OutlookItem, Pressed, PutAway, Today as TodayData } from "./contract";
import type { Until } from "./Later";
import { OpenedCard } from "./OpenedCard";
import styles from "./Today.module.css";
import { TodayEvents } from "./TodayEvents";
import { UpdateNotice } from "./UpdateNotice";

const SHOWN = 3;

interface Line {
  /** The pressed card's id, or ``away:<mail>`` for a mail put away from its sheet. */
  id: string;
  stamp: StampWord;
  text: string;
  undo: boolean;
  /** A mail put away for good from its sheet (MTR-047): what its Undo sends back. */
  away?: { mail: string; always: AlwaysAway };
  /** The notice of a newer version, put away or asked for (REL-024): what its Undo takes back. */
  update?: "not_now" | "tonight";
  /** Just added: it opens a little after the card's stamp lands (guidelines §4 Motion). */
  fresh?: boolean;
  /** Undone: it folds shut while its card opens back in its place. */
  folding?: boolean;
}

/** The card that is leaving, with the stamp that lands on it before it folds shut. */
interface Leaving {
  id: string;
  stamp: StampWord;
}

function lower(text: string): string {
  return text.charAt(0).toLowerCase() + text.slice(1);
}

function useSub(): (data: TodayData) => string {
  const t = useT();
  return (data) => {
    const plain = data.cards.filter((c) => !c.problem);
    const sub = (weather: TodayData["weather"]): string => {
      if (weather === "mostly_clear" && plain.length === 0) return t("today.sub.mostly_clear_soon");
      if (weather === "rain") {
        const due = plain.filter((c) => c.due !== null && c.due <= data.today).length;
        return t("today.sub.rain", { count: due });
      }
      if (weather === "clear" || weather === "fog") return t("today.sub.clear");
      return t(`today.sub.${weather}`, { count: plain.length });
    };
    if (data.weather === "fog") {
      const rest = data.without_fog ?? "clear";
      return t("today.sub.fog", { rest: `${lower(t(`weather.${rest}`))} ${sub(rest)}` });
    }
    return sub(data.weather);
  };
}

const MARK = "\u0000";

/** ``text`` with the one ``MARK`` in it replaced by ``link``. */
function withLink(text: string, link: ReactNode): ReactNode {
  const at = text.indexOf(MARK);
  if (at < 0) return text;
  return (
    <>
      {text.slice(0, at)}
      {link}
      {text.slice(at + MARK.length)}
    </>
  );
}

function upper(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/** The outlook as one sentence, its named things linked (BRF-013, guidelines §1). */
function Outlook({ items, more }: { items: OutlookItem[]; more: number }) {
  const t = useT();
  const language = useContext(LanguageContext);
  if (items.length === 0) return <p className={styles.prose}>{t("today.outlook.none")}</p>;
  const money = (minor: number) =>
    new Intl.NumberFormat(language, { style: "currency", currency: "EUR" }).format(minor / 100);
  const date = (iso: string) =>
    new Date(`${iso}T12:00:00`).toLocaleDateString(language, { day: "numeric", month: "long" });
  /** A VAT period from its key: `2026-Q4`, `2026-11` or `2026`. */
  const period = (key: string) => {
    const [year = key, part] = key.split("-");
    if (!part) return t("today.outlook.period.year", { year });
    if (part.startsWith("Q")) return t("today.outlook.period.quarter", { quarter: part.slice(1), year });
    return new Date(`${key}-15T12:00:00`).toLocaleDateString(language, { month: "long", year: "numeric" });
  };
  /** A deadline's words: its well-known key's own, else its label. */
  const known = (item: OutlookItem) => {
    const own = `today.outlook.key.${item.key}`;
    const found = item.key ? t(own) : own;
    return found === own ? (item.what ?? "") : found;
  };
  const parts: ReactNode[] = items.map((item, i) => {
    const linked = item.kind === "vat" ? "vat" : "title";
    const text = t(`today.outlook.${item.kind}`, {
      title: item.title,
      what: item.kind === "vat" ? period(item.what ?? "") : known(item),
      date: date(item.day),
      amount: item.vat ? money(item.vat.minor) : money(0),
      vat: t("today.outlook.vat_words"),
      [linked]: MARK,
    });
    const words = linked === "vat" ? t("today.outlook.vat_words") : item.title;
    const to =
      item.kind === "vat"
        ? "/money"
        : item.kind === "event" && item.event
          ? `/calendar?event=${encodeURIComponent(item.event)}`
          : item.link
            ? placePath(item.link.place, item.link.id)
            : null;
    return (
      <span key={`${item.kind}:${item.title}:${item.day}`} data-outlook-item={item.kind}>
        {withLink(i === 0 ? upper(text) : text, to ? <Link to={to}>{words}</Link> : words)}
      </span>
    );
  });
  if (more > 0) parts.push(<span key="more">{t("today.outlook.more", { count: more })}</span>);
  return (
    <p className={styles.prose} data-outlook>
      {parts.map((part, i) => (
        <Fragment key={i}>
          {i > 0 && (i === parts.length - 1 ? ` ${t("list.and")} ` : ", ")}
          {part}
        </Fragment>
      ))}
      .
    </p>
  );
}

function PutAwayText({ counts }: { counts: PutAway }) {
  const t = useT();
  const parts = (["mail", "papers", "money"] as const).filter((p) => counts[p] > 0);
  if (parts.length === 0 && counts.noise === 0)
    return <p className={styles.prose}>{t("today.put_away.none")}</p>;
  return (
    <p className={styles.prose} data-put-away>
      {parts.length > 0 && (
        <>
          {t("today.put_away.lead")}{" "}
          {parts.map((place, i) => (
            <Fragment key={place}>
              {i > 0 && (i === parts.length - 1 ? ` ${t("list.and")} ` : ", ")}
              <Link to={`/receipt?place=${place}`}>
                {t(`today.put_away.${place}`, { count: counts[place] })}
              </Link>
            </Fragment>
          ))}
          .{" "}
        </>
      )}
      {counts.noise > 0 && (
        <Link to="/receipt?place=mail">{t("today.put_away.noise", { count: counts.noise })}</Link>
      )}
    </p>
  );
}

/** Today (screens.md 1 and 2, BRF-006 to BRF-015): the report, the cards and what was put away. */
export function Today() {
  const t = useT();
  const language = useContext(LanguageContext);
  const { area } = useShell();
  const wide = useWide();
  const navigate = useNavigate();
  const { card: openId } = useParams();
  /** A mail opened from a card's link, over Today (BRF-023.b). */
  const [search] = useSearchParams();
  const mailId = openId ? null : search.get("mail");
  const sub = useSub();
  const titleOf = useTitle();
  const loaded = useAnswer(() => api.call("today.get", { query: { area } }), [area]);
  const [data, setData] = useState<TodayData>();
  const [lines, setLines] = useState<Line[]>([]);
  const [more, setMore] = useState(false);
  const [failing, setFailing] = useState<string>();
  const [error, setError] = useState<string>();
  const [sweep, setSweep] = useState(false);
  const [leaving, setLeaving] = useState<Leaving>();
  const [fresh, setFresh] = useState<ReadonlySet<string>>(new Set());
  const [pressing, setPressing] = useState<string>();

  useEffect(() => {
    if (loaded.data) setData(loaded.data);
  }, [loaded.data]);
  useEffect(() => {
    setMore(false);
  }, [area]);

  const close = useCallback(() => navigate("/"), [navigate]);

  /** Show a new report; cards that come into view unfold where they land. */
  const take = (pressed: Pressed, also: string[] = []) => {
    const before = new Set((data?.cards ?? []).slice(0, more ? undefined : SHOWN).map((c) => c.id));
    const now = pressed.today.cards.slice(0, more ? undefined : SHOWN).map((c) => c.id);
    const opened = new Set([...now.filter((id) => !before.has(id)), ...also]);
    setSweep(data !== undefined && pressed.today.weather !== data.weather);
    setData(pressed.today);
    if (opened.size > 0) {
      setFresh(opened);
      after(FRESH_MS, () => setFresh(new Set()));
    }
  };

  const press = async (card: Card, call: () => Promise<Pressed>, line: Omit<Line, "id"> | null) => {
    if (pressing) return;
    setError(undefined);
    setPressing(card.id);
    try {
      const pressed = await call();
      if (!pressed.done) {
        setFailing(card.id);
        take(pressed);
        return;
      }
      setFailing(undefined);
      if (openId) close();
      if (!line) {
        take(pressed);
        return;
      }
      // The stamp lands on the card, its line opens where the cards end, then the card folds shut (§4 Motion).
      setLeaving({ id: card.id, stamp: line.stamp });
      setLines((now) => [{ id: card.id, ...line, fresh: true }, ...now.filter((l) => l.id !== card.id)]);
      after(LEAVE_MS, () => {
        setLeaving(undefined);
        setLines((now) => now.map((l) => (l.id === card.id ? { ...l, fresh: false } : l)));
        // A choice that left something to do comes back as that todo (BRF-028).
        take(pressed, pressed.today.cards.some((c) => c.id === card.id) ? [card.id] : []);
      });
    } catch (found) {
      if (found instanceof ApiError && found.status === 409) {
        loaded.reload();
        setError(t("error.not_found"));
      } else setError(t("error.failed"));
    } finally {
      setPressing(undefined);
    }
  };

  const query = { area };
  const presses: Presses = {
    open: (card) => navigate(`/card/${encodeURIComponent(card.id)}`),
    done: (card) =>
      press(card, () => api.call("today.done", { params: { card: card.id }, query }), {
        stamp: card.problem ? "fixed" : card.stamp,
        text: card.problem
          ? t("today.line.fixed", { title: titleOf(card).replace(/\.$/, "") })
          : t("today.line.done", { title: titleOf(card) }),
        undo: !card.problem,
      }),
    skip: (card) =>
      press(card, () => api.call("today.not_needed", { params: { card: card.id }, query }), {
        stamp: "removed",
        text: t("today.line.not_needed", { title: titleOf(card) }),
        undo: true,
      }),
    answer: (card, answer) => {
      const label = card.answers.find((a) => a.id === answer);
      press(card, () => api.call("today.answer", { params: { card: card.id }, query, body: { answer } }), {
        stamp: "noted",
        text: t("today.line.answered", { answer: label?.label ?? t(`answer.${answer}`) }),
        undo: true,
      });
    },
    later: (card, until: Until) =>
      press(card, () => api.call("today.later", { params: { card: card.id }, query, body: { until } }), {
        stamp: "later",
        text: t(`later.${until}`, { title: lower(titleOf(card)) }),
        undo: true,
      }),
  };
  const drop = (card: Card, fromMail: boolean) =>
    press(card, () => api.call("today.not_for_me", { params: { card: card.id }, query }), {
      stamp: "removed",
      text: t(fromMail ? "today.line.dropped.mail" : "today.line.dropped"),
      undo: true,
    });
  const answerUpdate = async (answer: "not_now" | "tonight") => {
    setError(undefined);
    try {
      if (answer === "not_now") await api.call("today.update", { body: { show: false } });
      else await updateTonight(true);
      const line: Line = {
        id: "update",
        stamp: answer === "not_now" ? "put_away" : "noted",
        text: t(`today.line.update.${answer}`),
        undo: true,
        update: answer,
      };
      setLines((now) => [line, ...now.filter((l) => l.id !== line.id)]);
      await loaded.reload();
    } catch {
      setError(t("error.failed"));
    }
  };
  const undo = async (line: Line) => {
    setError(undefined);
    try {
      if (line.update) {
        if (line.update === "not_now") await api.call("today.update", { body: { show: true } });
        else await updateTonight(false);
        await loaded.reload();
      } else if (line.away) {
        const { mail, always } = line.away;
        await mailApi.call("mail.always_away_undo", { params: { mail }, body: always });
        await loaded.reload();
      } else take(await api.call("today.undo", { params: { card: line.id }, query }), [line.id]);
      setLines((now) => now.map((l) => (l === line ? { ...l, folding: true } : l)));
      after(UNDO_MS, () => setLines((now) => now.filter((l) => l.id !== line.id || !l.folding)));
    } catch {
      setError(t("error.failed"));
    }
  };

  if (!data) {
    return loaded.error ? <p className={styles.prose}>{t("error.unreachable")}</p> : <Waiting />;
  }
  const shown = more ? data.cards : data.cards.slice(0, SHOWN);
  const hidden = data.cards.length - shown.length;
  const date = new Date(`${data.today}T12:00:00`).toLocaleDateString(language, {
    weekday: "short",
    day: "numeric",
    month: "short",
  });
  return (
    <div className={styles.today} data-screen="today" data-weather={data.weather}>
      <div className={styles.lead}>
        <TopNote>
          <p className={styles.date} data-first-line>
            {t("today.date", { date })}
          </p>
        </TopNote>
        <Headline sweep={sweep}>{t(`weather.${data.weather}`)}</Headline>
        <p
          key={sweep ? `${data.weather}:new` : data.weather}
          className={`${styles.sub} ${sweep ? styles.drop : ""}`}
        >
          {sub(data)}
        </p>
        <section aria-label={t("today.cards")} className={styles.cards}>
          {data.cards.length === 0 ? (
            data.update ? null : (
              <p className={styles.empty} data-nothing>
                {lines.length > 0 ? t("quirk.last_card") : t("quirk.nothing_needs_you")}
              </p>
            )
          ) : (
            <div className={styles.deck}>
              {shown.map((card) => (
                <Fold
                  key={card.id}
                  state={leaving?.id === card.id ? "shut" : fresh.has(card.id) ? "open" : undefined}
                >
                  <CardView
                    card={card}
                    today={data.today}
                    current={
                      card.id === openId ||
                      (mailId !== null && card.goes_to?.place === "mail" && card.goes_to.id === mailId)
                    }
                    leaving={leaving?.id === card.id ? leaving.stamp : undefined}
                    stillFails={failing === card.id}
                    busy={pressing === card.id}
                    presses={presses}
                    mailAt={(id) => `/?mail=${encodeURIComponent(id)}`}
                  />
                </Fold>
              ))}
            </div>
          )}
          {hidden > 0 && (
            <Button
              kind="plain"
              onClick={() => {
                setFresh(new Set(data.cards.slice(SHOWN).map((c) => c.id)));
                setMore(true);
                after(FRESH_MS, () => setFresh(new Set()));
              }}
            >
              {t("more", { count: hidden })}
            </Button>
          )}
          {data.update && (
            <UpdateNotice
              update={data.update}
              onTonight={() => answerUpdate("tonight")}
              onNotNow={() => answerUpdate("not_now")}
            />
          )}
          {error && (
            <p role="alert" className={styles.late}>
              {error}
            </p>
          )}
          {lines.map((line) => (
            <Fold key={line.id} state={line.folding ? "shutNow" : line.fresh ? "openLate" : undefined}>
              <DoneLine
                stamp={line.stamp}
                text={line.text}
                late={line.fresh}
                onUndo={line.undo && !line.folding ? () => undo(line) : undefined}
              />
            </Fold>
          ))}
        </section>
        {!wide && <TodayEvents events={data.events} day={data.today} onChange={loaded.reload} />}
      </div>
      <div className={styles.side}>
        {wide && <TodayEvents events={data.events} day={data.today} onChange={loaded.reload} />}
        <section>
          <Label>{t("section.outlook")}</Label>
          <Outlook items={data.outlook} more={data.outlook_more} />
        </section>
        <section>
          <Label>{t("section.put_away")}</Label>
          <PutAwayText counts={data.put_away} />
        </section>
      </div>
      {openId && <OpenedCard id={openId} onClose={close} presses={presses} onDrop={drop} />}
      {mailId && (
        <OpenedMail
          key={mailId}
          id={mailId}
          onClose={close}
          onPutAway={(row, _subject, always) => {
            if (always) {
              const id = `away:${row.id}`;
              const text = t("mail.always_away.line");
              const away = { mail: row.id, always };
              setLines((now) => [
                { id, stamp: "put_away", text, undo: true, away },
                ...now.filter((l) => l.id !== id),
              ]);
            }
            close();
            loaded.reload();
          }}
          onMoved={loaded.reload}
        />
      )}
    </div>
  );
}
