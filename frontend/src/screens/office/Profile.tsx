import { type FormEvent, useState } from "react";
import { Link } from "react-router";
import { ApiError } from "../../app/api";
import { useT } from "../../app/i18n";
import { logOut } from "../../app/Menus";
import { createPasskey, deviceLabel, passkeysWork } from "../../app/passkeys";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { Avatar } from "../../ui/Avatar";
import { BackMark, Button } from "../../ui/Button";
import { Opened } from "../../ui/Opened";
import { useBusy } from "../../ui/useBusy";
import { useSettings } from "../settings/useSettings";
import type { PasskeyView, PhoneView } from "./contract";
import styles from "./Office.module.css";
import { api, Group, pictureOf, Row, SectionHead, TextButton, useFormat } from "./parts";
import { SettingRow } from "./SettingRows";

type Sheet = "name" | "picture" | "password" | "phone" | null;
type Adding = "busy" | "added" | "no_prf" | "failed" | undefined;

/** Your profile at `/profile` (CFG-032): a plain page of its own, opened from your menu (UIX-027), apart from the
 * Back office. */
export function ProfilePage() {
  const t = useT();
  return (
    <div className={styles.office} data-profile data-plain>
      <header className={styles.top}>
        <Link to="/" className={styles.back}>
          <BackMark />
          {t("office.back_today")}
        </Link>
        <h1 className={styles.title}>
          <span aria-hidden="true">{t("app.name")} · </span>
          {t("office.section.profile")}
        </h1>
      </header>
      <main className={styles.page}>
        <Profile />
      </main>
    </div>
  );
}

/** Your profile (CFG-032): your name and picture (USR-011), your look (CFG-039), your password (USR-002), your passkeys (USR-010) and
 * Log out. */
export function Profile() {
  const t = useT();
  const f = useFormat();
  const answer = useAnswer(() => api.call("office.profile"), []);
  const look = useSettings();
  const { refresh } = useShell();
  const [sheet, setSheet] = useState<Sheet>(null);
  const [version, setVersion] = useState(0);
  const [stamp, setStamp] = useState<"name" | "password">();
  const [adding, setAdding] = useState<Adding>();
  const [removing, setRemoving] = useState<string>();
  const [phone, setPhone] = useState<PhoneView>();
  const p = answer.data;
  const host = window.location.hostname;
  const done = (what?: "name" | "password") => {
    setSheet(null);
    if (what) setStamp(what);
    answer.reload();
    if (what === "name") refresh();
  };
  const removePicture = async () => {
    await api.call("office.remove_picture");
    setVersion((v) => v + 1);
    answer.reload();
    refresh();
  };
  const remove = async (passkey: string) => {
    setRemoving(passkey);
    try {
      await api.call("office.remove_passkey", { params: { passkey } });
    } catch {
      setRemoving(undefined);
      return;
    }
    answer.reload();
  };
  const add = async () => {
    setAdding("busy");
    try {
      const { options } = await api.call("office.passkey_options");
      const { credential, prf } = await createPasskey(options);
      await api.call("office.add_passkey", { body: { credential, prf, label: deviceLabel() } });
      setAdding("added");
      answer.reload();
    } catch (error) {
      setAdding(error instanceof ApiError && error.code === "no_prf" ? "no_prf" : "failed");
    }
  };
  const passkeyLine = (k: PasskeyView) => {
    const added = f.day(k.added);
    if (!k.in_use) return t("profile.passkey.gone", { host: k.host, added });
    if (!k.last_used) return t("profile.passkey.unused", { host: k.host, added });
    return t("profile.passkey.line", { host: k.host, added, used: f.day(k.last_used) });
  };
  const inUse = p?.passkeys.filter((k) => k.in_use).length ?? 0;
  const canAdd = Boolean(p?.passkey_here) && passkeysWork();
  return (
    <>
      <SectionHead title={t("office.section.profile")} intro={t("profile.intro")} load={answer} />
      {p && (
        <>
          <Group name={t("profile.you")}>
            <Row
              testId="me"
              face={<Avatar big name={p.called} picture={p.picture ? pictureOf(p.user, version) : null} />}
              title={p.called}
              line={t("profile.logs_in_as", { name: p.user })}
              stamp={stamp === "name" ? "saved" : undefined}
              links={
                <>
                  <TextButton onClick={() => setSheet("name")}>{t("profile.change_name")}</TextButton>
                  <TextButton onClick={() => setSheet("picture")}>
                    {t(p.picture ? "profile.change_picture" : "profile.add_picture")}
                  </TextButton>
                  {p.picture && (
                    <TextButton onClick={() => void removePicture()}>
                      {t("profile.remove_picture")}
                    </TextButton>
                  )}
                </>
              }
            />
          </Group>
          {look.settings && (
            <Group name={t("profile.look")}>
              <SettingRow store={look} settingKey="look.night_shift" />
              <SettingRow store={look} settingKey="look.text_size" />
              <SettingRow store={look} settingKey="look.motion" />
            </Group>
          )}
          <Group name={t("profile.password")}>
            <Row
              testId="password"
              title={t("profile.password.title")}
              line={stamp === "password" ? t("profile.password.changed") : t("profile.password.line")}
              stamp={stamp === "password" ? "saved" : undefined}
              links={
                <TextButton onClick={() => setSheet("password")}>{t("profile.password.change")}</TextButton>
              }
            />
          </Group>
          <Group name={t("profile.passkeys")}>
            {p.passkeys.map((k) => (
              <Row
                key={k.id}
                testId={`passkey-${k.id}`}
                title={k.label}
                line={passkeyLine(k)}
                stateText={k.in_use ? undefined : t("profile.passkey.not_in_use")}
                links={
                  <TextButton onClick={() => void remove(k.id)} busy={removing === k.id}>
                    {t("profile.passkey.remove")}
                  </TextButton>
                }
              />
            ))}
            <Row
              testId="passkey-add"
              title={t("profile.passkey.add")}
              line={
                !p.passkey_here
                  ? t("profile.passkey.no_host", { host })
                  : !passkeysWork()
                    ? t("profile.passkey.no_browser")
                    : adding === "no_prf" || adding === "failed"
                      ? t(`profile.passkey.${adding}`)
                      : `${t("profile.passkey.add_line")} ${
                          inUse ? t("profile.passkey.have", { count: inUse }) : t("profile.passkey.have_none")
                        }`
              }
              stamp={adding === "added" ? "made" : undefined}
              act={
                canAdd && (
                  <Button kind="act" onClick={() => void add()} busy={adding === "busy"}>
                    {t("profile.passkey.add")}
                  </Button>
                )
              }
            />
          </Group>
          <Group name={t("profile.phones")}>
            {p.phones.map((x) => (
              <Row
                key={x.id}
                testId={`phone-${x.id}`}
                title={x.name}
                line={
                  x.last_asked
                    ? t("profile.phone.line", {
                        added: f.day(x.added),
                        day: f.day(x.last_asked),
                        time: f.time(x.last_asked),
                      })
                    : t("profile.phone.quiet", { added: f.day(x.added) })
                }
                links={<TextButton onClick={() => setPhone(x)}>{t("profile.phone.remove")}</TextButton>}
              />
            ))}
            <Row
              testId="phone-add"
              title={t("profile.phone.add")}
              line={t("profile.phone.add_line")}
              act={
                <Button kind="open" onClick={() => setSheet("phone")}>
                  {t("profile.phone.add")}
                </Button>
              }
            />
          </Group>
          <Group>
            <Row
              testId="logout"
              title={t("profile.logout_line")}
              links={<TextButton onClick={() => void logOut()}>{t("profile.logout")}</TextButton>}
            />
          </Group>
          {sheet === "name" && (
            <NameSheet called={p.called} onClose={() => setSheet(null)} onDone={() => done("name")} />
          )}
          {sheet === "picture" && (
            <PictureSheet
              onClose={() => setSheet(null)}
              onDone={() => {
                setVersion((v) => v + 1);
                done();
                refresh();
              }}
            />
          )}
          {sheet === "password" && (
            <PasswordSheet onClose={() => setSheet(null)} onDone={() => done("password")} />
          )}
          {sheet === "phone" && <PhoneSheet onClose={() => setSheet(null)} />}
          {phone && (
            <RemovePhoneSheet
              phone={phone}
              onClose={() => setPhone(undefined)}
              onDone={() => {
                setPhone(undefined);
                answer.reload();
              }}
            />
          )}
        </>
      )}
    </>
  );
}

function NameSheet({ called, onClose, onDone }: { called: string; onClose: () => void; onDone: () => void }) {
  const t = useT();
  const [name, setName] = useState(called);
  const [refused, setRefused] = useState(false);
  const [busy, run] = useBusy();
  const save = (event: FormEvent) => {
    event.preventDefault();
    void run(async () => {
      try {
        await api.call("office.call_me", { body: { name } });
        onDone();
      } catch {
        setRefused(true);
      }
    });
  };
  return (
    <Opened title={t("profile.name.title")} onClose={onClose}>
      <form className={styles.form} onSubmit={save} data-profile-sheet="name">
        <p>{t("profile.name.line")}</p>
        <label>
          {t("profile.name.field")}
          <input
            className={styles.field}
            name="name"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
        </label>
        {refused && <p role="alert">{t("profile.name.refused")}</p>}
        <Button type="submit" kind="act" busy={busy}>
          {t("profile.save")}
        </Button>
      </form>
    </Opened>
  );
}

function PictureSheet({ onClose, onDone }: { onClose: () => void; onDone: () => void }) {
  const t = useT();
  const [file, setFile] = useState<File | null>(null);
  const [refused, setRefused] = useState(false);
  const [busy, run] = useBusy();
  const save = (event: FormEvent) => {
    event.preventDefault();
    if (!file) return;
    void run(async () => {
      try {
        await api.call("office.set_picture", { file });
        onDone();
      } catch {
        setRefused(true);
      }
    });
  };
  return (
    <Opened title={t("profile.picture.title")} onClose={onClose}>
      <form className={styles.form} onSubmit={save} data-profile-sheet="picture">
        <p>{t("profile.picture.line")}</p>
        <label>
          {t("profile.picture.field")}
          <input
            className={styles.field}
            name="picture"
            type="file"
            accept="image/jpeg,image/png,image/webp"
            onChange={(e) => {
              setRefused(false);
              setFile(e.target.files?.[0] ?? null);
            }}
          />
        </label>
        <p>{t("profile.picture.hint")}</p>
        {refused && <p role="alert">{t("profile.picture.bad")}</p>}
        <Button type="submit" kind="act" disabled={!file} busy={busy}>
          {t("profile.picture.use")}
        </Button>
      </form>
    </Opened>
  );
}

function PasswordSheet({ onClose, onDone }: { onClose: () => void; onDone: () => void }) {
  const t = useT();
  const [values, setValues] = useState({ password: "", password2: "" });
  const [refused, setRefused] = useState(false);
  const [busy, run] = useBusy();
  const save = (event: FormEvent) => {
    event.preventDefault();
    void run(async () => {
      try {
        await api.call("office.own_password", { body: values });
        onDone();
      } catch {
        setRefused(true);
      }
    });
  };
  const field = (name: keyof typeof values, label: string) => (
    <label>
      {label}
      <input
        className={styles.field}
        name={name}
        type="password"
        autoComplete="new-password"
        value={values[name]}
        onChange={(e) => setValues((v) => ({ ...v, [name]: e.target.value }))}
      />
    </label>
  );
  return (
    <Opened title={t("profile.password.change")} onClose={onClose}>
      <form className={styles.form} onSubmit={save} data-profile-sheet="password">
        <p>{t("profile.password.sheet_line")}</p>
        {field("password", t("profile.password.new"))}
        {field("password2", t("profile.password.again"))}
        {refused && <p role="alert">{t("profile.password.refused")}</p>}
        <Button type="submit" kind="act" busy={busy}>
          {t("profile.password.go")}
        </Button>
      </form>
    </Opened>
  );
}

/** Remove a phone (USR-014.c): its notifications stop, and a lost phone's passkey is a separate thing to remove. */
function RemovePhoneSheet({
  phone,
  onClose,
  onDone,
}: {
  phone: PhoneView;
  onClose: () => void;
  onDone: () => void;
}) {
  const t = useT();
  const [failed, setFailed] = useState(false);
  const [busy, run] = useBusy();
  const remove = () =>
    void run(async () => {
      try {
        await api.call("office.remove_phone", { params: { phone: phone.id } });
        onDone();
      } catch {
        setFailed(true);
      }
    });
  return (
    <Opened title={t("profile.phone.remove_title", { name: phone.name })} onClose={onClose}>
      <div className={styles.form} data-profile-sheet="remove-phone">
        <p>{t("profile.phone.remove_line")}</p>
        <p>{t("profile.phone.remove_lost")}</p>
        {failed && <p role="alert">{t("profile.phone.remove_failed")}</p>}
        <Button kind="act" onClick={remove} busy={busy}>
          {t("profile.phone.remove_go")}
        </Button>
      </div>
    </Opened>
  );
}

/** Add a phone (USR-012): the code the autodo app scans, holding only an address a phone can reach. */
function PhoneSheet({ onClose }: { onClose: () => void }) {
  const t = useT();
  const answer = useAnswer(() => api.call("office.add_a_phone"), []);
  const code = answer.data;
  return (
    <Opened title={t("profile.phone.title")} onClose={onClose}>
      <div className={styles.form} data-profile-sheet="phone">
        {code && !code.code && <p>{t("profile.phone.none")}</p>}
        {code?.code && (
          <>
            <p>{t("profile.phone.how")}</p>
            <img
              className={styles.phoneCode}
              src="/api/office/profile/phone.svg"
              alt={t("profile.phone.title")}
              width={240}
              height={240}
              data-phone-code={code.code}
            />
            <p>{t("profile.phone.then", { fp: code.fingerprint ? t("profile.phone.fp") : "" })}</p>
            <p>
              {t("profile.phone.address")}: <span data-phone-address>{code.address}</span>
            </p>
          </>
        )}
        <Button kind="act" onClick={onClose}>
          {t("profile.phone.done")}
        </Button>
      </div>
    </Opened>
  );
}
