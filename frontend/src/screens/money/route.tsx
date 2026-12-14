import { useCallback, useContext, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router";
import { client } from "../../app/api";
import { LanguageContext, useT } from "../../app/i18n";
import { placePath } from "../../app/places";
import type { ScreenRoute } from "../../app/routes";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { Button, OpenLink } from "../../ui/Button";
import { Opened } from "../../ui/Opened";
import { Tag } from "../../ui/Pill";
import { Card, Sheet } from "../../ui/Sheet";
import { InShort, Related, Section } from "../../ui/Side";
import { Label, Prose, Title } from "../../ui/Type";
import { Waiting } from "../../ui/Waiting";
import { SheetCards, useSheetCards } from "../today/SheetCards";
import {
  type Account,
  type Money as Amount,
  type Endpoints,
  endpoints,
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

function Row({ row, current, onOpen }: { row: PaymentRow; current: boolean; onOpen: () => void }) {
  const t = useT();
  const f = useFormat();
  const what = row.matched ?? t(`money.state.${row.state}`);
  return (
    <li>
      <Card area={row.area} current={current} className={styles.row}>
        <button type="button" className={styles.press} onClick={onOpen} data-payment={row.id}>
          <span className={styles.who}>{row.who ?? t("money.unknown")}</span>
          <span className={`${styles.amount} ${row.amount.minor > 0 ? styles.in : ""}`}>
            {f.amount(row.amount, true)}
          </span>
          <span className={styles.meta}>
            {f.day(row.day)} · {what}
          </span>
          {row.on_today && <Tag>{t("money.on_today")}</Tag>}
        </button>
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
}: {
  first: Payments;
  area: number | null;
  account: string | null;
  accounts: Account[];
  open: string | undefined;
  onOpen: (id: string) => void;
  onAll: () => void;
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
          <Row key={r.id} row={r} current={open === r.id} onOpen={() => onOpen(r.id)} />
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
function Payment({ id, onClose }: { id: string; onClose: () => void }) {
  const t = useT();
  const f = useFormat();
  const shell = useShell();
  const found = useAnswer(() => api.call("money.get", { params: { payment: id } }), [id]);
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
  const why =
    row.state === "matched" && p.papers[0]
      ? t("money.why.matched", { title: p.papers[0].paper.title })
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
            />
          </>
        )}
      </div>
      {payment && <Payment key={payment} id={payment} onClose={close} />}
    </div>
  );
}

export const route: ScreenRoute = {
  path: "/money/:payment?",
  element: <Money />,
  place: "money",
};
