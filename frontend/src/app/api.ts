/**
 * The API client (design D3, D4). Each screen makes its own typed client from its generated contract:
 *
 *   import { endpoints, type Endpoints } from "./contract";
 *   const api = client<Endpoints>(endpoints);
 *   const list = await api.call("mail.list", { query: { area } });
 *
 * With mocks on (`VITE_MOCK=1`, and in component tests) the answers come from the screens' `mock.ts`
 * files, built from the synthetic world, instead of the instance.
 */

import { mockFor } from "./mocks";

export interface EndpointShape {
  params: Record<string, string | number> | undefined;
  query: object | undefined;
  body: object | undefined;
  answer: unknown;
}

export type EndpointTable<E> = { [K in keyof E]: { readonly method: string; readonly path: string } };

export type Args<T extends EndpointShape> = (T["params"] extends undefined
  ? { params?: undefined }
  : { params: T["params"] }) &
  (T["body"] extends undefined ? { body?: undefined } : { body: T["body"] }) & {
    query?: T["query"];
    /** A file sent as the body itself, with its own type (adding a paper). */
    file?: Blob;
  };

/** An error answer: a stable code, and a code per refused field (API-003). */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    readonly fields: Record<string, string> = {},
    /** Numbers and keys that say why, for the screen to write its sentence (SET-012). */
    readonly detail: unknown = null,
  ) {
    super(code);
  }
}

/** Pages that are shown before anyone is logged in (CFG-020, CFG-021): a 401 there is their own answer. */
/** This tab, so the stream does not echo the tab's own changes back to it (API-009.c). */
export const TAB: string =
  typeof crypto !== "undefined" && "randomUUID" in crypto
    ? crypto.randomUUID()
    : Math.random().toString(36).slice(2);

export const OPEN_PAGES = /^\/(setup|login|recovery|tls)\/?$/;

let mocking = import.meta.env.VITE_MOCK === "1";

/** Answer from the mocks instead of the instance; component tests turn this on. */
export function useMocks(on: boolean): void {
  mocking = on;
}

/** Whether answers come from the mocks (component tests, the gallery and the preview). */
export function mocked(): boolean {
  return mocking;
}

export function fillPath(path: string, params: Record<string, string | number> | undefined): string {
  return path.replace(/\{(\w+)\}/g, (_, name: string) => encodeURIComponent(String(params?.[name] ?? "")));
}

function search(query: object | undefined): string {
  if (!query) return "";
  const found = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) {
    if (value !== undefined && value !== null) found.set(key, String(value));
  }
  const text = found.toString();
  return text ? `?${text}` : "";
}

async function request(method: string, url: string, body: object | undefined, file?: Blob): Promise<unknown> {
  const headers: Record<string, string> = file
    ? { "Content-Type": file.type || "application/octet-stream" }
    : body === undefined
      ? { Accept: "application/json" }
      : { "Content-Type": "application/json" };
  if (method !== "GET") headers["X-Autodo-Tab"] = TAB;
  const response = await fetch(`/api${url}`, {
    method,
    credentials: "same-origin",
    headers,
    body: file ?? (body === undefined ? undefined : JSON.stringify(body)),
  });
  if (response.status === 401 && !OPEN_PAGES.test(window.location.pathname)) {
    const here = window.location.pathname + window.location.search;
    window.location.assign(`/login?next=${encodeURIComponent(here)}`);
  }
  const data: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const error = (
      data as { error?: { code?: string; fields?: Record<string, string>; detail?: unknown } } | null
    )?.error;
    throw new ApiError(response.status, error?.code ?? "failed", error?.fields ?? {}, error?.detail ?? null);
  }
  return data;
}

async function mockAnswer(name: string, args: unknown): Promise<unknown> {
  const handler = mockFor(name);
  if (!handler) throw new ApiError(404, "not_found");
  return structuredClone(await handler(args as never));
}

/** An answer on its way, with what the same question was answered last, if nothing has changed since. */
export type Asked<T> = Promise<T> & { readonly known?: T };

/**
 * The last answers, by address, so a page you come back to is there at once (UIX-035). They live in this tab's memory
 * only, and go as soon as something may have changed: at any change made here, and at any announced (`live.tsx`).
 */
const answers = new Map<string, unknown>();
const KEPT = 60;
let changes = 0;

export function forgetAnswers(): void {
  changes += 1;
  answers.clear();
}

function keep(url: string, answer: unknown): void {
  answers.delete(url);
  answers.set(url, answer);
  const oldest = answers.keys().next();
  if (answers.size > KEPT && !oldest.done) answers.delete(oldest.value);
}

/** Ask, and remember. An answer that was on its way while something changed is not kept. */
async function ask(method: string, url: string, body: object | undefined, file?: Blob): Promise<unknown> {
  if (method === "GET") {
    const since = changes;
    const answer = await request(method, url, body, file);
    if (since === changes) keep(url, answer);
    return answer;
  }
  try {
    return await request(method, url, body, file);
  } finally {
    forgetAnswers();
  }
}

export function client<E extends { [K in keyof E]: EndpointShape }>(table: EndpointTable<E>) {
  return {
    call<K extends keyof E & string>(name: K, args: Args<E[K]> = {} as Args<E[K]>): Asked<E[K]["answer"]> {
      const { method, path } = table[name];
      if (mocking) return mockAnswer(name, args);
      const { params, query, body, file } = args as {
        params?: Record<string, string | number>;
        query?: object;
        body?: object;
        file?: Blob;
      };
      const url = fillPath(path, params) + search(query);
      const known = method === "GET" ? answers.get(url) : undefined;
      return Object.assign(ask(method, url, body, file), { known });
    },
  };
}
