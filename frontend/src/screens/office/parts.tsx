import { type ReactNode, useContext } from "react";
import { client } from "../../app/api";
import { LanguageContext } from "../../app/i18n";
import { Stamp, type StampWord } from "../../ui/Stamp";
import { type Endpoints, endpoints, type Money } from "./contract";
import styles from "./Office.module.css";

export const api = client<Endpoints>(endpoints);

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
}: {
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
  return (
    <li className={styles.row} data-struck={struck || undefined} data-row={testId}>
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

export function SectionHead({ title, intro }: { title: string; intro: string }) {
  return (
    <>
      <h2 className={styles.sectionTitle}>{title}</h2>
      <p className={styles.intro}>{intro}</p>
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
