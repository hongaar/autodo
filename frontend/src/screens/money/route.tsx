import { useCallback, useContext, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router";
import { client } from "../../app/api";
import { LanguageContext, useT } from "../../app/i18n";
import { placePath } from "../../app/places";
import type { ScreenRoute } from "../../app/routes";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { Button, OpenLink } from "../../ui/Button";
import { DoneLine } from "../../ui/Done";
import { Icon } from "../../ui/Icon";
import { Opened } from "../../ui/Opened";
import { Tag } from "../../ui/Pill";
import { Card, Sheet } from "../../ui/Sheet";
import { InShort, Related, Section } from "../../ui/Side";
import type { StampWord } from "../../ui/Stamp";
import { Label, Prose, Title } from "../../ui/Type";
import { Waiting } from "../../ui/Waiting";
import { SheetCards, useSheetCards } from "../today/SheetCards";
import {
  type Account,
  type Money as Amount,
  type Choice,
  type Endpoints,
  endpoints,
  type Maybe,
  type PaymentRow,
  type Payments,
  type Sentence,
} from "./contract";
import styles from "./Money.module.css";

const api = client<Endpoints>(endpoints);

/** Minor units as decimal text, without floats (P10): `-14210` in EUR is `"-142.10"`. */
export function decimal(minor: number, digits: number): string {
  const sign = minor < 0 ? "-" : "";
  const text = String(Math.abs(minor)).padStart(digits + 1, "0");
  return digits ? `${sign}${text.slice(0, -digits)}.${text.slice(-digits)}` : `${sign}${text}`;
}

function useFormat() {
  const language = useContext(LanguageContext);
  return useMemo(() => {
    const amount = (m: Amount, signed = false) => {
      const format = new Intl.NumberFormat(language, {
        style: "currency",
        currency: m.currency,
        signDisplay: signed ? "exceptZero" : "auto",
      });
      const digits = format.resolvedOptions().maximumFractionDigits ?? 2;
      // A decimal string keeps every cent exact; Intl formats strings as decimals.
      return format.format(decimal(m.minor, digits) as unknown as number);
    };
    const day = (iso: string, long = false) =>
      new Intl.DateTimeFormat(language, {
        day: "numeric",
        month: long ? "long" : "short",
        year: long ? "numeric" : undefined,
        timeZone: "UTC",
      }).format(new Date(`${iso}T00:00:00Z`));
    return { amount, day };
  }, [language]);
}

function sentenceText(s: Sentence, t: ReturnType<typeof useT>, f: ReturnType<typeof useFormat>): string {
  if (s.kind === "vat") return t("money.vat", { day: s.due ? f.day(s.due, true) : "" });
  if (s.kind === "worth") {
    if (!s.change) return t("money.worth");
    if (s.change.minor === 0) return t("money.worth.same");
    const change = f.amount({ ...s.change, minor: Math.abs(s.change.minor) });
    return t(s.change.minor > 0 ? "money.worth.more" : "money.worth.less", { change });
  }
  return t(`money.${s.kind}`);
}

/** One sentence with its highlighted figure, and "How so?" that unfolds what is behind it (LED-022). */
function Line({ sentence, accounts }: { sentence: Sentence; accounts: Account[] }) {
  const t = useT();
  const f = useFormat();
  const [open, setOpen] = useState(false);
  const empty = (sentence.kind === "to_pay" || sentence.kind === "owed") && sentence.behind.length === 0;
  const name = (id: string | null, text: string) => {
    const found = accounts.find((a) => a.id === id);
    if (found?.kind === "holding" && found.name) return found.name;
    return id?.startsWith("bank:") || found?.kind === "bank" ? t("money.account", { number: text }) : text;
  };
  if (empty) {
    return (
      <div className={styles.line} data-sentence={sentence.kind}>
        <p className={styles.sentence}>{t(`money.${sentence.kind}.none`)}</p>
      </div>
    );
  }
  const list = `behind-${sentence.kind}`;
  return (
    <div className={styles.line} data-sentence={sentence.kind}>
      <p className={styles.sentence}>
        <mark className={styles.figure}>{f.amount(sentence.amount)}</mark> {sentenceText(sentence, t, f)}
      </p>
      {sentence.behind.length > 0 && (
        <Button kind="plain" aria-expanded={open} aria-controls={list} onClick={() => setOpen(!open)}>
          {open ? t("money.less") : t("money.how_so")}
        </Button>
      )}
      {open && (
        <ul id={list} className={styles.behind}>
          {sentence.behind.map((b) => (
            <li key={`${b.text}-${b.account ?? b.link?.id ?? ""}`}>
              <span>{name(b.account, b.text)}</span>
              <span className={styles.amount}>{f.amount(b.amount)}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function accountName(a: Account | undefined, t: ReturnType<typeof useT>): string {
  if (!a) return "";
  return a.kind === "holding" && a.name ? a.name : t("money.account", { number: a.number ?? "" });
}

function Accounts({
  accounts,
  chosen,
  onChoose,
}: {
  accounts: Account[];
  chosen: string | null;
  onChoose: (id: string | null) => void;
}) {
  const t = useT();
  const f = useFormat();
  return (
    <section aria-labelledby="money-accounts" className={styles.accountsPart}>
      <span id="money-accounts">
        <Label>{t("money.accounts")}</Label>
      </span>
      {accounts.length === 0 && <Prose>{t("money.accounts.none")}</Prose>}
      <ul className={styles.accounts}>
        {accounts.map((a) => {
          const on = chosen === a.id;
          return (
            <li key={a.id}>
              <Card area={a.area} current={on} className={styles.account}>
                <button
                  type="button"
                  className={styles.press}
                  aria-pressed={on}
                  disabled={a.kind !== "bank"}
                  onClick={() => onChoose(on ? null : a.id)}
                  data-account={a.id}
                >
                  <span className={styles.who}>{accountName(a, t)}</span>
                  <span className={styles.amount}>
                    {a.balance ? f.amount(a.balance) : t("money.no_balance")}
                  </span>
                  {a.on && <span className={styles.meta}>{t("money.on_day", { day: f.day(a.on) })}</span>}
                </button>
              </Card>
            </li>
          );
        })}
      </ul>
      <p className={styles.look} data-only-look>
        {t("money.only_look")}
      </p>
    </section>
  );
}

/** What a press on a payment's papers left: a stamped line with Undo (LED-025, LED-026). */
interface MatchLine {
  stamp: StampWord;
  text: string;
  undo: string;
}

/**
 * Confirm, Not this and Link a paper, shared by the rows and the opened payment: each press leaves a line
 * with Undo on that payment, and the payment's row is fetched again so it shows its new state.
 */
function useMatches() {
  const t = useT();
  const [lines, setLines] = useState<Record<string, MatchLine>>({});
  const [rows, setRows] = useState<Record<string, PaymentRow>>({});
  const [round, setRound] = useState(0);
  const [failed, setFailed] = useState<string>();
  const [busy, setBusy] = useState<string>();
  const refresh = async (payment: string) => {
    const found = await api.call("money.get", { params: { payment } });
    setRows((now) => ({ ...now, [payment]: found.row }));
    setRound((n) => n + 1);
  };
  const press = async (
    payment: string,
    key: string,
    call: () => Promise<{ undo: string }>,
    line: Omit<MatchLine, "undo">,
  ) => {
    setFailed(undefined);
    setBusy(key);
    try {
      const done = await call();
      setLines((now) => ({ ...now, [payment]: { ...line, undo: done.undo } }));
      await refresh(payment);
    } catch {
      setFailed(payment);
    } finally {
      setBusy(undefined);
    }
  };
  return {
    round,
    busy,
    failed,
    row: (row: PaymentRow) => rows[row.id] ?? row,
    line: (payment: string): MatchLine | undefined => lines[payment],
    confirm: (payment: string, maybe: Maybe) =>
      press(
        payment,
        `confirm:${maybe.link}`,
        () => api.call("money.confirm", { params: { link: String(maybe.link) } }),
        { stamp: "put_together", text: t("money.line.confirmed", { title: maybe.paper.title }) },
      ),
    dismiss: (payment: string, maybe: Maybe) =>
      press(
        payment,
        `dismiss:${maybe.link}`,
        () => api.call("money.dismiss", { params: { link: String(maybe.link) } }),
        { stamp: "noted", text: t("money.line.dismissed", { title: maybe.paper.title }) },
      ),
    link: (payment: string, choice: Choice) =>
      press(
        payment,
        `link:${choice.paper.id}`,
        () => api.call("money.link", { params: { payment }, body: { paper: Number(choice.paper.id) } }),
        { stamp: "put_together", text: t("money.line.linked", { title: choice.paper.title }) },
      ),
    undo: async (payment: string) => {
      const line = lines[payment];
      if (!line) return;
      setFailed(undefined);
      try {
        await api.call("money.undo", { body: { undo: line.undo } });
        setLines((now) => {
          const { [payment]: _gone, ...rest } = now;
          return rest;
        });
        await refresh(payment);
      } catch {
        setFailed(payment);
      }
    },
  };
}

type Matches = ReturnType<typeof useMatches>;

/** What a row says after its date: the paper it pays, the paper it could be, or its state. */
function rowWhat(row: PaymentRow, t: ReturnType<typeof useT>): string {
  if (row.matched) return row.matched;
  const [first] = row.maybe;
  if (first && row.maybe.length === 1) return t("money.maybe.one", { title: first.paper.title });
  if (row.maybe.length > 1) return t("money.maybe.many", { count: row.maybe.length });
  return t(`money.state.${row.state}`);
}

/** Confirm and Not this for one proposed paper (LED-025). */
function MaybeButtons({ payment, maybe, matches }: { payment: string; maybe: Maybe; matches: Matches }) {
  const t = useT();
  return (
    <div className={styles.decide}>
      <Button
        busy={matches.busy === `confirm:${maybe.link}`}
        onClick={() => void matches.confirm(payment, maybe)}
        aria-label={t("money.confirm.named", { title: maybe.paper.title })}
      >
        {t("money.confirm")}
      </Button>
      <Button
        kind="plain"
        busy={matches.busy === `dismiss:${maybe.link}`}
        onClick={() => void matches.dismiss(payment, maybe)}
        aria-label={t("money.not_this.named", { title: maybe.paper.title })}
      >
        {t("money.not_this")}
      </Button>
    </div>
  );
}

function Row({
  row: given,
  current,
  onOpen,
  matches,
}: {
  row: PaymentRow;
  current: boolean;
  onOpen: () => void;
  matches: Matches;
}) {
  const t = useT();
  const f = useFormat();
  const row = matches.row(given);
  const line = matches.line(row.id);
  const [one] = row.maybe;
  return (
    <li>
      <Card area={row.area} current={current} className={styles.row}>
        <button type="button" className={styles.press} onClick={onOpen} data-payment={row.id}>
          <span className={styles.who}>{row.who ?? t("money.unknown")}</span>
          <span className={`${styles.amount} ${row.amount.minor > 0 ? styles.in : ""}`}>
            {f.amount(row.amount, true)}
          </span>
          <span className={styles.meta}>
            {f.day(row.day)} · {rowWhat(row, t)}
          </span>
          {row.on_today && <Tag>{t("money.on_today")}</Tag>}
        </button>
        {one && row.maybe.length === 1 && (
          <div className={styles.rowEnd} data-match-row>
            <MaybeButtons payment={row.id} maybe={one} matches={matches} />
          </div>
        )}
        {line && (
          <div className={styles.rowEnd}>
            <DoneLine stamp={line.stamp} text={line.text} onUndo={() => void matches.undo(row.id)} />
          </div>
        )}
        {matches.failed === row.id && (
          <p className={`${styles.rowEnd} ${styles.failed}`}>{t("money.press_failed")}</p>
        )}
      </Card>
    </li>
  );
}

function InAndOut({
  first,
  area,
  account,
  accounts,
  open,
  onOpen,
  onAll,
  matches,
}: {
  first: Payments;
  area: number | null;
  account: string | null;
  accounts: Account[];
  open: string | undefined;
  onOpen: (id: string) => void;
  onAll: () => void;
  matches: Matches;
}) {
  const t = useT();
  const [pages, setPages] = useState<Payments[]>([]);
  const narrowed = useAnswer(
    () => (account ? api.call("money.payments", { query: { area, account } }) : Promise.resolve(undefined)),
    [area, account],
  );
  const start = account ? narrowed.data : first;
  const all = [start, ...pages].filter((p): p is Payments => p !== undefined);
  const rows = all.flatMap((p) => p.rows);
  const last = all.at(-1);
  const more = async () => {
    if (last?.next == null) return;
    const next = await api.call("money.payments", { query: { area, account, offset: last.next } });
    setPages((found) => [...found, next]);
  };
  const chosen = accounts.find((a) => a.id === account);
  const title = chosen
    ? chosen.kind === "holding"
      ? t("money.in_and_out.holding", { name: chosen.name ?? "" })
      : t("money.in_and_out.account", { number: chosen.number ?? "" })
    : t("money.in_and_out");
  return (
    <section aria-labelledby="money-moves">
      <div className={styles.head}>
        <span id="money-moves">
          <Label>{title}</Label>
        </span>
        {account && (
          <Button kind="plain" onClick={onAll}>
            {t("money.all_accounts")}
          </Button>
        )}
      </div>
      {rows.length === 0 && start && <Prose>{t("money.none")}</Prose>}
      <ul className={styles.rows} data-moves>
        {rows.map((r) => (
          <Row key={r.id} row={r} current={open === r.id} onOpen={() => onOpen(r.id)} matches={matches} />
        ))}
      </ul>
      {last && last.more > 0 && (
        <Button kind="plain" onClick={() => void more()}>
          {t("money.more", { count: Math.min(last.more, 50) })}
        </Button>
      )}
    </section>
  );
}

/** A payment, opened (LED-020, LED-022, LED-023): its amount and state, in short why, its question, what
 * the bank says, the papers it pays, and where I put it. */
/** The papers a payment could be, each with Confirm and Not this (LED-025). */
function CouldItBe({ row, matches }: { row: PaymentRow; matches: Matches }) {
  const t = useT();
  const f = useFormat();
  const shell = useShell();
  if (row.maybe.length === 0) return null;
  return (
    <Section icon="file-text" label={t("money.could_it_be")} data-maybe>
      <ul className={styles.maybe}>
        {row.maybe.map((m) => (
          <li key={m.link} className={styles.box}>
            <span className={styles.who}>{m.paper.title}</span>
            <span className={styles.small}>{paperMeta(m, f, shell.areaById(m.area)?.name)}</span>
            <MaybeButtons payment={row.id} maybe={m} matches={matches} />
          </li>
        ))}
      </ul>
    </Section>
  );
}

function paperMeta(
  p: { day: string | null; amount: Amount | null },
  f: ReturnType<typeof useFormat>,
  area: string | undefined,
): string {
  return [p.day ? f.day(p.day) : null, p.amount ? f.amount(p.amount) : null, area]
    .filter((x): x is string => !!x)
    .join(" · ");
}

/** Link a paper by hand: likely papers first, a field to narrow by name, any area (LED-026). */
function LinkPaper({ payment, first, matches }: { payment: string; first: Choice[]; matches: Matches }) {
  const t = useT();
  const f = useFormat();
  const shell = useShell();
  const [open, setOpen] = useState(false);
  const [narrow, setNarrow] = useState("");
  const found = useAnswer(
    () =>
      narrow.trim()
        ? api
            .call("money.choices", { params: { payment }, query: { narrow: narrow.trim() } })
            .then((c) => c.choices)
        : Promise.resolve(first),
    [payment, narrow, first],
  );
  if (!open) {
    return (
      <div className={styles.linkStart}>
        <Button kind="plain" onClick={() => setOpen(true)}>
          <Icon name="paperclip" size={17} />
          {t("money.link")}
        </Button>
      </div>
    );
  }
  const choices = found.data ?? [];
  return (
    <Section icon="paperclip" label={t("money.link")} data-link-paper>
      <label className={styles.narrow}>
        <span className="visually-hidden">{t("money.link.narrow")}</span>
        <input
          type="text"
          value={narrow}
          placeholder={t("money.link.narrow")}
          onChange={(event) => setNarrow(event.target.value)}
        />
      </label>
      <ul className={styles.maybe}>
        {choices.map((c) => (
          <li key={c.paper.id}>
            <button
              type="button"
              className={`${styles.box} ${styles.pick}`}
              onClick={() => void matches.link(payment, c)}
              aria-busy={matches.busy === `link:${c.paper.id}` || undefined}
            >
              <span className={styles.who}>{c.paper.title}</span>
              <span className={styles.small}>
                {paperMeta(c, f, shell.areaById(c.area)?.name)}
                {c.same_amount && <Tag>{t("money.link.same")}</Tag>}
              </span>
            </button>
          </li>
        ))}
      </ul>
      {found.data && choices.length === 0 && (
        <Prose>{t(narrow.trim() ? "money.link.none" : "money.link.nothing")}</Prose>
      )}
      <Button kind="plain" className={styles.cancel} onClick={() => setOpen(false)}>
        {t("action.cancel")}
      </Button>
    </Section>
  );
}

function Payment({ id, onClose, matches }: { id: string; onClose: () => void; matches: Matches }) {
  const t = useT();
  const f = useFormat();
  const shell = useShell();
  const found = useAnswer(() => api.call("money.get", { params: { payment: id } }), [id, matches.round]);
  const asks = useSheetCards(found.reload);
  const p = found.data;
  if (!p) {
    return (
      <Opened title={found.error ? t("money.not_found") : t("money.loading")} onClose={onClose}>
        {found.error ? null : <Waiting />}
      </Opened>
    );
  }
  const row = p.row;
  const area = shell.areaById(row.area)?.name;
  const line = matches.line(row.id);
  const why =
    row.state === "matched" && p.papers[0]
      ? t("money.why.matched", { title: p.papers[0].paper.title })
      : row.maybe.length === 1
        ? t("money.why.maybe.one")
        : row.maybe.length > 1
          ? t("money.why.maybe.many", { count: row.maybe.length })
          : t(`money.why.${row.state}`);
  const facts: [string, string][] = [
    [t("money.bank.day"), f.day(p.bank.booked, true)],
    [t("money.bank.account"), t("money.account", { number: p.bank.account })],
    [
      t(row.amount.minor > 0 ? "money.bank.from" : "money.bank.to"),
      p.bank.counterparty ?? t("money.unknown"),
    ],
    [t("money.bank.description"), p.bank.description],
  ];
  const where = !area
    ? t("money.where.nowhere")
    : p.folder
      ? t("money.where.folder", { area, folder: p.folder })
      : t("money.where.area", { area });
  const opened = asks.openedCard(row.who ?? t("money.unknown"), onClose);
  if (opened) return opened;
  return (
    <Opened title={row.who ?? t("money.unknown")} onClose={onClose}>
      <p className={styles.big}>{f.amount(row.amount, true)}</p>
      <p data-state={row.state}>
        <Tag>{t(`money.state.${row.state}`)}</Tag>
      </p>
      <InShort>{why}</InShort>
      <SheetCards cards={p.asks} sheet={asks} icon="question" label={t("side.question")} data-payment-asks />
      <CouldItBe row={row} matches={matches} />
      {line && <DoneLine stamp={line.stamp} text={line.text} onUndo={() => void matches.undo(row.id)} />}
      {matches.failed === row.id && <p className={styles.failed}>{t("money.press_failed")}</p>}
      <Section icon="eye" label={t("money.bank_says")}>
        <dl className={styles.facts}>
          {facts.map(([k, v]) => (
            <div key={k}>
              <dt>{k}</dt>
              <dd>{v}</dd>
            </div>
          ))}
        </dl>
      </Section>
      <Related
        items={p.papers.map((paper) => ({
          key: paper.paper.id,
          icon: "file-text" as const,
          label: `${paper.paper.title}. ${t(`money.how.${paper.how}`)}`,
          where: t("place.papers"),
          to: placePath("papers", paper.paper.id),
        }))}
      />
      {p.papers.length === 0 && (
        <LinkPaper key={matches.round} payment={row.id} first={p.choices} matches={matches} />
      )}
      <Section icon="folder-simple" label={t("money.where")} data-payment-where>
        <Prose>{where}</Prose>
      </Section>
    </Opened>
  );
}

/** Money (screens.md 6): sentences, accounts, in and out, a payment opened. No charts (LED-022). */
function Money() {
  const t = useT();
  const shell = useShell();
  const navigate = useNavigate();
  const { payment } = useParams();
  const [account, setAccount] = useState<string | null>(null);
  const [seen, setSeen] = useState(shell.area);
  if (seen !== shell.area) {
    setSeen(shell.area);
    setAccount(null);
  }
  const home = useAnswer(() => api.call("money.home", { query: { area: shell.area } }), [shell.area]);
  const close = useCallback(() => navigate("/money"), [navigate]);
  const matches = useMatches();
  const data = home.data;
  return (
    <div className={styles.money}>
      <div className={styles.list}>
        <Title>{t("money.title")}</Title>
        {!data && (home.error ? <Prose>{t("money.failed")}</Prose> : <Waiting line={t("money.loading")} />)}
        {data && data.accounts.length === 0 && data.payments.rows.length === 0 && (
          <Sheet className={styles.empty} data-no-statement>
            <p className={styles.emptyHead}>{t("money.no_statement")}</p>
            <Prose>{t("money.no_statement.how")}</Prose>
            <OpenLink to="/papers">{t("money.no_statement.add")}</OpenLink>
          </Sheet>
        )}
        {data && (data.accounts.length > 0 || data.payments.rows.length > 0) && (
          <>
            <Sheet aria-label={t("money.sentences")} className={styles.sentences}>
              {data.sentences.map((s) => (
                <Line key={s.kind} sentence={s} accounts={data.accounts} />
              ))}
            </Sheet>
            <Accounts accounts={data.accounts} chosen={account} onChoose={setAccount} />
            <InAndOut
              key={`${shell.area}-${account}`}
              first={data.payments}
              area={shell.area}
              account={account}
              accounts={data.accounts}
              open={payment}
              onOpen={(id) => navigate(`/money/${id}`)}
              onAll={() => setAccount(null)}
              matches={matches}
            />
          </>
        )}
      </div>
      {payment && <Payment key={payment} id={payment} onClose={close} matches={matches} />}
    </div>
  );
}

export const route: ScreenRoute = {
  path: "/money/:payment?",
  element: <Money />,
  place: "money",
};
