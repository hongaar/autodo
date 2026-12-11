import { useCallback, useEffect, useState } from "react";
import { useT } from "../../app/i18n";
import { useShell } from "../../app/shell-state";
import type { Setting } from "./contract";
import { api, refusalLine, type Value } from "./model";

export interface Store {
  settings: Setting[] | undefined;
  failed: boolean;
  byKey: (key: string) => Setting | undefined;
  /** Store a value; resolves with the refusal line, or `null` when it was stored. */
  set: (key: string, value: Value) => Promise<string | null>;
  reset: (key: string) => Promise<void>;
  reload: () => void;
}

/** The settings of the store, as every view shows them: one change shows everywhere (CFG-017.c). */
export function useSettings(): Store {
  const t = useT();
  const { relook } = useShell();
  const [settings, setSettings] = useState<Setting[]>();
  const [failed, setFailed] = useState(false);
  const [round, setRound] = useState(0);
  useEffect(() => {
    let live = true;
    api
      .call("settings.list")
      .then((found) => {
        if (!live) return;
        setSettings(found.settings);
        // A text saved in Edit as text can change several at once (UIX-030).
        if (round > 0) for (const s of found.settings) relook(s.key, s.value);
        setFailed(false);
      })
      .catch(() => live && setFailed(true));
    return () => {
      live = false;
    };
  }, [round, relook]);
  const replace = (next: Setting) => {
    setSettings((all) => all?.map((s) => (s.key === next.key ? next : s)));
    relook(next.key, next.value);
  };
  const byKey = useCallback((key: string) => settings?.find((s) => s.key === key), [settings]);
  const set = async (key: string, value: Value) => {
    try {
      replace(await api.call("settings.set", { params: { key }, body: { value } }));
      return null;
    } catch (error) {
      const setting = settings?.find((s) => s.key === key);
      return setting ? refusalLine(t, setting, error) : t("settings.refused.failed");
    }
  };
  const reset = async (key: string) => {
    replace(await api.call("settings.reset", { params: { key } }));
  };
  return { settings, failed, byKey, set, reset, reload: () => setRound((n) => n + 1) };
}
