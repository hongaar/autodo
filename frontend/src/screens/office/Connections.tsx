import { type FormEvent, useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router";
import { ApiError } from "../../app/api";
import { useT } from "../../app/i18n";
import { useAnswer } from "../../app/useAnswer";
import { Button } from "../../ui/Button";
import { Opened } from "../../ui/Opened";
import { FilterRow } from "../../ui/Pill";
import { AiGroups, type AiSheet, AiSheetView } from "./Ai";
import type { CloudService, ConnectionChange, Editable, NewMailbox, Papers, Preset } from "./contract";
import styles from "./Office.module.css";
import { api, Group, Row, SectionHead, TextButton, useFormat } from "./parts";
import { OtherDataSheet, type ShareSheet, SharingRow, SharingSheet } from "./Sharing";

/** The sheet that is open: adding or changing a mailbox, adding cloud storage or changing one, choosing
 * where the backup goes, or one of the AI sheets. */
type Sheet =
  | { add: "mailbox" }
  | { change: string }
  | { cloud: true }
  | { drive: string }
  | { backup: true }
  | { papers: true }
  | { other: string }
  | ShareSheet
  | AiSheet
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
            />
            <Row
              testId="storage"
              title={
                c.storage.cloud
                  ? t("connections.storage.cloud", { cloud: c.storage.cloud })
                  : t("connections.storage.none")
              }
              line={c.storage.cloud ? t("connections.storage.cloud_line") : t("connections.storage.here")}
              meta={
                made
                  ? t("connections.storage.backup", { when: t("did.today") })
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
                  <Button kind="act" onClick={() => setSheet({ cloud: true })}>
                    {t("connections.drives.add")}
                  </Button>
                ) : c.storage.action === "choose" ? (
                  <Button kind="act" onClick={() => setSheet({ backup: true })}>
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
                  <TextButton onClick={() => setSheet({ backup: true })}>
                    {t("connections.change")}
                  </TextButton>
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

/** Add cloud storage (STO-018.c, STO-019): pick a service, sign in there, and wait while it is connected
 * in the background (STO-020). The first service also gets the backup, and the first copy starts. */
function Cloud({ onClose, onConnected }: { onClose: () => void; onConnected: () => void }) {
  const t = useT();
  const found = useAnswer(() => api.call("office.storage"), []);
  const [refused, setRefused] = useState(false);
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
  const start = async (driver: string) => {
    setRefused(false);
    try {
      await api.call("office.connect_storage", { body: { driver } });
      setStarted(driver);
    } catch (error) {
      if (error instanceof ApiError) setRefused(true);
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

/** A connected cloud storage service (STO-019): its account, the name of its papers folder
 * (STO-017.c), and `Disconnect`, which asks first and deletes nothing there (STO-018.b). */
function Drive({
  service,
  backup,
  papers,
  onClose,
  onDone,
  onOther,
}: {
  service: CloudService | undefined;
  backup: boolean;
  papers: boolean;
  onClose: () => void;
  onDone: () => void;
  onOther: () => void;
}) {
  const t = useT();
  const [asking, setAsking] = useState(false);
  const [folder, setFolder] = useState(service?.papers_folder ?? "");
  const [refused, setRefused] = useState(false);
  if (!service) return null;
  const disconnect = async () => {
    await api.call("office.disconnect_storage", { params: { driver: service.id } });
    onDone();
  };
  const save = async (event: FormEvent) => {
    event.preventDefault();
    setRefused(false);
    try {
      await api.call("office.papers_folder", {
        params: { driver: service.id },
        body: { name: folder },
      });
      onDone();
    } catch (error) {
      if (error instanceof ApiError) setRefused(true);
      else throw error;
    }
  };
  const uses = [
    backup && t("drive.uses.backup"),
    papers && t("drive.uses.papers"),
    papers && service.inbox && t("drive.uses.inbox"),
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
          <form onSubmit={(e) => void save(e)}>
            <p>{t(service.inbox ? "drive.line_inbox" : "drive.line", { account: service.account })}</p>
            <label>
              {t(service.inbox ? "drive.folder_inbox" : "drive.folder")}
              <input
                className={styles.field}
                name="folder"
                value={folder}
                onChange={(e) => setFolder(e.target.value)}
              />
            </label>
            <p>{t("drive.folder_hint")}</p>
            {refused && <p role="alert">{t("drive.folder_refused")}</p>}
            <div className={styles.links}>
              <Button kind="act" type="submit">
                {t("action.save")}
              </Button>
              <TextButton onClick={onOther}>{t("share.other_title", { label: service.label })}</TextButton>
              <TextButton onClick={() => setAsking(true)}>
                {t("drive.disconnect.ask", { label: service.label })}
              </TextButton>
            </div>
          </form>
        )}
      </div>
    </Opened>
  );
}

/** Where papers are kept (ARC-014, STO-021), with the Inbox folder when there is one (INB-003). */
function PapersRow({
  papers,
  services,
  onChange,
}: {
  papers: Papers;
  services: CloudService[];
  onChange: () => void;
}) {
  const t = useT();
  const service = services.find((d) => d.id === papers.place);
  const links = <TextButton onClick={onChange}>{t("connections.change")}</TextButton>;
  if (service)
    return (
      <Row
        testId="papers"
        title={t("keep.on_service", { label: service.label })}
        line={`${t("keep.on_service_line", { folder: papers.folder ?? "" })}${papers.inbox ? ` ${t("keep.inbox_line")}` : ""}`}
        state="fine"
        stateText={t("connections.fine")}
        links={links}
      />
    );
  if (papers.place === "this_computer")
    return (
      <Row
        testId="papers"
        title={t("keep.here")}
        line={`${t("keep.here_line", { folder: papers.folder ?? "" })} ${t("keep.inbox_line")}`}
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
