import { ApiError } from "../../app/api";
import type { Mocks } from "../../app/mocks";
import { world } from "../../world";
import type { Endpoints, PasskeyPossible, Setup, State } from "./contract";

type Question = State["questions"][number];

/** A synthetic certificate fingerprint, as Proton Mail Bridge's own would show. */
const FINGERPRINT = "SHA256:" + "AB:".repeat(31) + "CD";

const QUESTIONS: Question[] = ["you", "mail", "ai", "backup", "papers", "trust", "updates"];

/** A fresh instance as First run sees it, set up by Alex of the synthetic world. */
function freshState() {
  return {
    answers: new Map<Question, "answered" | "skipped">(),
    name: null as string | null,
    language: "en" as State["language"],
    mailbox: null as State["mailbox"],
    model: null as State["model"],
    modelReachable: false,
    backup: null as State["backup"],
    pending: false,
    papers: "nowhere" as State["papers"],
    papersFolder: null as string | null,
    trust: "when_sure" as State["trust"],
    updates: null as boolean | null,
    reported: false,
    connects: 0,
    report: { started: false, polls: 0 },
    passkey: { possible: true, any: true, elsewhere: false } as PasskeyPossible,
    setup: {
      step: "token" as Setup["step"],
      existing: false,
      computer: "",
      language: "en" as const,
      user: "",
    },
  };
}

let state = freshState();

export function resetFirstRunMock(): void {
  state = freshState();
}

/** Answer as a page opened where passkeys stand: by IP address, at an address with none, or where some are (CFG-021). */
export function passkeysAt(found: PasskeyPossible): void {
  state.passkey = found;
}

/** Answer as an instance where a model is reachable, so the AI question is not asked (CFG-025.b). */
export function withReachableModel(): void {
  state.modelReachable = true;
}

/** Answer as an instance set up in `language` (CFG-020.e). */
export function inLanguage(language: State["language"]): void {
  state.language = language;
}

/** Answer as if the launcher mounted a folder at `/papers` (ARC-014). */
export function withPapersFolder(path: string): void {
  state.papersFolder = path;
}

/** How often a mailbox was connected, so a test sees that nothing was connected twice. */
export function mailboxConnects(): number {
  return state.connects;
}

function questions(): Question[] {
  return QUESTIONS.filter((q) => q !== "ai" || state.answers.has("ai") || !state.modelReachable);
}

function next(): State["next"] {
  if (state.reported) return "report";
  if (state.answers.size === 0) return "hello";
  return questions().find((q) => !state.answers.has(q)) ?? "report";
}

function mark(question: Question, how: "answered" | "skipped") {
  state.answers.set(question, how);
}

const ok = { ok: true } as const;
const mails = world.mail.length;

export const mock: Mocks<Endpoints> = {
  "firstrun.state": () => {
    if (state.pending) {
      state.pending = false;
      state.backup = { driver: "google_drive", label: "Google Drive", account: world.user.email };
      mark("backup", "answered");
    }
    return {
      for_you: !state.reported,
      done: state.reported,
      questions: questions(),
      answered: [...state.answers].filter(([, h]) => h === "answered").map(([q]) => q),
      skipped: [...state.answers].filter(([, h]) => h === "skipped").map(([q]) => q),
      next: next(),
      name: state.name,
      language: state.language,
      mailbox: state.mailbox,
      model: state.model,
      model_reachable: state.modelReachable,
      backup: state.backup,
      backup_pending: state.pending ? { url: "https://www.google.com/device", code: "ABCD-EFGH" } : null,
      drivers: [
        { id: "google_drive", label: "Google Drive" },
        { id: "proton_drive", label: "Proton Drive" },
      ],
      papers: state.papers,
      papers_folder: state.papersFolder,
      trust: state.trust,
      updates: state.updates,
      updates_host: "autodo.now",
    };
  },
  "firstrun.you": ({ body }) => {
    if (!body.name.trim()) throw new ApiError(422, "invalid", { name: "missing" });
    state.name = body.name.trim();
    mark("you", "answered");
    return ok;
  },
  "firstrun.presets": () => ({
    presets: [
      { key: "gmail", host: "imap.gmail.com", port: 993 },
      { key: "proton-bridge", host: "", port: 1143 },
      { key: "other", host: "", port: 993 },
    ],
  }),
  "firstrun.mail": ({ body }) => {
    if (state.mailbox) throw new ApiError(409, "conflict");
    state.connects += 1;
    if (body.preset === "proton-bridge") {
      // Proton Mail Bridge makes its own certificate: it waits to be trusted (CFG-024.c).
      state.mailbox = { address: body.address, connected: false, certificate: FINGERPRINT };
      throw new ApiError(422, "invalid", { password: "certificate_not_trusted" });
    }
    state.mailbox = { address: body.address, connected: true, certificate: null };
    mark("mail", "answered");
    return ok;
  },
  "firstrun.mail_certificate": ({ body }) => {
    if (!state.mailbox?.certificate) throw new ApiError(409, "conflict");
    if (body.fingerprint !== state.mailbox.certificate) throw new ApiError(409, "conflict");
    state.mailbox = { ...state.mailbox, connected: true, certificate: null };
    mark("mail", "answered");
    return ok;
  },
  "firstrun.runtime": () => ({
    url: "http://host.docker.internal:11434/v1",
    label: "LM Studio",
    service: "lm_studio",
  }),
  "firstrun.model": ({ body }) => {
    state.model = { name: body.model ?? "", connected: true };
    mark("ai", "answered");
    return ok;
  },
  "firstrun.backup": () => {
    state.pending = true;
    return ok;
  },
  "firstrun.papers": ({ body }) => {
    if (body.copy_to !== "nowhere" && !body.confirm)
      throw new ApiError(422, "invalid", { answer: "confirm" });
    if (body.copy_to === "drive" && !state.backup) throw new ApiError(422, "invalid", { answer: "no_drive" });
    if (body.copy_to === "this_computer" && !state.papersFolder) {
      throw new ApiError(422, "invalid", { answer: "no_folder" });
    }
    state.papers = body.copy_to;
    mark("papers", "answered");
    return ok;
  },
  "firstrun.trust": ({ body }) => {
    state.trust = body.trust;
    mark("trust", "answered");
    return ok;
  },
  "firstrun.updates": ({ body }) => {
    state.updates = body.check;
    mark("updates", "answered");
    return ok;
  },
  "firstrun.skip": ({ params }) => {
    mark(params.question as Question, "skipped");
    return ok;
  },
  "firstrun.start_report": () => {
    state.reported = true;
    state.report.started = Boolean(state.mailbox);
    return ok;
  },
  "firstrun.report": () => {
    const has = Boolean(state.mailbox);
    return {
      started: state.report.started,
      finished: state.report.started,
      mailbox: has,
      read: has ? mails : 0,
      filed: has ? world.papers.length : 0,
      put_away: has ? mails - 3 : 0,
      need_you: has ? 3 : 0,
      weather: has ? "mostly_clear" : "fog",
    };
  },
  "firstrun.login": ({ body }) => {
    if (body.password !== "synthetic-password") throw new ApiError(401, "wrong_login");
    return { to: body.next || "/" };
  },
  "firstrun.recover": () => ok,
  "firstrun.passkey_possible": () => ({ ...state.passkey }),
  "firstrun.passkey_options": () => ({
    options: { challenge: "c3ludGhldGlj", rpId: "localhost", userVerification: "required" },
  }),
  "firstrun.passkey": ({ body }) => {
    if (!body.prf) throw new ApiError(401, "wrong_login");
    return { to: body.next || "/" };
  },
  "firstrun.setup": () => ({
    ...state.setup,
    drivers: [{ id: "google_drive", label: "Google Drive" }],
    pending: null,
    pending_driver: null,
    vaults: [],
    by_path: false,
    sheet:
      state.setup.step === "sheet"
        ? {
            groups: ["7KQ2", "M9XD", "R4TA", "PL3Z", "8WNC", "H6YB"],
            computer: state.setup.computer,
            vault_id: "v-synthetic",
            created: world.today,
          }
        : null,
  }),
  "firstrun.setup_token": ({ body }) => {
    if (body.token !== "SYNTHETIC-TOKEN") throw new ApiError(401, "wrong_token");
    state.setup.step = "start";
    return ok;
  },
  "firstrun.setup_start": ({ body }) => {
    state.setup.existing = body.existing;
    state.setup.step = body.existing ? "cloud" : "machine";
    return ok;
  },
  "firstrun.setup_back": () => {
    const back: Partial<Record<Setup["step"], Setup["step"]>> = {
      machine: "start",
      user: "machine",
      sheet: "user",
    };
    state.setup.step = back[state.setup.step] ?? "start";
    return ok;
  },
  "firstrun.setup_machine": ({ body }) => {
    state.setup.computer = body.computer;
    state.setup.step = "user";
    return ok;
  },
  "firstrun.setup_user": ({ body }) => {
    if (body.password !== body.password2) throw new ApiError(422, "invalid", { password2: "mismatch" });
    state.setup.user = body.user;
    state.setup.step = "sheet";
    return ok;
  },
  "firstrun.setup_confirm": ({ body }) => {
    if (body.last_group.toUpperCase() !== "H6YB") throw new ApiError(422, "invalid", { last_group: "wrong" });
    return { to: "/firstrun" };
  },
  "firstrun.setup_cloud": () => ok,
  "firstrun.setup_vault": () => ok,
  "firstrun.setup_vault_folder": ({ body }) => {
    if (body.folder !== "Backups/autodo") throw new ApiError(422, "invalid", { folder: "not_found" });
    return ok;
  },
  "firstrun.setup_unlock": () => ({ to: "/" }),
};
