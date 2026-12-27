import { useCallback, useContext, useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router";
import { client, mocked } from "../../app/api";
import { factKey, factValue } from "../../app/facts";
import { LanguageContext, useT } from "../../app/i18n";
import { placePath } from "../../app/places";
import type { ScreenRoute } from "../../app/routes";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { Button, OpenLink } from "../../ui/Button";
import { useFindField } from "../../ui/FindField";
import { Opened } from "../../ui/Opened";
import { Press } from "../../ui/Press";
import { Card, Sheet } from "../../ui/Sheet";
import { InShort, PLACE_ICON, Related, Section } from "../../ui/Side";
import { type StepLine, Steps } from "../../ui/Steps";
import { Label, Prose } from "../../ui/Type";
import type { OnPress } from "../../ui/usePress";
import { useWide } from "../../ui/useWide";
import { SheetQuestions, useSheetCards } from "../today/SheetCards";
import {
  type Answered,
  type Endpoints,
  endpoints,
  type Match,
  type Matches,
  type Step,
  type Subject,
  type Turn,
} from "./contract";
import styles from "./Find.module.css";
import { money, shortDay } from "./format";

const api = client<Endpoints>(endpoints);

type Place = "mail" | "papers" | "money";
const GROUPS = ["subjects", "mail", "papers", "money"] as const;
const DEBOUNCE_MS = 150;

function isPlace(value: string | null): value is Place {
  return value === "mail" || value === "papers" || value === "money";
}

function subLine(m: Match): string {
  const parts: string[] = [];
  if (m.kind !== "money" && m.amount) parts.push(money(m.amount));
  if (m.day) parts.push(shortDay(m.day));
  if (m.line) parts.push(m.line);
  return parts.join(" · ");
}

/** A person or thing, with "What I know" unfolding in place (SRH-015). */
function SubjectRow({ match }: { match: Match }) {
  const t = useT();
  const [open, setOpen] = useState(false);
  const [known, setKnown] = useState<Subject>();
  const [shown, setShown] = useState<Set<string>>(new Set());
  const toggle = () => {
    if (!open && !known) void api.call("find.subject", { params: { subject: match.id } }).then(setKnown);
    setOpen(!open);
  };
  return (
    <Card area={match.area} data-match="subject">
      <span className={styles.rowTitle}>{match.title}</span>
      <span className={styles.rowSub}>{match.line}</span>
      {open && known && (
        <dl className={styles.facts} data-what-i-know>
          {known.knows.map((k) => (
            <div key={k.id} className={styles.fact}>
              <dt>{k.sensitive ? t("find.sensitive") : (k.label ?? "")}</dt>
              <dd>
                {k.sensitive && !shown.has(k.id) ? (
                  <button
                    type="button"
                    className={styles.plain}
                    onClick={() => setShown(new Set([...shown, k.id]))}
                  >
                    {t("find.show")}
                  </button>
                ) : (
                  k.text
                )}
              </dd>
            </div>
          ))}
          <div className={styles.fact}>
            <dt>{t("find.with_me")}</dt>
            <dd>
              {t("find.with_me.counts", { papers: known.papers, mail: known.mail, money: known.money })}
            </dd>
          </div>
        </dl>
      )}
      <button type="button" className={styles.plain} aria-expanded={open} onClick={toggle}>
        {open ? t("find.less") : t("find.what_i_know")}
      </button>
    </Card>
  );
}

function MatchRow({ match, current, onOpen }: { match: Match; current: boolean; onOpen: () => void }) {
  const title =
    match.kind === "money" && match.amount ? `${match.title}, ${money(match.amount)}` : match.title;
  return (
    <Card area={match.area} current={current} className={styles.row} data-match={match.kind}>
      <button type="button" className={styles.rowButton} onClick={onOpen}>
        <span className={styles.rowTitle}>{title}</span>
        <span className={styles.rowSub}>{subLine(match)}</span>
      </button>
    </Card>
  );
}

function Groups({
  found,
  open,
  onOpen,
  inPlace,
}: {
  found: Matches;
  open: string | null;
  onOpen: (id: string) => void;
  inPlace: (place: Place) => void;
}) {
  const t = useT();
  return (
    <>
      {GROUPS.map((name) => {
        const group = found[name];
        if (group.matches.length === 0) return null;
        return (
          <section key={name} className={styles.group} data-group={name}>
            <Label>{t(`find.group.${name}`)}</Label>
            {group.matches.map((m) =>
              m.kind === "subject" ? (
                <SubjectRow key={m.id} match={m} />
              ) : (
                <MatchRow key={m.id} match={m} current={open === m.id} onOpen={() => onOpen(m.id)} />
              ),
            )}
            {group.more > 0 &&
              (isPlace(name) ? (
                <button type="button" className={styles.plain} onClick={() => inPlace(name)}>
                  {t("find.more", { count: group.more })}
                </button>
              ) : (
                <span className={styles.more}>{t("find.more", { count: group.more })}</span>
              ))}
          </section>
        );
      })}
    </>
  );
}

type T = ReturnType<typeof useT>;

/** A step in words: a search with what it found, else the tool, what about, and what came of it. */
function stepText(t: T, step: Step): string {
  const found = /^(\d+) found$/.exec(step.summary);
  const result = found ? t("find.step.found", { count: Number(found[1]) }) : step.summary;
  if (step.tool === "search.find" && step.about)
    return t("find.step.searched", { about: step.about, result });
  return [step.tool, step.about, result].filter(Boolean).join(" · ");
}

function lines(t: T, steps: Step[]): StepLine[] {
  return steps.map((s, n) => ({ key: `${n}-${s.tool}`, text: stepText(t, s), failed: s.failed }));
}

/** What an answer that runs has said so far (CHT-022, CHT-023): its steps, what it does now, its thinking. */
interface Live {
  steps: Step[];
  now: "hiding" | "thinking";
  thinking: string;
}

const NOTHING_YET: Live = { steps: [], now: "thinking", thinking: "" };

/**
 * Follow the conversation's running answer over server-sent events, from its first step, also after
 * coming back to it (CHT-021); fetch the conversation again once it ends.
 */
function useLive(answer: Answered | undefined, reload: () => void): Live | undefined {
  const [live, setLive] = useState<Live>();
  const running = answer?.turns.some((turn) => turn.state === "running") ?? false;
  const id = answer?.id;
  useEffect(() => {
    if (!id || !running || mocked() || typeof EventSource === "undefined") {
      setLive(undefined);
      return;
    }
    let seen = NOTHING_YET;
    setLive(seen);
    const put = (next: Partial<Live>) => {
      seen = { ...seen, ...next };
      setLive(seen);
    };
    const source = new EventSource(`/api/find/answers/${encodeURIComponent(id)}/events`);
    const data = (event: Event) =>
      JSON.parse((event as MessageEvent<string>).data) as Record<string, unknown>;
    source.addEventListener("hiding_names", () => put({ now: "hiding" }));
    source.addEventListener("model", () => put({ now: "thinking" }));
    source.addEventListener("tool", (event) => {
      const got = data(event);
      const step: Step = {
        tool: String(got.tool ?? ""),
        about: String(got.about ?? ""),
        summary: String(got.summary ?? ""),
        failed: "error" in got,
      };
      put({ steps: [...seen.steps, step], now: "thinking" });
    });
    source.addEventListener("thinking", (event) => {
      const text = String(data(event).text ?? "");
      put({ thinking: seen.thinking ? `${seen.thinking}\n\n${text}` : text });
    });
    source.addEventListener("end", () => {
      source.close();
      reload();
    });
    source.onerror = () => {
      // The stream broke (the app went away, a proxy cut it): look again rather than wait for ever.
      source.close();
      reload();
    };
    return () => source.close();
  }, [id, running, reload]);
  return live;
}

/** One question and its answer: the steps live, then the reply with "How I found this" (CHT-022). */
function TurnView({
  turn,
  live,
  open,
  onAgain,
  onOpen,
}: {
  turn: Turn;
  live: Live | undefined;
  open: string | null;
  onAgain: OnPress;
  onOpen: (id: string) => void;
}) {
  const t = useT();
  const [how, setHow] = useState(false);
  const running = turn.state === "running";
  const steps = running ? (live?.steps ?? []) : turn.steps;
  const showSteps = running || turn.state === "stopped" || how;
  return (
    <div className={styles.turn} data-turn={turn.state}>
      <p className={styles.question}>{turn.question}</p>
      {turn.state === "answered" && turn.steps.length > 0 && (
        <button type="button" className={styles.plain} aria-expanded={how} onClick={() => setHow(!how)}>
          {how ? t("find.how_hide") : t("find.how_found", { count: turn.steps.length })}
        </button>
      )}
      {showSteps && (
        <Steps
          lines={lines(t, steps)}
          now={running ? t(live?.now === "hiding" ? "find.now.hiding" : "find.now.thinking") : undefined}
          thinking={running ? live?.thinking : undefined}
        />
      )}
      {turn.state === "stopped" && (
        <div className={styles.stopped} data-stopped>
          <span>{t("find.stopped")}</span>
          <Press className={styles.plain} onClick={onAgain}>
            {t("find.ask_again")}
          </Press>
        </div>
      )}
      {turn.state === "waiting" && (
        <Prose>
          {t("find.waiting")} {turn.text}
        </Prose>
      )}
      {turn.state === "answered" && <Answer turn={turn} open={open} onOpen={onOpen} />}
    </div>
  );
}

/**
 * autodo's answer in prose, with where it came from (CHT-017, CHT-020). A source opens in place, beside the
 * conversation, as a match does (CHT-018).
 */
function Answer({ turn, open, onOpen }: { turn: Turn; open: string | null; onOpen: (id: string) => void }) {
  const t = useT();
  return (
    <div className={styles.answer} data-answer>
      <p className={styles.prose}>{turn.known ? turn.text : t("find.not_known")}</p>
      <Related
        label={t("find.where_from")}
        items={turn.sources.map((s) => ({
          key: `${s.place}:${s.id}`,
          icon: PLACE_ICON[s.place],
          label: s.title,
          where: t(`place.${s.place}`),
          onOpen: () => onOpen(s.id),
          current: open === s.id,
        }))}
      />
    </div>
  );
}

/** The box under the answer to ask on; Stop while an answer runs (CHT-024, CHT-025). */
function AskOn({
  running,
  onAsk,
  onStop,
}: {
  running: boolean;
  onAsk: (question: string) => Promise<void>;
  onStop: OnPress;
}) {
  const t = useT();
  const [text, setText] = useState("");
  return (
    <form
      className={styles.askOn}
      data-ask-on
      onSubmit={(event) => {
        event.preventDefault();
        if (running || !text.trim()) return;
        void onAsk(text).then(() => setText(""));
      }}
    >
      <input
        type="text"
        className={styles.askOnField}
        aria-label={t("find.ask_on")}
        placeholder={t("find.ask_on")}
        autoComplete="off"
        value={text}
        disabled={running}
        onChange={(event) => setText(event.target.value)}
      />
      {running ? (
        <Press className={styles.stop} onClick={onStop}>
          <span aria-hidden="true" className={styles.stopMark} />
          {t("find.stop")}
        </Press>
      ) : (
        <Button kind="act" type="submit">
          {t("find.ask")}
        </Button>
      )}
    </form>
  );
}

/** The conversation: each question with its answer, then the box to ask on. */
function Conversation({
  answer,
  live,
  open,
  onAsk,
  onStop,
  onOpen,
}: {
  answer: Answered;
  live: Live | undefined;
  open: string | null;
  onAsk: (question: string) => Promise<void>;
  onStop: OnPress;
  onOpen: (id: string) => void;
}) {
  const running = answer.turns.some((turn) => turn.state === "running");
  return (
    <div className={styles.conversation} data-conversation>
      {answer.turns.map((turn, n) => (
        <TurnView
          key={n}
          turn={turn}
          live={turn.state === "running" ? live : undefined}
          open={open}
          onAgain={() => onAsk(turn.question)}
          onOpen={onOpen}
        />
      ))}
      <AskOn running={running} onAsk={onAsk} onStop={onStop} />
    </div>
  );
}

/** Find with nothing typed: the recent chats, Show all for every earlier one, then things to try (CHT-019, SRH-017). */
function Empty({ onTry, onAsked }: { onTry: (q: string) => void; onAsked: (id: string) => void }) {
  const t = useT();
  const [all, setAll] = useState(false);
  const before = useAnswer(() => api.call("find.asked", { query: { all: all || undefined } }), [all]);
  return (
    <div className={styles.empty}>
      {before.data && before.data.asked.length > 0 && (
        <section data-recent-chats>
          <Label>{t("find.recent_chats")}</Label>
          <ul className={styles.asked}>
            {before.data.asked.map((a) => (
              <li key={a.id}>
                <button type="button" className={styles.askedButton} onClick={() => onAsked(a.id)}>
                  <span className={styles.askedQuestion}>{a.question}</span>
                  <span className={styles.rowSub}>{shortDay(a.at)}</span>
                </button>
              </li>
            ))}
          </ul>
          {before.data.more > 0 && (
            <button type="button" className={styles.plain} aria-expanded={false} onClick={() => setAll(true)}>
              {t("find.show_all", { count: before.data.asked.length + before.data.more })}
            </button>
          )}
        </section>
      )}
      {before.data && before.data.tries.length > 0 && (
        <section>
          <Label>{t("find.try")}</Label>
          <div className={styles.tries}>
            {before.data.tries.map((q) => (
              <button key={q} type="button" className={styles.try} onClick={() => onTry(q)}>
                {q}
              </button>
            ))}
          </div>
        </section>
      )}
      <Prose>{t("find.how")}</Prose>
    </div>
  );
}

/** A mail, paper or payment opened in place, with a way to its place (SRH-016). */
function OpenedMatch({ id, onClose }: { id: string; onClose: () => void }) {
  const t = useT();
  const language = useContext(LanguageContext);
  const found = useAnswer(() => api.call("find.item", { params: { item: id } }), [id]);
  const questions = useSheetCards(found.reload);
  const item = found.data;
  if (!item) return null;
  const place = t(`place.${item.place}`);
  return (
    <Opened title={item.title} meta={t("find.found_in", { place })} onClose={onClose}>
      {item.short && <InShort>{item.short}</InShort>}
      <SheetQuestions
        cards={item.questions}
        sheet={questions}
        mail={item.place === "mail" ? item.link.id : undefined}
      />
      <Section icon={PLACE_ICON[item.place]} label={place} data-found-facts>
        <Sheet className={styles.foundBox}>
          <dl className={`${styles.facts} ${styles.foundFacts}`}>
            {item.facts.map((f) => (
              <div key={f.key} className={styles.fact}>
                <dt data-autodo-wrote={!f.word || undefined}>{factKey(t, f)}</dt>
                <dd>{factValue(t, f, language)}</dd>
              </div>
            ))}
          </dl>
        </Sheet>
      </Section>
      <div className={styles.foundOpen}>
        <OpenLink to={placePath(item.link.place, item.link.id)}>{t(`find.open_in.${item.place}`)}</OpenLink>
      </div>
      <Prose>{t("find.short_version")}</Prose>
    </Opened>
  );
}

/** Find or ask (screens.md 7, SRH-017): one field; a word finds, a question gets an answer. */
function Find() {
  const t = useT();
  const wide = useWide();
  const { area } = useShell();
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();
  const location = useLocation();
  /** Where Find was opened from: Close and Escape go back there (SRH-017). */
  const from = (location.state as { from?: string } | null)?.from ?? "/";
  // The field keeps what is typed itself and writes it to the address as it goes, so fast typing loses no key
  // while the address catches up.
  // The frame's find field stays where it is and Find drives it (SRH-017); what it holds is `q`.
  const {
    text: q,
    setText: setQ,
    input: field,
  } = useFindField({
    change: (text) => change({ q: text, asked: null, open: null }),
    submit: () => {
      if (words >= 2) void ask(q);
    },
    clear: () => change({ q: null, asked: null, open: null }),
  });
  const inParam = params.get("in");
  const place = isPlace(inParam) ? inParam : null;
  const asked = params.get("asked");
  const open = params.get("open");
  const [found, setFound] = useState<Matches>();
  const [answer, setAnswer] = useState<Answered>();
  const [thinking, setThinking] = useState(false);
  const reload = useCallback(() => {
    if (!asked) return;
    void api.call("find.answer", { params: { conversation: asked } }).then(setAnswer);
  }, [asked]);
  const live = useLive(answer?.id === asked ? answer : undefined, reload);

  const address = useCallback(
    (next: Record<string, string | null>) =>
      setParams(
        (current) => {
          const made = new URLSearchParams(current);
          for (const [key, value] of Object.entries(next)) {
            if (value) made.set(key, value);
            else made.delete(key);
          }
          return made;
        },
        { replace: true, state: location.state },
      ),
    [setParams, location.state],
  );
  const change = (next: Record<string, string | null>) => {
    if ("q" in next) setQ(next.q ?? "");
    address(next);
  };

  useEffect(() => {
    const given = params.get("q") ?? "";
    if (!q && given) setQ(given); // back at Find's address, with the words it had
    const input = field.current;
    if (!input || document.activeElement === input) return;
    input.focus();
    input.setSelectionRange(input.value.length, input.value.length);
  }, []);

  // Words typed while Find was still opening reach the field first; the address follows them here (SRH-017).
  // Only the address: the field may hold more words by now.
  useEffect(() => {
    if (q && q !== (params.get("q") ?? "")) address({ q });
  }, [q]);

  useEffect(() => {
    if (!q.trim() || asked) {
      setFound(undefined);
      return;
    }
    let live = true;
    const timer = setTimeout(() => {
      void api.call("find.search", { query: { q, area, place } }).then((got) => {
        if (live) setFound(got);
      });
    }, DEBOUNCE_MS);
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [q, area, place, asked]);

  useEffect(() => {
    if (!asked) {
      setAnswer(undefined);
      return;
    }
    if (answer?.id === asked) return;
    let live = true;
    void api.call("find.answer", { params: { conversation: asked } }).then((got) => {
      if (live) setAnswer(got);
    });
    return () => {
      live = false;
    };
  }, [asked, answer?.id]);

  useEffect(() => {
    if (open) return; // Escape closes what is opened in place first
    const key = (event: KeyboardEvent) => {
      if (event.key !== "Escape" || event.defaultPrevented) return;
      event.preventDefault(); // a search field would empty itself, and Find with it, on the way out
      field.current?.blur(); // so that the next focus opens Find again
      navigate(from);
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [open, from, navigate, field]);

  const ask = async (question: string) => {
    const text = question.trim();
    if (!text) return;
    setThinking(true);
    setAnswer(undefined);
    change({ q: text, open: null, asked: null });
    try {
      const got = await api.call("find.ask", { body: { question: text, area } });
      setAnswer(got);
      change({ asked: got.id });
    } finally {
      setThinking(false);
    }
  };

  const askOn = async (question: string) => {
    if (!answer) return;
    const got = await api.call("find.ask_on", {
      params: { conversation: answer.id },
      body: { question: question.trim() },
    });
    setAnswer(got);
  };

  const stop = () => {
    if (!answer) return;
    return api.call("find.stop", { params: { conversation: answer.id } }).then(setAnswer);
  };

  const typing = q.trim().length > 0 && !asked && !thinking;
  const words = q.trim().split(/\s+/).filter(Boolean).length;
  const canAsk = typing && (found?.can_ask ?? words >= 2);
  const nothing =
    typing && found !== undefined && GROUPS.every((g) => found[g].matches.length === 0) && words < 2;

  return (
    <section className={styles.find} aria-labelledby="find-title">
      <div className={styles.head} data-first-line>
        <h1 id="find-title" className={wide ? "visually-hidden" : styles.title}>
          {t("find.title")}
        </h1>
        {!wide && (
          <Link to={from} className={styles.close}>
            {t("find.close")}
          </Link>
        )}
      </div>
      {place && (
        <p className={styles.inPlace}>
          {t(`find.in.${place}`)}{" "}
          <button type="button" className={styles.plain} onClick={() => change({ in: null })}>
            {t("find.everywhere")}
          </button>
        </p>
      )}

      {!q && !asked && !thinking && (
        <Empty
          onTry={(text) => change({ q: text })}
          onAsked={(id) => change({ asked: id, q: null, open: null })}
        />
      )}

      {typing && (
        <div className={styles.results} aria-live="polite">
          {canAsk && (
            <Sheet className={styles.offer} data-ask-offer>
              <span>{t("find.ask_offer")}</span>
              <Button kind="act" onClick={() => ask(q)}>
                {t("find.ask")}
              </Button>
            </Sheet>
          )}
          {found && (
            <Groups
              found={found}
              open={open}
              onOpen={(id) => change({ open: id })}
              inPlace={(p) => change({ in: p })}
            />
          )}
          {nothing && <Prose>{t("find.nothing")}</Prose>}
        </div>
      )}

      {(thinking || asked) && (
        <div className={styles.results}>
          {thinking && <p className={styles.thinking}>{t("find.thinking")}</p>}
          {answer && !thinking && (
            <Conversation
              answer={answer}
              live={live}
              open={open}
              onAsk={askOn}
              onStop={stop}
              onOpen={(id) => change({ open: id })}
            />
          )}
        </div>
      )}

      {open && <OpenedMatch id={open} onClose={() => change({ open: null })} />}
    </section>
  );
}

export const route: ScreenRoute = {
  path: "/find",
  element: <Find />,
};
