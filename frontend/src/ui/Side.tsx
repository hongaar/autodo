/**
 * The parts every side sheet is built from (#323, docs/ui.md "Side sheets"): a section's label always sits
 * above its box, with one icon per kind of thing; In short on yellow; the mail's own text in a thin frame;
 * Related as rows that end in › inside the app or ↗ outside it.
 */

import { type ReactNode, useId, useState } from "react";
import { Link } from "react-router";
import { useT } from "../app/i18n";
import { Button, Out } from "./Button";
import { Icon, type IconName } from "./Icon";
import { Press } from "./Press";
import styles from "./Side.module.css";
import type { OnPress } from "./usePress";

/** One section of a side sheet: its label, an icon and the words, above its box. */
export function Section({
  icon,
  label,
  children,
  ...rest
}: { icon: IconName; label: string; children: ReactNode } & Record<`data-${string}`, unknown>) {
  return (
    <section className={styles.section} aria-label={label} {...rest}>
      <h3 className={styles.label}>
        <Icon name={icon} size={15} />
        <span>{label}</span>
      </h3>
      {children}
    </section>
  );
}

/**
 * The end of a side sheet, after what it is about: one tinted block of rows for what goes with every sheet
 * (Improve this, dropping it, What happened), so they stand apart from its sections.
 */
export function SheetFoot({ children }: { children: ReactNode }) {
  return (
    <div className={styles.foot} data-sheet-foot>
      {children}
    </div>
  );
}

/** A row in a sheet's foot that does something at once. */
export function FootAction({ icon, label, onClick }: { icon: IconName; label: string; onClick: OnPress }) {
  return (
    <Press className={styles.footRow} onClick={onClick}>
      <Icon name={icon} />
      <span className={styles.footLabel}>{label}</span>
    </Press>
  );
}

/** A row in a sheet's foot that opens in place; it starts closed. */
export function FootFold({
  icon,
  label,
  children,
  ...rest
}: { icon: IconName; label: string; children: ReactNode } & Record<`data-${string}`, unknown>) {
  const [open, setOpen] = useState(false);
  return (
    <section aria-label={label} {...rest}>
      <button type="button" className={styles.footRow} aria-expanded={open} onClick={() => setOpen(!open)}>
        <Icon name={icon} />
        <span className={styles.footLabel}>{label}</span>
        <span className={styles.footCaret} aria-hidden="true">
          <Icon name="caret-down" size={16} />
        </span>
      </button>
      {open && <div className={styles.footOpen}>{children}</div>}
    </section>
  );
}

/**
 * "Improve this" in a sheet's foot (UIX-036): the ways to put right what autodo did with this one thing,
 * as `Correction` lines, or a picker one of them opens.
 */
export function Improve({ children }: { children: ReactNode }) {
  const t = useT();
  return (
    <FootFold icon="graduation-cap" label={t("side.change")} data-improve>
      <div className={styles.corrections} data-change>
        {children}
      </div>
    </FootFold>
  );
}

/** One correction: what it does as an underlined line, and under it what comes of it or whom it is about. */
export function Correction({
  label,
  line,
  onClick,
  ...rest
}: { label: string; line?: string; onClick: OnPress } & Record<`data-${string}`, unknown>) {
  const id = useId();
  return (
    <Press
      className={styles.correction}
      aria-labelledby={id}
      aria-describedby={line ? `${id}-line` : undefined}
      onClick={onClick}
      {...rest}
    >
      <span id={id}>{label}</span>
      {line && <small id={`${id}-line`}>{line}</small>}
    </Press>
  );
}

/** A correction that was pressed and asks something first: its name and line stay, what it asks is under them. */
export function Asking({
  label,
  line,
  onCancel,
  children,
}: {
  label: string;
  line?: string;
  onCancel: () => void;
  children: ReactNode;
}) {
  const t = useT();
  const id = useId();
  return (
    <div role="group" aria-labelledby={id} className={styles.asking}>
      <p>
        <span id={id}>{label}</span>
        {line && <small>{line}</small>}
      </p>
      <div className={styles.goals}>
        {children}
        <Button kind="plain" onClick={onCancel}>
          {t("action.cancel")}
        </Button>
      </div>
    </div>
  );
}

/** A place it can go to: one press moves it there. */
export function Goal({
  onClick,
  children,
  ...rest
}: { onClick: OnPress; children: ReactNode } & Record<`data-${string}`, unknown>) {
  return (
    <Press className={styles.goal} onClick={onClick} {...rest}>
      {children}
    </Press>
  );
}

/** autodo's own summary, first in a sheet, on yellow. */
export function InShort({ children }: { children: ReactNode }) {
  const t = useT();
  return (
    <Section icon="sparkle" label={t("side.in_short")} data-in-short>
      <p className={styles.inShort}>{children}</p>
    </Section>
  );
}

/** The icon of each place an item can live in, for a Related row. */
export const PLACE_ICON = { mail: "envelope-simple", papers: "file-text", money: "coins" } as const;

export interface RelatedItem {
  key: string;
  icon: IconName;
  label: string;
  /** Why it goes with this one, under its name. */
  note?: string;
  /** Where it lives in the app ("Papers"), shown small at the right. */
  where?: string;
  /** A place inside the app. */
  to?: string;
  /** An address outside the app, or a new message in the mail app. */
  href?: string;
  /** Opens the item in place, beside what is on screen (a source under an answer in Find). */
  onOpen?: () => void;
  /** The item is the one opened now. */
  current?: boolean;
}

/**
 * The Related rows that lead a mail out of the app: finding it at its web mail, and answering it. An answer starts
 * at the web mail too, since a new message from a `mailto:` link holds no quote and no thread (MTR-058).
 */
export function mailRows(
  t: (key: string, vars?: Record<string, string>) => string,
  webmail: { name: string; url: string } | null,
  newMessage: string,
): RelatedItem[] {
  if (!webmail)
    return [{ key: "answer", icon: "arrow-bend-up-left", label: t("side.answer"), href: newMessage }];
  const { name, url } = webmail;
  return [
    { key: "webmail", icon: "envelope-simple", label: t("side.webmail", { name }), href: url },
    { key: "answer", icon: "arrow-bend-up-left", label: t("side.answer.web", { name }), href: url },
  ];
}

/** The items that go with this one, one row each with its icon; `label` names them otherwise ("Where I got this"). */
export function Related({ items, label }: { items: RelatedItem[]; label?: string }) {
  const t = useT();
  if (items.length === 0) return null;
  return (
    <Section icon="paperclip" label={label ?? t("side.related")} data-related>
      <ul className={styles.rows}>
        {items.map((item) => {
          const inner = (
            <>
              <Icon name={item.icon} />
              {item.note ? (
                <span className={styles.rowText}>
                  <span className={styles.rowLabel}>{item.label}</span>
                  <span className={styles.rowNote}>{item.note}</span>
                </span>
              ) : (
                <span className={styles.rowLabel}>{item.label}</span>
              )}
              {item.where && <span className={styles.where}>{item.where}</span>}
              {(item.to || item.href || item.onOpen) && (
                <span aria-hidden="true" className={styles.end}>
                  {item.href ? <Out /> : <Icon name="caret-right" size={16} />}
                </span>
              )}
            </>
          );
          return (
            <li key={item.key}>
              {item.onOpen ? (
                <button
                  type="button"
                  className={`${styles.row} ${styles.button}`}
                  aria-current={item.current || undefined}
                  onClick={item.onOpen}
                >
                  {inner}
                </button>
              ) : item.to ? (
                <Link to={item.to} className={styles.row}>
                  {inner}
                </Link>
              ) : !item.href ? (
                <span className={`${styles.row} ${styles.plain}`}>{inner}</span>
              ) : (
                <a
                  href={item.href}
                  className={styles.row}
                  {...(item.href?.startsWith("mailto:")
                    ? {}
                    : { target: "_blank", rel: "noopener noreferrer" })}
                >
                  {inner}
                </a>
              )}
            </li>
          );
        })}
      </ul>
    </Section>
  );
}

/** One block of a mail for reading (MIN-014), as every screen's contract has it. */
export interface MailBlock {
  kind: "heading" | "paragraph" | "item" | "quote" | "pair";
  runs: { text: string; href: string | null }[];
  label: string;
}

function site(href: string): string {
  if (href.startsWith("mailto:")) return href.slice("mailto:".length).split("?")[0] ?? href;
  try {
    return new URL(href).hostname.replace(/^www\./, "");
  } catch {
    return href;
  }
}

function Runs({ runs }: { runs: MailBlock["runs"] }) {
  return (
    <>
      {runs.map((r, i) =>
        r.href ? (
          <a key={i} href={r.href} title={site(r.href)} target="_blank" rel="noopener noreferrer">
            {r.text}
            <Out />
          </a>
        ) : (
          <span key={i}>{r.text}</span>
        ),
      )}
    </>
  );
}

/** A mail's blocks, built from words and links, never from the mail's HTML (MIN-014, MTR-027). */
function Blocks({ blocks }: { blocks: MailBlock[] }) {
  return (
    <>
      {blocks.map((b, i) => {
        switch (b.kind) {
          case "heading":
            return (
              <h4 key={i}>
                <Runs runs={b.runs} />
              </h4>
            );
          case "item":
            return (
              <p key={i} className={styles.item}>
                <span aria-hidden="true">•</span>
                <span>
                  <Runs runs={b.runs} />
                </span>
              </p>
            );
          case "quote":
            return (
              <blockquote key={i}>
                <Runs runs={b.runs} />
              </blockquote>
            );
          case "pair":
            return (
              <p key={i} className={styles.pair} data-mail-pair>
                <span className={styles.pairLabel}>{b.label}</span>
                <span>
                  <Runs runs={b.runs} />
                </span>
              </p>
            );
          default:
            return (
              <p key={i}>
                <Runs runs={b.runs} />
              </p>
            );
        }
      })}
    </>
  );
}

/** A mail's own text in its frame: sender, date and subject on top when `head` is given; with `fold`,
 * the first two blocks until `Show the whole mail` (BRF-019). */
export function MailText({
  head,
  blocks,
  fold = false,
}: {
  head?: { from: string; date: string; subject: string };
  blocks: MailBlock[];
  fold?: boolean;
}) {
  const t = useT();
  const [whole, setWhole] = useState(!fold);
  return (
    <>
      <div className={styles.frame} data-mail-body>
        {head && (
          <div className={styles.frameHead}>
            <span className={styles.frameFrom}>
              {head.from} · {head.date}
            </span>
            <span className={styles.frameSubject}>{head.subject}</span>
          </div>
        )}
        <Blocks blocks={whole ? blocks : blocks.slice(0, 2)} />
      </div>
      {fold && blocks.length > 2 && (
        <button type="button" className={styles.quiet} aria-expanded={whole} onClick={() => setWhole(!whole)}>
          {t(whole ? "side.show_less" : "side.show_whole")}
        </button>
      )}
    </>
  );
}
