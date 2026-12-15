import { useContext, useEffect, useState } from "react";
import { LanguageContext, useT } from "../../app/i18n";
import { useClock } from "../../app/shell-state";
import { Button } from "../../ui/Button";
import { Opened } from "../../ui/Opened";
import { Waiting } from "../../ui/Waiting";
import { api } from "./api";
import styles from "./Calendar.module.css";
import type { Feed } from "./contract";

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
  onChange: (on: boolean) => void;
  testId: string;
}) {
  return (
    <button
      type="button"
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
    </button>
  );
}

/** In your own calendar app (CAL-001, EVT-007.e): the feed's link, made anew to see it, or turned off. */
export function FeedSheet({ onClose }: { onClose: () => void }) {
  const t = useT();
  const language = useContext(LanguageContext);
  const clock = useClock();
  const [feed, setFeed] = useState<Feed>();
  const [url, setUrl] = useState<string>();
  const [publicUrl, setPublicUrl] = useState<string>();
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    api
      .call("calendar.feed")
      .then(setFeed)
      .catch(() => setFailed(true));
  }, []);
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
      setPublicUrl(made.public_url ?? undefined);
    });
  const off = () =>
    press(async () => {
      setFeed(await api.call("calendar.feed_off"));
      setUrl(undefined);
      setPublicUrl(undefined);
    });
  /** Also for Proton or Google Calendar (CAL-005); turning it on makes a new link, shown with both URLs. */
  const setPublic = (on: boolean, plain: boolean) =>
    press(async () => {
      const made = await api.call("calendar.feed_public", { body: { public: on, plain_titles: plain } });
      setFeed(made.feed);
      if (made.url) setUrl(made.url);
      if (made.public_url) setPublicUrl(made.public_url);
      if (!on) setPublicUrl(undefined);
    });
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
              onChange={(on) => void setPublic(on, feed.plain_titles)}
            />
            {!feed.public && <p className={styles.small}>{t("calendar.feed.public_warn")}</p>}
            {feed.public && (
              <>
                {publicUrl ? (
                  <UrlRow url={publicUrl} />
                ) : (
                  <p className={styles.small}>{t("calendar.feed.public_on")}</p>
                )}
                <p className={styles.small}>{t("calendar.feed.public_where")}</p>
                <p className={styles.small}>{t("calendar.feed.funnel")}</p>
                <code className={styles.command} data-funnel>
                  {feed.funnel}
                </code>
                <Switch
                  testId="plain"
                  on={feed.plain_titles}
                  busy={busy}
                  label={t("calendar.feed.plain")}
                  onChange={(plain) => void setPublic(true, plain)}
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
            <Button busy={busy} onClick={() => void make()}>
              {feed.on ? t("calendar.feed.new") : t("calendar.feed.make")}
            </Button>
            {feed.on && (
              <Button kind="plain" disabled={busy} onClick={() => void off()}>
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
