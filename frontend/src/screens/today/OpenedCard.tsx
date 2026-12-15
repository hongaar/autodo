import { useContext, useEffect, useState } from "react";
import { LanguageContext, useT } from "../../app/i18n";
import { placePath } from "../../app/places";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { Out } from "../../ui/Button";
import { Icon } from "../../ui/Icon";
import { Opened } from "../../ui/Opened";
import { InShort, MailText, PLACE_ICON, Related, type RelatedItem, Section } from "../../ui/Side";
import { Waiting } from "../../ui/Waiting";
import { api } from "./api";
import { type Presses, useTitle } from "./CardView";
import { ChangeHow } from "./ChangeHow";
import type { Card, CardDetail, Copyable, Draft, FromMail, Link } from "./contract";
import { Later } from "./Later";
import styles from "./Today.module.css";

/** A new message in the person's own mail app; autodo sends nothing (BRF-012.b). */
function mailto(draft: Draft): string {
  const subject = encodeURIComponent(draft.subject);
  return `mailto:${draft.to ?? ""}?subject=${subject}&body=${encodeURIComponent(draft.body)}`;
}

/** A value to copy, its key above it; `wrote` marks a key autodo wrote itself, in the language it wrote in. */
function CopyRow({ item, wrote = false }: { item: Copyable; wrote?: boolean }) {
  const t = useT();
  const [copied, setCopied] = useState(false);
  return (
    <div className={styles.copyRow} data-copy={item.key}>
      <div className={styles.copyText}>
        <span className={styles.copyKey} data-autodo-wrote={wrote || undefined}>
          {item.key}
        </span>
        <span className={styles.copyValue}>{item.value}</span>
      </div>
      <button
        type="button"
        className={`${styles.copy} ${copied ? styles.copied : ""}`}
        aria-label={`${t("action.copy")}: ${item.key}`}
        onClick={() => {
          void navigator.clipboard?.writeText(item.value).catch(() => {});
          setCopied(true);
        }}
      >
        {copied ? t("action.copied") : t("action.copy")}
      </button>
    </div>
  );
}

type Writing = "writing" | "failed" | null;

/** Steps for a todo without them, written once when it opens (TDO-012). */
function useHow(id: string, found: CardDetail | undefined): [CardDetail | undefined, Writing] {
  const [written, setWritten] = useState<CardDetail>();
  const [writing, setWriting] = useState<Writing>(null);
  const asks = found?.writes_how === true;
  useEffect(() => {
    setWritten(undefined);
    if (!asks) {
      setWriting(null);
      return;
    }
    let live = true;
    setWriting("writing");
    api
      .call("today.how", { params: { card: id } })
      .then((wrote) => {
        if (!live) return;
        setWritten(wrote.detail);
        setWriting(wrote.written ? null : "failed");
      })
      .catch(() => live && setWriting("failed"));
    return () => {
      live = false;
    };
  }, [id, asks]);
  return [written ?? found, writing];
}

/** Related (#323): the items it came from, the mail on the web, and answering in the mail app. */
function related(
  t: (key: string, vars?: Record<string, string>) => string,
  sources: Link[],
  mail: FromMail | null,
) {
  const items: RelatedItem[] = sources.map((s) => ({
    key: `${s.place}:${s.id}`,
    icon: PLACE_ICON[s.place],
    label: s.title,
    where: t(`place.${s.place}`),
    to: placePath(s.place, s.id),
  }));
  if (mail?.webmail) {
    items.push({
      key: "webmail",
      icon: "envelope-simple",
      label: t("side.webmail", { name: mail.webmail.name }),
      href: mail.webmail.url,
    });
  }
  if (mail) {
    const subject = /^re:/i.test(mail.subject) ? mail.subject : `Re: ${mail.subject}`;
    items.push({
      key: "answer",
      icon: "arrow-bend-up-left",
      label: t("side.answer"),
      href: `mailto:${mail.address}?subject=${encodeURIComponent(subject)}`,
    });
  }
  return items;
}

/** A card, opened (BRF-012, #323): In short first, then how to do it, the mail it came from (BRF-019),
 * Related, and "Improve this" with dropping beside it (BRF-021, BRF-011). In Mail it opens over
 * its mail, with `back` as the way back (MTR-030.a). */
export function OpenedCard({
  id,
  onClose,
  presses,
  onDrop,
  back,
}: {
  id: string;
  onClose: () => void;
  presses: Presses;
  /** Drops the card (BRF-011); ``fromMail`` names it `Don't make todos like this`. */
  onDrop: (card: Card, fromMail: boolean) => void;
  /** The way back to where it was opened from (the mail's subject in Mail). */
  back?: { label: string; onBack: () => void };
}) {
  const t = useT();
  const titleOf = useTitle();
  const language = useContext(LanguageContext);
  const { areaById } = useShell();
  const found = useAnswer(() => api.call("today.card", { params: { card: id } }), [id]);
  const [detail, writing] = useHow(id, found.data);
  const [changing, setChanging] = useState(false);
  if (!detail) {
    return (
      <Opened title={found.error ? t("today.opened.gone") : t("loading")} onClose={onClose}>
        {found.error ? null : <Waiting />}
      </Opened>
    );
  }
  const { card, mail } = detail;
  const fromMail = detail.choices?.from_mail === true;
  const title = titleOf(card);
  const actions = (
    <>
      <button type="button" className={styles.barButton} onClick={() => presses.done(card)}>
        <Icon name="check-circle" />
        {card.done_label ?? t("today.done")}
      </button>
      {card.can_later && <Later title={title} inBar onLater={(until) => presses.later(card, until)} />}
    </>
  );
  const area = areaById(card.area)?.name;
  const meta = [t(`today.meta.${card.problem ? "problem" : card.kind}`), area].filter(Boolean).join(" · ");
  const how =
    card.kind === "do" ||
    detail.steps.length > 0 ||
    detail.go ||
    detail.copy_values.length > 0 ||
    detail.draft;
  const date = (at: string) =>
    new Intl.DateTimeFormat(language, { day: "numeric", month: "short" }).format(new Date(at));
  return (
    <Opened title={title} meta={meta} onClose={onClose} actions={actions} reading={mail !== null}>
      <div data-opened-card={card.id}>
        {back && (
          <button type="button" className={styles.backLink} onClick={back.onBack} data-back>
            <Icon name="caret-left" size={16} />
            {back.label}
          </button>
        )}
        {detail.body && <InShort>{detail.body}</InShort>}
        {how && (
          <Section icon="signpost" label={t("side.how")} data-how>
            <div className={styles.how}>
              {writing === "writing" && (
                <p className={styles.small} role="status">
                  {t("today.how.writing")}
                </p>
              )}
              {writing === "failed" && detail.steps.length === 0 && (
                <p className={styles.small} role="status">
                  {t("today.how.failed")}
                </p>
              )}
              {detail.steps.length > 0 && (
                <ol className={styles.stepList}>
                  {detail.steps.map((step, i) => (
                    <li key={step}>
                      <span className={styles.stepNumber} aria-hidden="true">
                        {i + 1}.
                      </span>
                      <span>{step}</span>
                    </li>
                  ))}
                </ol>
              )}
              {detail.copy_values.map((item) => (
                <CopyRow key={item.key} item={item} wrote />
              ))}
              {detail.draft && (
                <div className={styles.draft} data-draft>
                  <CopyRow item={{ key: t("today.opened.draft"), value: detail.draft.body }} />
                  <a className={styles.go} href={mailto(detail.draft)}>
                    {t("today.opened.write")}
                    <Out />
                  </a>
                </div>
              )}
              {detail.go && (
                <a className={styles.go} href={detail.go.url} target="_blank" rel="noopener noreferrer">
                  {detail.go.label ?? t("today.opened.go", { site: new URL(detail.go.url).hostname })}
                  <Out />
                </a>
              )}
              <p className={styles.small}>{t("today.opened.never")}</p>
            </div>
          </Section>
        )}
        {mail && (
          <Section icon="envelope-simple" label={t("side.mail_from")} data-from-mail>
            <MailText
              fold
              head={{ from: mail.sender, date: date(mail.at), subject: mail.subject }}
              blocks={mail.body}
            />
          </Section>
        )}
        <Related items={related(t, detail.sources, mail)} />
        {(detail.choices || card.can_drop) && (
          <div className={styles.improve} data-improve>
            {detail.choices && (
              <button
                type="button"
                className={styles.changeLink}
                aria-expanded={changing}
                onClick={() => setChanging(!changing)}
              >
                <Icon name="graduation-cap" size={20} />
                {t("side.change")}
              </button>
            )}
            {card.can_drop && (
              <button type="button" className={styles.changeLink} onClick={() => onDrop(card, fromMail)}>
                {t(fromMail ? "reply.no_todos_like_this" : "reply.not_for_me")}
              </button>
            )}
          </div>
        )}
        {changing && detail.choices && <ChangeHow card={card.id} area={area} start={detail.choices} />}
      </div>
    </Opened>
  );
}
