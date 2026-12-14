import { useContext, useEffect, useState } from "react";
import { Link } from "react-router";
import { factKey, factValue } from "../../app/facts";
import { LanguageContext, useT } from "../../app/i18n";
import { placePath } from "../../app/places";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { Button, Out } from "../../ui/Button";
import { Opened } from "../../ui/Opened";
import { Label, Prose } from "../../ui/Type";
import { useWide } from "../../ui/useWide";
import { Waiting } from "../../ui/Waiting";
import { api } from "./api";
import { type Presses, useTitle } from "./CardView";
import { ChangeHow } from "./ChangeHow";
import type { Card, CardDetail, Copyable, Draft } from "./contract";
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

/** A card, opened (BRF-012): how to do it first, then where it came from, what was read in it,
 * the actions, and the choices of "Change how this works" (BRF-017). */
export function OpenedCard({
  id,
  onClose,
  presses,
  onDrop,
}: {
  id: string;
  onClose: () => void;
  presses: Presses;
  onDrop: (card: Card) => void;
}) {
  const t = useT();
  const titleOf = useTitle();
  const language = useContext(LanguageContext);
  const { areaById } = useShell();
  const wide = useWide();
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
  const { card } = detail;
  const title = titleOf(card);
  const actions = (
    <>
      <Button kind="act" onClick={() => presses.done(card)}>
        {card.done_label ?? t("today.done")}
      </Button>
      {card.can_later && <Later title={title} outlined onLater={(until) => presses.later(card, until)} />}
      {card.can_drop && wide && (
        <button type="button" className={styles.dropLink} onClick={() => onDrop(card)}>
          {t("reply.not_for_me")}
        </button>
      )}
    </>
  );
  const area = areaById(card.area)?.name;
  const meta = [t(`today.meta.${card.problem ? "problem" : card.kind}`), area].filter(Boolean).join(" · ");
  return (
    <Opened title={title} meta={meta} onClose={onClose} actions={actions}>
      <div data-opened-card={card.id}>
        {detail.body && <Prose>{detail.body}</Prose>}
        {(card.kind === "do" ||
          detail.steps.length > 0 ||
          detail.go ||
          detail.copy_values.length > 0 ||
          detail.draft) && (
          <section className={styles.where} data-how>
            <Label>
              <mark className={styles.mark}>{t("today.how.title")}</mark>
            </Label>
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
            {detail.go && (
              <a className={styles.go} href={detail.go.url} target="_blank" rel="noopener noreferrer">
                {detail.go.label ?? t("today.opened.go", { site: new URL(detail.go.url).hostname })}
                <Out />
              </a>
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
            <p className={styles.small}>{t("today.opened.never")}</p>
          </section>
        )}
        {detail.sources.length > 0 && (
          <section>
            <Label>{t("section.where_from")}</Label>
            <div className={styles.sources}>
              {detail.sources.map((s) => (
                <Link key={`${s.place}:${s.id}`} to={placePath(s.place, s.id)}>
                  {s.title}
                </Link>
              ))}
            </div>
          </section>
        )}
        {detail.facts.length > 0 && (
          <section>
            <Label>{t("section.what_i_read")}</Label>
            <dl className={styles.facts}>
              {detail.facts.map((f) => (
                <div key={f.key}>
                  <dt data-autodo-wrote={!f.word || undefined}>{factKey(t, f)}</dt>{" "}
                  <dd>{factValue(t, f, language)}</dd>
                </div>
              ))}
            </dl>
          </section>
        )}
        <div className={styles.secondary}>
          {card.can_drop && !wide && (
            <button
              type="button"
              className={`${styles.dropLink} ${styles.dropTail}`}
              onClick={() => onDrop(card)}
            >
              {t("reply.not_for_me")}
            </button>
          )}
          {detail.choices ? (
            <button
              type="button"
              className={styles.changeLink}
              aria-expanded={changing}
              onClick={() => setChanging(!changing)}
            >
              {t("today.opened.change")}
            </button>
          ) : (
            <Link to="/office">{t("today.opened.change")}</Link>
          )}
        </div>
        {changing && detail.choices && <ChangeHow card={card.id} area={area} start={detail.choices} />}
      </div>
    </Opened>
  );
}
