import { type ReactNode, useId, useState } from "react";
import { useT } from "../../app/i18n";
import { Popup, useMenu } from "../../app/Menus";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { AreaMark } from "../../ui/AreaMark";
import { Button } from "../../ui/Button";
import { Icon } from "../../ui/Icon";
import { Opened } from "../../ui/Opened";
import type { StampWord } from "../../ui/Stamp";
import { Label, Prose } from "../../ui/Type";
import type { OnPress } from "../../ui/usePress";
import type { Account, Money as Amount, PayeeRef } from "./contract";
import { api, typedMinor, useFormat } from "./format";
import styles from "./Money.module.css";

type Kind = NonNullable<Account["account_kind"]>;
const KINDS: Kind[] = ["everyday", "savings", "investments"];

/** What is asked of an account in the side sheet (NW-011 to NW-013, LED-033). */
export type Asked = "add" | "value" | "change";

/** What a difference is: interest, or nothing to explain (LED-040). */
export type Off = "interest" | "balance";

/** What was done to an account, with its Undo. */
export interface Said {
  stamp: StampWord;
  text: string;
  undo: string;
  /** The account to show again after Undo. */
  back?: string | null;
}

/** What a user or the bank calls it, else the end of its number. */
export function accountName(a: Account | undefined, t: ReturnType<typeof useT>): string {
  if (!a) return "";
  return a.name || t("money.account", { number: a.number ?? "" });
}

/** The accounts' balances together, in the first one's currency. */
function total(list: Account[]): Amount | null {
  const currency = list.find((a) => a.balance)?.balance?.currency;
  if (!currency) return null;
  const same = list.filter((a) => a.balance?.currency === currency);
  return { minor: same.reduce((sum, a) => sum + (a.balance?.minor ?? 0), 0), currency };
}

/** Which account In and out shows: a pill on its heading line, not a card, with every account and its balance in
 * its list, grouped by kind, and Add an account at its end (LED-022, LED-037). */
export function AccountPicker({
  accounts,
  chosen,
  onChoose,
  onAdd,
}: {
  accounts: Account[];
  chosen: string | null;
  onChoose: (id: string | null) => void;
  onAdd: () => void;
}) {
  const t = useT();
  const f = useFormat();
  const shell = useShell();
  const { open, setOpen, button, menu, close } = useMenu();
  const id = useId();
  const listed = accounts.filter((a) => a.account_kind);
  const current = listed.find((a) => a.id === chosen);
  const stock = (a: Account | undefined) => (a ? (shell.areaById(a.area)?.stock ?? "pink") : "pink");
  const shown = current ? current.balance : total(listed);
  const groups = KINDS.map((kind) => ({ kind, list: listed.filter((a) => a.account_kind === kind) })).filter(
    (g) => g.list.length > 0,
  );
  const line = (a: Account) => {
    if (a.kind === "holding") return t("money.acc.by_hand", { day: a.on ? f.day(a.on) : "" });
    const read = a.fetched_from
      ? t("money.fetched", {
          bank: a.fetched_from,
          when: a.fetched_at ? f.dayOf(a.fetched_at) : t("money.not_yet"),
        })
      : a.on
        ? t("money.on_day", { day: f.day(a.on) })
        : t("money.no_balance");
    return a.name && a.number ? `${t("money.acc.ends", { number: a.number })} · ${read}` : read;
  };
  const item = (a: Account | undefined, small: string, balance: Amount | null) => (
    <button
      key={a?.id ?? "all"}
      type="button"
      role="menuitemradio"
      aria-checked={(a?.id ?? null) === chosen}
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
        <span className={styles.small}>{small}</span>
      </span>
      <span className={styles.amount}>{balance ? f.amount(balance) : ""}</span>
    </button>
  );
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
        <span className={styles.pillName}>{current ? accountName(current, t) : t("money.all_accounts")}</span>
        {shown && <span className={styles.pillAmount}>{f.amount(shown)}</span>}
        <Icon name="caret-down" size={16} />
      </button>
      {open && (
        <Popup id={id} label={t("money.accounts")} menu={menu} className={styles.accountMenu}>
          {item(undefined, t("money.accounts.count", { count: listed.length }), total(listed))}
          {groups.map(({ kind, list }) => {
            const sum = total(list);
            return (
              <div
                key={kind}
                role="group"
                aria-label={t(`money.acc.kind.${kind}`)}
                className={styles.accountGroup}
                data-kind={kind}
              >
                <span className={styles.accountHead} aria-hidden="true">
                  <Label>{t(`money.acc.kind.${kind}`)}</Label>
                  <span>{sum ? f.amount(sum) : ""}</span>
                </span>
                {list.map((a) => item(a, line(a), a.balance))}
              </div>
            );
          })}
          <button
            type="button"
            role="menuitem"
            className={`${styles.accountItem} ${styles.accountAdd}`}
            data-add-account
            onClick={() => {
              close();
              onAdd();
            }}
          >
            <Icon name="plus" size={14} />
            {t("money.acc.add")}
          </button>
        </Popup>
      )}
    </div>
  );
}

/** The account in view: a savings account's interest or what an investment account is up, where its value comes
 * from when it is kept by hand, and changing it (LED-036, NW-012). */
export function AccountView({
  account,
  onAsk,
  onSay,
}: {
  account: Account;
  onAsk: (what: Asked) => void;
  /** What a difference is (LED-040). */
  onSay: OnPress<[Off]>;
}) {
  const t = useT();
  const f = useFormat();
  const did = account.did;
  const byHand = account.kind === "holding";
  const said: ReactNode[] = [];
  const positive = (m: Amount) => f.amount({ ...m, minor: Math.abs(m.minor) });
  if (did?.up && did.put_in) {
    said.push(
      <Fact key="up" figure={f.amount(did.up, true)}>
        {t("money.acc.up", { amount: f.amount(did.put_in) })}
      </Fact>,
    );
    if (did.dividends.minor) said.push(t("money.acc.dividends", { amount: f.amount(did.dividends) }));
  } else if (did && !byHand) {
    said.push(
      <Fact key="interest" figure={f.amount(did.interest)}>
        {t("money.acc.interest")}
      </Fact>,
    );
    if (did.moved.minor)
      said.push(
        t(did.moved.minor > 0 ? "money.acc.moved_in" : "money.acc.moved_out", {
          amount: positive(did.moved),
        }),
      );
  } else if (!did && account.interest && account.interest_in === "balance") {
    said.push(
      <Fact key="interest" figure={f.amount(account.interest)}>
        {t("money.acc.interest.balance")}
      </Fact>,
    );
  }
  if (did?.given && account.on) {
    const added = did.added.minor;
    said.push(
      t(added > 0 ? "money.acc.given.in" : added < 0 ? "money.acc.given.out" : "money.acc.given", {
        amount: f.amount(did.given),
        day: f.date(account.on),
        moved: positive(did.added),
      }),
    );
  }
  return (
    <div className={styles.catSum} data-account-view>
      {said.length > 0 && (
        <p className={styles.accountSaid}>
          {said.map((part, i) => (
            <span key={i}>{part} </span>
          ))}
        </p>
      )}
      {account.difference && <DifferenceOf difference={account.difference} onSay={onSay} />}
      <div className={styles.decide}>
        {byHand && (
          <Button kind="open" onClick={() => onAsk("value")}>
            {t("money.acc.update")}
          </Button>
        )}
        <Button kind="plain" onClick={() => onAsk("change")}>
          {t("money.acc.change")}
        </Button>
      </div>
    </div>
  );
}

/** What the bank's balance has more or less than the payments explain (LED-040): how much and since when, and
 * after a week what it is. */
function DifferenceOf({
  difference,
  onSay,
}: {
  difference: NonNullable<Account["difference"]>;
  onSay: OnPress<[Off]>;
}) {
  const t = useT();
  const f = useFormat();
  const { amount, since, asks } = difference;
  const said = t(amount.minor > 0 ? "money.acc.off.more" : "money.acc.off.less", { day: f.date(since) });
  const figure = f.amount({ ...amount, minor: Math.abs(amount.minor) });
  if (!asks)
    return (
      <p className={styles.accountSaid} data-difference>
        {figure} {said} {t("money.acc.off.settles")}
      </p>
    );
  return (
    <div className={`${styles.box} ${styles.difference}`} data-difference="asks">
      <p className={styles.accountSaid}>
        <Fact figure={figure}>
          {said} {t("money.acc.off.what")}
        </Fact>
      </p>
      <div className={styles.decide}>
        <Button onClick={() => onSay("interest")}>{t("money.acc.off.interest")}</Button>
        <Button kind="open" onClick={() => onSay("balance")}>
          {t("money.acc.off.balance")}
        </Button>
      </div>
      <p className={styles.missing}>{t("money.acc.off.missing")}</p>
    </div>
  );
}

function Fact({ figure, children }: { figure: string; children: ReactNode }) {
  return (
    <>
      <mark className={styles.figure}>{figure}</mark> {children}
    </>
  );
}

function today(): string {
  const now = new Date();
  const two = (n: number) => String(n).padStart(2, "0");
  return `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}`;
}

/** Choices as outlined buttons, of which the picked ones are marked. An area has its colour beside its name. */
export function Choices({
  label,
  note,
  one = false,
  options,
  onPick,
  children,
}: {
  label: string;
  note?: string;
  /** Exactly one is picked. */
  one?: boolean;
  options: { id: string; name: string; on: boolean; mark?: Parameters<typeof AreaMark>[0]["stock"] }[];
  onPick: (id: string) => void;
  children?: ReactNode;
}) {
  const id = useId();
  return (
    <div
      {...{ role: one ? "radiogroup" : "group", "aria-labelledby": id }}
      className={`${styles.accountField} ${styles.accountChoices}`}
    >
      <span id={id}>{label}</span>
      {note && <small>{note}</small>}
      <div className={styles.catChoices}>
        {options.map((o) => {
          const shared = {
            type: "button" as const,
            className: styles.catChoice,
            onClick: () => onPick(o.id),
          };
          const body = (
            <>
              {o.mark && <AreaMark stock={o.mark} />}
              {o.name}
            </>
          );
          return one ? (
            <button key={o.id} role="radio" aria-checked={o.on} {...shared}>
              {body}
            </button>
          ) : (
            <button key={o.id} aria-pressed={o.on} {...shared}>
              {body}
            </button>
          );
        })}
      </div>
      {children}
    </div>
  );
}

/** Whose payments go to an account by hand (NW-011): the likely names, the picked ones first. */
function Payees({ chosen, onChange }: { chosen: PayeeRef[]; onChange: (chosen: PayeeRef[]) => void }) {
  const t = useT();
  const [narrow, setNarrow] = useState("");
  const found = useAnswer(
    () => api.call("money.payees", { query: { narrow: narrow.trim() } }),
    [narrow.trim()],
  );
  const others = (found.data?.payees ?? []).filter((p) => !chosen.some((c) => c.key === p.key));
  const all = [...chosen, ...others];
  return (
    <Choices
      label={t("money.acc.from")}
      note={t("money.acc.from.note")}
      options={all.map((p) => ({ id: p.key, name: p.name, on: chosen.includes(p) }))}
      onPick={(key) => {
        const one = all.find((p) => p.key === key);
        if (one) onChange(chosen.includes(one) ? chosen.filter((c) => c !== one) : [...chosen, one]);
      }}
    >
      <input
        type="search"
        className={styles.field}
        aria-label={t("money.acc.from.find")}
        placeholder={t("money.acc.from.find")}
        value={narrow}
        onChange={(event) => setNarrow(event.target.value)}
      />
    </Choices>
  );
}

/** Adding an account by hand, updating its value, or changing an account's name and kind, each with Undo
 * (NW-011 to NW-013, LED-033). */
export function AccountSheet({
  asked,
  account,
  accounts,
  inArea,
  onClose,
  onDone,
}: {
  asked: Asked;
  account: Account | undefined;
  accounts: Account[];
  /** The area a new account starts in. */
  inArea: number | null | undefined;
  onClose: () => void;
  /** Done: what to say, and the account to show next. */
  onDone: (said: Said, next: string | null) => Promise<void>;
}) {
  const t = useT();
  const f = useFormat();
  const shell = useShell();
  const areas = shell.shell?.areas ?? [];
  const add = asked === "add";
  const byHand = add || account?.kind === "holding";
  const currency = account?.balance?.currency ?? accounts.find((a) => a.balance)?.balance?.currency ?? "EUR";
  const did = account?.did;
  const shown = (m: Amount | null | undefined) => (m ? f.plain(m) : "");
  const [name, setName] = useState(account?.name ?? "");
  const [kind, setKind] = useState<Kind>(account?.account_kind ?? "savings");
  const cameIn = account?.interest_in ?? "payment";
  const [interest, setInterest] = useState(cameIn);
  const [area, setArea] = useState(inArea ?? areas[0]?.id);
  const [worth, setWorth] = useState(add ? "" : shown(account?.balance));
  const [on, setOn] = useState(today());
  const [put, setPut] = useState(shown(byHand ? did?.put_in : did?.earlier?.minor ? did.earlier : null));
  const [payees, setPayees] = useState<PayeeRef[]>(account?.payees ?? []);
  const [bad, setBad] = useState<"worth" | "put">();
  const [busy, setBusy] = useState<"save" | "remove">();
  const [failed, setFailed] = useState(false);
  const sign = f.sign(currency);
  const names = asked !== "value";
  const asksInterest = asked === "change" && !!account?.can_ask && kind !== "investments";
  const asksPut = names && (byHand || kind === "investments");

  const press = async (what: "save" | "remove", call: () => Promise<[Said, string | null]>) => {
    setBusy(what);
    setFailed(false);
    try {
      const [said, next] = await call();
      await onDone(said, next);
    } catch {
      setFailed(true);
      setBusy(undefined);
    }
  };
  const save = () => {
    const value = typedMinor(worth);
    const typed = put.trim() ? typedMinor(put) : null;
    if (asked !== "change" && value === undefined) return setBad("worth");
    if (asksPut && typed === undefined) return setBad("put");
    setBad(undefined);
    const money = { minor: value ?? 0, currency };
    const called = name.trim();
    void press("save", async () => {
      if (add) {
        const { undo } = await api.call("money.add_account", {
          body: {
            name: called,
            kind: kind === "investments" ? "investments" : "savings",
            area: area ?? 0,
            value: money,
            on,
            put: typed ?? null,
            payees,
          },
        });
        const now = await api.call("money.home", { query: { area: shell.area } });
        const made = now.accounts.find((a) => !accounts.some((b) => b.id === a.id));
        return [
          { stamp: "saved", text: t("money.acc.line.added", { name: called }), undo, back: null },
          made?.id ?? null,
        ];
      }
      const params = { account: account?.id ?? "" };
      if (asked === "value") {
        const { undo } = await api.call("money.set_value", { params, body: { value: money, on } });
        const text = t("money.acc.line.value", {
          name: accountName(account, t),
          amount: f.amount(money),
          day: f.date(on),
        });
        return [{ stamp: "saved", text, undo }, params.account];
      }
      const { undo } = await api.call("money.change_account", {
        params,
        body: {
          name: called,
          kind,
          put: asksPut ? (typed ?? null) : null,
          payees: byHand ? payees : [],
          interest: asksInterest && interest !== cameIn ? interest : null,
        },
      });
      const text = t("money.acc.line.changed", { name: called || accountName(account, t) });
      return [{ stamp: "saved", text, undo }, params.account];
    });
  };
  const remove = () =>
    press("remove", async () => {
      const params = { account: account?.id ?? "" };
      const { undo } = await api.call("money.remove_account", { params });
      const text = t("money.acc.line.removed", { name: accountName(account, t) });
      return [{ stamp: "noted", text, undo, back: params.account }, null];
    });

  const amountField = (key: "worth" | "put", label: string, value: string, set: (v: string) => void) => (
    <div className={styles.accountField}>
      <label className={styles.accountField}>
        <span>{label}</span>
        <input
          type="text"
          inputMode="decimal"
          className={styles.field}
          value={value}
          aria-invalid={bad === key || undefined}
          aria-describedby={bad === key ? `bad-${key}` : undefined}
          onChange={(event) => set(event.target.value)}
        />
      </label>
      {bad === key && (
        <p id={`bad-${key}`} className={styles.failed}>
          {t("money.limit.bad")}
        </p>
      )}
    </div>
  );
  const title = t(add ? "money.acc.add" : asked === "value" ? "money.acc.update" : "money.acc.change");
  const given = did?.given ?? account?.balance;
  return (
    <Opened title={title} onClose={onClose}>
      <form
        className={styles.accountForm}
        data-account-sheet={asked}
        onSubmit={(event) => {
          event.preventDefault();
          save();
        }}
      >
        <Prose>
          {asked === "value"
            ? t("money.acc.update.intro", {
                name: accountName(account, t),
                amount: given ? f.amount(given) : "",
                day: account?.on ? f.date(account.on) : "",
              })
            : t(add ? "money.acc.add.intro" : "money.acc.change.intro")}
        </Prose>
        {names && (
          <label className={styles.accountField}>
            <span>{t("money.acc.name")}</span>
            <input
              type="text"
              className={styles.field}
              maxLength={120}
              value={name}
              onChange={(event) => setName(event.target.value)}
            />
          </label>
        )}
        {names && (
          <Choices
            one
            label={t("money.acc.kind")}
            options={KINDS.filter((k) => !byHand || k !== "everyday").map((k) => ({
              id: k,
              name: t(`money.acc.kind.${k}`),
              on: k === kind,
            }))}
            onPick={(id) => setKind(id as Kind)}
          />
        )}
        {asksInterest && (
          <Choices
            one
            label={t("money.acc.interest_in")}
            note={t("money.acc.interest_in.note")}
            options={(["payment", "balance"] as const).map((way) => ({
              id: way,
              name: t(`money.acc.interest_in.${way}`),
              on: way === interest,
            }))}
            onPick={(id) => setInterest(id === "balance" ? "balance" : "payment")}
          />
        )}
        {add && areas.length > 1 && (
          <Choices
            one
            label={t("money.acc.area")}
            options={areas.map((a) => ({ id: String(a.id), name: a.name, on: a.id === area, mark: a.stock }))}
            onPick={(id) => setArea(Number(id))}
          />
        )}
        {asked !== "change" && (
          <>
            {amountField("worth", t("money.acc.worth", { sign }), worth, setWorth)}
            <label className={styles.accountField}>
              <span>{t("money.acc.on")}</span>
              <input
                type="date"
                required
                max={today()}
                className={styles.field}
                value={on}
                onChange={(event) => setOn(event.target.value)}
              />
            </label>
          </>
        )}
        {asksPut &&
          amountField("put", t(byHand ? "money.acc.put" : "money.acc.earlier", { sign }), put, setPut)}
        {names && byHand && <Payees chosen={payees} onChange={setPayees} />}
        <div className={styles.decide}>
          <Button type="submit" busy={busy === "save"} disabled={names && byHand && !name.trim()}>
            {t(add ? "money.acc.add.save" : "money.acc.save")}
          </Button>
          <Button kind="plain" onClick={onClose}>
            {t("action.cancel")}
          </Button>
        </div>
        {asked === "change" && byHand && (
          <Button kind="plain" className={styles.cancel} busy={busy === "remove"} onClick={remove}>
            {t("money.acc.remove")}
          </Button>
        )}
        {failed && <p className={styles.failed}>{t("money.press_failed")}</p>}
      </form>
    </Opened>
  );
}
