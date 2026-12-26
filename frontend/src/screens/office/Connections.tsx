import { type FormEvent, useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router";
import { ApiError } from "../../app/api";
import { useT } from "../../app/i18n";
import { useAnswer } from "../../app/useAnswer";
import { Button } from "../../ui/Button";
import { Opened } from "../../ui/Opened";
import { FilterRow } from "../../ui/Pill";
import { useBusy } from "../../ui/useBusy";
import { AiGroups, type AiSheet, AiSheetView } from "./Ai";
import { BankGroup, type BankSheet, BankSheetView } from "./Bank";
import type { Added, CloudService, NewMailbox, Papers, Preset } from "./contract";
import { MailboxSheet, type MailboxView } from "./Mailbox";
import styles from "./Office.module.css";
import { api, Group, Row, SectionHead, TextButton, useFormat } from "./parts";
import { OtherDataSheet, type ShareSheet, SharingRow, SharingSheet } from "./Sharing";
import { TailscaleGroup } from "./Tailscale";

/** The sheet that is open: adding a mailbox or its details, adding cloud storage or changing one, choosing
 * where the backup goes, or one of the AI sheets. */
type Sheet =
  | { add: "mailbox" }
  | { change: string; view?: MailboxView }
  | { cloud: true }
  | { drive: string }
  | { folder: FolderKind; driver: string }
  | { backup: true }
  | { papers: true }
  | { other: string }
  | ShareSheet
  | AiSheet
  | BankSheet
  | null;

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
  const cameBack = params.get("bank");
  const [bankError, setBankError] = useState<string | null>(null);
  // Back from signing in at the bank (SEB-002.a): a new connection goes on to its accounts' areas.
  useEffect(() => {
    const failed = params.get("bank_error");
    if (failed) {
      setBankError(failed);
      setParams({}, { replace: true });
      return;
    }
    if (!cameBack) return;
    void api.call("office.connections").then((c) => {
      const made = c.bank_connections.find((b) => String(b.id) === cameBack);
      if (made?.accounts.every((a) => a.area === null)) setSheet({ bank: "areas", connection: made.id });
    });
    setParams({}, { replace: true });
  }, [cameBack, params, setParams]);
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
  // A bank sheet about one connection may name one made a moment ago, so the list is fetched again.
  const openBank = useCallback(
    (next: BankSheet) => {
      setSheet(next);
      if ("connection" in next) answer.reload();
    },
    [answer.reload],
  );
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
  // A new mailbox whose server shows a certificate to trust goes on to it (CFG-034.a).
  const mailboxAdded = useCallback(
    (made: Added) => {
      setSheet(made.state === "needs_you" ? { change: made.id, view: "certificate" } : null);
      answer.reload();
      onChange();
    },
    [answer.reload, onChange],
  );
  const c = answer.data;
  const backupService = c?.storage.services.find((d) => d.id === c.storage.backup);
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
                  m.action === "sign_in" ? (
                    <Button
                      kind="act"
                      busy={busy.has(m.id)}
                      onClick={() =>
                        run(m.id, () => api.call("office.check", { params: { connection: m.id } }))
                      }
                    >
                      {t("connections.sign_in")}
                    </Button>
                  ) : (
                    m.action === "check_certificate" && (
                      <Button kind="act" onClick={() => setSheet({ change: m.id, view: "certificate" })}>
                        {t("mailbox.certificate.check")}
                      </Button>
                    )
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
          <BankGroup connections={c.bank_connections} files={c.banks} open={setSheet} onChange={reload} />
          {bankError && (
            <p role="alert" data-bank-error={bankError}>
              {t(`bank.refused.${bankError}`)}
            </p>
          )}
          {signInFailed && <p role="alert">{t("ai.add.openrouter.refused")}</p>}
          <AiGroups ai={c.ai} services={c.services} open={setSheet} onChange={reload} fresh={fresh} />
          <Group name={t("connections.drives")}>
            {c.storage.services.length === 0 && (
              <li className={styles.none} data-row="no-drive">
                {t("connections.drives.empty")}
              </li>
            )}
            {c.storage.services.map((d) => (
              <Row
                key={d.id}
                testId={`drive:${d.id}`}
                title={d.label}
                line={t("connections.drives.account", { account: d.account })}
                state="fine"
                stateText={stateWord("fine")}
                links={
                  <TextButton onClick={() => setSheet({ drive: d.id })}>{t("connections.change")}</TextButton>
                }
              />
            ))}
          </Group>
          <div className={styles.add}>
            <Button kind="open" onClick={() => setSheet({ cloud: true })}>
              {t("connections.drives.add")}
            </Button>
          </div>
          <Group name={t("connections.storage")}>
            <PapersRow
              papers={c.storage.papers}
              services={c.storage.services}
              onChange={() => setSheet({ papers: true })}
              onFolder={(driver) => setSheet({ folder: "papers", driver })}
            />
            <Row
              testId="storage"
              title={
                c.storage.cloud
                  ? t("connections.storage.cloud", { cloud: c.storage.cloud })
                  : t("connections.storage.none")
              }
              line={
                backupService
                  ? t("connections.storage.cloud_line", { folder: backupService.backup_folder })
                  : t("connections.storage.here")
              }
              meta={
                made
                  ? t("connections.storage.backup", { when: t("connections.storage.today") })
                  : c.storage.cloud && c.storage.backup_at
                    ? t("connections.storage.backup", {
                        when: `${f.day(c.storage.backup_at)} ${f.time(c.storage.backup_at)}`,
                      })
                    : c.storage.cloud
                      ? t("connections.storage.no_backup")
                      : undefined
              }
              state={c.storage.state}
              stateText={busy.has("storage") ? t("connections.working") : stateWord(c.storage.state)}
              stamp={made ? "made" : undefined}
              act={
                c.storage.action === "connect" ? (
                  <Button kind="open" onClick={() => setSheet({ cloud: true })}>
                    {t("connections.drives.add")}
                  </Button>
                ) : c.storage.action === "choose" ? (
                  <Button kind="open" onClick={() => setSheet({ backup: true })}>
                    {t("connections.storage.choose")}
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
              links={
                c.storage.cloud && (
                  <>
                    <TextButton onClick={() => setSheet({ backup: true })}>
                      {t("connections.change")}
                    </TextButton>
                    {backupService && (
                      <TextButton onClick={() => setSheet({ folder: "backup", driver: backupService.id })}>
                        {t("connections.change_folder")}
                      </TextButton>
                    )}
                  </>
                )
              }
            />
            {c.storage.sharing && (
              <SharingRow
                sharing={c.storage.sharing}
                drive={c.storage.cloud ?? ""}
                open={setSheet}
                onDone={done}
              />
            )}
          </Group>
          <TailscaleGroup tailscale={c.tailscale} onChange={reload} />
          <p className={styles.foot}>{t("connections.foot")}</p>
        </>
      )}
      {sheet && "add" in sheet && <Add onClose={close} onAdded={mailboxAdded} />}
      {sheet && "bank" in sheet && c && (
        <BankSheetView
          sheet={sheet}
          connections={c.bank_connections}
          open={openBank}
          onClose={close}
          onDone={done}
        />
      )}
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
      {sheet && "change" in sheet && (
        <MailboxSheet
          key={`${sheet.change}:${sheet.view ?? "details"}`}
          connection={sheet.change}
          start={sheet.view}
          onClose={close}
          onChanged={reload}
        />
      )}
      {sheet && "cloud" in sheet && <Cloud onClose={close} onConnected={done} />}
      {sheet && "papers" in sheet && c && (
        <PapersSheet
          papers={c.storage.papers}
          services={c.storage.services}
          onClose={close}
          onDone={done}
          onAdd={() => setSheet({ cloud: true })}
        />
      )}
      {sheet && "drive" in sheet && c && (
        <Drive
          service={c.storage.services.find((d) => d.id === sheet.drive)}
          backup={c.storage.backup === sheet.drive}
          papers={c.storage.papers.place === sheet.drive}
          onClose={close}
          onDone={done}
          onOther={() => setSheet({ other: sheet.drive })}
          onFolder={(what) => setSheet({ folder: what, driver: sheet.drive })}
        />
      )}
      {sheet && "folder" in sheet && c && (
        <FolderSheet
          service={c.storage.services.find((d) => d.id === sheet.driver)}
          what={sheet.folder}
          onClose={close}
          onDone={done}
        />
      )}
      {sheet && "share" in sheet && c?.storage.sharing && (
        <SharingSheet
          sheet={sheet}
          sharing={c.storage.sharing}
          drive={c.storage.cloud ?? ""}
          onClose={close}
          onDone={done}
        />
      )}
      {sheet && "other" in sheet && c && (
        <OtherDataView service={c.storage.services.find((d) => d.id === sheet.other)} onClose={close} />
      )}
      {sheet && "backup" in sheet && c && (
        <Backup
          services={c.storage.services}
          current={c.storage.backup}
          onClose={close}
          onDone={done}
          onAdd={() => setSheet({ cloud: true })}
        />
      )}
    </>
  );
}

function Add({ onClose, onAdded }: { onClose: () => void; onAdded: (made: Added) => void }) {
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
  const [saving, whileSaving] = useBusy();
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
      onAdded(await api.call("office.add_mailbox", { body }));
    } catch (error) {
      if (error instanceof ApiError) setRefused(true);
      else throw error;
    }
  };
  return (
    <Opened title={t("connections.add_mailbox")} onClose={onClose}>
      <form
        className={styles.form}
        onSubmit={(event) => void whileSaving(() => save(event))}
        data-add="mailbox"
      >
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
          <Button type="submit" kind="act" busy={saving}>
            {t("add.save_mailbox")}
          </Button>
        )}
      </form>
    </Opened>
  );
}

/** Add cloud storage (STO-018.c, STO-019): pick a service, sign in there, and wait while it is connected
 * in the background (STO-020). The first service also gets the backup, and the first copy starts. */
function Cloud({ onClose, onConnected }: { onClose: () => void; onConnected: () => void }) {
  const t = useT();
  const found = useAnswer(() => api.call("office.storage"), []);
  // Why the last sign-in didn't start: `not_here` when it can't run on this computer (STO-026.b).
  const [refused, setRefused] = useState<{ reason: string; label: string } | null>(null);
  const [started, setStarted] = useState<string | null>(null);
  const state = found.data;
  const following = Boolean(state?.pending || state?.connecting);
  useEffect(() => {
    if (
      started &&
      state &&
      !state.pending &&
      !state.connecting &&
      state.services.some((d) => d.id === started)
    )
      onConnected();
  }, [started, state, onConnected]);
  useEffect(() => {
    if (!following) return;
    const timer = window.setInterval(found.reload, 2000);
    return () => window.clearInterval(timer);
  }, [following, found.reload]);
  const start = async (driver: string, label: string) => {
    setRefused(null);
    try {
      await api.call("office.connect_storage", { body: { driver } });
      setStarted(driver);
    } catch (error) {
      if (error instanceof ApiError) setRefused({ reason: error.fields.cloud ?? "failed", label });
      else throw error;
    }
    found.reload();
  };
  const connected = new Set(state?.services.map((d) => d.id));
  return (
    <Opened title={t("cloud.title")} onClose={onClose}>
      <div className={styles.form} data-cloud>
        <p>{t("cloud.line")}</p>
        {state?.connecting ? (
          <p role="status">{t("cloud.connecting")}</p>
        ) : state?.pending ? (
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
            {state?.drivers
              .filter((d) => !connected.has(d.id))
              .map((d) => (
                <Button key={d.id} kind="act" onClick={() => void start(d.id, d.label)}>
                  {t("cloud.sign_in", { label: d.label })}
                </Button>
              ))}
          </div>
        )}
        {refused?.reason === "not_here" ? (
          <p role="alert">{t("cloud.not_here", { label: refused.label })}</p>
        ) : (
          (refused || state?.failed) && <p role="alert">{t("cloud.refused")}</p>
        )}
      </div>
    </Opened>
  );
}

/** A connected cloud storage service (STO-019): its account, the folders autodo keeps there with
 * links to move them (STO-022, STO-023), and `Disconnect`, which asks first and deletes nothing there
 * (STO-018.b). */
function Drive({
  service,
  backup,
  papers,
  onClose,
  onDone,
  onOther,
  onFolder,
}: {
  service: CloudService | undefined;
  backup: boolean;
  papers: boolean;
  onClose: () => void;
  onDone: () => void;
  onOther: () => void;
  onFolder: (what: FolderKind) => void;
}) {
  const t = useT();
  const [asking, setAsking] = useState(false);
  if (!service) return null;
  const disconnect = async () => {
    await api.call("office.disconnect_storage", { params: { driver: service.id } });
    onDone();
  };
  const uses = [
    backup && t("drive.uses.backup"),
    papers && t("drive.uses.papers"),
    papers && service.inbox && t("drive.uses.inbox"),
  ].filter(Boolean);
  const keeps = [
    papers &&
      t(service.inbox ? "drive.keeps.papers_inbox" : "drive.keeps.papers", {
        folder: service.papers_folder,
      }),
    backup && t("drive.keeps.backup", { folder: service.backup_folder }),
  ].filter(Boolean);
  return (
    <Opened
      title={asking ? t("drive.disconnect.title", { label: service.label }) : service.label}
      onClose={onClose}
    >
      <div className={styles.form} data-drive={service.id}>
        {asking ? (
          <>
            <p>
              {uses.length > 0 && `${t("drive.disconnect.stops", { uses: uses.join(", ") })} `}
              {t("drive.disconnect.line")}
            </p>
            {backup && <p>{t("drive.disconnect.backup")}</p>}
            <div className={styles.links}>
              <Button kind="act" onClick={() => void disconnect()}>
                {t("drive.disconnect")}
              </Button>
              <TextButton onClick={() => setAsking(false)}>{t("drive.keep")}</TextButton>
            </div>
          </>
        ) : (
          <>
            <p>
              {t("drive.line", { account: service.account })}
              {keeps.length > 0 && ` ${t("drive.keeps", { where: keeps.join(t("drive.keeps.and")) })}`}
            </p>
            {keeps.length > 0 && <p>{t("drive.keeps.choose")}</p>}
            <div className={styles.links}>
              {papers && (
                <TextButton onClick={() => onFolder("papers")}>{t("drive.change_papers")}</TextButton>
              )}
              {backup && (
                <TextButton onClick={() => onFolder("backup")}>{t("drive.change_backup")}</TextButton>
              )}
              <TextButton onClick={onOther}>{t("share.other_title", { label: service.label })}</TextButton>
              <TextButton onClick={() => setAsking(true)}>
                {t("drive.disconnect.ask", { label: service.label })}
              </TextButton>
            </div>
          </>
        )}
      </div>
    </Opened>
  );
}

type FolderKind = "papers" | "backup";

/** Why a folder can't move, by the code the API answers (STO-022.b, STO-023.b). */
const FOLDER_REFUSALS = new Set(["invalid", "taken", "inside", "shared", "unreachable", "failed"]);

/** The papers or backup folder on a service, a path from its top (STO-022, STO-023): saving another
 * path moves the folder with everything in it, and deletes nothing. */
function FolderSheet({
  service,
  what,
  onClose,
  onDone,
}: {
  service: CloudService | undefined;
  what: FolderKind;
  onClose: () => void;
  onDone: () => void;
}) {
  const t = useT();
  const now = (what === "papers" ? service?.papers_folder : service?.backup_folder) ?? "";
  const [typed, setTyped] = useState(now);
  const [refused, setRefused] = useState<{ code: string; to: string } | null>(null);
  const [saving, whileSaving] = useBusy();
  if (!service) return null;
  const to = typed
    .split("/")
    .map((p) => p.trim())
    .join("/");
  const label = service.label;
  const save = async (event: FormEvent) => {
    event.preventDefault();
    setRefused(null);
    if (to === now) return onClose();
    try {
      await api.call(what === "papers" ? "office.papers_folder" : "office.backup_folder", {
        params: { driver: service.id },
        body: { name: to },
      });
      onDone();
    } catch (error) {
      if (!(error instanceof ApiError)) throw error;
      setRefused({ code: FOLDER_REFUSALS.has(error.code) ? error.code : "failed", to });
    }
  };
  const inbox = what === "papers" && service.inbox;
  return (
    <Opened title={t(`folder.${what}_title`)} onClose={onClose}>
      <form className={styles.form} data-folder={what} onSubmit={(e) => void whileSaving(() => save(e))}>
        {saving ? (
          <p role="status">{t(`folder.moving_${what}`, { to, label })}</p>
        ) : (
          <>
            <p>
              {t(inbox ? "folder.papers_line_inbox" : `folder.${what}_line`, { label })}{" "}
              {t("folder.top", { label })}
              {service.id === "google_drive" && ` ${t("folder.google")}`}
            </p>
            {refused ? (
              <p role="alert">{t(`folder.refused.${refused.code}`, { to: refused.to, label })}</p>
            ) : (
              to !== now && to && <p>{t(inbox ? "folder.moves_inbox" : "folder.moves", { now, to })}</p>
            )}
          </>
        )}
        <label>
          {t("folder.field")}
          <input
            className={styles.field}
            name="folder"
            value={typed}
            placeholder={what === "papers" ? "Documents/Papers" : "Backups/autodo"}
            disabled={saving}
            onChange={(e) => {
              setTyped(e.target.value);
              setRefused(null);
            }}
          />
        </label>
        <div className={styles.links}>
          <Button kind="act" type="submit" busy={saving}>
            {t("action.save")}
          </Button>
          <TextButton onClick={onClose}>{t("action.back")}</TextButton>
        </div>
      </form>
    </Opened>
  );
}

/** Where papers are kept (ARC-014, STO-021), with the Inbox folder when there is one (INB-003). */
function PapersRow({
  papers,
  services,
  onChange,
  onFolder,
}: {
  papers: Papers;
  services: CloudService[];
  onChange: () => void;
  onFolder: (driver: string) => void;
}) {
  const t = useT();
  const service = services.find((d) => d.id === papers.place);
  const links = <TextButton onClick={onChange}>{t("connections.change")}</TextButton>;
  if (service)
    return (
      <Row
        testId="papers"
        title={t("keep.on_service", { label: service.label })}
        line={`${t("keep.on_service_line", { folder: papers.folder ?? "" })}${papers.inbox ? ` ${t("keep.inbox_line")}` : ""} ${t(service.id === "google_drive" ? "keep.back_line_own" : "keep.back_line")}`}
        state="fine"
        stateText={t("connections.fine")}
        links={
          <>
            {links}
            <TextButton onClick={() => onFolder(service.id)}>{t("connections.change_folder")}</TextButton>
          </>
        }
      />
    );
  if (papers.place === "this_computer")
    return (
      <Row
        testId="papers"
        title={t("keep.here")}
        line={`${t("keep.here_line", { folder: papers.folder ?? "" })} ${t("keep.inbox_line")} ${t("keep.back_line")}`}
        state="fine"
        stateText={t("connections.fine")}
        links={links}
      />
    );
  return (
    <Row
      testId="papers"
      title={t("keep.none")}
      line={t("keep.none_line")}
      stateText={t("privacy.off")}
      links={links}
    />
  );
}

/** Where papers are kept, chosen (ARC-016, STO-021): the sheet says first that the files there are
 * not locked, so picking a place is the confirmation. Stopping asks whether to leave the files; the
 * folder on this computer needs the launcher command while none is there (LCH-022). */
function PapersSheet({
  papers,
  services,
  onClose,
  onDone,
  onAdd,
}: {
  papers: Papers;
  services: CloudService[];
  onClose: () => void;
  onDone: () => void;
  onAdd: () => void;
}) {
  const t = useT();
  const [step, setStep] = useState<"choose" | "here" | "off">("choose");
  const put = async (place: string, remove = false) => {
    await api.call("office.papers_place", { body: { place, confirm: true, remove } });
    onDone();
  };
  const pick = (id: string) => {
    if (id === "nowhere") setStep("off");
    else if (id === "this_computer" && !papers.here) setStep("here");
    else void put(id);
  };
  const option = (id: string, title: string, line: string) => (
    <Row
      key={id}
      testId={`papers:${id}`}
      title={title}
      line={line}
      state={papers.place === id ? "fine" : undefined}
      stateText={papers.place === id ? t("backup.in_use") : undefined}
      act={
        papers.place !== id && (
          <Button kind="act" onClick={() => pick(id)}>
            {t("backup.use")}
          </Button>
        )
      }
    />
  );
  if (step === "here")
    return (
      <Opened title={t("keep.here_title")} onClose={onClose}>
        <div className={styles.form} data-papers-here>
          <p>{t("keep.here_how")}</p>
          <p className={styles.code}>autodo papers ~/autodo-papers</p>
          <div className={styles.links}>
            <Button kind="act" onClick={() => void put("this_computer")}>
              {t("keep.here_done")}
            </Button>
            <TextButton onClick={() => setStep("choose")}>{t("action.back")}</TextButton>
          </div>
        </div>
      </Opened>
    );
  if (step === "off")
    return (
      <Opened title={t("keep.off_title")} onClose={onClose}>
        <div className={styles.form} data-papers-off>
          <p>{t("keep.off_line")}</p>
          <div className={styles.links}>
            <Button kind="act" onClick={() => void put("nowhere")}>
              {t("keep.off_leave")}
            </Button>
            <TextButton onClick={() => void put("nowhere", true)}>{t("keep.off_remove")}</TextButton>
            <TextButton onClick={() => setStep("choose")}>{t("action.back")}</TextButton>
          </div>
        </div>
      </Opened>
    );
  return (
    <Opened title={t("keep.title")} onClose={onClose}>
      <div className={styles.form} data-papers>
        <p>{t("keep.line")}</p>
        <ul className={styles.rows}>
          {services
            .filter((d) => papers.choices.includes(d.id))
            .map((d) =>
              option(
                d.id,
                t("backup.in", { label: d.label }),
                t("keep.in_folder", { folder: d.papers_folder }),
              ),
            )}
          {option("this_computer", t("keep.option_here"), t("keep.option_here_line"))}
          {option("nowhere", t("keep.option_none"), t("keep.option_none_line"))}
        </ul>
        <div className={styles.links}>
          <TextButton onClick={onAdd}>{t("connections.drives.add")}</TextButton>
        </div>
      </div>
    </Opened>
  );
}

/** Where the backup goes (STO-018.d): any connected service, or no backup. */
function Backup({
  services,
  current,
  onClose,
  onDone,
  onAdd,
}: {
  services: CloudService[];
  current: string | null;
  onClose: () => void;
  onDone: () => void;
  onAdd: () => void;
}) {
  const t = useT();
  const pick = async (driver: string | null) => {
    await api.call("office.backup_target", { body: { driver } });
    onDone();
  };
  const option = (id: string | null, title: string, line: string) => (
    <Row
      key={id ?? "none"}
      testId={`backup:${id ?? "none"}`}
      title={title}
      line={line}
      state={current === id ? "fine" : undefined}
      stateText={current === id ? t("backup.in_use") : undefined}
      act={
        current !== id && (
          <Button kind="act" onClick={() => void pick(id)}>
            {t("backup.use")}
          </Button>
        )
      }
    />
  );
  return (
    <Opened title={t("backup.title")} onClose={onClose}>
      <div className={styles.form} data-backup>
        <p>{t("cloud.line")}</p>
        <ul className={styles.rows}>
          {services.map((d) => option(d.id, t("backup.in", { label: d.label }), t("backup.locked")))}
          {option(null, t("backup.none"), t("backup.none_line"))}
        </ul>
        <div className={styles.links}>
          <TextButton onClick={onAdd}>{t("connections.drives.add")}</TextButton>
        </div>
      </div>
    </Opened>
  );
}

function OtherDataView({ service, onClose }: { service: CloudService | undefined; onClose: () => void }) {
  return service ? <OtherDataSheet service={service} onClose={onClose} /> : null;
}
