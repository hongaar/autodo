import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router";
import { ApiError, client } from "../../app/api";
import { DOCS, docsLink } from "../../app/docs";
import { type Language, LanguageContext, useT } from "../../app/i18n";
import { Back, Button, OpenLink } from "../../ui/Button";
import { FilterRow } from "../../ui/Pill";
import { Stamp } from "../../ui/Stamp";
import { Label } from "../../ui/Type";
import { Waiting } from "../../ui/Waiting";
import {
  type NewService,
  type Endpoints as OfficeEndpoints,
  endpoints as officeEndpoints,
  type ServiceModels,
} from "../office/contract";
import { type Endpoints as TodayEndpoints, endpoints as todayEndpoints } from "../today/contract";
import {
  type Endpoints,
  endpoints,
  type MailChoice,
  type Report,
  type Runtime,
  type State,
} from "./contract";
import { Field, Frame, Option, type ProgressStep } from "./Frame";
import styles from "./firstrun.module.css";

const api = client<Endpoints>(endpoints);
const today = client<TodayEndpoints>(todayEndpoints);
const office = client<OfficeEndpoints>(officeEndpoints);

/** Where each service with a key makes its keys (CON-018). */
const KEY_PAGES = {
  anthropic: "https://platform.claude.com/settings/keys",
  openai: "https://platform.openai.com/api-keys",
} as const;

type Question = State["questions"][number];
type View = "hello" | Question | "report";
type Weather = Report["weather"];

const LINE_GAP = 750;
const REPORT_LIMIT = 60_000;

function errorCode(error: unknown, field: string): string {
  return error instanceof ApiError ? (error.fields[field] ?? error.code) : "failed";
}

/** The buttons under a question: Back, "Not now" where a question can be skipped, and Next. */
function Nav({
  onBack,
  onSkip,
  onNext,
  canNext = true,
}: {
  onBack?: () => void;
  onSkip?: () => void;
  onNext?: () => void;
  canNext?: boolean;
}) {
  const t = useT();
  return (
    <div className={styles.nav}>
      {onBack ? <Back onClick={onBack}>{t("firstrun.back")}</Back> : <span />}
      <div className={styles.navEnd}>
        {onSkip && (
          <Button kind="plain" onClick={onSkip}>
            {t("firstrun.not_now")}
          </Button>
        )}
        {onNext && (
          <Button
            kind="go"
            aria-disabled={!canNext}
            className={canNext ? "" : styles.faded}
            onClick={() => canNext && onNext()}
          >
            {t("firstrun.next")}
          </Button>
        )}
      </div>
    </div>
  );
}

function Hello({ state, onStart }: { state: State; onStart: () => void }) {
  const t = useT();
  return (
    <section data-view="hello">
      <h1 className={styles.hello}>
        {t("firstrun.hello.title")} <mark className={styles.word}>{t("firstrun.hello.name")}</mark>.
      </h1>
      <p className={styles.big}>{t("firstrun.hello.what")}</p>
      <p className={styles.small}>{t("firstrun.hello.cannot")}</p>
      <p className={styles.small}>{t("firstrun.hello.how_long", { count: state.questions.length })}</p>
      <Button kind="go" onClick={onStart}>
        {t("firstrun.hello.start")}
      </Button>
    </section>
  );
}

function Heading({ number, total, title }: { number: number; total: number; title: string }) {
  const t = useT();
  return (
    <>
      <Label as="span">{t("firstrun.question_of", { n: number, total })}</Label>
      <h1 className={styles.question}>{title}</h1>
    </>
  );
}

interface QuestionProps {
  state: State;
  number: number;
  total: number;
  onBack: () => void;
  onDone: () => void;
  reload: () => Promise<State>;
}

function You({ state, number, total, onBack, onDone }: QuestionProps) {
  const t = useT();
  const [name, setName] = useState(state.name ?? "");
  const filled = name.trim().length > 0;
  const next = async () => {
    await api.call("firstrun.you", { body: { name: name.trim() } });
    onDone();
  };
  return (
    <section data-view="you">
      <Heading number={number} total={total} title={t("firstrun.you.title")} />
      <Field
        name="name"
        label={t("firstrun.you.name")}
        value={name}
        onChange={setName}
        autoComplete="given-name"
      />
      {filled && (
        <p className={styles.greeting} data-greeting>
          {t("firstrun.you.hello")} <mark className={styles.word}>{name.trim()}</mark>.
        </p>
      )}
      <Nav onBack={onBack} onNext={() => void next()} canNext={filled} />
    </section>
  );
}

type Preset = MailChoice["preset"];
/** The article step for each kind of mailbox. */
const MAIL_DOCS: Record<Preset, string> = {
  gmail: DOCS.gmail,
  "proton-bridge": DOCS.protonBridge,
  other: DOCS.otherMail,
};

function Mail({ state, number, total, onBack, onDone, reload }: QuestionProps) {
  const t = useT();
  const [preset, setPreset] = useState<Preset>("gmail");
  const [address, setAddress] = useState("");
  const [password, setPassword] = useState("");
  const [host, setHost] = useState("");
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState<string>();
  const connect = async () => {
    setBusy(true);
    setFailed(undefined);
    try {
      await api.call("firstrun.mail", { body: { preset, address, password, host } });
      await reload();
    } catch (error) {
      const code = errorCode(error, "password");
      if (code === "certificate_not_trusted") await reload();
      else setFailed(code === "login_failed" || code === "not_reachable" ? code : "other");
    } finally {
      setBusy(false);
    }
  };
  const certificate = state.mailbox?.certificate;
  const trust = async () => {
    if (!certificate) return;
    setBusy(true);
    setFailed(undefined);
    try {
      await api.call("firstrun.mail_certificate", { body: { fingerprint: certificate } });
      await reload();
    } catch (error) {
      const code = errorCode(error, "password");
      setFailed(code === "login_failed" || code === "not_reachable" ? code : "other");
      await reload();
    } finally {
      setBusy(false);
    }
  };
  const skip = async () => {
    await api.call("firstrun.skip", { params: { question: "mail" } });
    onDone();
  };
  return (
    <section data-view="mail">
      <Heading number={number} total={total} title={t("firstrun.mail.title")} />
      <p className={styles.big}>{t("firstrun.mail.line")}</p>
      {state.mailbox && certificate ? (
        <div data-certificate>
          <p className={styles.small}>{t("firstrun.mail.certificate", { address: state.mailbox.address })}</p>
          <Label as="span">{t("firstrun.mail.fingerprint")}</Label>
          <code className={styles.fingerprint}>{certificate}</code>
          <p className={styles.small}>{t("firstrun.mail.certificate_check")}</p>
          {failed && (
            <p className={styles.error} role="alert">
              {t(`firstrun.mail.failed.${failed}`)}
            </p>
          )}
          <div className={styles.row}>
            <Button kind="act" busy={busy} onClick={() => void trust()}>
              {t("firstrun.mail.trust")}
            </Button>
          </div>
          <Nav onBack={onBack} onSkip={() => void skip()} />
        </div>
      ) : state.mailbox ? (
        <>
          <p className={styles.row}>
            <Stamp word="connected" landing />
            {t("firstrun.mail.connected", { address: state.mailbox.address })}
          </p>
          <Nav onBack={onBack} onNext={onDone} />
        </>
      ) : (
        <>
          <FilterRow
            label={t("firstrun.mail.provider")}
            choices={(["gmail", "proton-bridge", "other"] as Preset[]).map((value) => ({
              value,
              label: t(`firstrun.mail.${value}`),
            }))}
            value={preset}
            onChange={setPreset}
          />
          <p className={styles.small}>
            {t(`firstrun.mail.help.${preset}`)}{" "}
            <a href={MAIL_DOCS[preset]} {...docsLink} data-docs>
              {t("docs.how")}
            </a>
          </p>
          <Field
            name="address"
            label={t("firstrun.mail.address")}
            value={address}
            onChange={setAddress}
            type="email"
          />
          <Field
            name="app-password"
            label={t("firstrun.mail.password")}
            value={password}
            onChange={setPassword}
            type="password"
            autoComplete="off"
            error={failed ? t(`firstrun.mail.failed.${failed}`) : undefined}
          />
          {preset === "other" && (
            <Field name="host" label={t("firstrun.mail.host")} value={host} onChange={setHost} />
          )}
          <div className={styles.row}>
            <Button kind="act" busy={busy} onClick={() => void connect()}>
              {t("firstrun.mail.connect")}
            </Button>
            {busy && <span role="status">{t("firstrun.mail.connecting")}</span>}
          </div>
          <Nav onBack={onBack} onSkip={() => void skip()} />
        </>
      )}
    </section>
  );
}

type Way = "runtime" | "openrouter" | "key";

/** Which AI shall I use (CFG-025): connect a service the way Connections does (found here, signing in
 * with OpenRouter, or a key), then pick one of its models. */
function Ai({ state, number, total, onBack, onDone, reload }: QuestionProps) {
  const t = useT();
  const [runtime, setRuntime] = useState<Runtime>();
  const [way, setWay] = useState<Way>("runtime");
  const [preset, setPreset] = useState<"anthropic" | "openai">("anthropic");
  const [key, setKey] = useState("");
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [waiting, setWaiting] = useState(false);
  const [failed, setFailed] = useState(false);
  const [service, setService] = useState<ServiceModels>();
  const [model, setModel] = useState("");
  useEffect(() => {
    void api.call("firstrun.runtime").then((found) => {
      setRuntime(found);
      if (!found.url) setWay("openrouter");
    });
  }, []);
  const connected = useCallback(async (id: string) => {
    setWaiting(false);
    const found = await office.call("office.service", {
      params: { service: id },
    });
    setService(found);
    setModel(found.suggested ?? found.work[0]?.id ?? "");
  }, []);
  useEffect(() => {
    if (!waiting) return;
    const timer = window.setInterval(() => {
      void office.call("office.connections").then((c) => {
        const made = c.services.find((s) => s.how === "sign_in");
        if (made) void connected(made.id);
      });
    }, 2000);
    return () => window.clearInterval(timer);
  }, [waiting, connected]);
  const attempt = async (work: () => Promise<void>) => {
    setFailed(false);
    setBusy(true);
    try {
      await work();
    } catch (error) {
      if (!(error instanceof ApiError)) throw error;
      setFailed(true);
    } finally {
      setBusy(false);
    }
  };
  const connect = () =>
    attempt(async () => {
      if (way === "openrouter") {
        const page = window.open("", "_blank");
        const { url } = await office.call("office.sign_in");
        if (page) page.location.href = url;
        else window.open(url, "_blank", "noopener");
        setWaiting(true);
        return;
      }
      const body: NewService =
        way === "runtime" && runtime?.service
          ? { service: runtime.service }
          : { service: preset, api_key: key };
      const added = await office.call("office.add_service", { body });
      await connected(added.id);
    });
  const paste = () =>
    attempt(async () => {
      const added = await office.call("office.sign_in_code", {
        body: { code },
      });
      await connected(added.id);
    });
  const use = () =>
    attempt(async () => {
      if (!service) return;
      await api.call("firstrun.model", {
        body: { service: service.service, model },
      });
      await reload();
    });
  const skip = async () => {
    await api.call("firstrun.skip", { params: { question: "ai" } });
    onDone();
  };
  return (
    <section data-view="ai">
      <Heading number={number} total={total} title={t("firstrun.ai.title")} />
      <p className={styles.big}>{t("firstrun.ai.line")}</p>
      {state.model ? (
        <>
          <p className={styles.row}>
            <Stamp word="connected" landing />
            {t("firstrun.ai.connected", { name: state.model.name })}
          </p>
          <Nav onBack={onBack} onNext={onDone} />
        </>
      ) : service ? (
        <>
          <p className={styles.big}>{t("firstrun.ai.pick", { name: service.name })}</p>
          <p className={styles.small}>
            {t(service.here ? "firstrun.ai.model_here" : "firstrun.ai.model_online")}
          </p>
          <div
            role="radiogroup"
            className={styles.options}
            aria-label={t("firstrun.ai.pick", { name: service.name })}
          >
            {service.work.map((m) => (
              <Option
                key={m.id}
                name={m.id}
                title={m.name}
                tag={m.id === service.suggested ? t("firstrun.trust.good_start") : undefined}
                chosen={model === m.id}
                onPick={() => setModel(m.id)}
              />
            ))}
          </div>
          {service.work.length === 0 && <p className={styles.small}>{t("firstrun.ai.no_models")}</p>}
          {failed && <p role="alert">{t("firstrun.ai.failed")}</p>}
          <div className={styles.row}>
            <Button kind="act" busy={busy} disabled={!model} onClick={() => void use()}>
              {t("firstrun.ai.use")}
            </Button>
          </div>
          <Nav onBack={() => setService(undefined)} onSkip={() => void skip()} />
        </>
      ) : waiting ? (
        <>
          <p role="status">{t("firstrun.ai.waiting")}</p>
          <p className={styles.small}>{t("firstrun.ai.waiting_line")}</p>
          <Field name="code" label={t("firstrun.ai.code")} value={code} onChange={setCode} />
          {failed && <p role="alert">{t("firstrun.ai.failed")}</p>}
          <div className={styles.row}>
            <Button kind="plain" busy={busy} disabled={!code.trim()} onClick={() => void paste()}>
              {t("firstrun.ai.use_code")}
            </Button>
          </div>
          <Nav onBack={() => setWaiting(false)} onSkip={() => void skip()} />
        </>
      ) : (
        <>
          <div role="radiogroup" className={styles.options} aria-label={t("firstrun.ai.title")}>
            {runtime?.url ? (
              <Option
                name="runtime"
                title={t("firstrun.ai.runtime", { label: runtime.label ?? "" })}
                line={t("firstrun.ai.runtime_line")}
                chosen={way === "runtime"}
                onPick={() => setWay("runtime")}
              />
            ) : (
              runtime && <p className={styles.small}>{t("firstrun.ai.none_here")}</p>
            )}
            <Option
              name="openrouter"
              title={t("firstrun.ai.openrouter")}
              line={t("firstrun.ai.openrouter_line")}
              chosen={way === "openrouter"}
              onPick={() => setWay("openrouter")}
            />
            <Option
              name="key"
              title={t("firstrun.ai.key")}
              line={t("firstrun.ai.key_line")}
              chosen={way === "key"}
              onPick={() => setWay("key")}
            />
          </div>
          {way === "key" && (
            <>
              <FilterRow
                label={t("firstrun.ai.key")}
                choices={[
                  { value: "anthropic", label: "Anthropic" },
                  { value: "openai", label: "OpenAI" },
                ]}
                value={preset}
                onChange={setPreset}
              />
              <a className={styles.small} href={KEY_PAGES[preset]} target="_blank" rel="noreferrer noopener">
                {t(`firstrun.ai.key_page.${preset}`)}
              </a>
              <p className={styles.small}>
                {t("firstrun.ai.key_limit")}{" "}
                <a href={DOCS.aiKey} {...docsLink} data-docs>
                  {t("docs.how")}
                </a>
              </p>
              <Field
                name="api-key"
                label={t("firstrun.ai.api_key")}
                value={key}
                onChange={setKey}
                type="password"
                error={failed ? t("firstrun.ai.failed") : undefined}
              />
            </>
          )}
          {failed && way !== "key" && <p role="alert">{t("firstrun.ai.failed")}</p>}
          <div className={styles.row}>
            <Button
              kind="act"
              busy={busy}
              disabled={way === "key" && !key.trim()}
              onClick={() => void connect()}
            >
              {t(way === "openrouter" ? "firstrun.ai.sign_in" : "firstrun.ai.connect")}
            </Button>
          </div>
          <Nav onBack={onBack} onSkip={() => void skip()} />
        </>
      )}
    </section>
  );
}

function Backup({ state, number, total, onBack, onDone, reload }: QuestionProps) {
  const t = useT();
  const [driver, setDriver] = useState(state.drivers[0]?.id ?? "google_drive");
  const label = state.drivers.find((d) => d.id === driver)?.label ?? driver;
  const waiting = state.backup_pending;
  useEffect(() => {
    if (!waiting) return;
    const timer = window.setInterval(() => void reload(), 2000);
    return () => window.clearInterval(timer);
  }, [waiting, reload]);
  const signIn = async () => {
    await api.call("firstrun.backup", { body: { driver } });
    await reload();
  };
  const skip = async () => {
    await api.call("firstrun.skip", { params: { question: "backup" } });
    onDone();
  };
  return (
    <section data-view="backup">
      <Heading number={number} total={total} title={t("firstrun.backup.title")} />
      <p className={styles.big}>{t("firstrun.backup.line")}</p>
      {state.backup ? (
        <>
          <p className={styles.row}>
            <Stamp word="connected" landing />
            {t("firstrun.backup.connected", {
              label: state.backup.label,
              account: state.backup.account ?? "",
            })}
          </p>
          <Nav onBack={onBack} onNext={onDone} />
        </>
      ) : (
        <>
          <FilterRow
            label={t("firstrun.backup.drive")}
            choices={state.drivers.map((d) => ({ value: d.id, label: d.label }))}
            value={driver}
            onChange={setDriver}
          />
          {waiting ? (
            <div className={styles.signingIn}>
              <Waiting line={t("firstrun.backup.waiting", { label })} />
              <p className={styles.small}>
                {t(waiting.code ? "firstrun.backup.open" : "firstrun.backup.open_link")}
              </p>
              <p className={styles.small}>
                <a className={styles.signin} href={waiting.url} target="_blank" rel="noreferrer">
                  {waiting.url}
                </a>
              </p>
              {waiting.code && <span className={styles.code}>{waiting.code}</span>}
            </div>
          ) : (
            <>
              <div className={styles.row}>
                <Button kind="act" onClick={() => void signIn()}>
                  {t("firstrun.backup.sign_in", { label })}
                </Button>
              </div>
              <p className={styles.small}>{t("firstrun.backup.sign_in_line")}</p>
            </>
          )}
          <Nav onBack={onBack} onSkip={() => void skip()} />
        </>
      )}
    </section>
  );
}

/** How often the papers question asks where First run stands while the folder command restarts autodo. */
const RESTART_POLL = 3000;

function Papers({
  state,
  number,
  total,
  onBack,
  onDone,
  reload,
  goTo,
}: QuestionProps & { goTo: (v: View) => void }) {
  const t = useT();
  const [place, setPlace] = useState<"drive" | "this_computer" | null>(
    state.papers === "nowhere" ? null : state.papers,
  );
  const [failed, setFailed] = useState(false);
  const keep = async () => {
    if (!place) return;
    try {
      await api.call("firstrun.papers", { body: { copy_to: place, confirm: true } });
      onDone();
    } catch {
      setFailed(true);
    }
  };
  const skip = async () => {
    await api.call("firstrun.skip", { params: { question: "papers" } });
    onDone();
  };
  const folder = state.papers_folder;
  const restarting = place === "this_computer" && !folder;
  useEffect(() => {
    // While the command restarts autodo: the folder shows up here, or the login after the restart opens (CFG-030.b).
    if (!restarting) return;
    const timer = window.setInterval(() => void reload().catch(() => undefined), RESTART_POLL);
    return () => window.clearInterval(timer);
  }, [restarting, reload]);
  return (
    <section data-view="papers">
      <Heading number={number} total={total} title={t("firstrun.papers.title")} />
      <p className={styles.big}>{t("firstrun.papers.line")}</p>
      <div role="radiogroup" className={styles.options} aria-label={t("firstrun.papers.title")}>
        {state.backup ? (
          <Option
            name="drive"
            title={t("firstrun.papers.drive", { label: state.backup.label })}
            line={t("firstrun.papers.drive_line")}
            chosen={place === "drive"}
            onPick={() => setPlace("drive")}
          />
        ) : (
          <Option
            name="drive"
            title={t("firstrun.papers.no_drive")}
            line={t("firstrun.papers.no_drive_line")}
            chosen={false}
            onPick={() => goTo("backup")}
          />
        )}
        <Option
          name="this_computer"
          title={t("firstrun.papers.folder")}
          line={
            folder ? t("firstrun.papers.folder_line", { path: folder }) : t("firstrun.papers.no_folder_line")
          }
          chosen={place === "this_computer"}
          onPick={() => setPlace("this_computer")}
        />
      </div>
      {restarting ? (
        <div data-papers-command>
          <p className={styles.small}>{t("firstrun.papers.command")}</p>
          <code className={styles.code}>autodo papers ~/autodo-papers</code>
        </div>
      ) : (
        place && (
          <>
            <p className={`${styles.small} ${styles.warning}`}>{t("firstrun.papers.not_locked")}</p>
            <div className={styles.row}>
              <Button kind="act" onClick={() => void keep()}>
                {t("firstrun.papers.confirm")}
              </Button>
            </div>
            {failed && (
              <p className={styles.error} role="alert">
                {t("firstrun.mail.failed.other")}
              </p>
            )}
          </>
        )
      )}
      <Nav
        onBack={onBack}
        onSkip={() => void skip()}
        onNext={state.answered.includes("papers") ? onDone : undefined}
      />
    </section>
  );
}

const TRUST = ["ask_first", "when_sure", "whenever_can"] as const;

function Trust({ state, number, total, onBack, onDone }: QuestionProps) {
  const t = useT();
  const [level, setLevel] = useState<State["trust"]>(state.trust);
  const next = async () => {
    await api.call("firstrun.trust", { body: { trust: level } });
    onDone();
  };
  return (
    <section data-view="trust">
      <Heading number={number} total={total} title={t("firstrun.trust.title")} />
      <div role="radiogroup" className={styles.options} aria-label={t("firstrun.trust.title")}>
        {TRUST.map((value) => (
          <Option
            key={value}
            name={value}
            title={t(`firstrun.trust.${value}`)}
            line={t(`firstrun.trust.${value}_line`)}
            tag={value === "when_sure" ? t("firstrun.trust.good_start") : undefined}
            chosen={level === value}
            onPick={() => setLevel(value)}
          />
        ))}
      </div>
      <Nav onBack={onBack} onNext={() => void next()} />
    </section>
  );
}

function Updates({ state, number, total, onBack, onDone }: QuestionProps) {
  const t = useT();
  const [on, setOn] = useState<"on" | "off">(state.updates === false ? "off" : "on");
  const next = async () => {
    await api.call("firstrun.updates", { body: { check: on === "on" } });
    onDone();
  };
  return (
    <section data-view="updates">
      <Heading number={number} total={total} title={t("firstrun.updates.title")} />
      <p className={styles.big}>{t("firstrun.updates.line", { host: state.updates_host })}</p>
      <FilterRow
        label={t("firstrun.updates.title")}
        choices={[
          { value: "on", label: t("firstrun.updates.on") },
          { value: "off", label: t("firstrun.updates.off") },
        ]}
        value={on}
        onChange={setOn}
      />
      <Nav onBack={onBack} onNext={() => void next()} />
    </section>
  );
}

function FirstReport({ state, onMail }: { state: State; onMail: () => void }) {
  const t = useT();
  const [report, setReport] = useState<Report>();
  const [shown, setShown] = useState(0);
  const [word, setWord] = useState<Weather>();
  useEffect(() => {
    let live = true;
    const began = Date.now();
    const poll = async () => {
      const found = await api.call("firstrun.report");
      if (!live) return;
      setReport(found);
      if (found.mailbox && found.started && !found.finished && Date.now() - began < REPORT_LIMIT) {
        window.setTimeout(() => void poll(), 1000);
      }
    };
    void poll();
    return () => {
      live = false;
    };
  }, []);
  const settled = report !== undefined && (!report.mailbox || !report.started || report.finished);
  useEffect(() => {
    if (!settled || shown >= 3) return;
    const timer = window.setTimeout(() => setShown((n) => n + 1), LINE_GAP);
    return () => window.clearTimeout(timer);
  }, [settled, shown]);
  useEffect(() => {
    if (!settled || !report) return;
    if (!report.mailbox) {
      setWord("fog");
      return;
    }
    today
      .call("today.get", { query: { area: null } })
      .then((found) => setWord(found.weather))
      .catch(() => setWord(report.weather));
  }, [settled, report]);
  if (!report) return null;
  const lines = report.mailbox
    ? [
        t("firstrun.report.read", { count: report.read }),
        t("firstrun.report.filed", { count: report.filed }),
        t("firstrun.report.put_away", { count: report.put_away, need: report.need_you }),
      ]
    : [t("firstrun.report.no_mail"), t("firstrun.report.no_papers"), t("firstrun.report.quick")];
  return (
    <section data-view="report">
      <Label as="span">{t("firstrun.report.label")}</Label>
      <ol className={styles.lines} aria-live="polite">
        {lines.slice(0, shown).map((line) => (
          <li key={line} className={styles.line} data-report-line>
            {line}
          </li>
        ))}
      </ol>
      {shown >= 3 && word && (
        <>
          <h1 className={styles.hello} data-weather={word}>
            <mark className={styles.word}>{t(`weather.${word}`).replace(/\.$/, "")}</mark>
            {state.name ? `, ${state.name}.` : "."}
          </h1>
          <p className={styles.big}>
            {report.mailbox
              ? t("firstrun.report.line", { need: report.need_you, away: report.put_away })
              : t("firstrun.report.line_none")}
          </p>
          {report.mailbox && !report.finished && <p className={styles.small}>{t("firstrun.report.rest")}</p>}
          <div className={styles.row}>
            {!report.mailbox && (
              <Button kind="open" onClick={onMail}>
                {t("firstrun.report.connect_mail")}
              </Button>
            )}
            <OpenLink to="/">{t("firstrun.report.open_today")}</OpenLink>
          </div>
        </>
      )}
    </section>
  );
}

/** First run (CFG-022 to CFG-030): hello, one question per screen, then the first report. */
export function FirstRun() {
  const navigate = useNavigate();
  const [state, setState] = useState<State>();
  const [view, setView] = useState<View>();
  const [language, setLanguage] = useState<Language>("en");
  const moving = useRef(false);
  const reload = useCallback(async () => {
    const found = await api.call("firstrun.state");
    setState(found);
    return found;
  }, []);
  useEffect(() => {
    void reload().then((found) => {
      if (!found.for_you && found.done) navigate("/", { replace: true });
      setLanguage(found.language);
      setView(found.next);
    });
  }, [reload, navigate]);
  if (!state || !view) return null;
  const questions = state.questions;
  const index = view === "report" ? questions.length : questions.indexOf(view as Question);
  const goTo = (next: View) => {
    setView(next);
    window.scrollTo?.(0, 0);
  };
  const back = () => goTo(index <= 0 ? "hello" : (questions[index - 1] ?? "hello"));
  const done = async () => {
    if (moving.current) return; // a second press while the first one moves on
    moving.current = true;
    try {
      const found = await reload();
      const following = found.done
        ? undefined
        : found.questions[found.questions.indexOf(view as Question) + 1];
      if (following) {
        goTo(following);
        return;
      }
      await api.call("firstrun.start_report");
      await reload();
      goTo("report");
    } finally {
      moving.current = false;
    }
  };
  const steps: ProgressStep[] = [...questions, "report" as const].map((key, i) => ({
    key,
    mark:
      key === view
        ? "now"
        : state.skipped.includes(key as Question)
          ? "skipped"
          : state.answered.includes(key as Question) || (view === "report" && i < questions.length)
            ? "done"
            : "later",
  }));
  const props: QuestionProps = {
    state,
    number: index + 1,
    total: questions.length,
    onBack: back,
    onDone: () => void done(),
    reload,
  };
  return (
    <LanguageContext.Provider value={language}>
      <Frame steps={view === "hello" ? undefined : steps}>
        {view === "hello" && <Hello state={state} onStart={() => goTo(questions[0] ?? "you")} />}
        {view === "you" && <You key="you" {...props} />}
        {view === "mail" && <Mail key="mail" {...props} />}
        {view === "ai" && <Ai key="ai" {...props} />}
        {view === "backup" && <Backup key="backup" {...props} />}
        {view === "papers" && <Papers key="papers" {...props} goTo={goTo} />}
        {view === "trust" && <Trust key="trust" {...props} />}
        {view === "updates" && <Updates key="updates" {...props} />}
        {view === "report" && <FirstReport state={state} onMail={() => goTo("mail")} />}
      </Frame>
    </LanguageContext.Provider>
  );
}
