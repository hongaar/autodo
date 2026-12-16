import { type FormEvent, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router";
import { ApiError, client } from "../../app/api";
import { useT } from "../../app/i18n";
import { type Answered, markOffered, offeredHere, passkeysWork, pickPasskey } from "../../app/passkeys";
import { Button } from "../../ui/Button";
import { useBusy } from "../../ui/useBusy";
import { type Endpoints as OfficeEndpoints, endpoints as officeEndpoints } from "../office/contract";
import { type Endpoints, endpoints, type PasskeyPossible } from "./contract";
import { Field, Frame } from "./Frame";
import styles from "./firstrun.module.css";
import { PasskeyOffer } from "./Offer";
import { leaveTo } from "./Setup";

const api = client<Endpoints>(endpoints);
const office = client<OfficeEndpoints>(officeEndpoints);

function errorOf(error: unknown): string {
  return error instanceof ApiError ? error.code : "failed";
}

type Mode = "passkey" | "password";
type Why = "ip" | "other" | "none" | "browser";

/** Which way the login opens, and why it opens on name and password (CFG-021). */
export function opening(found: PasskeyPossible | null, works: boolean): { mode: Mode; why?: Why } {
  if (!works) return { mode: "password", why: "browser" };
  if (!found) return { mode: "password" };
  if (!found.possible) return { mode: "password", why: "ip" };
  if (found.any) return { mode: "passkey" };
  return { mode: "password", why: found.elsewhere ? "other" : "none" };
}

/** The login (CFG-021): a passkey first where one can be used, name and password as the backup, then back to the
 * page that was asked for. After a password login, the offer of a passkey comes once per browser (CFG-031). */
export function Login() {
  const t = useT();
  const [params] = useSearchParams();
  const [user, setUser] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string>();
  const [possible, setPossible] = useState<PasskeyPossible | null>();
  const [chosen, setChosen] = useState<Mode>();
  const [offerTo, setOfferTo] = useState<string>();
  const [busy, setBusy] = useState(false);
  const recovered = params.get("done") === "recovered";
  const next = params.get("next") ?? "";
  const works = passkeysWork();
  useEffect(() => {
    api.call("firstrun.passkey_possible").then(setPossible, () => setPossible(null));
  }, []);
  if (possible === undefined) return <Frame>{null}</Frame>;
  const opened = opening(possible, works);
  const mode = chosen ?? opened.mode;
  const host = window.location.hostname;
  const canPasskey = works && Boolean(possible?.possible);
  const choose = (to: Mode) => {
    setError(undefined);
    setChosen(to);
  };
  /** Says why a login failed. A fault of autodo (a server error or no answer) is not the user's mistake, so it is
   * not shown as a wrong login (CFG-045); returns whether it was one. */
  const failed = (found: unknown, otherwise: string): boolean => {
    if (!(found instanceof ApiError) || found.status >= 500) {
      setError(t("login.fault"));
      return true;
    }
    const code = errorOf(found);
    setError(t(code === "locked" || code === "newer_database" ? `login.${code}` : otherwise));
    return false;
  };
  const offerOrLeave = async (to: string) => {
    if (!canPasskey || offeredHere()) return leaveTo(to);
    try {
      const mine = await office.call("office.profile");
      if (!mine.passkey_here || mine.passkeys.some((p) => p.in_use && p.host === host)) return leaveTo(to);
    } catch {
      return leaveTo(to);
    }
    markOffered();
    setOfferTo(to);
  };
  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError(undefined);
    setBusy(true);
    try {
      const { to } = await api.call("firstrun.login", { body: { user, password, next } });
      await offerOrLeave(to);
    } catch (found) {
      if (!failed(found, "login.wrong_login")) setPassword("");
    } finally {
      setBusy(false);
    }
  };
  const withPasskey = async () => {
    setError(undefined);
    setBusy(true);
    try {
      const { options } = await api.call("firstrun.passkey_options");
      let answered: Answered;
      try {
        answered = await pickPasskey(options);
      } catch {
        return; // the browser's sheet was closed: nothing to say
      }
      const { to } = await api.call("firstrun.passkey", { body: { ...answered, next } });
      leaveTo(to);
    } catch (found) {
      failed(found, "login.passkey.wrong");
    } finally {
      setBusy(false);
    }
  };
  if (offerTo !== undefined) {
    return (
      <Frame>
        <PasskeyOffer to={offerTo} onLeave={leaveTo} />
      </Frame>
    );
  }
  const status = recovered && (
    <p className={styles.big} role="status">
      {t("recovery.done")}
    </p>
  );
  if (mode === "passkey") {
    return (
      <Frame>
        <div data-view="login" data-mode="passkey">
          <h1 className={styles.question}>{t("login.title")}</h1>
          {status}
          <p className={styles.big}>{t("login.passkey.line")}</p>
          {error && (
            <p className={styles.big} role="alert">
              {error}
            </p>
          )}
          <div className={styles.row}>
            <Button kind="go" onClick={() => void withPasskey()} busy={busy}>
              {t("login.passkey.submit")}
            </Button>
          </div>
          <Button kind="plain" onClick={() => choose("password")}>
            {t("login.use_password")}
          </Button>
        </div>
      </Frame>
    );
  }
  return (
    <Frame>
      <form onSubmit={(event) => void submit(event)} data-view="login" data-mode="password">
        <h1 className={styles.question}>{t("login.title")}</h1>
        {status}
        {!chosen && opened.why && (
          <p className={styles.big} data-why={opened.why}>
            {t(`login.why.${opened.why}`, { host })}
          </p>
        )}
        <Field name="user" label={t("login.user")} value={user} onChange={setUser} autoComplete="username" />
        <Field
          name="password"
          label={t("login.password")}
          value={password}
          onChange={setPassword}
          type="password"
          autoComplete="current-password"
          error={error}
        />
        <div className={styles.row}>
          <Button kind="go" type="submit" busy={busy}>
            {t("login.submit")}
          </Button>
          <Link to="/recovery">{t("login.forgot")}</Link>
        </div>
        {canPasskey && (
          <Button kind="plain" onClick={() => choose("passkey")}>
            {t("login.use_passkey")}
          </Button>
        )}
      </form>
    </Frame>
  );
}

/** A new password with the recovery key (VLT-005). */
export function Recovery() {
  const t = useT();
  const [values, setValues] = useState({ key: "", user: "", password: "", password2: "" });
  const [error, setError] = useState<string>();
  const set = (name: keyof typeof values) => (value: string) =>
    setValues((old) => ({ ...old, [name]: value }));
  const [saving, whileSaving] = useBusy();
  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError(undefined);
    try {
      await api.call("firstrun.recover", {
        body: {
          recovery_key: values.key,
          user: values.user,
          password: values.password,
          password2: values.password2,
        },
      });
      leaveTo("/login?done=recovered");
    } catch (found) {
      const code = errorOf(found);
      setError(
        t(
          code === "locked"
            ? "login.locked"
            : code === "invalid"
              ? "setup.user.too_short"
              : "recovery.wrong_key",
        ),
      );
    }
  };
  return (
    <Frame>
      <form onSubmit={(event) => void whileSaving(() => submit(event))} data-view="recovery">
        <h1 className={styles.question}>{t("recovery.title")}</h1>
        <p className={styles.big}>{t("recovery.line")}</p>
        <Field name="recovery-key" label={t("recovery.key")} value={values.key} onChange={set("key")} />
        <Field name="user" label={t("login.user")} value={values.user} onChange={set("user")} />
        <Field
          name="password"
          label={t("setup.user.password")}
          value={values.password}
          onChange={set("password")}
          type="password"
        />
        <Field
          name="password2"
          label={t("setup.user.password2")}
          value={values.password2}
          onChange={set("password2")}
          type="password"
          error={error}
        />
        <Button kind="go" type="submit" busy={saving}>
          {t("recovery.submit")}
        </Button>
      </form>
    </Frame>
  );
}
