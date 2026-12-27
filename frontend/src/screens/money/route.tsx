import {
  Fragment,
  type RefObject,
  useCallback,
  useContext,
  useEffect,
  useId,
  useMemo,
  useRef,
  useState,
} from "react";
import { useNavigate, useParams } from "react-router";
import { client } from "../../app/api";
import { LanguageContext, useT } from "../../app/i18n";
import { Popup, useMenu } from "../../app/Menus";
import { placePath } from "../../app/places";
import type { ScreenRoute } from "../../app/routes";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { AreaMark } from "../../ui/AreaMark";
import { Button, OpenLink } from "../../ui/Button";
import { DoneLine } from "../../ui/Done";
import { Icon } from "../../ui/Icon";
import { Opened } from "../../ui/Opened";
import { Tag } from "../../ui/Pill";
import { Card, Sheet } from "../../ui/Sheet";
import { Correction, Improve, InShort, Related, Section, SheetFoot } from "../../ui/Side";
import type { StampWord } from "../../ui/Stamp";
import { Label, Prose, Title } from "../../ui/Type";
import { useWide } from "../../ui/useWide";
import { Waiting } from "../../ui/Waiting";
import { WhatHappened } from "../history/History";
import { SheetCards, SheetQuestions, useSheetCards } from "../today/SheetCards";
import {
  type Account,
  type Money as Amount,
  type CategoryRef,
  type Choice,
  type Endpoints,
  endpoints,
  type Maybe,
  type PaymentDetail,
  type PaymentRow,
  type Payments,
  type Plan,
  type PlanContract,
  type PlanDetail,
  type Sentence,
  type Spent,
  type SpentLine,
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
    /** The day of a moment, such as the last fetch, in the reader's own time zone. */
    const dayOf = (moment: string) =>
      new Intl.DateTimeFormat(language, { day: "numeric", month: "short" }).format(new Date(moment));
    /** A rounded figure without cents, for what is usual and for limits. */
    const whole = (m: Amount) => {
      const format = new Intl.NumberFormat(language, {
        style: "currency",
        currency: m.currency,
        maximumFractionDigits: 0,
        minimumFractionDigits: 0,
      });
      const digits =
        new Intl.NumberFormat(language, { style: "currency", currency: m.currency }).resolvedOptions()
          .maximumFractionDigits ?? 2;
      const unit = 10 ** digits;
      return format.format(Math.round(m.minor / unit));
    };
    /** The day alone ("3 January"), or the month alone ("January"). */
    const date = (iso: string, only?: "month") =>
      new Intl.DateTimeFormat(language, {
        day: only ? undefined : "numeric",
        month: "long",
        timeZone: "UTC",
      }).format(new Date(`${iso}T00:00:00Z`));
    return { amount, day, dayOf, whole, date };
  }, [language]);
}

function sentenceText(s: Sentence, t: ReturnType<typeof useT>, f: ReturnType<typeof useFormat>): string {
  if (s.kind === "vat") return t("money.vat", { day: s.due ? f.day(s.due, true) : "" });
  if (s.kind === "comes_back") return t("money.comes_back", { count: s.behind.length });
  if (s.kind === "worth") {
    if (!s.change) return t("money.worth");
    if (s.change.minor === 0) return t("money.worth.same");
    const change = f.amount({ ...s.change, minor: Math.abs(s.change.minor) });
    return t(s.change.minor > 0 ? "money.worth.more" : "money.worth.less", { change });
  }
  return t(`money.${s.kind}`);
}

type T = ReturnType<typeof useT>;
type Format = ReturnType<typeof useFormat>;

/** A category's name in the page's language: a fixed one by its key, one that was added as it was named (CAT-001). */
function categoryName(c: CategoryRef | null, t: T): string {
  if (!c) return t("money.cat.unsorted");
  return c.fixed ? t(`money.cat.${c.key}`) : c.name;
}

/** A category's name inside a sentence: a fixed one in lower case, a name someone gave as it was given. */
function categoryInSentence(c: CategoryRef | null, t: T): string {
  const name = categoryName(c, t);
  return c?.fixed ? name.toLocaleLowerCase() : name;
}

/** Whole units, no cents: the usual and the limits are rounded figures. */
function roundAmount(m: Amount, f: Format): string {
  return f.whole(m);
}

/** What went out this month: the two largest categories, then the one furthest over its limit, else the one
 * with least left (BUD-003). */
function spentText(spent: Spent, t: T, f: Format): string {
  const named = spent.lines.filter((l) => l.category);
  const [first, second] = named;
  const head = second
    ? t("money.spent.two", {
        first: categoryInSentence(first?.category ?? null, t),
        second: categoryInSentence(second.category, t),
      })
    : first
      ? t("money.spent.one", { first: categoryInSentence(first.category, t) })
      : t("money.spent");
  const limited = spent.lines.filter((l) => l.left);
  const over = limited
    .filter((l) => (l.left?.left.minor ?? 0) < 0)
    .sort((a, b) => (a.left?.left.minor ?? 0) - (b.left?.left.minor ?? 0))[0];
  const near = limited
    .filter((l) => (l.left?.left.minor ?? 0) >= 0)
    .sort((a, b) => (a.left?.left.minor ?? 0) - (b.left?.left.minor ?? 0))[0];
  if (over?.left) {
    const amount = f.amount({ ...over.left.left, minor: -over.left.left.minor });
    return `${head} ${t("money.spent.over", { name: categoryName(over.category, t), amount })}`;
  }
  if (near?.left) {
    return `${head} ${t("money.spent.left", { name: categoryInSentence(near.category, t), amount: f.amount(near.left.left) })}`;
  }
  return head;
}

/** What a category's row says under its name: its limit, else what is usual, else that it is new (BUD-003). */
function spentMeta(l: SpentLine, t: T, f: Format): string {
  if (l.left) {
    const limit = roundAmount(l.left.limit, f);
    return l.left.left.minor < 0
      ? t("money.spent.row.over", { amount: f.amount({ ...l.left.left, minor: -l.left.left.minor }), limit })
      : t("money.spent.row.left", { amount: f.amount(l.left.left), limit });
  }
  return l.usual ? t("money.spent.row.usual", { amount: roundAmount(l.usual, f) }) : t("money.spent.row.new");
}

/** What went out this month, with How so? listing every category; a press shows its payments in In and
 * out (BUD-003, LED-022). */
function SpentSentence({
  spent,
  chosen,
  onPick,
}: {
  spent: Spent;
  chosen: number | null;
  onPick: (category: number) => void;
}) {
  const t = useT();
  const f = useFormat();
  const [open, setOpen] = useState(false);
  return (
    <div className={styles.line} data-sentence="spent">
      <p className={styles.sentence}>
        <mark className={styles.figure}>{f.amount(spent.amount)}</mark> {spentText(spent, t, f)}
      </p>
      {spent.lines.length > 0 && (
        <Button kind="plain" aria-expanded={open} aria-controls="behind-spent" onClick={() => setOpen(!open)}>
          {open ? t("money.less") : t("money.how_so")}
        </Button>
      )}
      {open && (
        <ul id="behind-spent" className={styles.categories} data-categories>
          {spent.lines.map((l) => {
            const c = l.category;
            const body = (
              <>
                <span className={styles.catText}>
                  <span className={styles.who}>
                    {categoryName(c, t)}
                    {c?.new && <span className={styles.newTag}>{t("money.cat.new")}</span>}
                  </span>
                  <span className={styles.small}>{spentMeta(l, t, f)}</span>
                </span>
                <span className={styles.amount}>{f.amount(l.amount)}</span>
              </>
            );
            return (
              <li key={c?.id ?? "unsorted"}>
                {c ? (
                  <button
                    type="button"
                    className={styles.catRow}
                    aria-pressed={chosen === c.id}
                    data-category={c.key}
                    onClick={() => onPick(c.id)}
                  >
                    {body}
                    <Icon name="caret-right" size={16} />
                  </button>
                ) : (
                  <div className={styles.catRow}>{body}</div>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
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

/** Which account In and out shows: a pill on its heading line, not a card, with every account and its
 * balance in its list (LED-022). */
export function AccountPicker({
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
  const shell = useShell();
  const { open, setOpen, button, menu, close } = useMenu();
  const id = useId();
  const banks = accounts.filter((a) => a.kind === "bank");
  const current = banks.find((a) => a.id === chosen);
  const total = (list: Account[]) => {
    const [first] = list;
    if (!first?.balance) return null;
    const same = list.filter((a) => a.balance?.currency === first.balance?.currency);
    return {
      minor: same.reduce((sum, a) => sum + (a.balance?.minor ?? 0), 0),
      currency: first.balance.currency,
    };
  };
  const stock = (a: Account | undefined) => (a ? (shell.areaById(a.area)?.stock ?? "pink") : "pink");
  const shown = current ? current.balance : total(banks);
  if (banks.length === 0) return null;
  const choices: (Account | undefined)[] = [undefined, ...banks];
  return (
    <div className={styles.picker} data-account-picker>
      <button
        type="button"
        ref={button}
        className={styles.pill}
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={open ? id : undefined}
        aria-label={`${t("money.accounts")}: ${current ? accountName(current, t) : t("money.all_accounts")}${shown ? `, ${f.amount(shown)}` : ""}`}
        onClick={() => setOpen(!open)}
      >
        <AreaMark stock={stock(current)} />
        <span>{current ? accountName(current, t) : t("money.all_accounts")}</span>
        {shown && <span className={styles.pillAmount}>{f.amount(shown)}</span>}
        <Icon name="caret-down" size={16} />
      </button>
      {open && (
        <Popup id={id} label={t("money.accounts")} menu={menu} className={styles.accountMenu}>
          {choices.map((a) => {
            const on = (a?.id ?? null) === chosen;
            const balance = a ? a.balance : total(banks);
            return (
              <button
                key={a?.id ?? "all"}
                type="button"
                role="menuitemradio"
                aria-checked={on}
                className={styles.accountItem}
                data-account={a?.id ?? "all"}
                onClick={() => {
                  onChoose(a?.id ?? null);
                  close();
                }}
              >
                <AreaMark stock={stock(a)} />
                <span className={styles.accountText}>
                  <span className={styles.who}>{a ? accountName(a, t) : t("money.all_accounts")}</span>
                  <span className={styles.small}>
                    {a
                      ? a.fetched_from
                        ? t("money.fetched", {
                            bank: a.fetched_from,
                            when: a.fetched_at ? f.dayOf(a.fetched_at) : t("money.not_yet"),
                          })
                        : a.on
                          ? t("money.on_day", { day: f.day(a.on) })
                          : t("money.no_balance")
                      : t("money.accounts.count", { count: banks.length })}
                  </span>
                </span>
                <span className={styles.amount}>{balance ? f.amount(balance) : ""}</span>
              </button>
            );
          })}
        </Popup>
      )}
    </div>
  );
}

/** In place of a category's id: the payments that have none yet (LED-022.e). */
const UNSORTED = 0;

/** The filter button beside In and out: Every category and this month's categories with their amounts,
 * the payments not sorted yet among them (LED-022.c, LED-022.e). */
export function CategoryFilter({
  spent,
  chosen,
  onChoose,
}: {
  spent: Spent | null;
  chosen: number | null;
  onChoose: (id: number | null) => void;
}) {
  const t = useT();
  const f = useFormat();
  const { open, setOpen, button, menu, close } = useMenu();
  const id = useId();
  const lines = spent?.lines ?? [];
  const choices: (SpentLine | undefined)[] = [
    undefined,
    ...lines.filter((l) => l.category),
    ...lines.filter((l) => !l.category),
  ];
  return (
    <div className={styles.filter} data-category-filter>
      <button
        type="button"
        ref={button}
        className={`${styles.filterButton} ${chosen !== null ? styles.filterOn : ""}`}
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={open ? id : undefined}
        aria-label={t("money.filter")}
        title={t("money.filter")}
        onClick={() => setOpen(!open)}
      >
        <Icon name="funnel-simple" size={20} />
      </button>
      {open && (
        <Popup id={id} label={t("money.filter.list")} menu={menu} className={styles.categoryMenu}>
          {choices.map((l) => {
            const cid = l ? (l.category?.id ?? UNSORTED) : null;
            return (
              <button
                key={cid ?? "all"}
                type="button"
                role="menuitemradio"
                aria-checked={cid === chosen}
                className={styles.accountItem}
                data-category={l ? (l.category?.key ?? "unsorted") : "all"}
                onClick={() => {
                  onChoose(cid);
                  close();
                }}
              >
                <span className={styles.who}>{l ? categoryName(l.category, t) : t("money.filter.all")}</span>
                <span className={styles.amount}>{spent && f.amount(l ? l.amount : spent.amount)}</span>
              </button>
            );
          })}
          {choices.length === 1 && <p className={styles.filterNone}>{t("money.filter.none")}</p>}
        </Popup>
      )}
    </div>
  );
}

/** Minor units from what was typed: `450`, `450,50` or `450.5`; `undefined` when it is not an amount. */
export function typedMinor(text: string, digits = 2): number | undefined {
  const found = /^\s*(\d{1,9})(?:[.,](\d{1,2}))?\s*$/.exec(text);
  if (!found) return undefined;
  const cents = (found[2] ?? "").padEnd(digits, "0").slice(0, digits);
  return Number(found[1]) * 10 ** digits + (cents ? Number(cents) : 0);
}

/** One category in view: what went out on it, what is usual, its limit, and setting one (BUD-002, BUD-004). */
function CategoryView({
  category,
  line,
  area,
  onChanged,
}: {
  category: CategoryRef;
  line: SpentLine | undefined;
  area: number | null;
  onChanged: () => void;
}) {
  const t = useT();
  const f = useFormat();
  const shell = useShell();
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [bad, setBad] = useState(false);
  const [said, setSaid] = useState<{ text: string; undo: string }>();
  const currency = line?.amount.currency ?? "EUR";
  const amount = line?.amount ?? { minor: 0, currency };
  const left = line?.left ?? null;
  const limitArea = area ?? (line && line.areas.length === 1 ? (line.areas[0] ?? null) : null);
  const name = categoryInSentence(category, t);
  const start = left ? String(Math.round(left.limit.minor / 100)) : "";
  const [typed, setTyped] = useState(start);
  const save = async (minor: number | null) => {
    if (limitArea === null) return;
    setBusy(true);
    try {
      const done = await api.call("money.limit", {
        body: { area: limitArea, category: category.id, amount: minor === null ? null : { minor, currency } },
      });
      setSaid({
        text:
          minor === null
            ? t("money.limit.dropped", { name })
            : t("money.limit.saved", { name, limit: f.whole({ minor, currency }) }),
        undo: done.undo,
      });
      setEditing(false);
      onChanged();
    } finally {
      setBusy(false);
    }
  };
  const undo = async () => {
    if (!said) return;
    await api.call("money.undo", { body: { undo: said.undo } });
    setSaid(undefined);
    onChanged();
  };
  return (
    <div className={styles.catSum} data-category-sum>
      <Prose>
        {t("money.cat.sum", { amount: f.amount(amount), name })}
        {line?.usual && ` ${t("money.cat.usual", { amount: f.whole(line.usual) })}`}
      </Prose>
      {left && (
        <p className={styles.limitLine} data-over={left.left.minor < 0 || undefined}>
          <mark className={styles.mark}>
            {left.left.minor < 0
              ? t("money.cat.over", {
                  amount: f.amount({ ...left.left, minor: -left.left.minor }),
                  limit: f.whole(left.limit),
                })
              : t("money.cat.left", { amount: f.amount(left.left), limit: f.whole(left.limit) })}
          </mark>
        </p>
      )}
      {said && <DoneLine stamp="saved" text={said.text} onUndo={() => void undo()} />}
      {!editing && limitArea !== null && (
        <Button kind="plain" className={styles.cancel} onClick={() => setEditing(true)}>
          {left ? t("money.limit.change") : t("money.limit.set")}
        </Button>
      )}
      {!editing && limitArea === null && <p className={styles.note}>{t("money.limit.area")}</p>}
      {editing && limitArea !== null && (
        <form
          className={styles.limitForm}
          data-limit
          onSubmit={(event) => {
            event.preventDefault();
            const minor = typedMinor(typed);
            if (minor === undefined || minor <= 0) {
              setBad(true);
              return;
            }
            setBad(false);
            void save(minor);
          }}
        >
          <label className={styles.dateField}>
            <span>{t("money.limit.for", { name, area: shell.areaById(limitArea)?.name ?? "" })}</span>
            <input
              type="text"
              inputMode="decimal"
              value={typed}
              aria-invalid={bad || undefined}
              onChange={(event) => setTyped(event.target.value)}
            />
          </label>
          {bad && <p className={styles.failed}>{t("money.limit.bad")}</p>}
          <p className={styles.note}>{t("money.limit.note")}</p>
          <div className={styles.decide}>
            <Button type="submit" busy={busy}>
              {t("money.limit.save")}
            </Button>
            {left && (
              <Button kind="plain" onClick={() => void save(null)}>
                {t("money.limit.none")}
              </Button>
            )}
            <Button kind="plain" onClick={() => setEditing(false)}>
              {t("action.cancel")}
            </Button>
          </div>
        </form>
      )}
    </div>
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
    refresh,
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

/** What a row says after its date: the paper it pays, the paper it could be, or its state when that asks for
 * a paper. */
function rowWhat(row: PaymentRow, t: ReturnType<typeof useT>): string | null {
  if (row.matched) return row.matched;
  const [first] = row.maybe;
  if (first && row.maybe.length === 1) return t("money.maybe.one", { title: first.paper.title });
  if (row.maybe.length > 1) return t("money.maybe.many", { count: row.maybe.length });
  return row.state === "no_paper_needed" ? null : t(`money.state.${row.state}`);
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
            {[
              f.day(row.day),
              row.category && categoryName(row.category, t),
              rowWhat(row, t),
              row.every && t(`money.every.${row.every}`),
            ]
              .filter(Boolean)
              .join(" · ")}
          </span>
          {row.on_today && <Tag marked>{t("money.on_today")}</Tag>}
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
  category,
  spent,
  open,
  onOpen,
  onChoose,
  onCategory,
  onChanged,
  place,
  matches,
}: {
  first: Payments;
  area: number | null;
  account: string | null;
  accounts: Account[];
  category: number | null;
  spent: Spent | null;
  open: string | undefined;
  onOpen: (id: string) => void;
  onChoose: (id: string | null) => void;
  onCategory: (id: number | null) => void;
  onChanged: () => void;
  place: RefObject<HTMLElement | null>;
  matches: Matches;
}) {
  const t = useT();
  const [pages, setPages] = useState<Payments[]>([]);
  const narrow = account !== null || category !== null;
  const narrowed = useAnswer(
    () =>
      narrow
        ? api.call("money.payments", { query: { area, account, category } })
        : Promise.resolve(undefined),
    [area, account, category],
  );
  const start = narrow ? narrowed.data : first;
  const line = spent?.lines.find((l) => (l.category?.id ?? UNSORTED) === category);
  const chosenCategory = line?.category ?? null;
  const all = [start, ...pages].filter((p): p is Payments => p !== undefined);
  const rows = all.flatMap((p) => p.rows);
  const last = all.at(-1);
  const more = async () => {
    if (last?.next == null) return;
    const next = await api.call("money.payments", { query: { area, account, category, offset: last.next } });
    setPages((found) => [...found, next]);
  };
  const chosen = accounts.find((a) => a.id === account);
  const title = chosen
    ? chosen.kind === "holding"
      ? t("money.in_and_out.holding", { name: chosen.name ?? "" })
      : t("money.in_and_out.account", { number: chosen.number ?? "" })
    : t("money.in_and_out");
  return (
    <section aria-labelledby="money-moves" className={styles.moves} ref={place} data-in-and-out>
      <div className={styles.head}>
        <span className={styles.headStart}>
          <span id="money-moves">
            <Label>
              <span aria-hidden="true">{t("money.in_and_out")}</span>
              <span className="visually-hidden">{title}</span>
            </Label>
          </span>
          <CategoryFilter spent={spent} chosen={category} onChoose={onCategory} />
        </span>
        <AccountPicker accounts={accounts} chosen={account} onChoose={onChoose} />
      </div>
      {line && (
        <>
          <button
            type="button"
            className={styles.chip}
            data-category-chip
            aria-label={t("money.filter.clear", { name: categoryName(chosenCategory, t) })}
            onClick={() => onCategory(null)}
          >
            {categoryName(chosenCategory, t)}
            <Icon name="x" size={14} />
          </button>
          {chosenCategory && (
            <CategoryView category={chosenCategory} line={line} area={area} onChanged={onChanged} />
          )}
        </>
      )}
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

/** The one tag of a subscription (SUB-008): New, Went up, Cancel by, Fixed until or Runs on monthly. */
function planTag(p: Plan, t: ReturnType<typeof useT>, f: ReturnType<typeof useFormat>): string {
  if (!p.tag) return "";
  if (p.tag === "cancel_by" && p.cancel_by) return t("money.tag.cancel_by", { day: f.day(p.cancel_by) });
  if (p.tag === "fixed_until" && p.fixed_until)
    return t("money.tag.fixed_until", { day: f.day(p.fixed_until) });
  return t(`money.tag.${p.tag}`);
}

/** From here what comes back stands beside In and out (Money.module.css); narrower, it folds. */
const BESIDE = "(min-width: 1100px)";

/** What comes back (SUB-008): one row per subscription, with how often, the next date and one tag. */
function ComesBack({
  plans,
  open,
  onOpen,
}: {
  plans: Plan[];
  open: string | undefined;
  onOpen: (id: string) => void;
}) {
  const t = useT();
  const f = useFormat();
  const beside = useWide(BESIDE);
  const [shown, setShown] = useState(false);
  const changed = plans.filter((p) => p.tag === "new" || p.tag === "went_up").length;
  const fold = !beside && plans.length > 0;
  return (
    <section aria-labelledby="money-comes-back" className={styles.comesBack} data-comes-back>
      <span id="money-comes-back">
        <Label>{t("money.comes_back.title")}</Label>
      </span>
      {plans.length === 0 && <Prose>{t("money.comes_back.none")}</Prose>}
      {fold && (
        <button
          type="button"
          className={styles.foldButton}
          aria-expanded={shown}
          aria-controls="comes-back-rows"
          data-comes-back-toggle
          onClick={() => setShown(!shown)}
        >
          <span className={styles.accountText}>
            <span className={styles.who}>
              {shown ? t("money.comes_back.hide") : t("money.comes_back.show")}
            </span>
            <span className={styles.small}>
              {t("money.comes_back.count", { count: plans.length })}
              {changed > 0 && t("money.comes_back.changed", { count: changed })}
            </span>
          </span>
          <span className={styles.turn} data-turned={shown || undefined}>
            <Icon name="caret-down" size={18} />
          </span>
        </button>
      )}
      <ul className={styles.rows} id="comes-back-rows" hidden={fold && !shown}>
        {plans.map((p) => (
          <li key={p.id}>
            <Card area={p.area} current={open === p.id} className={styles.row}>
              <button type="button" className={styles.press} onClick={() => onOpen(p.id)} data-plan={p.id}>
                <span className={styles.who}>
                  {p.who}
                  {(p.kind || p.what) && (
                    <span className={styles.what}> {p.kind ? t(`money.what.${p.kind}`) : p.what}</span>
                  )}
                </span>
                <span className={styles.amount}>{f.amount(p.amount)}</span>
                <span className={styles.meta}>
                  {t(`money.every.${p.every}`)}
                  {p.next && ` · ${t("money.next", { day: f.day(p.next) })}`}
                </span>
                {p.tag && <Tag>{planTag(p, t, f)}</Tag>}
              </button>
            </Card>
          </li>
        ))}
      </ul>
    </section>
  );
}

/** What a press on a subscription left: a stamped line with Undo (SUB-007). */
interface PlanLine {
  stamp: StampWord;
  text: string;
  undo: string;
}

function datesSaid(p: PlanDetail, t: ReturnType<typeof useT>): string {
  const d = p.dates;
  const from = d.renews_from ?? d.cancel_from;
  const source = !from
    ? t("money.dates.unknown")
    : from === "paper"
      ? t("money.dates.paper")
      : t("money.dates.user");
  const note =
    p.row.every === "month"
      ? t("money.dates.monthly")
      : d.cancel_by
        ? t("money.dates.todo.cancel")
        : d.renews_on
          ? t("money.dates.todo.renew")
          : t("money.dates.todo.set");
  return `${source} ${note}`;
}

/** Renews on and Cancel by, with where they came from and Set the dates (SUB-009, SUB-007.c). */
function Dates({
  plan,
  onSave,
}: {
  plan: PlanDetail;
  onSave: (renews: string, cancel: string) => Promise<void>;
}) {
  const t = useT();
  const f = useFormat();
  const [editing, setEditing] = useState(false);
  const [renews, setRenews] = useState(plan.dates.renews_on ?? "");
  const [cancel, setCancel] = useState(plan.dates.cancel_by ?? "");
  const [busy, setBusy] = useState(false);
  const rows: [string, string | null][] = [
    [t("money.dates.renews"), plan.dates.renews_on],
    [t("money.dates.cancel"), plan.dates.cancel_by],
  ];
  return (
    <Section icon="calendar-blank" label={t("money.dates")} data-plan-dates>
      {!editing && (
        <>
          <dl className={styles.facts}>
            {rows.map(([k, v]) => (
              <div key={k}>
                <dt>{k}</dt>
                <dd>{v ? f.day(v, true) : t("money.dates.not_known")}</dd>
              </div>
            ))}
          </dl>
          <p className={styles.note}>{datesSaid(plan, t)}</p>
          <Button kind="plain" className={styles.cancel} onClick={() => setEditing(true)}>
            {t("money.dates.set")}
          </Button>
        </>
      )}
      {editing && (
        <form
          className={styles.dateForm}
          onSubmit={(event) => {
            event.preventDefault();
            setBusy(true);
            void onSave(renews, cancel).finally(() => {
              setBusy(false);
              setEditing(false);
            });
          }}
        >
          <label className={styles.dateField}>
            <span>{t("money.dates.renews")}</span>
            <input type="date" value={renews} onChange={(event) => setRenews(event.target.value)} />
          </label>
          <label className={styles.dateField}>
            <span>{t("money.dates.cancel")}</span>
            <input type="date" value={cancel} onChange={(event) => setCancel(event.target.value)} />
          </label>
          <div className={styles.decide}>
            <Button type="submit" busy={busy}>
              {t("money.dates.save")}
            </Button>
            <Button kind="plain" onClick={() => setEditing(false)}>
              {t("action.cancel")}
            </Button>
          </div>
        </form>
      )}
    </Section>
  );
}

/** Where a contract's terms came from and which todos they bring (SUB-009, SUB-013, SUB-014). */
function termsSaid(c: PlanContract, t: ReturnType<typeof useT>, f: ReturnType<typeof useFormat>): string {
  const source = c.fixed_from === "user" ? t("money.contract.user") : t("money.contract.paper");
  const todos = [
    c.compare_on ? t("money.contract.todo.compare", { day: f.day(c.compare_on, true) }) : null,
    c.paid_off_todo ? t("money.contract.todo.device") : null,
  ].filter((x): x is string => x !== null);
  return [source, ...(todos.length ? todos : [t("money.contract.todo.none")])].join(" ");
}

/** The contract behind a plan, with Change the contract (SUB-009, SUB-016). */
function Contract({
  terms,
  ended,
  onSave,
}: {
  terms: PlanContract;
  ended: boolean;
  onSave: (fixed: string, notice: string, device: string) => Promise<void>;
}) {
  const t = useT();
  const f = useFormat();
  const [editing, setEditing] = useState(false);
  const [fixed, setFixed] = useState(terms.fixed_until ?? "");
  const [notice, setNotice] = useState(terms.notice ?? "");
  const [device, setDevice] = useState(terms.device_paid_off ?? "");
  const [busy, setBusy] = useState(false);
  const fixedSaid = terms.fixed_until
    ? ended
      ? t("money.contract.ended", { day: f.day(terms.fixed_until, true) })
      : f.day(terms.fixed_until, true)
    : null;
  const rows: [string, string | null][] = [
    [t("money.contract.kind"), t(`money.contract.kind.${terms.kind}`)],
    [t("money.contract.fixed"), fixedSaid],
    [t("money.contract.notice"), terms.notice],
    [t("money.contract.after"), terms.after_term ? t(`money.contract.after.${terms.after_term}`) : null],
    [t("money.contract.device"), terms.device_paid_off ? f.day(terms.device_paid_off, true) : null],
  ];
  return (
    <Section icon="file-text" label={t("money.contract")} data-plan-contract>
      {!editing && (
        <>
          <dl className={styles.facts}>
            {rows
              .filter((r): r is [string, string] => r[1] !== null)
              .map(([k, v]) => (
                <div key={k}>
                  <dt>{k}</dt>
                  <dd>{v}</dd>
                </div>
              ))}
          </dl>
          <p className={styles.note}>{termsSaid(terms, t, f)}</p>
          <Button kind="plain" className={styles.cancel} onClick={() => setEditing(true)}>
            {t("money.contract.change")}
          </Button>
        </>
      )}
      {editing && (
        <form
          className={styles.dateForm}
          onSubmit={(event) => {
            event.preventDefault();
            setBusy(true);
            void onSave(fixed, notice, device).finally(() => {
              setBusy(false);
              setEditing(false);
            });
          }}
        >
          <label className={styles.dateField}>
            <span>{t("money.contract.fixed")}</span>
            <input type="date" value={fixed} onChange={(event) => setFixed(event.target.value)} />
          </label>
          <label className={styles.dateField}>
            <span>{t("money.contract.notice")}</span>
            <input
              type="text"
              maxLength={40}
              value={notice}
              onChange={(event) => setNotice(event.target.value)}
            />
          </label>
          {terms.kind === "phone" && (
            <label className={styles.dateField}>
              <span>{t("money.contract.device")}</span>
              <input type="date" value={device} onChange={(event) => setDevice(event.target.value)} />
            </label>
          )}
          <div className={styles.decide}>
            <Button type="submit" busy={busy}>
              {t("money.dates.save")}
            </Button>
            <Button kind="plain" onClick={() => setEditing(false)}>
              {t("action.cancel")}
            </Button>
          </div>
        </form>
      )}
    </Section>
  );
}

/** Give it another name (SUB-019): a correction that opens a field; empty takes the name away again. */
function Rename({
  who,
  name,
  onSave,
}: {
  who: string;
  name: string;
  onSave: (name: string) => Promise<void>;
}) {
  const t = useT();
  const [open, setOpen] = useState(false);
  const [typed, setTyped] = useState(who);
  const [busy, setBusy] = useState(false);
  if (!open)
    return (
      <Correction
        label={t("money.plan.name")}
        line={t("money.plan.name.line")}
        onClick={() => {
          setTyped(who);
          setOpen(true);
        }}
      />
    );
  const now = typed.trim();
  return (
    <form
      className={styles.nameForm}
      data-plan-name
      onSubmit={(event) => {
        event.preventDefault();
        setBusy(true);
        void onSave(now).finally(() => {
          setBusy(false);
          setOpen(false);
        });
      }}
    >
      <label className={styles.nameField}>
        <span>{t("money.plan.name.ask")}</span>
        <input
          type="text"
          maxLength={60}
          value={typed}
          // biome-ignore lint/a11y/noAutofocus: the field was asked for by the press that opens it
          autoFocus
          onChange={(event) => setTyped(event.target.value)}
        />
      </label>
      <small>{t("money.plan.name.empty", { name })}</small>
      <div className={styles.decide}>
        <Button type="submit" busy={busy} disabled={now === who || (!now && who === name)}>
          {t("money.dates.save")}
        </Button>
        <Button kind="plain" onClick={() => setOpen(false)}>
          {t("action.cancel")}
        </Button>
      </div>
    </form>
  );
}

/** A subscription, opened (SUB-009): what it costs, in short, its question or todo, Contract or Dates, For, Payments,
 * Related, It has stopped and Not a subscription, and where I put it. */
function PlanSheet({ id, onClose, onChanged }: { id: string; onClose: () => void; onChanged: () => void }) {
  const t = useT();
  const f = useFormat();
  const shell = useShell();
  const [round, setRound] = useState(0);
  const [line, setLine] = useState<PlanLine>();
  const [failed, setFailed] = useState(false);
  const found = useAnswer(() => api.call("money.plan", { params: { plan: id } }), [id, round]);
  const asks = useSheetCards(found.reload);
  const p = found.data;
  const press = async (call: () => Promise<{ undo: string }>, said: Omit<PlanLine, "undo">) => {
    setFailed(false);
    try {
      const done = await call();
      setLine({ ...said, undo: done.undo });
      setRound((n) => n + 1);
      onChanged();
    } catch {
      setFailed(true);
    }
  };
  const undo = async () => {
    if (!line) return;
    try {
      await api.call("money.undo", { body: { undo: line.undo } });
      setLine(undefined);
      setRound((n) => n + 1);
      onChanged();
    } catch {
      setFailed(true);
    }
  };
  if (!p) {
    return (
      <Opened title={found.error ? t("money.plan.not_found") : t("money.loading")} onClose={onClose}>
        {found.error ? null : <Waiting />}
      </Opened>
    );
  }
  const row = p.row;
  const area = shell.areaById(row.area)?.name;
  const amount = f.amount(row.amount);
  const per = t(`money.per.${row.every}`);
  const since = p.since ? f.day(p.since, true) : "";
  const why = !p.since
    ? t("money.plan.why.paper", { who: row.who, amount, per })
    : row.tag === "went_up" && p.previous
      ? t("money.plan.why.up", { who: row.who, from: f.amount(p.previous), to: amount, per })
      : row.tag === "new"
        ? t("money.plan.why.new", { who: row.who, amount, per, since })
        : t("money.plan.why", { who: row.who, amount, per, since, number: p.account });
  const opened = asks.openedCard("subscription", onClose);
  if (opened) return opened;
  const rename = (name: string) =>
    press(() => api.call("money.plan_name", { params: { plan: id }, body: { name } }), {
      stamp: "saved",
      text:
        name && name !== p.name
          ? t("money.plan.line.name", { name })
          : t("money.plan.line.name.back", { name: p.name }),
    });
  return (
    <Opened title={row.who} onClose={onClose}>
      <p className={styles.big}>
        {amount} <span className={styles.per}>{per}</span>
      </p>
      {row.who !== p.name && (
        <p className={styles.note} data-plan-paid-to>
          {t("money.plan.paid_to", { name: p.name })}
        </p>
      )}
      {row.tag && (
        <p data-plan-tag>
          <Tag>{planTag(row, t, f)}</Tag>
        </p>
      )}
      <InShort>{why}</InShort>
      <SheetCards
        cards={p.asks}
        here={{ place: "money", id: `plan-${id}` }}
        sheet={asks}
        icon="question"
        label={t("side.question")}
        data-plan-asks
      />
      {p.contract ? (
        <Contract
          key={`${p.contract.fixed_until}-${p.contract.notice}-${p.contract.device_paid_off}`}
          terms={p.contract}
          ended={row.tag === "runs_on"}
          onSave={(fixed, notice, device) =>
            press(
              () =>
                api.call("money.plan_terms", {
                  params: { plan: id },
                  body: {
                    fixed_until: fixed || null,
                    notice: notice || null,
                    device_paid_off: device || null,
                  },
                }),
              { stamp: "saved", text: t("money.plan.line.terms") },
            )
          }
        />
      ) : (
        <Dates
          key={`${p.dates.renews_on}-${p.dates.cancel_by}`}
          plan={p}
          onSave={(renews, cancel) =>
            press(
              () =>
                api.call("money.plan_dates", {
                  params: { plan: id },
                  body: { renews_on: renews || null, cancel_by: cancel || null },
                }),
              { stamp: "saved", text: t("money.plan.line.dates") },
            )
          }
        />
      )}
      {p.about.length > 0 && (
        <Section icon="user" label={t("money.plan.for")} data-plan-for>
          <Prose>{p.about.map((s) => s.name).join(", ")}</Prose>
        </Section>
      )}
      <Section icon="coins" label={t("money.plan.payments")} data-plan-payments>
        <ul className={styles.behind}>
          {p.payments.map((x) => (
            <li key={x.id}>
              <span>
                {f.day(x.day, true)}
                {x.up && <Tag>{t("money.plan.up")}</Tag>}
              </span>
              <span className={styles.amount}>{f.amount(x.amount, true)}</span>
            </li>
          ))}
        </ul>
      </Section>
      <Related
        items={p.papers.map((paper) => ({
          key: paper.id,
          icon: "file-text" as const,
          label: paper.title,
          where: t("place.papers"),
          to: placePath("papers", paper.id),
        }))}
      />
      {line && <DoneLine stamp={line.stamp} text={line.text} onUndo={() => void undo()} />}
      {failed && <p className={styles.failed}>{t("money.press_failed")}</p>}
      <SheetFoot>
        {!line && (
          <Improve>
            <Rename who={row.who} name={p.name} onSave={rename} />
            <Correction
              label={t("money.plan.not_one")}
              line={t("money.plan.not_one.line")}
              onClick={() =>
                void press(() => api.call("money.not_a_plan", { params: { plan: id } }), {
                  stamp: "noted",
                  text: t("money.plan.line.not_one", { who: row.who }),
                })
              }
            />
            <Correction
              label={t("money.plan.stopped")}
              line={t("money.plan.cannot_cancel")}
              onClick={() =>
                void press(() => api.call("money.plan_stopped", { params: { plan: id } }), {
                  stamp: "noted",
                  text: t("money.plan.line.stopped", { who: row.who }),
                })
              }
            />
          </Improve>
        )}
        <WhatHappened
          item={id}
          seen={p}
          onChange={() => setRound((n) => n + 1)}
          where={<p data-plan-where>{area ? t("money.plan.where", { area }) : t("money.where.nowhere")}</p>}
        />
      </SheetFoot>
    </Opened>
  );
}

/** In short for a payment that needs no paper: that it comes back, how many went to the same name that month,
 * or the one before it; `null` when there is nothing to say (LED-032). */
function beforeSaid(p: PaymentDetail, t: T, f: ReturnType<typeof useFormat>): string | null {
  const { row, before, next } = p;
  if (row.every) {
    const every = t(`money.every.${row.every}`);
    return next ? t("money.why.next", { every, day: f.date(next) }) : t("money.why.every", { every });
  }
  if (!before || !row.who) return null;
  const way = row.amount.minor > 0 ? "from" : "to";
  if (before.count > 1)
    return t(`money.why.month.${way}`, {
      count: before.count,
      who: row.who,
      month: f.date(row.day, "month"),
      amount: f.amount({ ...before.amount, minor: Math.abs(before.amount.minor) }),
    });
  if (before.day && before.last)
    return t("money.why.last", {
      day: f.day(before.day, true),
      amount: f.amount({ ...before.last, minor: Math.abs(before.last.minor) }),
    });
  return null;
}

function Payment({
  id,
  onClose,
  matches,
  onChanged,
}: {
  id: string;
  onClose: () => void;
  matches: Matches;
  onChanged: () => void;
}) {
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
          : row.state === "no_paper_needed"
            ? beforeSaid(p, t, f)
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
  const opened = asks.openedCard("payment", onClose);
  if (opened) return opened;
  return (
    <Opened title={row.who ?? t("money.unknown")} onClose={onClose}>
      <p className={styles.big}>{f.amount(row.amount, true)}</p>
      {row.state !== "no_paper_needed" && (
        <p data-state={row.state}>
          <Tag>{t(`money.state.${row.state}`)}</Tag>
        </p>
      )}
      {why && <InShort>{why}</InShort>}
      <SheetQuestions cards={p.asks} sheet={asks} />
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
          label: paper.paper.title,
          note: t(`money.how.${paper.how}`),
          where: t("place.papers"),
          to: placePath("papers", paper.paper.id),
        }))}
      />
      {p.papers.length === 0 && (
        <LinkPaper key={matches.round} payment={row.id} first={p.choices} matches={matches} />
      )}
      <PaymentCategory
        payment={row.id}
        who={row.who}
        category={row.category}
        placedBy={p.placed_by}
        plan={p.plan}
        onChanged={() => {
          void matches.refresh(row.id);
          onChanged();
        }}
      />
      <SheetFoot>
        <WhatHappened
          item={row.id}
          seen={p}
          onChange={found.reload}
          where={<p data-payment-where>{where}</p>}
        />
      </SheetFoot>
    </Opened>
  );
}

/** Why a payment is in its category (CAT-002 to CAT-004). */
function placedWhy(by: string | null, who: string | null, plan: string | null, t: T): string {
  if (by === "rule") return t("money.category.why.rule", { who: who ?? t("money.unknown") });
  if (by === "plan") return t("money.category.why.plan", { plan: plan ?? "" });
  if (by === "own" || by === "income" || by === "model" || by === "user")
    return t(`money.category.why.${by}`);
  return t("money.category.why.none");
}

/** Every category as small pills: what counts as spending with New category among them, and apart what does not. */
export function CategoryPicks({
  categories,
  chosen,
  busy,
  onChoose,
  onAdd,
}: {
  categories: CategoryRef[];
  chosen: number | null;
  busy?: string;
  onChoose: (category: CategoryRef) => void;
  onAdd: (name: string) => void;
}) {
  const t = useT();
  const [adding, setAdding] = useState(false);
  const [name, setName] = useState("");
  const picks = (spending: boolean) =>
    categories
      .filter((c) => c.spending === spending)
      .map((c) => (
        <li key={c.id}>
          <button
            type="button"
            className={styles.catChoice}
            aria-pressed={c.id === chosen}
            aria-busy={busy === `c${c.id}` || undefined}
            onClick={() => onChoose(c)}
          >
            {categoryName(c, t)}
          </button>
        </li>
      ));
  return (
    <>
      <ul className={styles.catChoices}>
        {picks(true)}
        {!adding && (
          <li>
            <button
              type="button"
              className={`${styles.catChoice} ${styles.catNew}`}
              onClick={() => setAdding(true)}
            >
              <Icon name="plus" size={14} />
              {t("money.category.new")}
            </button>
          </li>
        )}
      </ul>
      {adding && (
        <form
          className={styles.newCategory}
          onSubmit={(event) => {
            event.preventDefault();
            if (name.trim()) onAdd(name.trim());
          }}
        >
          <input
            type="text"
            maxLength={40}
            aria-label={t("money.category.new")}
            placeholder={t("money.category.new")}
            value={name}
            // biome-ignore lint/a11y/noAutofocus: the field was asked for by the press that opens it
            autoFocus
            onChange={(event) => setName(event.target.value)}
          />
          <Button type="submit" busy={busy === "new"} disabled={!name.trim()}>
            {t("money.category.add")}
          </Button>
        </form>
      )}
      <div className={styles.catApart}>
        <small>{t("money.category.apart")}</small>
        <ul className={styles.catChoices}>{picks(false)}</ul>
      </div>
    </>
  );
}

/** A payment's category as a pill with why it is there; the pill opens every category, and a pick puts every
 * payment to the same name there (CAT-004). */
function PaymentCategory({
  payment,
  who,
  category,
  placedBy,
  plan,
  onChanged,
}: {
  payment: string;
  who: string | null;
  category: CategoryRef | null;
  placedBy: string | null;
  plan: string | null;
  onChanged: () => void;
}) {
  const t = useT();
  const id = useId();
  const [picking, setPicking] = useState(false);
  const [busy, setBusy] = useState<string>();
  const [failed, setFailed] = useState(false);
  const [said, setSaid] = useState<{ text: string; undo: string }>();
  const all = useAnswer(
    () => (picking ? api.call("money.categories") : Promise.resolve(undefined)),
    [picking],
  );
  const choose = async (body: { category?: number; new?: string }, key: string, label: string) => {
    setBusy(key);
    setFailed(false);
    try {
      const done = await api.call("money.category", { params: { payment }, body });
      setSaid({
        text: t("money.category.moved", { name: label, who: who ?? t("money.unknown") }),
        undo: done.undo,
      });
      setPicking(false);
      onChanged();
    } catch {
      setFailed(true);
    } finally {
      setBusy(undefined);
    }
  };
  const undo = async () => {
    if (!said) return;
    try {
      await api.call("money.undo", { body: { undo: said.undo } });
      setSaid(undefined);
      onChanged();
    } catch {
      setFailed(true);
    }
  };
  return (
    <Section icon="tag" label={t("money.category")} data-payment-category>
      {said && <DoneLine stamp="moved" text={said.text} onUndo={() => void undo()} />}
      {!said && (
        <button
          type="button"
          className={`${styles.pill} ${styles.cancel}`}
          aria-expanded={picking}
          aria-controls={picking ? id : undefined}
          data-category-pill
          onClick={() => setPicking(!picking)}
        >
          {category ? categoryName(category, t) : t("money.category.pick")}
          <span className={styles.turn} data-turned={picking || undefined}>
            <Icon name="caret-down" size={16} />
          </span>
        </button>
      )}
      {!said && !picking && <Prose>{placedWhy(placedBy, who, plan, t)}</Prose>}
      {!said && picking && (
        <div id={id} className={styles.catPicker} data-category-picker>
          <Prose>{t("money.category.goes", { who: who ?? t("money.unknown") })}</Prose>
          {all.data ? (
            <CategoryPicks
              categories={all.data.categories}
              chosen={category?.id ?? null}
              busy={busy}
              onChoose={(c) => void choose({ category: c.id }, `c${c.id}`, categoryName(c, t))}
              onAdd={(name) => void choose({ new: name }, "new", name)}
            />
          ) : (
            <Waiting />
          )}
        </div>
      )}
      {failed && <p className={styles.failed}>{t("money.press_failed")}</p>}
    </Section>
  );
}

const PLAN = "plan-";

/** Money (screens.md 6): sentences, what comes back, in and out with its account picker, a payment or a
 * subscription opened. No charts (LED-022). */
function Money() {
  const t = useT();
  const shell = useShell();
  const navigate = useNavigate();
  const { payment: opened } = useParams();
  const plan = opened?.startsWith(PLAN) ? opened.slice(PLAN.length) : undefined;
  const payment = plan ? undefined : opened;
  const [account, setAccount] = useState<string | null>(null);
  const [category, setCategory] = useState<number | null>(null);
  const [seen, setSeen] = useState(shell.area);
  const moves = useRef<HTMLElement>(null);
  const [scroll, setScroll] = useState(0);
  if (seen !== shell.area) {
    setSeen(shell.area);
    setAccount(null);
    setCategory(null);
  }
  useEffect(() => {
    if (scroll) moves.current?.scrollIntoView?.({ behavior: "smooth", block: "start" });
  }, [scroll]);
  const home = useAnswer(() => api.call("money.home", { query: { area: shell.area } }), [shell.area]);
  const close = useCallback(() => navigate("/money"), [navigate]);
  const matches = useMatches();
  const data = home.data;
  return (
    <div className={styles.money}>
      <div className={styles.list}>
        <div className={styles.top}>
          <Title first>{t("money.title")}</Title>
          <p className={styles.look} data-only-look>
            {t("money.only_look")}
          </p>
        </div>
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
                <Fragment key={s.kind}>
                  {s.kind === "comes_back" && data.spent && (
                    <SpentSentence
                      spent={data.spent}
                      chosen={category}
                      onPick={(id) => {
                        setCategory(id);
                        setScroll((n) => n + 1);
                      }}
                    />
                  )}
                  <Line sentence={s} accounts={data.accounts} />
                </Fragment>
              ))}
              {data.spent && !data.sentences.some((s) => s.kind === "comes_back") && (
                <SpentSentence
                  spent={data.spent}
                  chosen={category}
                  onPick={(id) => {
                    setCategory(id);
                    setScroll((n) => n + 1);
                  }}
                />
              )}
            </Sheet>
            <ComesBack plans={data.plans} open={plan} onOpen={(id) => navigate(`/money/${PLAN}${id}`)} />
            <InAndOut
              key={`${shell.area}-${account}-${category}`}
              first={data.payments}
              area={shell.area}
              account={account}
              accounts={data.accounts}
              category={category}
              spent={data.spent}
              open={payment}
              onOpen={(id) => navigate(`/money/${id}`)}
              onChoose={setAccount}
              onCategory={setCategory}
              onChanged={home.reload}
              place={moves}
              matches={matches}
            />
          </>
        )}
      </div>
      {payment && (
        <Payment key={payment} id={payment} onClose={close} matches={matches} onChanged={home.reload} />
      )}
      {plan && <PlanSheet key={plan} id={plan} onClose={close} onChanged={home.reload} />}
    </div>
  );
}

export const route: ScreenRoute = {
  path: "/money/:payment?",
  element: <Money />,
  place: "money",
};
