import { useId, useState } from "react";
import { useSearchParams } from "react-router";
import { useT } from "../../app/i18n";
import { Button, OpenLink } from "../../ui/Button";
import { Press } from "../../ui/Press";
import { Label } from "../../ui/Type";
import { Control } from "./Control";
import type { Setting } from "./contract";
import { groupName, settingHelp, settingName, shown } from "./model";
import styles from "./settings.module.css";
import type { Store } from "./useSettings";

function Row({ setting, store }: { setting: Setting; store: Store }) {
  const t = useT();
  const [refusal, setRefusal] = useState<string | null>(null);
  const help = useId();
  const name = settingName(t, setting);
  return (
    <li className={styles.row} data-row={setting.key}>
      <div className={styles.about}>
        <span className={styles.name}>{name}</span>
        <span id={help} className={styles.help}>
          {settingHelp(t, setting)}
          {setting.restart && <> {t("settings.restart")}.</>}
        </span>
        <code className={styles.key}>{setting.key}</code>
      </div>
      <div className={styles.control}>
        <Control
          setting={setting}
          label={name}
          describedBy={help}
          onSet={(value) => store.set(setting.key, value)}
          onRefusal={setRefusal}
        />
        {refusal && (
          <p className={styles.refusal} role="alert" data-refusal>
            {refusal}
          </p>
        )}
        {setting.changed && (
          <p className={styles.changed} data-changed>
            {t("settings.changed")} ·{" "}
            <Press
              className={styles.link}
              aria-label={t("settings.reset_named", { name })}
              title={t("settings.came_as", { value: shown(t, setting, setting.default) })}
              onClick={() => {
                setRefusal(null);
                return store.reset(setting.key);
              }}
            >
              {t("settings.reset")}
            </Press>
          </p>
        )}
      </div>
    </li>
  );
}

/** All settings: one table, grouped, searchable, with "Changed only" and reset (CFG-017, CFG-019). */
export function All({ store }: { store: Store }) {
  const t = useT();
  const [params, setParams] = useSearchParams();
  const [q, setQ] = useState("");
  const [changedOnly, setChangedOnly] = useState(false);
  const all = store.settings ?? [];
  const only = params.get("only")?.split(",").filter(Boolean) ?? null;
  const pool = only ? all.filter((s) => only.includes(s.key)) : all;
  const changed = pool.filter((s) => s.changed);
  const words = q.trim().toLowerCase();
  const rows = pool.filter(
    (s) =>
      (!changedOnly || s.changed) &&
      (!words || `${settingName(t, s)} ${settingHelp(t, s)} ${s.key}`.toLowerCase().includes(words)),
  );
  const groups = [...new Set(rows.map((s) => s.group))];
  const count =
    rows.length !== pool.length
      ? t("settings.count.some", { count: rows.length, total: pool.length })
      : changed.length
        ? t("settings.count.changed", { count: changed.length, total: pool.length })
        : t("settings.count.all", { count: pool.length });
  return (
    <div className={styles.all}>
      {only && (
        <p className={styles.filtered} data-filtered>
          {t("settings.filtered")}{" "}
          <Button kind="plain" onClick={() => setParams({})}>
            {t("settings.show_all")}
          </Button>
        </p>
      )}
      <div className={styles.tools}>
        <input
          type="search"
          className={styles.search}
          placeholder={t("settings.search")}
          aria-label={t("settings.search")}
          value={q}
          onChange={(event) => setQ(event.target.value)}
        />
        <button
          type="button"
          className={`${styles.toggle} ${changedOnly ? styles.on : ""}`}
          aria-pressed={changedOnly}
          onClick={() => setChangedOnly(!changedOnly)}
        >
          {t("settings.changed_only", { count: changed.length })}
        </button>
        <OpenLink to="/settings/text">{t("settings.edit_text")}</OpenLink>
      </div>
      <p className={styles.count} aria-live="polite" data-count>
        {count}
      </p>
      {rows.length === 0 && (
        <p className={styles.empty}>
          {changedOnly && !words ? t("settings.nothing_changed") : t("settings.no_rows")}
        </p>
      )}
      {groups.map((group) => (
        <section key={group} className={styles.group} aria-label={groupName(t, group)}>
          <Label>{groupName(t, group)}</Label>
          <ul className={styles.rows}>
            {rows
              .filter((s) => s.group === group)
              .map((s) => (
                <Row key={s.key} setting={s} store={store} />
              ))}
          </ul>
        </section>
      ))}
    </div>
  );
}
