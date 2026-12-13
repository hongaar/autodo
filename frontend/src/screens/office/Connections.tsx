import { type FormEvent, useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router";
import { ApiError } from "../../app/api";
import { useT } from "../../app/i18n";
import { useAnswer } from "../../app/useAnswer";
import { Button } from "../../ui/Button";
import { Opened } from "../../ui/Opened";
import { FilterRow } from "../../ui/Pill";
import { AiGroups, type AiSheet, AiSheetView } from "./Ai";
import type { ConnectionChange, Editable, NewMailbox, Preset } from "./contract";
import styles from "./Office.module.css";
import { api, Group, Row, SectionHead, TextButton, useFormat } from "./parts";

/** The sheet that is open: adding or changing a mailbox, keeping a copy in the cloud, or one of the AI
 * sheets. */
type Sheet = { add: "mailbox" } | { change: string } | { cloud: true } | AiSheet | null;

/** Connections (CFG-011): each row a state word and at most one act button; adding opens from a button,
 * changing from the row, in the same sheet. */
export function Connections({ onChange }: { onChange: () => void }) {
  const t = useT();
  const f = useFormat();
  const answer = useAnswer(() => api.call("office.connections"), []);
  const [busy, setBusy] = useState<Set<string>>(new Set());
  const [sheet, setSheet] = useState<Sheet>(null);
  const [made, setMade] = useState(false);
  const [fresh, setFresh] = useState<string | null>(null);
  const [params, setParams] = useSearchParams();
  const signedIn = params.get("signed_in");
  const signInFailed = params.get("sign_in") === "again";
  // Back from OpenRouter's sign-in page (CON-017): this tab shows the new service's models.
  useEffect(() => {
    if (!signedIn) return;
    setFresh(signedIn);
    setSheet({ ai: "service", service: signedIn });
    setParams({}, { replace: true });
  }, [signedIn, setParams]);
  const run = async (id: string, work: () => Promise<unknown>) => {
    setBusy((b) => new Set(b).add(id));
    try {
      await work();
    } finally {
      setBusy((b) => {
        const next = new Set(b);
        next.delete(id);
        return next;
      });
      answer.reload();
      onChange();
    }
  };
  const close = () => setSheet(null);
  const done = useCallback(() => {
    setSheet(null);
    answer.reload();
    onChange();
  }, [answer.reload, onChange]);
  const reload = useCallback(() => {
    answer.reload();
    onChange();
  }, [answer.reload, onChange]);
  // A new AI service goes on to its own models, to choose one (CON-018.b).
  const added = useCallback(
    (id: string) => {
      setFresh(id);
      setSheet({ ai: "service", service: id });
      answer.reload();
      onChange();
    },
    [answer.reload, onChange],
  );
  const c = answer.data;
  const stateWord = (state: "fine" | "needs_you") => t(`connections.${state}`);
  return (
    <>
      <SectionHead title={t("office.section.connections")} intro={t("connections.intro")} load={answer} />
      {c && (
        <>
          <Group name={t("connections.mailboxes")}>
            {c.mailboxes.length === 0 && <li className={styles.none}>{t("connections.mailboxes.empty")}</li>}
            {c.mailboxes.map((m) => (
              <Row
                key={m.id}
                testId={m.id}
                title={m.name}
                meta={
                  m.last_read
                    ? t("connections.last_read", { when: f.day(m.last_read) })
                    : t("connections.never_read")
                }
                state={m.state}
                stateText={busy.has(m.id) ? t("connections.working") : stateWord(m.state)}
                act={
                  m.action === "sign_in" && (
                    <Button
                      kind="act"
                      busy={busy.has(m.id)}
                      onClick={() =>
                        run(m.id, () => api.call("office.check", { params: { connection: m.id } }))
                      }
                    >
                      {t("connections.sign_in")}
                    </Button>
                  )
                }
                links={
                  <>
                    <TextButton onClick={() => setSheet({ change: m.id })}>
                      {t("connections.change")}
                    </TextButton>
                    <TextButton
                      disabled={busy.has(m.id)}
                      onClick={() =>
                        run(m.id, () => api.call("office.remove", { params: { connection: m.id } }))
                      }
                    >
                      {t("connections.remove")}
                    </TextButton>
                  </>
                }
              />
            ))}
          </Group>
          <div className={styles.add}>
            <Button kind="open" onClick={() => setSheet({ add: "mailbox" })}>
              {t("connections.add_mailbox")}
            </Button>
          </div>
          <Group name={t("connections.bank")}>
            {c.banks.length === 0 && (
              <li className={styles.none} data-row="no-bank">
                {t("connections.bank.empty")}
              </li>
            )}
            {c.banks.map((b) => (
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
                stateText={stateWord("fine")}
              />
            ))}
          </Group>
          {signInFailed && <p role="alert">{t("ai.add.openrouter.refused")}</p>}
          <AiGroups ai={c.ai} services={c.services} open={setSheet} onChange={reload} fresh={fresh} />
          <Group name={t("connections.storage")}>
            <Row
              testId="storage"
              title={
                c.storage.cloud
                  ? t("connections.storage.cloud", { cloud: c.storage.cloud })
                  : t("connections.storage.here")
              }
              meta={
                made
                  ? t("connections.storage.backup", { when: t("did.today") })
                  : c.storage.cloud && c.storage.backup_at
                    ? t("connections.storage.backup", {
                        when: `${f.day(c.storage.backup_at)} ${f.time(c.storage.backup_at)}`,
                      })
                    : t("connections.storage.no_backup")
              }
              state={c.storage.state}
              stateText={busy.has("storage") ? t("connections.working") : stateWord(c.storage.state)}
              stamp={made ? "made" : undefined}
              act={
                c.storage.action === "connect" ? (
                  <Button kind="act" onClick={() => setSheet({ cloud: true })}>
                    {t("connections.storage.connect")}
                  </Button>
                ) : (
                  c.storage.action &&
                  !made && (
                    <Button
                      kind="act"
                      busy={busy.has("storage")}
                      onClick={() =>
                        run("storage", async () => {
                          await api.call("office.backup");
                          setMade(true);
                        })
                      }
                    >
                      {t(c.storage.action === "try_again" ? "action.try_again" : "connections.make_backup")}
                    </Button>
                  )
                )
              }
            />
          </Group>
          <p className={styles.foot}>{t("connections.foot")}</p>
        </>
      )}
      {sheet && "add" in sheet && <Add onClose={close} onAdded={done} />}
      {sheet && "ai" in sheet && c && (
        <AiSheetView
          sheet={sheet}
          ai={c.ai}
          services={c.services}
          open={setSheet}
          onClose={close}
          onDone={done}
          onAdded={added}
        />
      )}
      {sheet && "change" in sheet && <Change connection={sheet.change} onClose={close} onChanged={done} />}
      {sheet && "cloud" in sheet && <Cloud onClose={close} onConnected={done} />}
    </>
  );
}

function Add({ onClose, onAdded }: { onClose: () => void; onAdded: () => void }) {
  const t = useT();
  const presets = useAnswer(() => api.call("office.presets"), []);
  const [preset, setPreset] = useState<Preset | null>(null);
  const [values, setValues] = useState<Record<string, string>>({});
  const [refused, setRefused] = useState(false);
  const list = presets.data?.mailboxes;
  const pick = (id: string) => {
    const found = list?.find((p) => p.id === id) ?? null;
    setPreset(found);
    setValues((v) => ({
      ...v,
      host: found?.host ?? "",
      port: String(found?.port ?? ""),
    }));
  };
  const field = (name: string, label: string, type = "text") => (
    <label>
      {label}
      <input
        className={styles.field}
        name={name}
        type={type}
        autoComplete={type === "password" ? "new-password" : "off"}
        value={values[name] ?? ""}
        onChange={(e) => setValues((v) => ({ ...v, [name]: e.target.value }))}
      />
    </label>
  );
  const save = async (event: FormEvent) => {
    event.preventDefault();
    if (!preset) return;
    try {
      const body: NewMailbox = {
        name: values.username ?? "",
        host: values.host ?? "",
        port: Number(values.port || preset.port || 993),
        security: preset.security === "starttls" ? "starttls" : "tls",
        username: values.username ?? "",
        password: values.password ?? "",
        preset: preset.id === "proton-bridge" || preset.id === "gmail" ? preset.id : "other",
      };
      await api.call("office.add_mailbox", { body });
      onAdded();
    } catch (error) {
      if (error instanceof ApiError) setRefused(true);
      else throw error;
    }
  };
  return (
    <Opened title={t("connections.add_mailbox")} onClose={onClose}>
      <form className={styles.form} onSubmit={save} data-add="mailbox">
        {list && (
          <FilterRow<string>
            label={t("add.preset")}
            value={preset?.id ?? null}
            onChange={pick}
            choices={list.map((p) => ({
              value: p.id,
              label: t(`add.preset.${p.id}`),
            }))}
          />
        )}
        {preset && (
          <>
            {field("username", t("add.username"))}
            {field("password", t("add.password"), "password")}
            {field("host", t("add.host"))}
            {field("port", t("add.port"))}
          </>
        )}
        {refused && <p role="alert">{t("add.refused")}</p>}
        {preset && (
          <Button type="submit" kind="act">
            {t("add.save_mailbox")}
          </Button>
        )}
      </form>
    </Opened>
  );
}

/** Change a mailbox (CFG-011.e): the add form, filled in. The stored password is never sent here; an
 * empty field keeps it. */
function Change({
  connection,
  onClose,
  onChanged,
}: {
  connection: string;
  onClose: () => void;
  onChanged: () => void;
}) {
  const t = useT();
  const found = useAnswer(() => api.call("office.connection", { params: { connection } }), [connection]);
  const [values, setValues] = useState<Record<string, string>>({});
  const [refused, setRefused] = useState(false);
  const was: Editable | undefined = found.data;
  useEffect(() => {
    if (!was) return;
    setValues({
      host: was.host,
      port: String(was.port),
      username: was.username,
    });
  }, [was]);
  const field = (name: string, label: string, type = "text", hint?: string) => (
    <label>
      {label}
      <input
        className={styles.field}
        name={name}
        type={type}
        placeholder={hint}
        autoComplete={type === "password" ? "new-password" : "off"}
        value={values[name] ?? ""}
        onChange={(e) => setValues((v) => ({ ...v, [name]: e.target.value }))}
      />
    </label>
  );
  const save = async (event: FormEvent) => {
    event.preventDefault();
    if (!was) return;
    const username = values.username ?? "";
    const body: ConnectionChange = {
      // A mailbox named after its address follows a new address.
      name: was.name === was.username ? username : was.name,
      host: values.host ?? "",
      port: Number(values.port || was.port || 993),
      username,
      password: values.password ?? "",
    };
    try {
      await api.call("office.change", { params: { connection }, body });
      onChanged();
    } catch (error) {
      if (error instanceof ApiError) setRefused(true);
      else throw error;
    }
  };
  return (
    <Opened title={t("change.title", { name: was?.name ?? "" })} onClose={onClose}>
      {was && (
        <form className={styles.form} onSubmit={save} data-change="mailbox">
          {field("username", t("add.username"))}
          {field("password", t("add.password"), "password", t("change.keep"))}
          {field("host", t("add.host"))}
          {field("port", t("add.port"))}
          {refused && <p role="alert">{t("change.refused")}</p>}
          <Button type="submit" kind="act">
            {t("change.save")}
          </Button>
        </form>
      )}
    </Opened>
  );
}

/** Keep a copy in the cloud (STO-018.c): pick a drive, sign in there, and the first copy starts. */
function Cloud({ onClose, onConnected }: { onClose: () => void; onConnected: () => void }) {
  const t = useT();
  const found = useAnswer(() => api.call("office.storage"), []);
  const [refused, setRefused] = useState(false);
  const state = found.data;
  const waiting = Boolean(state?.pending);
  useEffect(() => {
    if (state?.connected) onConnected();
  }, [state, onConnected]);
  useEffect(() => {
    if (!waiting) return;
    const timer = window.setInterval(found.reload, 2000);
    return () => window.clearInterval(timer);
  }, [waiting, found.reload]);
  const start = async (driver: string) => {
    setRefused(false);
    try {
      await api.call("office.connect_storage", { body: { driver } });
    } catch (error) {
      if (error instanceof ApiError) setRefused(true);
      else throw error;
    }
    found.reload();
  };
  return (
    <Opened title={t("cloud.title")} onClose={onClose}>
      <div className={styles.form} data-cloud>
        <p>{t("cloud.line")}</p>
        {state?.pending ? (
          <div role="status">
            <p>{t("cloud.waiting")}</p>
            <p>{t(state.pending.code ? "cloud.open" : "cloud.open_link")}</p>
            <p>
              <a className={styles.signin} href={state.pending.url} target="_blank" rel="noreferrer">
                {state.pending.url}
              </a>
            </p>
            {state.pending.code && <p className={styles.code}>{state.pending.code}</p>}
          </div>
        ) : (
          <div className={styles.links}>
            {state?.drivers.map((d) => (
              <Button key={d.id} kind="act" onClick={() => void start(d.id)}>
                {t("cloud.sign_in", { label: d.label })}
              </Button>
            ))}
          </div>
        )}
        {(refused || state?.failed) && <p role="alert">{t("cloud.refused")}</p>}
      </div>
    </Opened>
  );
}
