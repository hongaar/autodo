import { type FormEvent, useState } from "react";
import { useNavigate } from "react-router";
import { useT } from "../../app/i18n";
import { useAnswer } from "../../app/useAnswer";
import { Avatar } from "../../ui/Avatar";
import { Button } from "../../ui/Button";
import { Opened } from "../../ui/Opened";
import { useBusy } from "../../ui/useBusy";
import { Waiting } from "../../ui/Waiting";
import type { Health, Login, Version } from "./contract";
import { healthLines } from "./health";
import styles from "./Office.module.css";
import { api, Group, pictureOf, Row, SectionHead, TextButton, useFormat } from "./parts";
import { NewerVersion } from "./VersionRow";

/** This installation (CFG-013): where autodo lives, its version with Check now, health and who can log in. */
export function Installation({ onChange }: { onChange: () => void }) {
  const t = useT();
  const f = useFormat();
  const answer = useAnswer(() => api.call("office.installation"), []);
  // The checks run afresh and can take a while; the rest of the page shows at once (HLT-012).
  const checks = useAnswer(() => api.call("office.health"), []);
  const [looking, setLooking] = useState(false);
  const [checked, setChecked] = useState<Version | null>(null);
  const c = answer.data;
  const checkNow = async () => {
    setLooking(true);
    try {
      setChecked(await api.call("office.check_release"));
      onChange();
    } finally {
      setLooking(false);
    }
  };
  const turnOn = async () => {
    await api.call("office.release_check", { body: { on: true } });
    answer.reload();
  };
  const refresh = () => {
    setChecked(null);
    answer.reload();
    onChange();
  };
  const version = checked ?? c?.version;
  const versionLine = (v: Version) => {
    if (!v.check) return t("installation.version.off");
    if (v.failed) return t("installation.version.failed");
    if (v.checked_at)
      return t("installation.version.checked", { when: `${f.day(v.checked_at)} ${f.time(v.checked_at)}` });
    return t("installation.version.never");
  };
  return (
    <>
      <SectionHead title={t("office.section.installation")} intro={t("installation.intro")} load={answer} />
      {c && version && (
        <>
          <Group name={t("installation.where")}>
            <Row testId="name" title={c.name} line={t("installation.name.line")} />
            <Row
              testId="address"
              title={c.address}
              line={`${t("installation.address.line")} ${t(c.lan ? "installation.address.lan" : "installation.address.here")}`}
              stateText={t("installation.address.home")}
            />
            {c.tailnet && (
              <Row
                testId="tailnet"
                title={c.tailnet}
                line={t("installation.tailnet.line")}
                stateText={t("installation.tailnet.state")}
              />
            )}
            <Row
              testId="certificate"
              title={t("installation.certificate")}
              line={
                c.certificate.until
                  ? t("installation.certificate.until", { day: f.day(c.certificate.until) })
                  : t("installation.certificate.none")
              }
              state="fine"
              stateText={t("connections.fine")}
            />
          </Group>
          <Group name={t("installation.version")}>
            {version.update ? (
              <NewerVersion running={version.running} update={version.update} changed={refresh} />
            ) : (
              <Row
                testId="version"
                title={t("installation.version.title", { version: version.running })}
                line={versionLine(version)}
                stateText={looking ? t("installation.looking") : undefined}
                stamp={checked && !checked.failed ? "up_to_date" : undefined}
                act={
                  version.check ? (
                    !checked && (
                      <Button kind="act" onClick={checkNow} disabled={looking}>
                        {t("installation.check_now")}
                      </Button>
                    )
                  ) : (
                    <TextButton onClick={turnOn}>{t("installation.version.turn_on")}</TextButton>
                  )
                }
              />
            )}
          </Group>
          <Group name={t("installation.health")}>
            {checks.data ? (
              checks.data.health.map((h) => <Check key={h.check} health={h} />)
            ) : checks.error ? (
              <Row
                testId="health-failed"
                title={t("error.load")}
                links={<TextButton onClick={checks.reload}>{t("action.try_again")}</TextButton>}
              />
            ) : (
              <Row testId="health-checking" title={<Waiting line={t("installation.health.checking")} />} />
            )}
          </Group>
          <Logins logins={c.logins} changed={answer.reload} />
        </>
      )}
    </>
  );
}

/** One check; what a failed job said itself opens on a press (HLT-015). */
function Check({ health }: { health: Health }) {
  const t = useT();
  const f = useFormat();
  const [open, setOpen] = useState(false);
  const { title, line, error } = healthLines(t, f, health);
  return (
    <Row
      testId={`health-${health.check}`}
      title={title}
      line={line || undefined}
      state={health.state}
      stateText={t(`connections.${health.state}`)}
      links={
        error && (
          <TextButton aria-expanded={open} onClick={() => setOpen(!open)}>
            {t(open ? "health.error.hide" : "health.error.show")}
          </TextButton>
        )
      }
    >
      {open && (
        <span className={styles.rowLine} data-error>
          {error}
        </span>
      )}
    </Row>
  );
}

type LoginSheet = { kind: "new" } | { kind: "password"; name: string } | null;

/** Who can log in (CFG-013.d): each with their picture or initial and their passkeys; you open your own profile,
 * the others get Set a new password and Remove (USR-001 to USR-003). */
function Logins({ logins, changed }: { logins: Login[]; changed: () => unknown }) {
  const t = useT();
  const go = useNavigate();
  const [sheet, setSheet] = useState<LoginSheet>(null);
  const [sure, setSure] = useState<string>();
  const remove = async (name: string) => {
    await api.call("office.remove_login", { params: { name } });
    setSure(undefined);
    await changed();
  };
  return (
    <Group name={t("installation.logins")}>
      {logins.map((l) => (
        <Row
          key={l.name}
          testId={`login-${l.name}`}
          face={<Avatar name={l.called} picture={l.picture ? pictureOf(l.name) : null} />}
          title={l.called}
          line={`${t("installation.logins.line", { name: l.name })} ${
            l.passkeys
              ? t("installation.logins.passkeys", { count: l.passkeys })
              : t("installation.logins.no_passkey")
          }`}
          meta={l.you ? t("installation.logins.you") : undefined}
          links={
            l.you ? (
              <TextButton onClick={() => go("/profile")}>{t("installation.logins.profile")}</TextButton>
            ) : sure === l.name ? (
              <TextButton onClick={() => remove(l.name)}>
                {t("installation.logins.remove_sure", { name: l.called })}
              </TextButton>
            ) : (
              <>
                <TextButton onClick={() => setSheet({ kind: "password", name: l.name })}>
                  {t("installation.logins.set_password")}
                </TextButton>
                <TextButton onClick={() => setSure(l.name)}>{t("installation.logins.remove")}</TextButton>
              </>
            )
          }
        />
      ))}
      <Row
        testId="login-add"
        title={t("installation.logins.add")}
        line={t("installation.logins.add_line")}
        act={
          <Button kind="open" onClick={() => setSheet({ kind: "new" })}>
            {t("installation.logins.add")}
          </Button>
        }
      />
      {sheet && (
        <LoginSheetView
          sheet={sheet}
          onClose={() => setSheet(null)}
          onDone={() => {
            setSheet(null);
            changed();
          }}
        />
      )}
    </Group>
  );
}

function LoginSheetView({
  sheet,
  onClose,
  onDone,
}: {
  sheet: NonNullable<LoginSheet>;
  onClose: () => void;
  onDone: () => void;
}) {
  const t = useT();
  const [values, setValues] = useState({ name: "", password: "", password2: "" });
  const [refused, setRefused] = useState(false);
  const field = (name: keyof typeof values, label: string, type = "text") => (
    <label>
      {label}
      <input
        className={styles.field}
        name={name}
        type={type}
        autoComplete={type === "password" ? "new-password" : "off"}
        value={values[name]}
        onChange={(e) => setValues((v) => ({ ...v, [name]: e.target.value }))}
      />
    </label>
  );
  const [saving, whileSaving] = useBusy();
  const save = async (event: FormEvent) => {
    event.preventDefault();
    setRefused(false);
    try {
      if (sheet.kind === "new") await api.call("office.add_login", { body: values });
      else
        await api.call("office.password", {
          params: { name: sheet.name },
          body: { password: values.password, password2: values.password2 },
        });
      onDone();
    } catch {
      setRefused(true);
    }
  };
  const isNew = sheet.kind === "new";
  return (
    <Opened
      title={isNew ? t("installation.login.new") : t("installation.login.new_password", { name: sheet.name })}
      onClose={onClose}
    >
      <form
        className={styles.form}
        onSubmit={(e) => void whileSaving(() => save(e))}
        data-login-sheet={sheet.kind}
      >
        <p>{t(isNew ? "installation.login.new_line" : "installation.login.new_password_line")}</p>
        {isNew && field("name", t("installation.login.name"))}
        {field("password", t("installation.login.password"), "password")}
        {field("password2", t("installation.login.password2"), "password")}
        {refused && (
          <p role="alert">
            {t(isNew ? "installation.login.refused" : "installation.login.password_refused")}
          </p>
        )}
        <Button type="submit" kind="act" busy={saving}>
          {t(isNew ? "installation.login.add" : "installation.login.set")}
        </Button>
      </form>
    </Opened>
  );
}
