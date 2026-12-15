import { type FormEvent, useState } from "react";
import { DOCS } from "../../app/docs";
import { useT } from "../../app/i18n";
import { Button } from "../../ui/Button";
import { Opened } from "../../ui/Opened";
import type { Tailscale } from "./contract";
import styles from "./Office.module.css";
import { api, Group, Row, TextButton, useFormat } from "./parts";

/** The Tailscale key that publishes the public calendar feed (CAL-010): shown once a key is kept,
 * changed or removed from its sheet, never shown back. Its switch pauses the feed for everyone,
 * keeping the key and every link (CAL-013). */
export function TailscaleGroup({ tailscale, onChange }: { tailscale: Tailscale; onChange: () => void }) {
  const t = useT();
  const f = useFormat();
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const switchPaused = async (paused: boolean) => {
    setBusy(true);
    try {
      await api.call("office.tailscale_paused", { body: { paused } });
      onChange();
    } finally {
      setBusy(false);
    }
  };
  return (
    <>
      <Group name={t("connections.tailscale")}>
        <Row
          testId="tailscale"
          title={t("connections.tailscale.title")}
          line={
            tailscale.paused
              ? t("connections.tailscale.paused")
              : tailscale.host
                ? t("connections.tailscale.up", { host: tailscale.host })
                : t("connections.tailscale.line")
          }
          meta={t("connections.tailscale.set", { day: f.day(tailscale.set_at) })}
          state={tailscale.state}
          stateText={
            tailscale.paused ? t("connections.tailscale.paused_state") : t(`connections.${tailscale.state}`)
          }
          links={
            <>
              <TextButton
                role="switch"
                aria-checked={!tailscale.paused}
                busy={busy}
                onClick={() => void switchPaused(!tailscale.paused)}
                data-tailscale-pause
              >
                {t(tailscale.paused ? "connections.tailscale.resume" : "connections.tailscale.pause")}
              </TextButton>
              <TextButton onClick={() => setOpen(true)}>{t("connections.change")}</TextButton>
            </>
          }
        />
      </Group>
      {open && (
        <TailscaleSheet
          onClose={() => setOpen(false)}
          onDone={() => {
            setOpen(false);
            onChange();
          }}
        />
      )}
    </>
  );
}

function TailscaleSheet({ onClose, onDone }: { onClose: () => void; onDone: () => void }) {
  const t = useT();
  const [key, setKey] = useState("");
  const save = async (k: string | null) => {
    await api.call("office.tailscale_key", { body: { key: k } });
    onDone();
  };
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (key.trim()) void save(key.trim());
  };
  return (
    <Opened title={t("connections.tailscale.title")} onClose={onClose}>
      <form className={styles.form} data-tailscale onSubmit={submit}>
        <p>{t("connections.tailscale.sheet")}</p>
        <label>
          {t("connections.tailscale.new_key")}
          <input
            className={styles.field}
            name="key"
            type="password"
            autoComplete="new-password"
            value={key}
            onChange={(e) => setKey(e.target.value)}
            data-tailscale-key-input
          />
        </label>
        <a className={styles.pageLink} href={DOCS.tailscaleKey} target="_blank" rel="noopener noreferrer">
          {t("connections.tailscale.how")}
        </a>
        <div className={styles.links}>
          <Button kind="act" type="submit" disabled={!key.trim()}>
            {t("connections.tailscale.save")}
          </Button>
          <TextButton onClick={() => void save(null)}>{t("connections.remove")}</TextButton>
        </div>
        <p>{t("connections.tailscale.remove_line")}</p>
      </form>
    </Opened>
  );
}
