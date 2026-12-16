import { type FormEvent, useState } from "react";
import { ApiError } from "../../app/api";
import { useT } from "../../app/i18n";
import { useAnswer } from "../../app/useAnswer";
import { Button } from "../../ui/Button";
import { Opened } from "../../ui/Opened";
import { useBusy } from "../../ui/useBusy";
import type { CloudService, OtherData, Sharing, SharingVersion } from "./contract";
import styles from "./Office.module.css";
import { api, Row, TextButton, useFormat } from "./parts";

/** A sheet of the sharing row: taking over, the two versions, or deleting the version set aside. */
export type ShareSheet = { share: "take_over" | "versions" | "delete" };

function useWhen() {
  const f = useFormat();
  return (iso: string | null) => (iso ? `${f.day(iso)} ${f.time(iso)}` : "");
}

/** Who makes the changes (SHR-012, SHR-013): one row, only once another computer uses the same data,
 * with at most one action. */
export function SharingRow({
  sharing,
  drive,
  open,
  onDone,
}: {
  sharing: Sharing;
  drive: string;
  open: (sheet: ShareSheet) => void;
  onDone: () => void;
}) {
  const t = useT();
  const when = useWhen();
  const [busy, setBusy] = useState(false);
  const act = (label: string, run: () => Promise<unknown>) => (
    <Button
      kind="act"
      busy={busy}
      onClick={async () => {
        setBusy(true);
        try {
          await run();
          onDone();
        } finally {
          setBusy(false);
        }
      }}
    >
      {label}
    </Button>
  );
  const facts = {
    who: sharing.who ?? t("share.someone"),
    machine: sharing.machine ?? "",
    since: when(sharing.since),
    seen: when(sharing.seen),
  };
  const aside = sharing.set_aside[0];
  const reading = t("share.reader_line", facts);
  switch (sharing.state) {
    case "here":
      return (
        <Row
          testId="sharing"
          title={t("share.here")}
          line={aside ? t("share.aside_line", { machine: aside.machine, drive }) : t("share.here_line")}
          state="fine"
          stateText={t("connections.fine")}
          links={
            aside && (
              <TextButton onClick={() => open({ share: "delete" })}>{t("share.delete_other")}</TextButton>
            )
          }
        />
      );
    case "asked":
      return (
        <Row
          testId="sharing"
          title={t("share.here")}
          line={t("share.asked_line", facts)}
          state="needs_you"
          stateText={t("connections.needs_you")}
          act={act(t("share.hand_over"), () => api.call("office.hand_over"))}
        />
      );
    case "reader":
    case "lapsed":
      return (
        <Row
          testId="sharing"
          title={t("share.reader")}
          line={sharing.state === "lapsed" ? `${reading} ${t("share.lapsed")}` : reading}
          act={act(t("share.ask"), () => api.call("office.ask_lease"))}
        />
      );
    case "asking":
      return (
        <Row
          testId="sharing"
          title={t("share.reader")}
          line={reading}
          stateText={t("share.asked", facts)}
          links={
            <TextButton
              onClick={async () => {
                await api.call("office.withdraw_ask");
                onDone();
              }}
            >
              {t("share.withdraw")}
            </TextButton>
          }
        />
      );
    case "holder_gone":
      return (
        <Row
          testId="sharing"
          title={t("share.reader")}
          line={t("share.gone_line", facts)}
          state="needs_you"
          stateText={t("connections.needs_you")}
          act={
            <Button kind="act" onClick={() => open({ share: "take_over" })}>
              {t("share.take_over")}
            </Button>
          }
        />
      );
    case "claiming":
      return <Row testId="sharing" title={t("share.claiming")} line={t("share.claiming_line")} />;
    default:
      return (
        <Row
          testId="sharing"
          title={t("share.two")}
          line={t("share.two_line")}
          state="needs_you"
          stateText={t("connections.needs_you")}
          act={
            <Button kind="act" onClick={() => open({ share: "versions" })}>
              {t("share.choose")}
            </Button>
          }
        />
      );
  }
}

/** The sheets of the sharing row: taking over asks first (SHR-006), the two versions (SHR-013.a), and
 * deleting the version set aside asks first (SHR-013.b). */
export function SharingSheet({
  sheet,
  sharing,
  drive,
  onClose,
  onDone,
}: {
  sheet: ShareSheet;
  sharing: Sharing;
  drive: string;
  onClose: () => void;
  onDone: () => void;
}) {
  const t = useT();
  const when = useWhen();
  const run = async (call: () => Promise<unknown>) => {
    await call();
    onDone();
  };
  if (sheet.share === "take_over") {
    const machine = sharing.machine ?? "";
    return (
      <Opened title={t("share.take_over_title", { machine })} onClose={onClose}>
        <div className={styles.form} data-take-over>
          <p>{t("share.take_over_line", { machine, seen: when(sharing.seen) })}</p>
          <div className={styles.links}>
            <Button
              kind="act"
              onClick={() => run(() => api.call("office.take_over", { body: { confirm: true } }))}
            >
              {t("share.take_over")}
            </Button>
            <TextButton onClick={onClose}>{t("action.not_now")}</TextButton>
          </div>
        </div>
      </Opened>
    );
  }
  if (sheet.share === "delete") {
    const aside = sharing.set_aside[0];
    if (!aside) return null;
    return (
      <Opened title={t("share.delete_title")} onClose={onClose}>
        <div className={styles.form} data-delete-version>
          <p>{t("share.delete_line", { machine: aside.machine, drive })}</p>
          <div className={styles.links}>
            <Button
              kind="act"
              onClick={() => run(() => api.call("office.delete_set_aside", { body: { stem: aside.stem } }))}
            >
              {t("share.delete_it")}
            </Button>
            <TextButton onClick={onClose}>{t("drive.keep")}</TextButton>
          </div>
        </div>
      </Opened>
    );
  }
  const version = (v: SharingVersion) => (
    <Row
      key={v.stem}
      testId={`version:${v.machine}`}
      title={v.machine}
      line={t("share.version_line", { who: v.user || t("share.someone"), when: when(v.at) })}
      meta={t("share.version_meta", { papers: v.papers, mails: v.mails, payments: v.payments })}
      act={
        <Button
          kind="act"
          onClick={() => run(() => api.call("office.choose_version", { body: { stem: v.stem } }))}
        >
          {t("share.go_on")}
        </Button>
      }
    />
  );
  return (
    <Opened title={t("share.two")} onClose={onClose}>
      <div className={styles.form} data-versions>
        <p>{t("share.versions_line", { drive })}</p>
        <ul className={styles.rows}>{sharing.versions.map(version)}</ul>
      </div>
    </Opened>
  );
}

/** Use other data from a service (SHR-014): the account's other autodo data, then unlocking one with a
 * login name and password. Changes here that no copy holds are named first (SHR-011.b). Afterwards the
 * person logs in to the new data. */
export function OtherDataSheet({ service, onClose }: { service: CloudService; onClose: () => void }) {
  const t = useT();
  const f = useFormat();
  const found = useAnswer(
    () => api.call("office.other_data", { params: { driver: service.id } }),
    [service.id],
  );
  const [picked, setPicked] = useState<OtherData | null>(null);
  const [user, setUser] = useState("");
  const [password, setPassword] = useState("");
  const [refused, setRefused] = useState(false);
  const [busy, setBusy] = useState(false);
  // Data found by the path of its folder (STO-024): Proton Drive lists only what is in `autodo/`.
  const [path, setPath] = useState("");
  const [looked, setLooked] = useState<Record<string, string>>({});
  const [missing, setMissing] = useState<string | null>(null);
  const [looking, whileLooking] = useBusy();
  const list = found.data;
  const names = (v: OtherData) => v.users.join(t("share.and")) || t("share.someone");
  const [extra, setExtra] = useState<OtherData[]>([]);
  const shown = [...(list?.vaults ?? []), ...extra.filter((v) => !list?.vaults.some((w) => w.id === v.id))];
  const look = async (event: FormEvent) => {
    event.preventDefault();
    setMissing(null);
    const folder = path.trim();
    try {
      const vault = await api.call("office.look_for_data", {
        params: { driver: service.id },
        body: { name: folder },
      });
      setLooked((l) => ({ ...l, [vault.id]: folder }));
      setExtra((e) => [...e.filter((v) => v.id !== vault.id), vault]);
      setPath("");
    } catch (error) {
      if (error instanceof ApiError) setMissing(folder);
      else throw error;
    }
  };
  if (picked && list) {
    const replace = async (event: FormEvent) => {
      event.preventDefault();
      setRefused(false);
      setBusy(true);
      try {
        await api.call("office.replace_data", {
          params: { driver: service.id },
          body: {
            vault: picked.id,
            user,
            password,
            acknowledge: list.unsaved,
            folder: looked[picked.id] ?? "",
          },
        });
        window.location.assign("/");
      } catch (error) {
        if (error instanceof ApiError) setRefused(true);
        else throw error;
      } finally {
        setBusy(false);
      }
    };
    const since = list.synced_at ? `${f.day(list.synced_at)} ${f.time(list.synced_at)}` : t("share.set_up");
    return (
      <Opened title={t("share.unlock_title", { names: names(picked) })} onClose={onClose}>
        <form className={styles.form} data-unlock onSubmit={(e) => void replace(e)}>
          <p>{t("share.unlock_line")}</p>
          {list.unsaved && <p>{t("share.unsaved", { since })}</p>}
          <label>
            {t("share.login_name")}
            <input
              className={styles.field}
              name="user"
              autoComplete="off"
              value={user}
              onChange={(e) => setUser(e.target.value)}
            />
          </label>
          <label>
            {t("share.password")}
            <input
              className={styles.field}
              name="password"
              type="password"
              autoComplete="off"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </label>
          {refused && <p role="alert">{t("share.refused")}</p>}
          <div className={styles.links}>
            <Button kind="act" type="submit" busy={busy}>
              {t(list.unsaved ? "share.replace_lose" : "share.replace")}
            </Button>
            <TextButton onClick={() => setPicked(null)}>{t("action.back")}</TextButton>
          </div>
        </form>
      </Opened>
    );
  }
  return (
    <Opened title={t("share.other_title", { label: service.label })} onClose={onClose}>
      <div className={styles.form} data-other-data>
        <p>{t("share.other_line", { label: service.label })}</p>
        <p>{t("share.other_kept")}</p>
        {list && list.vaults.length === 0 && extra.length === 0 && (
          <p>{t("share.other_none", { label: service.label })}</p>
        )}
        <ul className={styles.rows}>
          {shown.map((v) => (
            <Row
              key={v.id}
              testId={`other:${v.id}`}
              title={t("share.other_name", { names: names(v) })}
              act={
                <Button
                  kind="act"
                  onClick={() => {
                    setPicked(v);
                    setUser(v.users[0] ?? "");
                  }}
                >
                  {t("backup.use")}
                </Button>
              }
            />
          ))}
        </ul>
        {list?.by_path && (
          <form data-look onSubmit={(e) => void whileLooking(() => look(e))}>
            <label>
              {t("share.look_field")}
              <input
                className={styles.field}
                name="path"
                value={path}
                placeholder="Backups/autodo"
                onChange={(e) => setPath(e.target.value)}
              />
            </label>
            {missing !== null && <p role="alert">{t("share.look_none", { folder: missing })}</p>}
            <div className={styles.links}>
              <Button kind="open" type="submit" busy={looking} disabled={!path.trim()}>
                {t("share.look")}
              </Button>
            </div>
          </form>
        )}
      </div>
    </Opened>
  );
}
