import { type FormEvent, useState } from "react";
import { ApiError } from "../../app/api";
import { useT } from "../../app/i18n";
import { useAnswer } from "../../app/useAnswer";
import { Button } from "../../ui/Button";
import { Opened } from "../../ui/Opened";
import { FilterRow } from "../../ui/Pill";
import type { NewMailbox, NewModel, Preset } from "./contract";
import styles from "./Office.module.css";
import { api, Group, Row, SectionHead, TextButton, useFormat } from "./parts";

type Adding = "mailbox" | "model" | null;

/** Connections (CFG-011): each row a state word and at most one act button; adding opens from a button. */
export function Connections({ onChange }: { onChange: () => void }) {
  const t = useT();
  const f = useFormat();
  const answer = useAnswer(() => api.call("office.connections"), []);
  const [busy, setBusy] = useState<Set<string>>(new Set());
  const [adding, setAdding] = useState<Adding>(null);
  const [made, setMade] = useState(false);
  const run = async (id: string, work: () => Promise<unknown>) => {
    setBusy((b) => new Set(b).add(id));
    try {
      await work();
    } finally {
      setBusy((b) => {
        const next = new Set(b);
        next.delete(id);
        return next;
      });
      answer.reload();
      onChange();
    }
  };
  const c = answer.data;
  const stateWord = (state: "fine" | "needs_you") => t(`connections.${state}`);
  return (
    <>
      <SectionHead title={t("office.section.connections")} intro={t("connections.intro")} load={answer} />
      {c && (
        <>
          <Group name={t("connections.mailboxes")}>
            {c.mailboxes.map((m) => (
              <Row
                key={m.id}
                testId={m.id}
                title={m.name}
                meta={
                  m.last_read
                    ? t("connections.last_read", { when: f.day(m.last_read) })
                    : t("connections.never_read")
                }
                state={m.state}
                stateText={busy.has(m.id) ? t("connections.working") : stateWord(m.state)}
                act={
                  m.action === "sign_in" && (
                    <Button
                      kind="act"
                      onClick={() =>
                        run(m.id, () => api.call("office.check", { params: { connection: m.id } }))
                      }
                    >
                      {t("connections.sign_in")}
                    </Button>
                  )
                }
                links={
                  <TextButton
                    onClick={() =>
                      run(m.id, () => api.call("office.remove", { params: { connection: m.id } }))
                    }
                  >
                    {t("connections.remove")}
                  </TextButton>
                }
              />
            ))}
          </Group>
          <Button kind="open" onClick={() => setAdding("mailbox")}>
            {t("connections.add_mailbox")}
          </Button>
          <Group name={t("connections.bank")}>
            {c.banks.map((b) => (
              <Row
                key={b.id}
                testId={b.id}
                title={t("connections.bank.name", { last4: b.last4 })}
                line={t("connections.bank.line")}
                meta={
                  b.last_statement
                    ? t("connections.bank.last", { day: f.day(b.last_statement) })
                    : t("connections.bank.none")
                }
                state="fine"
                stateText={stateWord("fine")}
              />
            ))}
          </Group>
          <Group name={t("connections.models")}>
            {c.models.map((m) => (
              <Row
                key={m.id}
                testId={m.id}
                title={m.name}
                line={t(m.here ? "connections.model.here" : "connections.model.online")}
                meta={
                  m.enabled
                    ? t("connections.model.used", { count: m.used_this_month })
                    : t("connections.model.off")
                }
                state={m.state}
                stateText={stateWord(m.state)}
                links={
                  <>
                    <TextButton
                      onClick={() =>
                        run(m.id, () =>
                          api.call("office.enable", {
                            params: { connection: m.id },
                            body: { on: !m.enabled },
                          }),
                        )
                      }
                    >
                      {t(m.enabled ? "connections.model.switch_off" : "connections.model.switch_on")}
                    </TextButton>
                    <TextButton
                      onClick={() =>
                        run(m.id, () => api.call("office.remove", { params: { connection: m.id } }))
                      }
                    >
                      {t("connections.remove")}
                    </TextButton>
                  </>
                }
              />
            ))}
          </Group>
          <Button kind="open" onClick={() => setAdding("model")}>
            {t("connections.add_model")}
          </Button>
          <Group name={t("connections.storage")}>
            <Row
              testId="storage"
              title={
                c.storage.cloud
                  ? t("connections.storage.cloud", { cloud: c.storage.cloud })
                  : t("connections.storage.here")
              }
              meta={
                made
                  ? t("connections.storage.backup", { when: t("did.today") })
                  : c.storage.backup_at
                    ? t("connections.storage.backup", {
                        when: `${f.day(c.storage.backup_at)} ${f.time(c.storage.backup_at)}`,
                      })
                    : t("connections.storage.no_backup")
              }
              state={c.storage.state}
              stateText={busy.has("storage") ? t("connections.working") : stateWord(c.storage.state)}
              stamp={made ? "made" : undefined}
              act={
                c.storage.action === "make_backup" &&
                !made && (
                  <Button
                    kind="act"
                    onClick={() =>
                      run("storage", async () => {
                        await api.call("office.backup");
                        setMade(true);
                      })
                    }
                  >
                    {t("connections.make_backup")}
                  </Button>
                )
              }
            />
          </Group>
          <p className={styles.foot}>{t("connections.foot")}</p>
        </>
      )}
      {adding && (
        <Add
          what={adding}
          onClose={() => setAdding(null)}
          onAdded={() => {
            setAdding(null);
            answer.reload();
            onChange();
          }}
        />
      )}
    </>
  );
}

function Add({
  what,
  onClose,
  onAdded,
}: {
  what: "mailbox" | "model";
  onClose: () => void;
  onAdded: () => void;
}) {
  const t = useT();
  const presets = useAnswer(() => api.call("office.presets"), []);
  const [preset, setPreset] = useState<Preset | null>(null);
  const [values, setValues] = useState<Record<string, string>>({});
  const [refused, setRefused] = useState(false);
  const list = what === "mailbox" ? presets.data?.mailboxes : presets.data?.models;
  const pick = (id: string) => {
    const found = list?.find((p) => p.id === id) ?? null;
    setPreset(found);
    setValues((v) => ({ ...v, host: found?.host ?? "", port: String(found?.port ?? "") }));
  };
  const field = (name: string, label: string, type = "text") => (
    <label>
      {label}
      <input
        className={styles.field}
        name={name}
        type={type}
        autoComplete={type === "password" ? "new-password" : "off"}
        value={values[name] ?? ""}
        onChange={(e) => setValues((v) => ({ ...v, [name]: e.target.value }))}
      />
    </label>
  );
  const save = async (event: FormEvent) => {
    event.preventDefault();
    if (!preset) return;
    try {
      if (what === "mailbox") {
        const body: NewMailbox = {
          name: values.username ?? "",
          host: values.host ?? "",
          port: Number(values.port || preset.port || 993),
          security: preset.security === "starttls" ? "starttls" : "tls",
          username: values.username ?? "",
          password: values.password ?? "",
          preset: preset.id === "proton-bridge" || preset.id === "gmail" ? preset.id : "other",
        };
        await api.call("office.add_mailbox", { body });
      } else {
        const body: NewModel = {
          name: values.name ?? "",
          kind: preset.kind,
          base_url: values.host ?? "",
          model: values.model ?? "",
          model_class: preset.model_class === "local" ? "local" : "cloud_large",
          api_key: values.key ?? "",
        };
        await api.call("office.add_model", { body });
      }
      onAdded();
    } catch (error) {
      if (error instanceof ApiError) setRefused(true);
      else throw error;
    }
  };
  const title = t(what === "mailbox" ? "connections.add_mailbox" : "connections.add_model");
  const presetName = (id: string) =>
    t(what === "model" && id === "other" ? "add.preset.model.other" : `add.preset.${id}`);
  return (
    <Opened title={title} onClose={onClose}>
      <form className={styles.form} onSubmit={save} data-add={what}>
        {list && (
          <FilterRow<string>
            label={t("add.preset")}
            value={preset?.id ?? null}
            onChange={pick}
            choices={list.map((p) => ({ value: p.id, label: presetName(p.id) }))}
          />
        )}
        {preset && what === "mailbox" && (
          <>
            {field("username", t("add.username"))}
            {field("password", t("add.password"), "password")}
            {field("host", t("add.host"))}
            {field("port", t("add.port"))}
          </>
        )}
        {preset && what === "model" && (
          <>
            {field("name", t("add.name"))}
            {field("model", t("add.model"))}
            {preset.model_class !== "local" && field("key", t("add.key"), "password")}
            <details>
              <summary>{t("add.advanced")}</summary>
              {field("host", t("add.address"))}
            </details>
          </>
        )}
        {refused && <p role="alert">{t("add.refused")}</p>}
        {preset && (
          <Button type="submit" kind="act">
            {t(what === "mailbox" ? "add.save_mailbox" : "add.save_model")}
          </Button>
        )}
      </form>
    </Opened>
  );
}
