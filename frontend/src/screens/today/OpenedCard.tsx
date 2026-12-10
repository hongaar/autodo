import { useContext, useState } from "react";
import { Link } from "react-router";
import { factKey, factValue } from "../../app/facts";
import { LanguageContext, useT } from "../../app/i18n";
import { placePath } from "../../app/places";
import { useAnswer } from "../../app/useAnswer";
import { Button } from "../../ui/Button";
import { Opened } from "../../ui/Opened";
import { Label, Prose } from "../../ui/Type";
import { api } from "./api";
import type { Presses } from "./CardView";
import type { Card, Copyable, Draft } from "./contract";
import { Later } from "./Later";
import styles from "./Today.module.css";

/** A new message in the person's own mail app; autodo sends nothing (BRF-012.b). */
function mailto(draft: Draft): string {
  const subject = encodeURIComponent(draft.subject);
  return `mailto:${draft.to ?? ""}?subject=${subject}&body=${encodeURIComponent(draft.body)}`;
}

/** A value to copy; `wrote` marks a key autodo wrote itself, in the language it wrote in. */
function CopyRow({ item, wrote = false }: { item: Copyable; wrote?: boolean }) {
  const t = useT();
  const [copied, setCopied] = useState(false);
  return (
    <div className={styles.copyRow} data-copy={item.key}>
      <span className={styles.copyKey} data-autodo-wrote={wrote || undefined}>
        {item.key}
      </span>
      <span className={styles.copyValue}>{item.value}</span>
      <Button
        kind="plain"
        aria-label={`${t("action.copy")}: ${item.key}`}
        onClick={() => {
          void navigator.clipboard?.writeText(item.value).catch(() => {});
          setCopied(true);
        }}
      >
        {copied ? t("action.copied") : t("action.copy")}
      </Button>
    </div>
  );
}

/** A card, opened (BRF-012): the read, the facts, where to do it, and the actions. */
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
  const language = useContext(LanguageContext);
  const found = useAnswer(() => api.call("today.card", { params: { card: id } }), [id]);
  const detail = found.data;
  if (!detail) {
    return (
      <Opened title={found.error ? t("today.opened.gone") : t("loading")} onClose={onClose}>
        {null}
      </Opened>
    );
  }
  const { card } = detail;
  const actions = (
    <>
      <Button kind="act" onClick={() => presses.done(card)}>
        {card.done_label ?? t("today.done")}
      </Button>
      {card.can_later && <Later title={card.title} onLater={(until) => presses.later(card, until)} />}
    </>
  );
  return (
    <Opened title={card.title} onClose={onClose} actions={actions}>
      <div data-opened-card={card.id}>
        {detail.body && <Prose>{detail.body}</Prose>}
        {(detail.steps.length > 0 || detail.go || detail.copy_values.length > 0 || detail.draft) && (
          <section className={styles.where}>
            <Label>
              <mark className={styles.mark}>{t("section.where_to_do_it")}</mark>
            </Label>
            {detail.steps.length > 0 && (
              <ol className={styles.stepList}>
                {detail.steps.map((step) => (
                  <li key={step}>{step}</li>
                ))}
              </ol>
            )}
            {detail.go && (
              <a className={styles.go} href={detail.go.url} target="_blank" rel="noopener noreferrer">
                {detail.go.label ?? detail.go.url}
                <span aria-hidden="true"> →</span>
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
                </a>
              </div>
            )}
            <p className={styles.small}>{t("today.opened.never")}</p>
          </section>
        )}
        {detail.sources.length > 0 && (
          <section>
            <Label>{t("section.where_from")}</Label>
            <ul className={styles.sources}>
              {detail.sources.map((s) => (
                <li key={`${s.place}:${s.id}`}>
                  <Link to={placePath(s.place, s.id)}>{s.title}</Link>
                </li>
              ))}
            </ul>
          </section>
        )}
        {detail.facts.length > 0 && (
          <section>
            <Label>{t("section.what_i_read")}</Label>
            <dl className={styles.facts}>
              {detail.facts.map((f) => (
                <div key={f.key}>
                  <dt data-autodo-wrote={!f.word || undefined}>{factKey(t, f)}</dt>
                  <dd>{factValue(t, f, language)}</dd>
                </div>
              ))}
            </dl>
          </section>
        )}
        <div className={styles.secondary}>
          {card.can_drop && (
            <Button kind="plain" onClick={() => onDrop(card)}>
              {t("reply.not_for_me")}
            </Button>
          )}
          <Link to="/office">{t("today.opened.change")}</Link>
        </div>
      </div>
    </Opened>
  );
}
