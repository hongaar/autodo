import { useEffect, useId, useRef, useState } from "react";
import { ApiError } from "../../app/api";
import { useT } from "../../app/i18n";
import { Button, OpenLink } from "../../ui/Button";
import { Waiting } from "../../ui/Waiting";
import type { Checked, Problem } from "./contract";
import { api, commentsIn, problemLine } from "./model";
import styles from "./settings.module.css";
import type { Store } from "./useSettings";

/** Edit as text: the store as `key = value` lines, checked while typing, saved all at once (CFG-018). */
export function AsText({ store }: { store: Store }) {
  const t = useT();
  const [base, setBase] = useState<{ text: string; revision: number }>();
  const [text, setText] = useState("");
  const [checked, setChecked] = useState<Checked>({ problems: [], changes: 0 });
  const [saved, setSaved] = useState<number | null>(null);
  const [stale, setStale] = useState(false);
  const gutter = useRef<HTMLDivElement>(null);
  const box = useId();

  const load = () => {
    void api.call("settings.text").then((found) => {
      const shown = { ...found, text: commentsIn(t, found.text) };
      setBase(shown);
      setText(shown.text);
      setChecked({ problems: [], changes: 0 });
      setStale(false);
    });
  };
  useEffect(load, []);

  useEffect(() => {
    if (base === undefined) return;
    let live = true;
    const timer = setTimeout(() => {
      void api.call("settings.check", { body: { text } }).then((found) => live && setChecked(found));
    }, 150);
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [text, base]);

  const problems = checked.problems;
  const wrong = new Set(problems.map((p: Problem) => p.line));
  const ready = problems.length === 0 && checked.changes > 0 && !stale;
  const lines = text.split("\n");

  const save = async () => {
    if (!ready || base === undefined) return;
    try {
      const done = await api.call("settings.save", { body: { text, revision: base.revision } });
      setSaved(done.changes);
      store.reload();
      load();
    } catch (error) {
      if (error instanceof ApiError && error.code === "stale") setStale(true);
      else if (error instanceof ApiError && error.status === 422) {
        const detail = error.detail as { problems?: Problem[] } | null;
        setChecked({ problems: detail?.problems ?? [], changes: 0 });
      }
    }
  };

  if (base === undefined) return <Waiting line={t("settings.loading")} />;
  return (
    <div className={styles.text}>
      <div className={styles.tools}>
        <OpenLink to="/settings/all">{t("settings.back_to_table")}</OpenLink>
      </div>
      <div className={styles.editor}>
        <div className={styles.gutter} ref={gutter} aria-hidden="true" data-gutter>
          {lines.map((_, i) => (
            <span
              key={i}
              className={wrong.has(i + 1) ? styles.wrongLine : undefined}
              data-line={i + 1}
              data-wrong={wrong.has(i + 1) || undefined}
            >
              {i + 1}
            </span>
          ))}
        </div>
        <textarea
          className={styles.area}
          aria-label={t("settings.text.label")}
          aria-describedby={problems.length ? box : undefined}
          aria-invalid={problems.length > 0}
          spellCheck={false}
          rows={lines.length + 1}
          value={text}
          onScroll={(event) => {
            if (gutter.current) gutter.current.scrollTop = event.currentTarget.scrollTop;
          }}
          onChange={(event) => {
            setText(event.target.value);
            setSaved(null);
          }}
        />
      </div>
      {problems.length > 0 && (
        <div id={box} className={styles.errors} role="alert" data-errors>
          <p>{t("settings.text.wrong", { count: problems.length })}</p>
          <ul>
            {problems.map((p) => (
              <li key={p.line}>
                <strong>{t("settings.text.line", { line: p.line })}</strong> {problemLine(t, p)}
              </li>
            ))}
          </ul>
        </div>
      )}
      {stale && (
        <p className={styles.refusal} role="alert">
          {t("settings.text.stale")}{" "}
          <Button kind="plain" onClick={load}>
            {t("settings.text.discard")}
          </Button>
        </p>
      )}
      <p className={styles.status} aria-live="polite" data-status>
        {saved !== null && text === base.text
          ? t("settings.text.saved", { count: saved })
          : ready
            ? t("settings.text.ready", { count: checked.changes })
            : problems.length === 0 && !stale
              ? t("settings.text.clean")
              : ""}
      </p>
      <div className={styles.actions}>
        <Button disabled={!ready} aria-disabled={!ready} onClick={() => void save()}>
          {t("action.save")}
        </Button>
        {text !== base.text && (
          <Button kind="plain" onClick={load}>
            {t("settings.text.discard")}
          </Button>
        )}
      </div>
    </div>
  );
}
