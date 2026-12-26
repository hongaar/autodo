import { type ReactNode, useContext } from "react";
import { client, fillPath, mocked } from "../../app/api";
import { LanguageContext, useT } from "../../app/i18n";
import { useClock } from "../../app/shell-state";
import type { Answer } from "../../app/useAnswer";
import { DRAWN_PICTURE } from "../../ui/Avatar";
import { Button } from "../../ui/Button";
import { Stamp, type StampWord } from "../../ui/Stamp";
import { BusyMark } from "../../ui/Waiting";
import { type Endpoints, endpoints, type Money } from "./contract";
import styles from "./Office.module.css";

export const api = client<Endpoints>(endpoints);

/** The address of a user's picture (USR-011); ``version`` changes when the picture does, so the browser fetches it again. */
export function pictureOf(name: string, version = 0): string {
  if (mocked()) return DRAWN_PICTURE;
  return `/api${fillPath(endpoints["office.picture_of"].path, { name })}?v=${version}`;
}

/** A row of a Back office list: a title, a line, a state word, at most one act button, and links. */
export function Row({
  title,
  line,
  meta,
  state,
  stateText,
  stamp,
  struck,
  act,
  links,
  children,
  testId,
  face,
}: {
  face?: ReactNode;
  title: ReactNode;
  line?: ReactNode;
  meta?: ReactNode;
  state?: "fine" | "needs_you";
  stateText?: string;
  stamp?: StampWord;
  struck?: boolean;
  act?: ReactNode;
  links?: ReactNode;
  children?: ReactNode;
  testId?: string;
}) {
  const body = (
    <>
      <div className={styles.rowHead}>
        <span className={styles.rowTitle}>{title}</span>
        {stateText && (
          <span className={styles.status} data-state={state}>
            {stateText}
          </span>
        )}
        {stamp && <Stamp word={stamp} landing />}
      </div>
      {line && <span className={styles.rowLine}>{line}</span>}
      {meta && <span className={styles.meta}>{meta}</span>}
      {(act || links) && (
        <div className={`${styles.links} ${act ? styles.withAct : ""}`}>
          {act}
          {links}
        </div>
      )}
      {children}
    </>
  );
  return (
    <li className={styles.row} data-struck={struck || undefined} data-row={testId}>
      {face ? (
        <div className={styles.withFace}>
          {face}
          <div className={styles.faceBody}>{body}</div>
        </div>
      ) : (
        body
      )}
    </li>
  );
}

export function Group({ name, children }: { name?: string; children: ReactNode }) {
  return (
    <section className={styles.group}>
      {name && <h3 className={styles.groupName}>{name}</h3>}
      <ul className={styles.rows}>{children}</ul>
    </section>
  );
}

/** Plain underlined text: a secondary action inside a row. Busy, it takes no second press and shows the small scribble. */
export function TextButton({
  children,
  busy,
  disabled,
  ...rest
}: React.ButtonHTMLAttributes<HTMLButtonElement> & { busy?: boolean }) {
  return (
    <button
      type="button"
      className={styles.link}
      disabled={disabled || busy}
      aria-busy={busy || undefined}
      {...rest}
    >
      {children}
      {busy && <BusyMark />}
    </button>
  );
}

/** A section's title and intro; when its answer could not be loaded, a plain line and Try again instead of a blank page. */
export function SectionHead({
  title,
  intro,
  load,
}: {
  title: string;
  intro: string;
  load?: Pick<Answer<unknown>, "error" | "reload">;
}) {
  const t = useT();
  return (
    <>
      <h2 className={styles.sectionTitle}>{title}</h2>
      <p className={styles.intro}>{intro}</p>
      {load?.error && (
        <p role="alert" className={styles.failed} data-load-failed>
          {t(load.error.status === 0 ? "error.unreachable" : "error.load")}{" "}
          <Button kind="plain" onClick={load.reload}>
            {t("action.try_again")}
          </Button>
        </p>
      )}
    </>
  );
}

/** A time in the user's time zone as its clock on the wall, for `useFormat`, which writes times as they are. */
export function wallClock(iso: string): string {
  return `${iso.slice(0, 19)}Z`;
}

/** How many days before today a day of the user's time zone is. */
export function daysAgo(iso: string): number {
  const now = new Date();
  const today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
  return Math.round((today - Date.parse(iso.slice(0, 10))) / 86_400_000);
}

export function useFormat() {
  const language = useContext(LanguageContext);
  const locale = language === "nl" ? "nl-NL" : "en-GB";
  const clock = useClock();
  return {
    locale,
    count: (n: number) => n.toLocaleString(locale),
    time: (iso: string) => clock(new Date(iso), locale, { timeZone: "UTC" }),
    day: (iso: string) =>
      new Date(iso).toLocaleDateString(locale, { day: "numeric", month: "long", timeZone: "UTC" }),
    weekday: (iso: string) =>
      new Date(iso).toLocaleDateString(locale, {
        weekday: "short",
        day: "numeric",
        month: "short",
        timeZone: "UTC",
      }),
    seconds: (ms: number) =>
      (ms / 1000).toLocaleString(locale, {
        style: "unit",
        unit: "second",
        unitDisplay: "long",
        maximumFractionDigits: 1,
      }),
    /** The cost of AI calls, from millionths: small amounts keep the digits that say something. */
    smallMoney: (micro: number, currency: string) =>
      new Intl.NumberFormat(locale, {
        style: "currency",
        currency,
        maximumFractionDigits: micro < 100_000 ? 4 : 2,
      }).format(micro / 1_000_000),
    money: (m: Money) =>
      new Intl.NumberFormat(locale, { style: "currency", currency: m.currency }).format(m.minor / 100),
  };
}
