import { type FormEvent, type ReactNode, useCallback, useEffect, useState } from "react";
import { ApiError, client } from "../../app/api";
import { type Language, LanguageContext, translate, type Vars } from "../../app/i18n";
import { passkeysWork } from "../../app/passkeys";
import { Back, Button } from "../../ui/Button";
import { CopyButton } from "../../ui/Copy";
import { FilterRow } from "../../ui/Pill";
import { Label } from "../../ui/Type";
import { Waiting } from "../../ui/Waiting";
import { type Endpoints, endpoints, type Setup as SetupState } from "./contract";
import { Field, Frame, Option } from "./Frame";
import styles from "./firstrun.module.css";
import { PasskeyOffer } from "./Offer";

const api = client<Endpoints>(endpoints);

/** Go to an address of the app with a full load, so the shell starts with the new session. */
export function leaveTo(to: string): void {
  window.location.assign(to);
}

function code(error: unknown): { code: string; fields: Record<string, string> } {
  return error instanceof ApiError
    ? { code: error.code, fields: error.fields }
    : { code: "failed", fields: {} };
}

function Form({ onSubmit, children }: { onSubmit: () => Promise<void>; children: ReactNode }) {
  const submit = (event: FormEvent) => {
    event.preventDefault();
    void onSubmit();
  };
  return <form onSubmit={submit}>{children}</form>;
}

/** Setting up this computer (CFG-020), before anyone can log in. */
export function Setup() {
  const [state, setState] = useState<SetupState>();
  const [error, setError] = useState<string>();
  const [values, setValues] = useState<Record<string, string>>({});
  const [language, setLanguage] = useState<Language>("en");
  /** The words in the language picked on this screen, at once (CFG-020.e). */
  const t = (key: string, vars?: Vars) => translate(language, key, vars);
  const [offerTo, setOfferTo] = useState<string>();
  /** What is on its way: "form" for a step's own button, or a driver's id; its button is busy meanwhile. */
  const [busy, setBusy] = useState<string>();
  const value = (name: string) => values[name] ?? "";
  const set = (name: string) => (v: string) => setValues((old) => ({ ...old, [name]: v }));
  const reload = useCallback(async () => {
    const found = await api.call("firstrun.setup");
    setState(found);
    setLanguage(found.language);
    return found;
  }, []);
  useEffect(() => {
    void reload();
  }, [reload]);
  useEffect(() => {
    if (state?.step !== "cloud" || !state.pending) return;
    const timer = window.setInterval(() => void reload(), 2000);
    return () => window.clearInterval(timer);
  }, [state, reload]);
  if (!state) return null;
  if (offerTo !== undefined) {
    return (
      <LanguageContext.Provider value={language}>
        <Frame>
          <PasskeyOffer to={offerTo} setup onLeave={leaveTo} />
        </Frame>
      </LanguageContext.Provider>
    );
  }
  /** After the recovery sheet, a passkey is offered before First run, where this address allows one (CFG-031.c). */
  const offerPasskey = async (to: string) => {
    const found = passkeysWork() ? await api.call("firstrun.passkey_possible").catch(() => null) : null;
    if (found?.possible) setOfferTo(to);
    else leaveTo(to);
  };
  const run = async (
    work: () => Promise<unknown>,
    onError: (found: ReturnType<typeof code>) => string,
    onTo: (to: string) => void | Promise<void> = leaveTo,
    what = "form",
  ) => {
    setError(undefined);
    setBusy(what);
    try {
      const answer = await work();
      if (answer && typeof answer === "object" && "to" in answer) {
        await onTo(String((answer as { to: string }).to));
        return;
      }
      setValues({});
      await reload();
    } catch (found) {
      const failed = code(found);
      if (failed.code === "start_again" || failed.code === "wrong_step") {
        setError(t("setup.start_again"));
        await reload();
        return;
      }
      setError(failed.code === "storage_not_empty" ? t("setup.storage_not_empty") : onError(failed));
    } finally {
      setBusy(undefined);
    }
  };
  const back = state.step !== "token" && state.step !== "start" && (
    <Back
      onClick={() =>
        void run(
          () => api.call("firstrun.setup_back"),
          () => "",
          leaveTo,
          "back",
        )
      }
    >
      {t("firstrun.back")}
    </Back>
  );
  /** Back on the left and the step's own button on the right, as First run's questions have them. */
  const nav = (next?: ReactNode) =>
    (back || next) && (
      <div className={styles.nav}>
        {back || <span />}
        {next}
      </div>
    );
  const alert = error && (
    <p className={styles.error} role="alert">
      {error}
    </p>
  );
  let body: ReactNode;
  switch (state.step) {
    case "token":
      body = (
        <Form
          onSubmit={() =>
            run(
              () => api.call("firstrun.setup_token", { body: { token: value("token").trim() } }),
              (f) => t(f.code === "locked" ? "setup.token.locked" : "setup.token.wrong_token"),
            )
          }
        >
          <h1 className={styles.question}>{t("setup.token.title")}</h1>
          <p className={styles.big}>{t("setup.token.line")}</p>
          <Field name="token" label={t("setup.token.field")} value={value("token")} onChange={set("token")} />
          {alert}
          {nav(
            <Button kind="go" type="submit" busy={busy === "form"}>
              {t("setup.go_on")}
            </Button>,
          )}
        </Form>
      );
      break;
    case "start":
      body = (
        <>
          <h1 className={styles.question}>{t("setup.start.title")}</h1>
          <div role="radiogroup" className={styles.options} aria-label={t("setup.start.title")}>
            <Option
              name="fresh"
              title={t("setup.start.fresh")}
              line={t("setup.start.fresh_line")}
              chosen={false}
              onPick={() =>
                void run(
                  () => api.call("firstrun.setup_start", { body: { existing: false } }),
                  () => "",
                )
              }
            />
            <Option
              name="existing"
              title={t("setup.start.existing")}
              line={t("setup.start.existing_line")}
              chosen={false}
              onPick={() =>
                void run(
                  () => api.call("firstrun.setup_start", { body: { existing: true } }),
                  () => "",
                )
              }
            />
          </div>
          {alert}
        </>
      );
      break;
    case "machine":
      body = (
        <Form
          onSubmit={() =>
            run(
              () =>
                api.call("firstrun.setup_machine", {
                  body: { computer: value("computer") || state.computer, language },
                }),
              () => t("setup.machine.invalid"),
            )
          }
        >
          <h1 className={styles.question}>{t("setup.machine.title")}</h1>
          <Field
            name="computer"
            label={t("setup.machine.computer")}
            value={value("computer") || state.computer}
            onChange={set("computer")}
          />
          <Label as="span">{t("setup.machine.language")}</Label>
          <FilterRow
            label={t("setup.machine.language")}
            choices={[
              { value: "en", label: "English" },
              { value: "nl", label: "Nederlands" },
            ]}
            value={language}
            onChange={setLanguage}
          />
          {alert}
          {nav(
            <Button kind="go" type="submit" busy={busy === "form"}>
              {t("setup.go_on")}
            </Button>,
          )}
        </Form>
      );
      break;
    case "user":
      body = (
        <Form
          onSubmit={() =>
            run(
              () =>
                api.call("firstrun.setup_user", {
                  body: { user: value("user"), password: value("password"), password2: value("password2") },
                }),
              (f) => t(`setup.user.${Object.values(f.fields)[0] ?? "invalid"}`),
            )
          }
        >
          <h1 className={styles.question}>{t("setup.user.title")}</h1>
          <Field
            name="user"
            label={t("setup.user.user")}
            value={value("user")}
            onChange={set("user")}
            autoComplete="username"
          />
          <Field
            name="password"
            label={t("setup.user.password")}
            value={value("password")}
            onChange={set("password")}
            type="password"
            autoComplete="new-password"
          />
          <Field
            name="password2"
            label={t("setup.user.password2")}
            value={value("password2")}
            onChange={set("password2")}
            type="password"
            autoComplete="new-password"
          />
          {alert}
          {nav(
            <Button kind="go" type="submit" busy={busy === "form"}>
              {t("setup.go_on")}
            </Button>,
          )}
        </Form>
      );
      break;
    case "sheet":
      body = (
        <Form
          onSubmit={() =>
            run(
              () => api.call("firstrun.setup_confirm", { body: { last_group: value("last").trim() } }),
              () => t("setup.sheet.wrong"),
              offerPasskey,
            )
          }
        >
          <h1 className={styles.question}>{t("setup.sheet.title")}</h1>
          <p className={styles.big}>{t("setup.sheet.line")}</p>
          <div className={styles.sheet}>
            {/* Plain spaces between the groups, so a copied selection reads as one line. */}
            <p className={styles.groups} data-recovery-sheet>
              {state.sheet?.groups.map((group, i) => (
                <span key={`${i}-${group}`}>
                  {i > 0 && " "}
                  <span className={styles.group} data-group={group}>
                    {group}
                  </span>
                </span>
              ))}
            </p>
            <CopyButton text={state.sheet?.groups.join("-") ?? ""} label={t("setup.sheet.title")} />
          </div>
          <p className={styles.small}>
            {state.sheet?.computer} · {state.sheet?.vault_id} · {state.sheet?.created}
          </p>
          <Field
            name="last-group"
            label={t("setup.sheet.last")}
            value={value("last")}
            onChange={set("last")}
          />
          {alert}
          {nav(
            <Button kind="go" type="submit" busy={busy === "form"}>
              {t("setup.sheet.done")}
            </Button>,
          )}
        </Form>
      );
      break;
    case "cloud":
      body = (
        <>
          <h1 className={styles.question}>{t("setup.cloud.title")}</h1>
          {state.pending ? (
            <div className={styles.signingIn}>
              <Waiting line={t("setup.cloud.waiting")} />
              <p className={styles.small}>
                {t(state.pending.code ? "firstrun.backup.open" : "firstrun.backup.open_link")}
              </p>
              <p className={styles.small}>
                <a className={styles.signin} href={state.pending.url} target="_blank" rel="noreferrer">
                  {state.pending.url}
                </a>
              </p>
              {state.pending.code && <span className={styles.code}>{state.pending.code}</span>}
            </div>
          ) : (
            <div className={styles.row}>
              {state.drivers.map((d) => (
                <Button
                  key={d.id}
                  kind="act"
                  onClick={() =>
                    void run(
                      () => api.call("firstrun.setup_cloud", { body: { driver: d.id } }),
                      () => "",
                      leaveTo,
                      d.id,
                    )
                  }
                  busy={busy === d.id}
                >
                  {t("firstrun.backup.sign_in", { label: d.label })}
                </Button>
              ))}
            </div>
          )}
          {alert}
          {nav()}
        </>
      );
      break;
    case "folder":
      body = (
        <>
          <h1 className={styles.question}>{t("setup.folder.title")}</h1>
          {state.vaults.length === 0 && <p className={styles.big}>{t("setup.folder.none")}</p>}
          <div className={styles.options}>
            {state.vaults.map((v) => (
              <Option
                key={v}
                name={v}
                title={v}
                line=""
                chosen={false}
                onPick={() =>
                  void run(
                    () => api.call("firstrun.setup_vault", { body: { vault: v } }),
                    () => "",
                  )
                }
              />
            ))}
          </div>
          {state.by_path && (
            <Form
              onSubmit={() =>
                run(
                  () =>
                    api.call("firstrun.setup_vault_folder", {
                      body: { folder: value("folder").trim() },
                    }),
                  () => t("setup.folder.look_none", { folder: value("folder").trim() }),
                )
              }
            >
              <Field
                name="folder"
                label={t("setup.folder.look_field")}
                value={value("folder")}
                onChange={set("folder")}
              />
              <Button kind="open" type="submit" busy={busy === "form"} disabled={!value("folder").trim()}>
                {t("setup.folder.look")}
              </Button>
            </Form>
          )}
          {alert}
          {nav()}
        </>
      );
      break;
    case "unlock":
      body = (
        <Form
          onSubmit={() =>
            run(
              () =>
                api.call("firstrun.setup_unlock", {
                  body: { user: value("user"), password: value("password") },
                }),
              () => t("setup.unlock.wrong"),
            )
          }
        >
          <h1 className={styles.question}>{t("setup.unlock.title")}</h1>
          <Field name="user" label={t("setup.unlock.user")} value={value("user")} onChange={set("user")} />
          <Field
            name="password"
            label={t("setup.unlock.password")}
            value={value("password")}
            onChange={set("password")}
            type="password"
          />
          {alert}
          {nav(
            <Button kind="go" type="submit" busy={busy === "form"}>
              {t("setup.go_on")}
            </Button>,
          )}
        </Form>
      );
      break;
  }
  return (
    <LanguageContext.Provider value={language}>
      <Frame>
        <section data-setup-step={state.step}>
          <Label as="span">{t("setup.title")}</Label>
          {body}
        </section>
      </Frame>
    </LanguageContext.Provider>
  );
}
