import { Fragment, useCallback, useContext, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { ApiError } from "../../app/api";
import { LanguageContext, useT } from "../../app/i18n";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { Button } from "../../ui/Button";
import { DoneLine } from "../../ui/Done";
import type { StampWord } from "../../ui/Stamp";
import { Headline, Label } from "../../ui/Type";
import { api } from "./api";
import { CardView, day, type Presses } from "./CardView";
import type { Card, OutlookItem, Pressed, PutAway, Today as TodayData } from "./contract";
import type { Until } from "./Later";
import { OpenedCard } from "./OpenedCard";
import styles from "./Today.module.css";

const SHOWN = 3;

interface Line {
  card: Card;
  stamp: StampWord;
  text: string;
  undo: boolean;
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

function Outlook({ items, more }: { items: OutlookItem[]; more: number }) {
  const t = useT();
  const language = useContext(LanguageContext);
  if (items.length === 0) return <p className={styles.prose}>{t("today.outlook.none")}</p>;
  const money = (minor: number) =>
    new Intl.NumberFormat(language, { style: "currency", currency: "EUR" }).format(minor / 100);
  return (
    <p className={styles.prose} data-outlook>
      {items.map((item, i) => (
        <Fragment key={`${item.kind}:${item.title}:${item.day}`}>
          {i > 0 && "; "}
          <span data-outlook-item={item.kind}>
            {t(`today.outlook.${item.kind}`, {
              title: item.title,
              what: item.what ?? "",
              date: day(item.day, language),
              amount: item.vat ? money(item.vat.minor) : money(0),
            })}
          </span>
        </Fragment>
      ))}
      {more > 0 && `; ${t("today.outlook.more", { count: more })}`}.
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
  const navigate = useNavigate();
  const { card: openId } = useParams();
  const sub = useSub();
  const loaded = useAnswer(() => api.call("today.get", { query: { area } }), [area]);
  const [data, setData] = useState<TodayData>();
  const [lines, setLines] = useState<Line[]>([]);
  const [more, setMore] = useState(false);
  const [failing, setFailing] = useState<string>();
  const [error, setError] = useState<string>();
  const [sweep, setSweep] = useState(false);

  useEffect(() => {
    if (loaded.data) setData(loaded.data);
  }, [loaded.data]);
  useEffect(() => {
    setMore(false);
  }, [area]);

  const close = useCallback(() => navigate("/"), [navigate]);

  const take = (pressed: Pressed) => {
    setSweep(data !== undefined && pressed.today.weather !== data.weather);
    setData(pressed.today);
  };

  const press = async (card: Card, call: () => Promise<Pressed>, line: Omit<Line, "card"> | null) => {
    setError(undefined);
    try {
      const pressed = await call();
      if (!pressed.done) {
        setFailing(card.id);
        take(pressed);
        return;
      }
      setFailing(undefined);
      if (openId) close();
      if (line) setLines((now) => [{ card, ...line }, ...now.filter((l) => l.card.id !== card.id)]);
      take(pressed);
    } catch (found) {
      if (found instanceof ApiError && found.status === 409) {
        loaded.reload();
        setError(t("error.not_found"));
      } else setError(t("error.failed"));
    }
  };

  const query = { area };
  const presses: Presses = {
    open: (card) => navigate(`/card/${encodeURIComponent(card.id)}`),
    done: (card) =>
      void press(card, () => api.call("today.done", { params: { card: card.id }, query }), {
        stamp: card.problem ? "fixed" : card.stamp,
        text: card.problem
          ? t("today.line.fixed", { title: card.title })
          : t("today.line.done", { title: card.title }),
        undo: !card.problem,
      }),
    answer: (card, answer) => {
      const label = card.answers.find((a) => a.id === answer);
      void press(
        card,
        () => api.call("today.answer", { params: { card: card.id }, query, body: { answer } }),
        {
          stamp: "noted",
          text: t("today.line.answered", { answer: label?.label ?? t(`answer.${answer}`) }),
          undo: true,
        },
      );
    },
    later: (card, until: Until) =>
      void press(card, () => api.call("today.later", { params: { card: card.id }, query, body: { until } }), {
        stamp: "later",
        text: t(until === "tomorrow" ? "later.tomorrow" : "later.next_week", { title: lower(card.title) }),
        undo: true,
      }),
  };
  const drop = (card: Card) =>
    void press(card, () => api.call("today.not_for_me", { params: { card: card.id }, query }), {
      stamp: "done",
      text: t("today.line.dropped"),
      undo: true,
    });
  const undo = async (line: Line) => {
    setError(undefined);
    try {
      take(await api.call("today.undo", { params: { card: line.card.id }, query }));
      setLines((now) => now.filter((l) => l !== line));
    } catch {
      setError(t("error.failed"));
    }
  };

  if (!data) {
    return <p className={styles.prose}>{loaded.error ? t("error.unreachable") : t("loading")}</p>;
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
        <p className={styles.date}>{t("today.date", { date })}</p>
        <Headline sweep={sweep}>{t(`weather.${data.weather}`)}</Headline>
        <p className={styles.sub}>{sub(data)}</p>
        <section aria-label={t("today.cards")} className={styles.cards}>
          {data.cards.length === 0 ? (
            <p className={styles.empty} data-nothing>
              {lines.length > 0 ? t("quirk.last_card") : t("quirk.nothing_needs_you")}
            </p>
          ) : (
            shown.map((card) => (
              <CardView
                key={card.id}
                card={card}
                today={data.today}
                current={card.id === openId}
                leaving={undefined}
                stillFails={failing === card.id}
                presses={presses}
              />
            ))
          )}
          {hidden > 0 && (
            <Button kind="plain" onClick={() => setMore(true)}>
              {t("more", { count: hidden })}
            </Button>
          )}
          {error && (
            <p role="alert" className={styles.late}>
              {error}
            </p>
          )}
          {lines.map((line) => (
            <DoneLine
              key={line.card.id}
              stamp={line.stamp}
              text={line.text}
              onUndo={line.undo ? () => void undo(line) : undefined}
            />
          ))}
        </section>
      </div>
      <div className={styles.side}>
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
    </div>
  );
}
