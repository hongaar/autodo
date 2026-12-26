import { useEffect, useState } from "react";
import type { Update } from "./contract";
import { api } from "./parts";

/** The launcher's link (LCH-025). It carries nothing: the launcher asks, and picks the version itself. */
export const UPDATE_LINK = "autodo://update";
/** How often the page looks whether autodo is back. */
const LOOK_MS = 3000;

/**
 * Updating on the computer autodo runs on (REL-025): `start` opens the launcher's link, and from then on the page looks
 * whether another version runs, until `stop`. After the restart the session is gone, so the look itself brings the
 * login (the API client's answer to a 401).
 */
export function useLauncher(): { waiting: boolean; start: () => void; stop: () => void } {
  const [waiting, setWaiting] = useState(false);
  useEffect(() => {
    if (!waiting) return;
    let running: string | undefined;
    const look = async () => {
      try {
        const { version } = await api.call("office.installation");
        if (running !== undefined && version.running !== running) window.location.reload();
        running = version.running;
      } catch {
        // It is away for the update; look again.
      }
    };
    void look();
    const timer = window.setInterval(() => void look(), LOOK_MS);
    return () => window.clearInterval(timer);
  }, [waiting]);
  return {
    waiting,
    start: () => {
      window.location.assign(UPDATE_LINK);
      setWaiting(true);
    },
    stop: () => setWaiting(false),
  };
}

/** `Update tonight`, or not after all (REL-026). */
export async function updateTonight(on: boolean): Promise<void> {
  await api.call("office.update", { body: { on } });
}

export type { Update };
