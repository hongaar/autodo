import { type FormEvent, useState } from "react";
import { Link, useSearchParams } from "react-router";
import { ApiError, client } from "../../app/api";
import { useT } from "../../app/i18n";
import { Button } from "../../ui/Button";
import { type Endpoints, endpoints } from "./contract";
import { Field, Frame } from "./Frame";
import styles from "./firstrun.module.css";
import { leaveTo } from "./Setup";

const api = client<Endpoints>(endpoints);

function errorOf(error: unknown): string {
  return error instanceof ApiError ? error.code : "failed";
}

/** The login in the new look (CFG-021): back to the page that was asked for. */
export function Login() {
  const t = useT();
  const [params] = useSearchParams();
  const [user, setUser] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string>();
  const recovered = params.get("done") === "recovered";
  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError(undefined);
    try {
      const { to } = await api.call("firstrun.login", {
        body: { user, password, next: params.get("next") ?? "" },
      });
      leaveTo(to);
    } catch (found) {
      const code = errorOf(found);
      setError(t(code === "locked" || code === "newer_database" ? `login.${code}` : "login.wrong_login"));
      setPassword("");
    }
  };
  return (
    <Frame>
      <form onSubmit={(event) => void submit(event)} data-view="login">
        <h1 className={styles.question}>{t("login.title")}</h1>
        {recovered && (
          <p className={styles.big} role="status">
            {t("recovery.done")}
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
          <Button kind="open" type="submit">
            {t("login.submit")}
          </Button>
          <Link to="/recovery">{t("login.forgot")}</Link>
        </div>
      </form>
    </Frame>
  );
}

/** A new password with the recovery key (VLT-005), in the new look. */
export function Recovery() {
  const t = useT();
  const [values, setValues] = useState({ key: "", user: "", password: "", password2: "" });
  const [error, setError] = useState<string>();
  const set = (name: keyof typeof values) => (value: string) =>
    setValues((old) => ({ ...old, [name]: value }));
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
      leaveTo("/next/login?done=recovered");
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
      <form onSubmit={(event) => void submit(event)} data-view="recovery">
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
        <Button kind="open" type="submit">
          {t("recovery.submit")}
        </Button>
      </form>
    </Frame>
  );
}
