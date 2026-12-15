import { type FormEvent, useState } from "react";
import { ApiError } from "../../app/api";
import { DOCS, docsLink } from "../../app/docs";
import { useT } from "../../app/i18n";
import { useAnswer } from "../../app/useAnswer";
import { Button } from "../../ui/Button";
import { Opened } from "../../ui/Opened";
import { useBusy } from "../../ui/useBusy";
import type { ConnectionChange, Editable, OlderCount, TidyChange } from "./contract";
import styles from "./Office.module.css";
import { api, Group, Row, TextButton, useFormat } from "./parts";

/** Which part of a mailbox's sheet is open. */
export type MailboxView = "details" | "login" | "certificate" | "tidy" | "older";

type LabelMode = TidyChange["label_mode"];
const LABEL_MODES: { mode: LabelMode; key: string }[] = [
  { mode: "label mailboxes", key: "folders" },
  { mode: "keywords", key: "keywords" },
  { mode: "off", key: "off" },
];

/** A SHA-256 fingerprint as people compare it: pairs of capitals, joined by colons. */
export function pairs(fingerprint: string): string {
  return (fingerprint.match(/../g) ?? []).join(":").toUpperCase();
}

/** A mailbox's details (CFG-034): its sign-in, the certificate when it needs trusting, tidying and
 * older mail, each saved on its own. The stored password is never sent here. */
export function MailboxSheet({
  connection,
  start = "details",
  onClose,
  onChanged,
}: {
  connection: string;
  start?: MailboxView;
  onClose: () => void;
  onChanged: () => void;
}) {
  const t = useT();
  const f = useFormat();
  const found = useAnswer(() => api.call("office.connection", { params: { connection } }), [connection]);
  const [view, setView] = useState<MailboxView>(start);
  const [saved, setSaved] = useState<string | null>(null);
  const [tidyBusy, setTidyBusy] = useState(false);
  const [tidyRefused, setTidyRefused] = useState(false);
  const box = found.data;
  const back = (what?: string) => {
    setSaved(what ?? null);
    setView("details");
    found.reload();
    onChanged();
  };
  if (!box) return <Opened title={t("connections.change")} onClose={onClose} children={null} />;
  const certificate = box.certificate;
  // Asked for the certificate, but nothing waits to be trusted: the details instead.
  const shown =
    view === "certificate" && (!certificate || certificate.state === "trusted") ? "details" : view;
  const switchTidy = async (on: boolean) => {
    setTidyBusy(true);
    setTidyRefused(false);
    try {
      await api.call("office.tidy", { params: { connection }, body: { ...box.tidy, on } });
      setSaved(on ? "tidy" : null);
    } catch (error) {
      if (error instanceof ApiError) setTidyRefused(true);
      else throw error;
    } finally {
      setTidyBusy(false);
      found.reload();
      onChanged();
    }
  };
  if (shown === "login")
    return (
      <Login box={box} onClose={onClose} onSaved={() => back("login")} onBack={() => setView("details")} />
    );
  if (shown === "certificate" && certificate)
    return <Certificate box={box} onClose={onClose} onTrusted={() => back("certificate")} />;
  if (shown === "tidy")
    return (
      <Tidy box={box} onClose={onClose} onSaved={() => back("tidy")} onBack={() => setView("details")} />
    );
  if (shown === "older")
    return (
      <OlderSheet
        box={box}
        onClose={onClose}
        onStarted={() => back("older")}
        onBack={() => setView("details")}
      />
    );
  return (
    <Opened title={box.name} onClose={onClose}>
      <div className={styles.form} data-mailbox={box.id}>
        <p>{t("mailbox.saved_each")}</p>
        <Group name={t("mailbox.signing_in")}>
          <Row
            testId="sign-in"
            title={t("mailbox.sign_in.title", { user: box.username, host: box.host })}
            line={t("mailbox.sign_in.line", { port: box.port })}
            stamp={saved === "login" ? "saved" : undefined}
            links={<TextButton onClick={() => setView("login")}>{t("mailbox.sign_in.change")}</TextButton>}
          />
          {certificate && (
            <Row
              testId="certificate"
              title={t("mailbox.certificate")}
              line={t(`mailbox.certificate.${certificate.state}`)}
              meta={<span className={styles.fingerprint}>{pairs(certificate.fingerprint)}</span>}
              state={certificate.state === "trusted" ? "fine" : "needs_you"}
              stateText={t(
                certificate.state === "trusted"
                  ? "mailbox.certificate.state.trusted"
                  : "connections.needs_you",
              )}
              act={
                certificate.state !== "trusted" && (
                  <Button kind="act" onClick={() => setView("certificate")}>
                    {t("mailbox.certificate.check")}
                  </Button>
                )
              }
            />
          )}
        </Group>
        <Group name={t("mailbox.in_mailbox")}>
          <Row
            testId="tidy"
            title={t("tidy.title")}
            line={
              tidyRefused
                ? t("tidy.refused")
                : box.tidy.on
                  ? t("tidy.on", { folder: box.tidy.completed_folder.replace(/^\\/, "") })
                  : t("tidy.off")
            }
            state={tidyRefused ? "needs_you" : "fine"}
            stateText={tidyBusy ? t("connections.working") : t(box.tidy.on ? "privacy.on" : "privacy.off")}
            stamp={saved === "tidy" ? "saved" : undefined}
            links={
              <>
                <TextButton
                  role="switch"
                  aria-checked={box.tidy.on}
                  disabled={tidyBusy}
                  onClick={() => void switchTidy(!box.tidy.on)}
                >
                  {t(box.tidy.on ? "ai.turn_off" : "ai.turn_on")}
                </TextButton>
                <TextButton onClick={() => setView("tidy")}>{t("tidy.settings")}</TextButton>
              </>
            }
          />
          <Row
            testId="older"
            title={t("older.title")}
            line={
              box.older.bringing_in
                ? t("older.busy", { days: box.older.bringing_in })
                : t("older.line", { day: f.day(box.older.since) })
            }
            stamp={saved === "older" ? "saved" : undefined}
            links={
              !box.older.bringing_in && (
                <TextButton onClick={() => setView("older")}>{t("older.open")}</TextButton>
              )
            }
          />
        </Group>
      </div>
    </Opened>
  );
}

function BackLink({ onBack }: { onBack: () => void }) {
  const t = useT();
  return <TextButton onClick={onBack}>{t("mailbox.back")}</TextButton>;
}

/** Change the sign-in (CFG-011.e): the stored password is never sent here; an empty field keeps it. */
function Login({
  box,
  onClose,
  onSaved,
  onBack,
}: {
  box: Editable;
  onClose: () => void;
  onSaved: () => void;
  onBack: () => void;
}) {
  const t = useT();
  const [values, setValues] = useState<Record<string, string>>({
    host: box.host,
    port: String(box.port),
    username: box.username,
  });
  const [refused, setRefused] = useState(false);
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
  const [saving, whileSaving] = useBusy();
  const save = async (event: FormEvent) => {
    event.preventDefault();
    const username = values.username ?? "";
    const body: ConnectionChange = {
      // A mailbox named after its address follows a new address.
      name: box.name === box.username ? username : box.name,
      host: values.host ?? "",
      port: Number(values.port || box.port || 993),
      username,
      password: values.password ?? "",
    };
    try {
      await api.call("office.change", { params: { connection: box.id }, body });
      onSaved();
    } catch (error) {
      if (error instanceof ApiError) setRefused(true);
      else throw error;
    }
  };
  return (
    <Opened title={t("mailbox.login.title", { name: box.name })} onClose={onClose}>
      <form
        className={styles.form}
        onSubmit={(event) => void whileSaving(() => save(event))}
        data-change="mailbox"
      >
        <p>{t("mailbox.login.line")}</p>
        {field("username", t("add.username"))}
        {field("password", t("add.password"), "password", t("change.keep"))}
        {field("host", t("add.host"))}
        {field("port", t("add.port"))}
        {refused && <p role="alert">{t("change.refused")}</p>}
        <div className={styles.links}>
          <Button type="submit" kind="act" busy={saving}>
            {t("change.save")}
          </Button>
          <BackLink onBack={onBack} />
        </div>
      </form>
    </Opened>
  );
}

/** Trust the certificate its server shows (CON-009, CFG-034.a), then check the mailbox again. */
function Certificate({
  box,
  onClose,
  onTrusted,
}: {
  box: Editable;
  onClose: () => void;
  onTrusted: () => void;
}) {
  const t = useT();
  const [busy, setBusy] = useState(false);
  const [refused, setRefused] = useState(false);
  const certificate = box.certificate;
  if (!certificate) return null;
  const trust = async () => {
    setBusy(true);
    try {
      await api.call("office.trust_certificate", {
        params: { connection: box.id },
        body: { fingerprint: certificate.fingerprint },
      });
      onTrusted();
    } catch (error) {
      if (error instanceof ApiError) setRefused(true);
      else throw error;
    } finally {
      setBusy(false);
    }
  };
  return (
    <Opened title={t("certificate.title")} onClose={onClose}>
      <div className={styles.form} data-certificate={certificate.state}>
        <p>
          {t(certificate.state === "changed" ? "certificate.changed" : "certificate.line", {
            host: box.host,
          })}
        </p>
        <p>
          {t("certificate.after")}{" "}
          <a href={DOCS.mailCertificate} {...docsLink} data-docs>
            {t("docs.how")}
          </a>
        </p>
        <Group>
          <Row
            testId="fingerprint"
            title={t("certificate.fingerprint")}
            meta={<span className={styles.fingerprint}>{pairs(certificate.fingerprint)}</span>}
          />
        </Group>
        {refused && <p role="alert">{t("certificate.refused")}</p>}
        <div className={styles.links}>
          <Button kind="act" busy={busy} onClick={() => void trust()}>
            {t("certificate.trust")}
          </Button>
          <TextButton onClick={onClose}>{t("certificate.not_now")}</TextButton>
        </div>
      </div>
    </Opened>
  );
}

/** How tidying works for this mailbox (CON-012): the label mode, prefixes and folders. */
function Tidy({
  box,
  onClose,
  onSaved,
  onBack,
}: {
  box: Editable;
  onClose: () => void;
  onSaved: () => void;
  onBack: () => void;
}) {
  const t = useT();
  const [mode, setMode] = useState<LabelMode>(box.tidy.label_mode);
  const [values, setValues] = useState<Record<string, string>>({
    label_prefix: box.tidy.label_prefix,
    completed_folder: box.tidy.completed_folder,
    folder_prefix: box.tidy.folder_prefix,
    noise_folder: box.tidy.noise_folder,
  });
  const [refused, setRefused] = useState(false);
  const field = (name: string, label: string, hint?: string) => (
    <label>
      {label}
      <input
        className={styles.field}
        name={name}
        placeholder={hint}
        autoComplete="off"
        value={values[name] ?? ""}
        onChange={(e) => setValues((v) => ({ ...v, [name]: e.target.value }))}
      />
    </label>
  );
  const [saving, whileSaving] = useBusy();
  const save = async (event: FormEvent) => {
    event.preventDefault();
    setRefused(false);
    const body: TidyChange = {
      on: box.tidy.on,
      label_mode: mode,
      label_prefix: values.label_prefix ?? "",
      completed_folder: values.completed_folder ?? "",
      folder_prefix: values.folder_prefix ?? "",
      noise_folder: values.noise_folder ?? "",
    };
    try {
      await api.call("office.tidy", { params: { connection: box.id }, body });
      onSaved();
    } catch (error) {
      if (error instanceof ApiError) setRefused(true);
      else throw error;
    }
  };
  return (
    <Opened title={t("tidy.sheet.title", { name: box.name })} onClose={onClose}>
      <form
        className={styles.form}
        onSubmit={(event) => void whileSaving(() => save(event))}
        data-tidy={box.id}
      >
        <p>{t("tidy.sheet.line")}</p>
        <Group name={t("tidy.labels")}>
          {LABEL_MODES.map(({ mode: m, key }) => (
            <Row
              key={key}
              testId={`labels:${key}`}
              title={t(`tidy.labels.${key}`)}
              line={t(`tidy.labels.${key}.line`)}
              stateText={mode === m ? t("ai.in_use") : undefined}
              act={
                mode !== m && (
                  <Button kind="act" onClick={() => setMode(m)}>
                    {t("ai.use_this")}
                  </Button>
                )
              }
            />
          ))}
        </Group>
        {field("label_prefix", t("tidy.label_prefix"))}
        {field("completed_folder", t("tidy.completed"), t("tidy.completed.hint"))}
        {field("folder_prefix", t("tidy.folder_prefix"))}
        {field("noise_folder", t("tidy.noise"))}
        {refused && <p role="alert">{t("tidy.refused")}</p>}
        <div className={styles.links}>
          <Button type="submit" kind="act" busy={saving}>
            {t("change.save")}
          </Button>
          <BackLink onBack={onBack} />
        </div>
      </form>
    </Opened>
  );
}

/** Bring in older mail (MIN-006, CFG-034.c): count first, import only once confirmed. */
function OlderSheet({
  box,
  onClose,
  onStarted,
  onBack,
}: {
  box: Editable;
  onClose: () => void;
  onStarted: () => void;
  onBack: () => void;
}) {
  const t = useT();
  const [days, setDays] = useState("30");
  const [counted, setCounted] = useState<OlderCount | null>(null);
  const [also, setAlso] = useState(false);
  const [busy, setBusy] = useState(false);
  const [refused, setRefused] = useState(false);
  const attempt = async (work: () => Promise<void>) => {
    setBusy(true);
    setRefused(false);
    try {
      await work();
    } catch (error) {
      if (error instanceof ApiError) setRefused(true);
      else throw error;
    } finally {
      setBusy(false);
    }
  };
  const count = (event: FormEvent) => {
    event.preventDefault();
    void attempt(async () => {
      setCounted(
        await api.call("office.count_older", {
          params: { connection: box.id },
          body: { days: Number(days) },
        }),
      );
    });
  };
  const confirm = () =>
    attempt(async () => {
      if (!counted) return;
      await api.call("office.bring_in_older", {
        params: { connection: box.id },
        body: { days: counted.days, tidy: also && box.tidy.on },
      });
      onStarted();
    });
  const mb = counted ? Math.max(1, Math.round(counted.size / 1024 / 1024)) : 0;
  return (
    <Opened title={t("older.sheet.title")} onClose={onClose}>
      {counted ? (
        <div className={styles.form} data-older="counted">
          <p role="status">{t("older.counted", { count: counted.count, days: counted.days, mb })}</p>
          <p>{t("older.how")}</p>
          <label>
            <span>
              <input
                type="checkbox"
                checked={also && box.tidy.on}
                disabled={!box.tidy.on}
                onChange={(e) => setAlso(e.target.checked)}
              />{" "}
              {t("older.tidy")}
            </span>
          </label>
          {!box.tidy.on && <p className={styles.meta}>{t("older.tidy.needs")}</p>}
          {refused && <p role="alert">{t("older.refused")}</p>}
          <div className={styles.links}>
            <Button kind="act" busy={busy} onClick={() => void confirm()}>
              {t("older.confirm")}
            </Button>
            <TextButton onClick={() => setCounted(null)}>{t("older.again")}</TextButton>
            <BackLink onBack={onBack} />
          </div>
        </div>
      ) : (
        <form className={styles.form} onSubmit={count} data-older="ask">
          <p>{t("older.ask")}</p>
          <label>
            {t("older.days")}
            <input
              className={styles.field}
              name="days"
              inputMode="numeric"
              value={days}
              onChange={(e) => setDays(e.target.value)}
            />
          </label>
          {refused && <p role="alert">{t("older.refused")}</p>}
          <div className={styles.links}>
            <Button type="submit" kind="act" busy={busy}>
              {t("older.count")}
            </Button>
            <BackLink onBack={onBack} />
          </div>
        </form>
      )}
    </Opened>
  );
}
