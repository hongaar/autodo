import { type FormEvent, useState } from "react";
import { DOCS } from "../../app/docs";
import { useT } from "../../app/i18n";
import { Button } from "../../ui/Button";
import { Opened } from "../../ui/Opened";
import { useBusy } from "../../ui/useBusy";
import type { Tailscale } from "./contract";
import styles from "./Office.module.css";
import { api, Group, Row, TextButton, useFormat } from "./parts";

/** The Tailscale group (WEB-006, CAL-010, CAL-013): open from anywhere on the household's tailnet,
 * the public calendar feed with its pause switch, and the key, changed or removed from its sheet and
 * never shown back. Turning on "Open from anywhere" without a key asks for the key first. */
export function TailscaleGroup({ tailscale, onChange }: { tailscale: Tailscale; onChange: () => unknown }) {
  const t = useT();
  const f = useFormat();
  const [open, setOpen] = useState<"key" | "key_then_tailnet" | null>(null);
  const [busy, setBusy] = useState<"pause" | "tailnet" | null>(null);
  const switchPaused = async (paused: boolean) => {
    setBusy("pause");
    try {
      await api.call("office.tailscale_paused", { body: { paused } });
      await onChange();
    } finally {
      setBusy(null);
    }
  };
  const switchTailnet = async (on: boolean) => {
    setBusy("tailnet");
    try {
      await api.call("office.tailscale_tailnet", { body: { on } });
      await onChange();
    } finally {
      setBusy(null);
    }
  };
  const hasKey = tailscale.set_at !== null;
  const tailnetLine = !tailscale.tailnet
    ? t("connections.tailnet.off")
    : tailscale.tailnet_url
      ? t("connections.tailnet.on", { url: tailscale.tailnet_url })
      : tailscale.tailnet_state === "needs_you"
        ? t("connections.tailnet.down")
        : t("connections.tailnet.starting");
  return (
    <>
      <Group name={t("connections.tailscale.title")}>
        <Row
          testId="tailnet"
          title={t("connections.tailnet.title")}
          line={tailnetLine}
          state={tailscale.tailnet ? tailscale.tailnet_state : undefined}
          stateText={
            tailscale.tailnet
              ? t(`connections.${tailscale.tailnet_state}`)
              : t("connections.tailnet.off_state")
          }
          act={
            !tailscale.tailnet && (
              <Button
                kind="act"
                busy={busy === "tailnet"}
                onClick={() => (hasKey ? switchTailnet(true) : setOpen("key_then_tailnet"))}
                data-tailnet-on
              >
                {t("connections.tailnet.turn_on")}
              </Button>
            )
          }
          links={
            tailscale.tailnet && (
              <TextButton busy={busy === "tailnet"} onClick={() => switchTailnet(false)} data-tailnet-off>
                {t("connections.tailnet.turn_off")}
              </TextButton>
            )
          }
        />
        {hasKey && (tailscale.feed || tailscale.paused) && (
          <Row
            testId="tailscale"
            title={t("connections.tailscale")}
            line={
              tailscale.paused
                ? t("connections.tailscale.paused")
                : tailscale.host
                  ? t("connections.tailscale.up", { host: tailscale.host })
                  : t("connections.tailscale.line")
            }
            state={tailscale.state}
            stateText={
              tailscale.paused ? t("connections.tailscale.paused_state") : t(`connections.${tailscale.state}`)
            }
            links={
              <TextButton
                role="switch"
                aria-checked={!tailscale.paused}
                busy={busy === "pause"}
                onClick={() => switchPaused(!tailscale.paused)}
                data-tailscale-pause
              >
                {t(tailscale.paused ? "connections.tailscale.resume" : "connections.tailscale.pause")}
              </TextButton>
            }
          />
        )}
        <Row
          testId="tailscale-key"
          title={t("connections.tailscale.key")}
          line={
            tailscale.set_at
              ? t("connections.tailscale.set", { day: f.day(tailscale.set_at) })
              : t("connections.tailscale.no_key")
          }
          links={
            <TextButton onClick={() => setOpen("key")}>
              {t(hasKey ? "connections.tailscale.change_key" : "connections.tailscale.add_key")}
            </TextButton>
          }
        />
      </Group>
      {open && (
        <TailscaleSheet
          hasKey={hasKey}
          onClose={() => setOpen(null)}
          onDone={async () => {
            const then = open === "key_then_tailnet";
            setOpen(null);
            if (then) await switchTailnet(true);
            else onChange();
          }}
        />
      )}
    </>
  );
}

function TailscaleSheet({
  hasKey,
  onClose,
  onDone,
}: {
  hasKey: boolean;
  onClose: () => void;
  onDone: () => void | Promise<void>;
}) {
  const t = useT();
  const [key, setKey] = useState("");
  const [saving, whileSaving] = useBusy();
  const save = async (k: string | null) => {
    await api.call("office.tailscale_key", { body: { key: k } });
    await onDone();
  };
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (key.trim()) void whileSaving(() => save(key.trim()));
  };
  return (
    <Opened title={t("connections.tailscale.key")} onClose={onClose}>
      <form className={styles.form} data-tailscale onSubmit={submit}>
        <p>{t(hasKey ? "connections.tailscale.sheet" : "connections.tailscale.sheet_new")}</p>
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
          <Button kind="act" type="submit" busy={saving} disabled={!key.trim()}>
            {t("connections.tailscale.save")}
          </Button>
          {hasKey && <TextButton onClick={() => save(null)}>{t("connections.remove")}</TextButton>}
        </div>
        {hasKey && <p>{t("connections.tailscale.remove_line")}</p>}
      </form>
    </Opened>
  );
}
