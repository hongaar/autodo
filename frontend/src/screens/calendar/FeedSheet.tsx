import { useContext, useEffect, useState } from "react";
import { DOCS } from "../../app/docs";
import { LanguageContext, useT } from "../../app/i18n";
import { useClock } from "../../app/shell-state";
import { Button } from "../../ui/Button";
import { Opened } from "../../ui/Opened";
import { Press } from "../../ui/Press";
import type { OnPress } from "../../ui/usePress";
import { Waiting } from "../../ui/Waiting";
import { api } from "./api";
import styles from "./Calendar.module.css";
import type { Feed } from "./contract";

/** How long the sheet waits for Tailscale to come up after the switch, asking every two seconds. */
const POLL_MS = 2000;
const POLL_TRIES = 45;

/** The address to paste in a calendar app, with Copy. */
function UrlRow({ url }: { url: string }) {
  const t = useT();
  const [copied, setCopied] = useState(false);
  return (
    <div className={styles.url} data-feed-url>
      <span className={styles.urlText}>{url}</span>
      <button
        type="button"
        className={styles.copy}
        onClick={() => {
          void navigator.clipboard?.writeText(url).catch(() => {});
          setCopied(true);
        }}
      >
        {copied ? t("action.copied") : t("action.copy")}
      </button>
    </div>
  );
}

/** An on/off switch with its label, as the prototype draws it. */
export function Switch({
  on,
  busy,
  label,
  onChange,
  testId,
}: {
  on: boolean;
  busy: boolean;
  label: string;
  onChange: OnPress<[boolean]>;
  testId: string;
}) {
  return (
    <Press
      role="switch"
      aria-checked={on}
      disabled={busy}
      className={styles.switch}
      data-switch={testId}
      onClick={() => onChange(!on)}
    >
      <span aria-hidden="true" className={styles.track} data-on={on || undefined}>
        <span className={styles.knob} />
      </span>
      <span>{label}</span>
    </Press>
  );
}

/** In your own calendar app (CAL-001, EVT-007.e): the feed's link, made anew to see it, or turned off. */
export function FeedSheet({ onClose }: { onClose: () => void }) {
  const t = useT();
  const language = useContext(LanguageContext);
  const clock = useClock();
  const [feed, setFeed] = useState<Feed>();
  const [url, setUrl] = useState<string>();
  const [publicPath, setPublicPath] = useState<string>();
  const [askKey, setAskKey] = useState(false);
  const [key, setKey] = useState("");
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    api
      .call("calendar.feed")
      .then(setFeed)
      .catch(() => setFailed(true));
  }, []);
  // While Tailscale comes up (CAL-009), ask again until it is on the internet or says why not.
  const waiting =
    !!feed?.public &&
    !feed.public_host &&
    (!feed.public_problem || feed.public_problem === "starting" || feed.public_problem === "offline");
  useEffect(() => {
    if (!waiting) return;
    let tries = 0;
    const timer = window.setInterval(() => {
      tries += 1;
      if (tries > POLL_TRIES) window.clearInterval(timer);
      api
        .call("calendar.feed")
        .then(setFeed)
        .catch(() => {});
    }, POLL_MS);
    return () => window.clearInterval(timer);
  }, [waiting]);
  const press = async (call: () => Promise<void>) => {
    setBusy(true);
    setFailed(false);
    try {
      await call();
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  };
  const make = () =>
    press(async () => {
      const made = await api.call("calendar.feed_new");
      setFeed(made.feed);
      setUrl(made.url);
      setPublicPath(made.public_path ?? undefined);
    });
  const off = () =>
    press(async () => {
      setFeed(await api.call("calendar.feed_off"));
      setUrl(undefined);
      setPublicPath(undefined);
    });
  /** Also for Proton or Google Calendar (CAL-005); turning it on makes a new link, shown with both URLs.
   * The first time, it asks for a Tailscale key (CAL-010). */
  const setPublic = (on: boolean, plain: boolean, tailscaleKey?: string) =>
    press(async () => {
      const body = { public: on, plain_titles: plain, tailscale_key: tailscaleKey ?? null };
      const made = await api.call("calendar.feed_public", { body });
      setFeed(made.feed);
      setAskKey(false);
      setKey("");
      if (made.url) setUrl(made.url);
      if (made.public_path) setPublicPath(made.public_path);
      if (!on) setPublicPath(undefined);
    });
  const flip = (on: boolean) => {
    if (on && feed && !feed.has_key) setAskKey(!askKey);
    else return setPublic(on, feed?.plain_titles ?? false);
  };
  const publicUrl = feed?.public_host && publicPath ? `https://${feed.public_host}${publicPath}` : undefined;
  const fetched = (at: string) => {
    const when = new Date(at);
    return `${when.toLocaleDateString(language, { day: "numeric", month: "long" })} ${clock(when, language)}`;
  };
  return (
    <Opened title={t("calendar.feed.title")} meta={t("place.calendar")} onClose={onClose}>
      <div className={styles.sheet} data-feed-sheet data-on={feed?.on || undefined}>
        {!feed && !failed && <Waiting />}
        {feed && <p className={styles.prose}>{t("calendar.feed.lead")}</p>}
        {feed && url && (
          <>
            <UrlRow url={url} />
            <p className={styles.small}>{t("calendar.feed.once")}</p>
          </>
        )}
        {feed?.on && !url && (
          <p className={styles.prose} data-feed-on>
            {feed.last_fetch_at
              ? t("calendar.feed.on_fetched", {
                  when: fetched(feed.last_fetch_at),
                  client: feed.last_fetch_client ?? t("calendar.feed.an_app"),
                })
              : t("calendar.feed.on")}
          </p>
        )}
        {feed && <p className={styles.small}>{t("calendar.feed.home")}</p>}
        {feed && (
          <div className={styles.public} data-feed-public data-on={feed.public || undefined}>
            <Switch
              testId="public"
              on={feed.public}
              busy={busy}
              label={t("calendar.feed.public")}
              onChange={flip}
            />
            {!feed.public && !askKey && <p className={styles.small}>{t("calendar.feed.public_warn")}</p>}
            {askKey && !feed.public && (
              <form
                className={styles.form}
                data-tailscale-key
                noValidate
                onSubmit={(e) => {
                  e.preventDefault();
                  if (key.trim()) void setPublic(true, feed.plain_titles, key.trim());
                }}
              >
                <p className={styles.small}>
                  {t("calendar.feed.key_lead")}{" "}
                  <a href={DOCS.tailscaleKey} target="_blank" rel="noopener noreferrer">
                    {t("calendar.feed.key_how")}
                  </a>
                </p>
                <label>
                  {t("calendar.feed.key")}
                  <input
                    className={styles.field}
                    type="password"
                    autoComplete="off"
                    placeholder="tskey-auth-…"
                    value={key}
                    onChange={(e) => setKey(e.target.value)}
                  />
                </label>
                <p className={styles.small}>{t("calendar.feed.key_kept")}</p>
                <div className={styles.formButtons}>
                  <Button busy={busy} disabled={!key.trim()} type="submit">
                    {t("calendar.feed.key_on")}
                  </Button>
                  <Button kind="plain" disabled={busy} onClick={() => setAskKey(false)}>
                    {t("action.cancel")}
                  </Button>
                </div>
              </form>
            )}
            {feed.public && (
              <>
                {publicUrl && <UrlRow url={publicUrl} />}
                {!publicUrl && waiting && publicPath && (
                  <p className={styles.small} data-feed-starting>
                    {t("calendar.feed.public_starting")}
                  </p>
                )}
                {feed.public_problem === "paused" && (
                  <p className={styles.small} data-feed-paused>
                    {t("calendar.feed.problem.paused")}
                  </p>
                )}
                {!publicUrl && !waiting && feed.public_problem && feed.public_problem !== "paused" && (
                  <p role="alert" className={styles.small} data-feed-problem={feed.public_problem}>
                    {t(`calendar.feed.problem.${feed.public_problem}`)}{" "}
                    <a href={DOCS.tailscaleKey} target="_blank" rel="noopener noreferrer">
                      {t("calendar.feed.key_how")}
                    </a>
                  </p>
                )}
                {!publicPath && !feed.public_problem && (
                  <p className={styles.small}>{t("calendar.feed.public_on")}</p>
                )}
                <p className={styles.small}>{t("calendar.feed.public_where")}</p>
                <Switch
                  testId="plain"
                  on={feed.plain_titles}
                  busy={busy}
                  label={t("calendar.feed.plain")}
                  onChange={(plain) => setPublic(true, plain)}
                />
              </>
            )}
          </div>
        )}
        {failed && (
          <p role="alert" className={styles.fieldError}>
            {t("error.failed")}
          </p>
        )}
        {feed && (
          <div className={styles.formButtons}>
            <Button busy={busy} onClick={() => make()}>
              {feed.on ? t("calendar.feed.new") : t("calendar.feed.make")}
            </Button>
            {feed.on && (
              <Button kind="plain" disabled={busy} onClick={() => off()}>
                {t("calendar.feed.off")}
              </Button>
            )}
          </div>
        )}
        {feed?.on && url === undefined && <p className={styles.small}>{t("calendar.feed.new_line")}</p>}
      </div>
    </Opened>
  );
}
