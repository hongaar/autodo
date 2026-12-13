import { type ReactNode, useContext } from "react";
import { client, fillPath, mocked } from "../../app/api";
import { LanguageContext, useT } from "../../app/i18n";
import type { Answer } from "../../app/useAnswer";
import { Button } from "../../ui/Button";
import { Stamp, type StampWord } from "../../ui/Stamp";
import { type Endpoints, endpoints, type Money } from "./contract";
import styles from "./Office.module.css";

export const api = client<Endpoints>(endpoints);

/** A drawn stand-in for a photo, so the mocks show a picture without a file (synthetic). */
const DRAWN =
  "data:image/svg+xml," +
  encodeURIComponent(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" fill="#F4B183"/>' +
      '<circle cx="32" cy="25" r="12" fill="#7A3E1D"/><path d="M10 64c2-14 11-21 22-21s20 7 22 21z" fill="#2E6F6A"/></svg>',
  );

/** The address of a user's picture (USR-011); ``version`` changes when the picture does, so the browser fetches it again. */
export function pictureOf(name: string, version = 0): string {
  if (mocked()) return DRAWN;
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
        <div className={styles.links}>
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

/** Plain underlined text: a secondary action inside a row. */
export function TextButton({ children, ...rest }: React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button type="button" className={styles.link} {...rest}>
      {children}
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

export function useFormat() {
  const language = useContext(LanguageContext);
  const locale = language === "nl" ? "nl-NL" : "en-GB";
  return {
    time: (iso: string) =>
      new Date(iso).toLocaleTimeString(locale, { hour: "2-digit", minute: "2-digit", timeZone: "UTC" }),
    day: (iso: string) =>
      new Date(iso).toLocaleDateString(locale, { day: "numeric", month: "long", timeZone: "UTC" }),
    money: (m: Money) =>
      new Intl.NumberFormat(locale, { style: "currency", currency: m.currency }).format(m.minor / 100),
  };
}
