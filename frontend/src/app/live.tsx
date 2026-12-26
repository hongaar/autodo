/**
 * Live updates (API-008, UIX-032): one event stream per tab says which views went stale, and the screens on show
 * fetch them again quietly. An event holds topic names only; the data comes through the normal API.
 */

import { createContext, type ReactNode, useContext, useEffect, useRef } from "react";
import { forgetAnswers, mocked, OPEN_PAGES, TAB } from "./api";

export type Topic = "today" | "mail" | "papers" | "money" | "office" | "calendar" | "settings" | "shell";

type Heard = (topics: readonly Topic[] | "all") => void;

const listeners = new Set<Heard>();

/** Seconds before the stream is opened again after the server closed it for good (a 401, a restart). */
const RETRY_MS = 5000;

/** Keeps the tab's stream open while the app is not mocked and not on an open page (setup, login). */
export function LiveProvider({ children }: { children: ReactNode }) {
  useEffect(() => {
    if (mocked() || typeof EventSource === "undefined" || OPEN_PAGES.test(window.location.pathname)) return;
    let source: EventSource | undefined;
    let retry: ReturnType<typeof setTimeout> | undefined;
    let broken = false;
    const tell = (topics: readonly Topic[] | "all") => {
      forgetAnswers();
      for (const heard of [...listeners]) heard(topics);
    };
    const open = () => {
      source = new EventSource(`/api/shell/events?tab=${encodeURIComponent(TAB)}`);
      source.onopen = () => {
        // Events may have gone by while the stream was away: fetch everything on show once (UIX-032.c).
        if (broken) tell("all");
        broken = false;
      };
      source.addEventListener("stale", (event) => {
        const data = JSON.parse((event as MessageEvent<string>).data) as { topics?: Topic[] };
        tell(data.topics ?? []);
      });
      source.onerror = () => {
        broken = true;
        // The browser tries again by itself unless the server refused the stream; then wait and open it anew.
        if (source?.readyState === EventSource.CLOSED) retry = setTimeout(open, RETRY_MS);
      };
    };
    open();
    return () => {
      clearTimeout(retry);
      source?.close();
    };
  }, []);
  return <>{children}</>;
}

/** The topic of the screen on show: what makes its answers stale. Outside a screen nothing does. */
export const ScreenTopic = createContext<Topic | undefined>(undefined);

/** Run `stale` when `topic` is announced, or after the stream came back from a break. */
export function useStale(topic: Topic | undefined, stale: () => void): void {
  const latest = useRef(stale);
  latest.current = stale;
  useEffect(() => {
    if (!topic) return;
    const heard: Heard = (topics) => {
      if (topics === "all" || topics.includes(topic)) latest.current();
    };
    listeners.add(heard);
    return () => {
      listeners.delete(heard);
    };
  }, [topic]);
}

/** The screen's topic, for `useAnswer`. */
export function useScreenTopic(): Topic | undefined {
  return useContext(ScreenTopic);
}
