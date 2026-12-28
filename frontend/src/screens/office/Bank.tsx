import { type FormEvent, useEffect, useRef, useState } from "react";
import { ApiError } from "../../app/api";
import { DOCS, docsLink } from "../../app/docs";
import { useT } from "../../app/i18n";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { AreaMark } from "../../ui/AreaMark";
import { Button } from "../../ui/Button";
import { Opened } from "../../ui/Opened";
import { useBusy } from "../../ui/useBusy";
import type { Bank, BankChoice, BankConnectionRow, BankLine } from "./contract";
import styles from "./Office.module.css";
import { api, Group, Row, TextButton, useFormat } from "./parts";

/** The bank sheets (CON-025, SEB-001, SEB-002, SEB-005, SEB-007, SRB-001). */
export type BankSheet =
  | { bank: "choose" }
  | { bank: "setup"; name: string; country: string }
  | { bank: "signing"; name: string; country: string; renew?: number }
  | { bank: "areas"; connection: number }
  | { bank: "key"; name: string; connection?: number }
  | { bank: "file" }
  | { bank: "change"; connection: number }
  | { bank: "renew"; connection: number };

const LEAVE_OUT = "out";
const ENABLE_BANKING = "https://enablebanking.com/cp/";
const REVOLUT = "https://business.revolut.com/";
/** The broker whose key comes with a secret, by its name in the list of banks. */
const TRADING212 = "Trading 212";

/** The Bank group (CON-023, CON-024): each connection with its accounts, areas, last fetch and, when it
 * signs in at the bank, the end of its permission; then the accounts read only from statement files. */
export function BankGroup({
  connections,
  files,
  open,
  onChange,
}: {
  connections: BankConnectionRow[];
  files: Bank[];
  open: (sheet: BankSheet) => void;
  onChange: () => void;
}) {
  const t = useT();
  const f = useFormat();
  const shell = useShell();
  const [busy, setBusy] = useState<number | null>(null);
  const [fetched, setFetched] = useState<number | null>(null);
  const area = (id: number | null) => (id === null ? "" : (shell.areaById(id)?.name ?? ""));
  const accounts = (c: BankConnectionRow) =>
    c.accounts
      .filter((a) => a.area !== null)
      .map((a) => t("bank.account_in", { name: a.name, last4: a.last4, area: area(a.area) }))
      .join("; ");
  const fetchNow = async (c: BankConnectionRow) => {
    setBusy(c.id);
    try {
      await api.call("office.bank_fetch", { params: { connection: String(c.id) } });
      setFetched(c.id);
    } finally {
      setBusy(null);
      onChange();
    }
  };
  const remove = async (c: BankConnectionRow) => {
    setBusy(c.id);
    try {
      await api.call("office.bank_remove", { params: { connection: String(c.id) } });
    } finally {
      setBusy(null);
      onChange();
    }
  };
  const meta = (c: BankConnectionRow) => {
    const when = c.last_fetch
      ? fetched === c.id
        ? t("bank.fetched_now")
        : t("bank.fetched", { day: f.day(c.last_fetch), time: f.time(c.last_fetch) })
      : t(c.bank === TRADING212 ? "bank.t212.first_fetch" : "bank.first_fetch");
    if (!c.until) return when;
    const ends = t(c.state === "ended" ? "bank.ended_on" : "bank.ends_on", { day: f.day(c.until) });
    return `${when} · ${ends}`;
  };
  const reason = (c: BankConnectionRow) =>
    c.reason === "off" && c.off
      ? t("bank.reason.off", { amount: f.money(c.off) })
      : c.reason === "currency" && c.other
        ? t("bank.reason.currency", { account: c.other.account, currency: c.other.currency })
        : c.reason
          ? t(`bank.reason.${c.reason}`)
          : undefined;
  const renews = (c: BankConnectionRow) =>
    c.how === "sign_in" && (c.reason === "ends" || c.reason === "ended" || c.reason === "refused");
  return (
    <>
      <Group name={t("connections.bank")}>
        {connections.length === 0 && files.length === 0 && (
          <li className={styles.none} data-row="no-bank">
            {t("connections.bank.empty")}
          </li>
        )}
        {connections.map((c) => (
          <Row
            key={c.id}
            testId={`bankc:${c.id}`}
            title={c.bank}
            line={
              <>
                {accounts(c) ? `${accounts(c)}. ` : ""}
                {t("bank.only_look")}
                {c.state !== "fine" && (
                  <>
                    {" "}
                    <span data-bank-reason={c.reason}>{reason(c)}</span>
                  </>
                )}
              </>
            }
            meta={meta(c)}
            state={c.state === "fine" ? "fine" : "needs_you"}
            stateText={
              busy === c.id
                ? t("connections.working")
                : t(`connections.${c.state === "fine" ? "fine" : "needs_you"}`)
            }
            stamp={fetched === c.id ? "fetched" : undefined}
            act={
              renews(c) ? (
                <Button kind="act" onClick={() => open({ bank: "renew", connection: c.id })}>
                  {t("bank.renew")}
                </Button>
              ) : (
                c.how === "key" &&
                c.reason === "refused" && (
                  <Button kind="act" onClick={() => open({ bank: "key", name: c.bank, connection: c.id })}>
                    {t("bank.change_key")}
                  </Button>
                )
              )
            }
            links={
              <>
                {c.state !== "ended" && (
                  <TextButton busy={busy === c.id} onClick={() => fetchNow(c)}>
                    {t("bank.fetch_now")}
                  </TextButton>
                )}
                <TextButton onClick={() => open({ bank: "change", connection: c.id })}>
                  {t("connections.change")}
                </TextButton>
                <TextButton disabled={busy === c.id} onClick={() => remove(c)}>
                  {t("connections.remove")}
                </TextButton>
              </>
            }
          />
        ))}
        {files.map((b) => (
          <Row
            key={b.id}
            testId={b.id}
            title={t("connections.bank.name", { last4: b.last4 })}
            line={t("connections.bank.line")}
            meta={
              b.last_statement
                ? t("connections.bank.last", { day: f.day(b.last_statement) })
                : t("connections.bank.none")
            }
            state="fine"
            stateText={t("connections.fine")}
          />
        ))}
      </Group>
      <div className={styles.add}>
        <Button kind="open" onClick={() => open({ bank: "choose" })} data-connect-bank>
          {t("bank.connect")}
        </Button>
      </div>
    </>
  );
}

/** One of the bank sheets. */
export function BankSheetView({
  sheet,
  connections,
  open,
  onClose,
  onDone,
}: {
  sheet: BankSheet;
  connections: BankConnectionRow[];
  open: (sheet: BankSheet) => void;
  onClose: () => void;
  onDone: () => void;
}) {
  const found = "connection" in sheet ? connections.find((c) => c.id === sheet.connection) : undefined;
  switch (sheet.bank) {
    case "choose":
      return <Choose open={open} onClose={onClose} />;
    case "setup":
      return <Setup name={sheet.name} country={sheet.country} open={open} onClose={onClose} />;
    case "signing":
      return (
        <Signing
          name={sheet.name}
          country={sheet.country}
          renew={sheet.renew}
          known={connections.map((c) => c.id)}
          open={open}
          onClose={onClose}
          onDone={onDone}
        />
      );
    case "key":
      return (
        <Key bank={sheet.name} connection={sheet.connection} open={open} onClose={onClose} onDone={onDone} />
      );
    case "file":
      return <File open={open} onClose={onClose} />;
    case "areas":
      return found ? <Areas connection={found} onClose={onClose} onDone={onDone} /> : null;
    case "change":
      return found ? <Change connection={found} open={open} onClose={onClose} onDone={onDone} /> : null;
    case "renew":
      return found ? <Renew connection={found} open={open} onClose={onClose} /> : null;
  }
}

/** Connect a bank: one list of banks with a find field, the service behind each left unsaid (CON-025). */
function Choose({ open, onClose }: { open: (sheet: BankSheet) => void; onClose: () => void }) {
  const t = useT();
  const choices = useAnswer(() => api.call("office.bank_choices"), []);
  const [find, setFind] = useState("");
  const needle = find.trim().toLowerCase();
  const banks = (choices.data?.banks ?? []).filter((b) => !needle || b.name.toLowerCase().includes(needle));
  const twice = new Set(
    (choices.data?.banks ?? []).map((b) => b.name).filter((n, i, all) => all.indexOf(n) !== i),
  );
  const choose = (b: BankChoice) => {
    if (b.how === "key") open({ bank: "key", name: b.name });
    else if (choices.data?.ready) open({ bank: "signing", name: b.name, country: b.country });
    else open({ bank: "setup", name: b.name, country: b.country });
  };
  return (
    <Opened title={t("bank.connect")} onClose={onClose}>
      <div className={styles.form} data-bank-sheet="choose">
        <p>{t("bank.choose.line")}</p>
        <label>
          {t("bank.find")}
          <input
            className={styles.field}
            name="find"
            type="search"
            autoComplete="off"
            value={find}
            onChange={(e) => setFind(e.target.value)}
          />
        </label>
      </div>
      <Group>
        {banks.map((b) => (
          <Row
            key={`${b.name}:${b.country}`}
            testId={`bank-choice:${b.name}`}
            title={twice.has(b.name) && b.country ? `${b.name} (${b.country})` : b.name}
            act={
              <Button kind="act" onClick={() => choose(b)}>
                {t("bank.choose")}
              </Button>
            }
          />
        ))}
        <Row
          testId="bank-choice:file"
          title={t("bank.not_listed")}
          line={t("bank.not_listed.line")}
          act={
            <Button kind="plain" onClick={() => open({ bank: "file" })}>
              {t("bank.how")}
            </Button>
          }
        />
      </Group>
    </Opened>
  );
}

/** The one-time setup, only before the first bank that needs it (SEB-001). */
function Setup({
  name,
  country,
  open,
  onClose,
}: {
  name: string;
  country: string;
  open: (sheet: BankSheet) => void;
  onClose: () => void;
}) {
  const t = useT();
  const setup = useAnswer(() => api.call("office.bank_setup"), []);
  const [appId, setAppId] = useState("");
  const [wrong, setWrong] = useState(false);
  const [saving, whileSaving] = useBusy();
  const download = () => {
    if (!setup.data) return;
    const blob = new Blob([setup.data.public_key], { type: "application/x-pem-file" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = "autodo-public-key.pem";
    link.click();
    URL.revokeObjectURL(link.href);
  };
  const save = async (event: FormEvent) => {
    event.preventDefault();
    setWrong(false);
    try {
      await api.call("office.bank_app_id", { body: { app_id: appId.trim() } });
      open({ bank: "signing", name, country });
    } catch (error) {
      if (error instanceof ApiError) setWrong(true);
      else throw error;
    }
  };
  return (
    <Opened title={t("bank.setup.title", { bank: name })} onClose={onClose}>
      <form
        className={styles.form}
        data-bank-sheet="setup"
        onSubmit={(event) => void whileSaving(() => save(event))}
      >
        <p>{t("bank.setup.why", { bank: name })}</p>
        <p>{t("bank.setup.one", { back: setup.data?.back ?? "" })}</p>
        <p>{t("bank.setup.two")}</p>
        <p>{t("bank.setup.three")}</p>
        <p>{t("bank.setup.four")}</p>
        <div className={styles.links}>
          <a className={styles.pageLink} href={ENABLE_BANKING} target="_blank" rel="noopener noreferrer">
            {t("bank.setup.open")}
          </a>
          <TextButton onClick={download} disabled={!setup.data} data-bank-download>
            {t("bank.setup.download")}
          </TextButton>
          <a className={styles.pageLink} href={DOCS.bankSetup} {...docsLink} data-docs>
            {t("docs.how")}
          </a>
        </div>
        <label>
          {t("bank.setup.app_id")}
          <input
            className={styles.field}
            name="app_id"
            autoComplete="off"
            placeholder={t("bank.setup.app_id_hint")}
            value={appId}
            onChange={(e) => setAppId(e.target.value)}
          />
        </label>
        {wrong && <p role="alert">{t("bank.setup.wrong")}</p>}
        <div className={styles.links}>
          <Button kind="go" type="submit" disabled={!appId.trim()} busy={saving}>
            {t("bank.setup.next", { bank: name })}
          </Button>
          <Button kind="plain" onClick={() => open({ bank: "choose" })}>
            {t("bank.back")}
          </Button>
        </div>
      </form>
    </Opened>
  );
}

/** Why connecting failed; accounts not linked yet are linked at Enable Banking (SEB-010.a). */
export function BankRefused({ code }: { code: string }) {
  const t = useT();
  const line = useRef<HTMLParagraphElement>(null);
  // Back from the bank the page opens at its top, and this line stands further down.
  useEffect(() => {
    line.current?.scrollIntoView?.({ block: "center" });
  }, []);
  return (
    <p ref={line} role="alert" data-bank-error={code}>
      {t(`bank.refused.${code}`)}
      {code === "no_accounts" && (
        <>
          {" "}
          <a className={styles.pageLink} href={ENABLE_BANKING} target="_blank" rel="noopener noreferrer">
            {t("bank.setup.open")}
          </a>
        </>
      )}
    </p>
  );
}

/** Signing in at the bank in a new tab; the return address comes back by itself, or is pasted (SEB-002). */
function Signing({
  name,
  country,
  renew,
  known,
  open,
  onClose,
  onDone,
}: {
  name: string;
  country: string;
  renew?: number;
  known: number[];
  open: (sheet: BankSheet) => void;
  onClose: () => void;
  onDone: () => void;
}) {
  const t = useT();
  const [waiting, setWaiting] = useState(false);
  const [address, setAddress] = useState("");
  const [refused, setRefused] = useState<string | null>(null);
  const [saving, whileSaving] = useBusy();
  const [before] = useState(() => new Set(known));
  useEffect(() => {
    if (!waiting || renew !== undefined) return;
    const timer = window.setInterval(() => {
      void api.call("office.connections").then((c) => {
        const made = c.bank_connections.find((b) => !before.has(b.id));
        if (made) open({ bank: "areas", connection: made.id });
      });
    }, 2000);
    return () => window.clearInterval(timer);
  }, [waiting, before, renew, open]);
  const start = async () => {
    setRefused(null);
    const page = window.open("", "_blank");
    try {
      const { url } = await api.call("office.bank_start", {
        body: { name, country, connection: renew ?? null },
      });
      if (page) page.location.href = url;
      else window.open(url, "_blank", "noopener");
      setWaiting(true);
    } catch (error) {
      page?.close();
      if (error instanceof ApiError) setRefused(error.fields.bank ?? "provider");
      else throw error;
    }
  };
  const paste = async (event: FormEvent) => {
    event.preventDefault();
    setRefused(null);
    try {
      const made = await api.call("office.bank_address", { body: { address } });
      if (renew !== undefined) onDone();
      else open({ bank: "areas", connection: made.id });
    } catch (error) {
      if (error instanceof ApiError) setRefused(error.fields.bank ?? "provider");
      else throw error;
    }
  };
  return (
    <Opened title={t("bank.sign_in.title", { bank: name })} onClose={onClose}>
      <div className={styles.form} data-bank-sheet="signing">
        {waiting ? (
          <>
            <p role="status">{t("bank.sign_in.waiting", { bank: name })}</p>
            <p>{t("bank.sign_in.waiting_line", { bank: name })}</p>
            <form className={styles.form} onSubmit={(event) => void whileSaving(() => paste(event))}>
              <label>
                {t("bank.sign_in.address")}
                <input
                  className={styles.field}
                  name="address"
                  autoComplete="off"
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                />
              </label>
              <Button type="submit" kind="act" disabled={!address.trim()} busy={saving}>
                {t("bank.sign_in.done")}
              </Button>
            </form>
            <Button kind="plain" onClick={() => setWaiting(false)}>
              {t("action.cancel")}
            </Button>
          </>
        ) : (
          <>
            <p>{t("bank.sign_in.line", { bank: name })}</p>
            <div className={styles.links}>
              <Button kind="go" onClick={() => start()}>
                {t("bank.sign_in.button", { bank: name })}
              </Button>
              <Button kind="plain" onClick={() => open({ bank: "choose" })}>
                {t("bank.back")}
              </Button>
            </div>
          </>
        )}
        {refused && <BankRefused code={refused} />}
      </div>
    </Opened>
  );
}

/** The area buttons of one account, with Leave out (SEB-007). */
function AccountAreas({
  account,
  value,
  warn,
  onPick,
}: {
  account: BankLine;
  value: string;
  warn: boolean;
  onPick: (value: string) => void;
}) {
  const t = useT();
  const shell = useShell();
  const areas = shell.shell?.areas ?? [];
  return (
    <Row
      testId={`bank-account:${account.id}`}
      title={t("bank.account", { name: account.name, last4: account.last4 })}
      line={warn && account.business ? t("bank.business") : undefined}
      act={
        <div
          role="radiogroup"
          aria-label={t("bank.area_of", { name: account.name })}
          className={styles.links}
        >
          {areas.map((a) => (
            <Button
              key={a.id}
              kind={value === String(a.id) ? "act" : "plain"}
              role="radio"
              aria-checked={value === String(a.id)}
              onClick={() => onPick(String(a.id))}
              data-bank-area={a.name}
            >
              <AreaMark stock={a.stock} />
              {a.name}
            </Button>
          ))}
          <Button
            kind={value === LEAVE_OUT ? "act" : "plain"}
            role="radio"
            aria-checked={value === LEAVE_OUT}
            onClick={() => onPick(LEAVE_OUT)}
            data-bank-area="out"
          >
            {t("bank.leave_out")}
          </Button>
        </div>
      }
    />
  );
}

function useAreaPicks(connection: BankConnectionRow) {
  const shell = useShell();
  const first = shell.shell?.area ?? shell.shell?.areas[0]?.id;
  const [chosen, setPicks] = useState<Record<string, string>>({});
  // An account not picked yet keeps its area, or goes to the area in view, else the first one (SEB-007).
  const picks = Object.fromEntries(
    connection.accounts.map((a) => [
      String(a.id),
      chosen[String(a.id)] ??
        (a.area !== null ? String(a.area) : first !== undefined ? String(first) : LEAVE_OUT),
    ]),
  );
  const body = {
    areas: Object.fromEntries(
      Object.entries(picks).map(([id, v]) => [id, v === LEAVE_OUT ? null : Number(v)]),
    ),
  };
  return { picks, setPicks, body };
}

/** Which area is each account for, or left out (SEB-007). */
function Areas({
  connection,
  onClose,
  onDone,
}: {
  connection: BankConnectionRow;
  onClose: () => void;
  onDone: () => void;
}) {
  const t = useT();
  const { picks, setPicks, body } = useAreaPicks(connection);
  const [saving, whileSaving] = useBusy();
  const broker = connection.bank === TRADING212;
  const count = Object.values(picks).filter((v) => v !== LEAVE_OUT).length;
  const save = async () => {
    await api.call("office.bank_areas", { params: { connection: String(connection.id) }, body });
    onDone();
  };
  return (
    <Opened title={t(broker ? "bank.t212.areas.title" : "bank.areas.title")} onClose={onClose}>
      <div className={styles.form} data-bank-sheet="areas">
        <p>
          {broker
            ? t("bank.t212.areas.line")
            : connection.accounts.length === 1
              ? t("bank.areas.line.one", { bank: connection.bank })
              : t("bank.areas.line", { count: connection.accounts.length, bank: connection.bank })}
        </p>
      </div>
      <Group>
        {connection.accounts.map((a) => (
          <AccountAreas
            key={a.id}
            account={a}
            warn={connection.how === "sign_in"}
            value={picks[String(a.id)] ?? LEAVE_OUT}
            onPick={(v) => setPicks((p) => ({ ...p, [String(a.id)]: v }))}
          />
        ))}
      </Group>
      <div className={styles.links}>
        {count > 0 ? (
          <Button kind="act" busy={saving} onClick={() => whileSaving(save)} data-bank-connect>
            {count === 1 ? t("bank.areas.connect.one") : t("bank.areas.connect", { count })}
          </Button>
        ) : (
          <Button kind="plain" busy={saving} onClick={() => whileSaving(save)} data-bank-connect>
            {t("bank.areas.nothing")}
          </Button>
        )}
      </div>
    </Opened>
  );
}

/** A bank or broker with a read-only key, checked at once (SRB-001, ST2-001). With ``connection`` the new
 * key takes the place of that connection's. */
function Key({
  bank,
  connection,
  open,
  onClose,
  onDone,
}: {
  bank: string;
  connection?: number;
  open: (sheet: BankSheet) => void;
  onClose: () => void;
  onDone: () => void;
}) {
  const t = useT();
  const broker = bank === TRADING212;
  const [key, setKey] = useState("");
  const [secret, setSecret] = useState("");
  const [refused, setRefused] = useState<string | null>(null);
  const [saving, whileSaving] = useBusy();
  const check = async (event: FormEvent) => {
    event.preventDefault();
    setRefused(null);
    try {
      const made = await api.call("office.bank_key", {
        body: { bank, key, secret, connection: connection ?? null },
      });
      if (connection !== undefined) onDone();
      else open({ bank: "areas", connection: made.id });
    } catch (error) {
      if (error instanceof ApiError) setRefused(error.fields.key ?? "key_refused");
      else throw error;
    }
  };
  const why = (code: string) => {
    if (code === "provider" || code === "key_other") return t(`bank.key.refused.${code}`, { bank });
    if (!broker) return t("bank.key.refused");
    if (code === "key_account" || code === "key_dividends" || code === "key_transactions")
      return t(`bank.t212.refused.${code}`);
    return t("bank.t212.refused");
  };
  return (
    <Opened
      title={t(connection === undefined ? "bank.key.title" : "bank.key.change_title", { bank })}
      onClose={onClose}
    >
      <form
        className={styles.form}
        data-bank-sheet="key"
        onSubmit={(event) => void whileSaving(() => check(event))}
      >
        <p>{t(broker ? "bank.t212.one" : "bank.key.one")}</p>
        <p>{t(broker ? "bank.t212.two" : "bank.key.two")}</p>
        {!broker && (
          <a className={styles.pageLink} href={REVOLUT} target="_blank" rel="noopener noreferrer">
            {t("bank.key.open")}
          </a>
        )}
        <a
          className={styles.pageLink}
          href={broker ? DOCS.trading212Key : DOCS.revolutKey}
          {...docsLink}
          data-docs
        >
          {t(broker ? "bank.t212.open" : "docs.how")}
        </a>
        <label>
          {t("bank.key.field")}
          <input
            className={styles.field}
            name="key"
            type="password"
            autoComplete="new-password"
            value={key}
            onChange={(e) => setKey(e.target.value)}
          />
        </label>
        {broker && (
          <label>
            {t("bank.t212.secret")}
            <input
              className={styles.field}
              name="secret"
              type="password"
              autoComplete="new-password"
              value={secret}
              onChange={(e) => setSecret(e.target.value)}
            />
          </label>
        )}
        {refused && <p role="alert">{why(refused)}</p>}
        <div className={styles.links}>
          <Button kind="act" type="submit" disabled={!key.trim() || (broker && !secret.trim())} busy={saving}>
            {t("bank.key.check")}
          </Button>
          <Button
            kind="plain"
            onClick={() =>
              open(connection === undefined ? { bank: "choose" } : { bank: "change", connection })
            }
          >
            {t("bank.back")}
          </Button>
        </div>
      </form>
    </Opened>
  );
}

/** A bank not in the list: its statements as files. */
function File({ open, onClose }: { open: (sheet: BankSheet) => void; onClose: () => void }) {
  const t = useT();
  return (
    <Opened title={t("bank.file.title")} onClose={onClose}>
      <div className={styles.form} data-bank-sheet="file">
        <p>{t("bank.file.one")}</p>
        <p>{t("bank.file.two")}</p>
        <Button kind="plain" onClick={() => open({ bank: "choose" })}>
          {t("bank.back")}
        </Button>
      </div>
    </Opened>
  );
}

/** A connection's accounts and areas, and when its permission ends (CON-023). */
function Change({
  connection,
  open,
  onClose,
  onDone,
}: {
  connection: BankConnectionRow;
  open: (sheet: BankSheet) => void;
  onClose: () => void;
  onDone: () => void;
}) {
  const t = useT();
  const f = useFormat();
  const { picks, setPicks, body } = useAreaPicks(connection);
  const [saving, whileSaving] = useBusy();
  const save = async () => {
    await api.call("office.bank_areas", { params: { connection: String(connection.id) }, body });
    onDone();
  };
  return (
    <Opened title={connection.bank} onClose={onClose}>
      <div className={styles.form} data-bank-sheet="change">
        <p>
          {connection.until
            ? t("bank.change.until", { day: f.day(connection.until) })
            : t(connection.bank === TRADING212 ? "bank.t212.change" : "bank.change.key")}
        </p>
      </div>
      <Group name={t("bank.accounts")}>
        {connection.accounts.map((a) => (
          <AccountAreas
            key={a.id}
            account={a}
            warn={false}
            value={picks[String(a.id)] ?? LEAVE_OUT}
            onPick={(v) => setPicks((p) => ({ ...p, [String(a.id)]: v }))}
          />
        ))}
      </Group>
      <div className={styles.links}>
        <Button kind="act" busy={saving} onClick={() => whileSaving(save)}>
          {t("bank.done")}
        </Button>
        {connection.how === "sign_in" ? (
          <Button kind="plain" onClick={() => open({ bank: "renew", connection: connection.id })}>
            {t("bank.renew_now")}
          </Button>
        ) : (
          <Button
            kind="plain"
            onClick={() => open({ bank: "key", name: connection.bank, connection: connection.id })}
          >
            {t("bank.change_key")}
          </Button>
        )}
      </div>
    </Opened>
  );
}

/** Renew the permission at the bank: sign in once more, nothing else changes (SEB-005.b). */
function Renew({
  connection,
  open,
  onClose,
}: {
  connection: BankConnectionRow;
  open: (sheet: BankSheet) => void;
  onClose: () => void;
}) {
  const t = useT();
  return (
    <Opened title={t("bank.renew.title", { bank: connection.bank })} onClose={onClose}>
      <div className={styles.form} data-bank-sheet="renew">
        <p>{t("bank.renew.line", { bank: connection.bank })}</p>
        <div className={styles.links}>
          <Button
            kind="go"
            onClick={() =>
              open({ bank: "signing", name: connection.bank, country: "", renew: connection.id })
            }
          >
            {t("bank.sign_in.button", { bank: connection.bank })}
          </Button>
          <Button kind="plain" onClick={onClose}>
            {t("bank.not_now")}
          </Button>
        </div>
      </div>
    </Opened>
  );
}
