import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";
import { TestApp } from "../../app/App";
import { useMocks } from "../../app/api";
import { withoutPasskeys, withPasskeys } from "../../test/passkeys";
import { setWide } from "../../test/setup";
import { spec } from "../../test/spec";
import { world } from "../../world";
import { noPasskeys, resetOfficeMock } from "../office/mock";
import {
  inLanguage,
  mailboxConnects,
  passkeysAt,
  resetFirstRunMock,
  withPapersFolder,
  withReachableModel,
} from "./mock";

let assigned: string[] = [];

beforeEach(() => {
  assigned = [];
  Object.defineProperty(window, "location", {
    configurable: true,
    value: { ...window.location, pathname: "/firstrun", assign: (to: string) => assigned.push(to) },
  });
});

afterEach(() => {
  resetFirstRunMock();
  resetOfficeMock();
});

async function start() {
  const user = userEvent.setup();
  render(<TestApp at="/firstrun" />);
  await user.click(await screen.findByRole("button", { name: /Start/ }));
  return user;
}

async function answerYou(user: ReturnType<typeof userEvent.setup>, name = "Alex") {
  await user.type(await screen.findByLabelText("Your name"), name);
  await user.click(screen.getByRole("button", { name: /Next/ }));
}

async function connectMail(user: ReturnType<typeof userEvent.setup>) {
  await user.type(await screen.findByLabelText("Your mail address"), world.user.email);
  await user.type(screen.getByLabelText("App password"), "synthetic-app-password");
  await user.click(screen.getByRole("button", { name: "Connect" }));
  await screen.findByText("Connected");
}

async function next(user: ReturnType<typeof userEvent.setup>) {
  await user.click(await screen.findByRole("button", { name: /Next/ }));
}

/** "Not now" on the question after `after`, once it has opened. */
async function notNow(user: ReturnType<typeof userEvent.setup>) {
  await user.click(await screen.findByRole("button", { name: "Not now" }));
}

function heading() {
  return screen.getByRole("heading", { level: 1 });
}

spec(
  ["CFG-023.a"],
  "only the name is asked, Next stays faded until there is one, and Dutch stays",
  async () => {
    inLanguage("nl");
    const user = userEvent.setup();
    render(<TestApp at="/firstrun" />);
    await user.click(await screen.findByRole("button", { name: /Beginnen/ }));
    await screen.findByRole("heading", { name: "Hoe zal ik je noemen?" });
    expect(screen.queryByRole("radio", { name: "Nederlands" })).not.toBeInTheDocument();
    const nextButton = screen.getByRole("button", { name: /Volgende/ });
    expect(nextButton).toHaveAttribute("aria-disabled", "true");
    await user.click(nextButton);
    expect(heading()).toHaveTextContent("Hoe zal ik je noemen?");
    await user.type(screen.getByLabelText("Je naam"), "Alex");
    expect(screen.getByText(/Hallo,/, { selector: "[data-greeting]" })).toHaveTextContent("Hallo, Alex.");
    await user.click(screen.getByRole("button", { name: /Volgende/ }));
    expect(await screen.findByRole("heading", { name: "Welke mail zal ik lezen?" })).toBeInTheDocument();
  },
);

spec(["CFG-022.c"], "Back twice and Next twice keep every answer and connect nothing twice", async () => {
  withReachableModel();
  const user = await start();
  await answerYou(user);
  await connectMail(user);
  await next(user);
  await screen.findByRole("heading", { name: "Where shall I keep a backup?" });
  await user.click(screen.getByRole("button", { name: /Back/ }));
  await screen.findByRole("heading", { name: "Which mail shall I read?" });
  await user.click(screen.getByRole("button", { name: /Back/ }));
  expect(await screen.findByLabelText("Your name")).toHaveValue("Alex");
  await next(user);
  expect(await screen.findByText(`I can read ${world.user.email}.`)).toBeInTheDocument();
  await next(user);
  await screen.findByRole("heading", { name: "Where shall I keep a backup?" });
  expect(mailboxConnects()).toBe(1);
});

spec(["CFG-024.a", "CFG-024.b"], "a mailbox is connected in place, or skipped and marked so", async () => {
  setWide(true);
  const user = await start();
  await answerYou(user);
  await notNow(user);
  await screen.findByRole("heading", { name: "Which AI shall I use?" });
  const progress = screen.getByRole("list", { name: "Questions" });
  expect(within(progress).getByText(/Mail/).closest("li")).toHaveAttribute("data-mark", "skipped");
  expect(within(progress).getByText(/You/).closest("li")).toHaveAttribute("data-mark", "done");
  await user.click(screen.getByRole("button", { name: /Back/ }));
  await connectMail(user);
  expect(screen.getByText(`I can read ${world.user.email}.`)).toBeInTheDocument();
});

spec(["CFG-024.c"], "Proton Mail Bridge's own certificate is shown and trusted in place", async () => {
  const user = await start();
  await answerYou(user);
  await user.click(await screen.findByRole("radio", { name: "Proton Mail" }));
  await user.type(screen.getByLabelText("Your mail address"), world.user.email);
  await user.type(screen.getByLabelText("App password"), "synthetic-app-password");
  await user.click(screen.getByRole("button", { name: "Connect" }));
  expect(await screen.findByText("Its fingerprint")).toBeInTheDocument();
  expect(screen.getByText(/^SHA256:AB:/)).toBeInTheDocument();
  expect(screen.queryByText("Connected")).not.toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Trust this certificate" }));
  expect(await screen.findByText("Connected")).toBeInTheDocument();
  expect(screen.getByText(`I can read ${world.user.email}.`)).toBeInTheDocument();
});

spec(["CFG-025.d"], "a good start is picked in the list of models, and no line repeats", async () => {
  const user = await start();
  await answerYou(user);
  await notNow(user);
  await user.click(await screen.findByRole("radio", { name: /with a key/ }));
  await user.type(screen.getByLabelText("API key"), "sk-synthetic");
  await user.click(screen.getByRole("button", { name: "Connect" }));
  const pick = await screen.findByRole("radiogroup", { name: "Which AI of Anthropic shall I use?" });
  const haiku = within(pick).getByRole("radio", { name: /Claude Haiku 5\.5/ });
  expect(haiku).toHaveAttribute("aria-checked", "true");
  expect(haiku).toHaveTextContent("A good start");
  expect(within(pick).queryByText(/run online/)).not.toBeInTheDocument();
  expect(screen.getAllByText("They run online, with names hidden first.")).toHaveLength(1);
});

spec(
  ["CFG-025.a", "CFG-025.b"],
  "the AI question offers the runtime here, and is left out when a model answers",
  async () => {
    const user = await start();
    await answerYou(user);
    await notNow(user);
    await screen.findByRole("heading", { name: "Which AI shall I use?" });
    expect(await screen.findByRole("radio", { name: /Use LM Studio/ })).toHaveAttribute(
      "aria-checked",
      "true",
    );
    await user.click(screen.getByRole("button", { name: "Connect" }));
    const pick = await screen.findByRole("radiogroup", { name: "Which AI of LM Studio shall I use?" });
    expect(within(pick).getByRole("radio", { name: /Qwen 3\.5/ })).toHaveAttribute("aria-checked", "true");
    await user.click(screen.getByRole("button", { name: "Use this one" }));
    expect(await screen.findByText("Connected")).toBeInTheDocument();
    expect(screen.getByText("I use qwen.")).toBeInTheDocument();
  },
);

spec(["CFG-025.c"], "signing in with OpenRouter from the AI question", async () => {
  const opened = { location: { href: "" }, close: vi.fn() };
  const open = vi.spyOn(window, "open").mockReturnValue(opened as unknown as Window);
  const user = await start();
  await answerYou(user);
  await notNow(user);
  await user.click(await screen.findByRole("radio", { name: /Sign in with OpenRouter/ }));
  await user.click(screen.getByRole("button", { name: "Sign in" }));
  expect(await screen.findByText("Waiting for you to sign in…")).toBeInTheDocument();
  expect(open).toHaveBeenCalled();
  expect(opened.location.href).toBe("https://openrouter.example.com/auth");
  const pick = await screen.findByRole(
    "radiogroup",
    { name: "Which AI of OpenRouter shall I use?" },
    { timeout: 4000 },
  );
  await user.click(within(pick).getByRole("radio", { name: /Llama 4 Maverick/ }));
  await user.click(screen.getByRole("button", { name: "Use this one" }));
  expect(await screen.findByText("Connected")).toBeInTheDocument();
  expect(screen.getByText("I use llama.")).toBeInTheDocument();
  open.mockRestore();
});

spec(["CFG-025.b"], "with a reachable model the progress shows six questions", async () => {
  withReachableModel();
  const user = await start();
  await answerYou(user);
  await notNow(user);
  await screen.findByRole("heading", { name: "Where shall I keep a backup?" });
  const steps = screen.getByRole("list", { name: "Questions" }).querySelectorAll("li[data-step]");
  const questions = [...steps].map((s) => s.getAttribute("data-step")).filter((s) => s !== "report");
  expect(questions).toEqual(["you", "mail", "backup", "papers", "trust", "updates"]);
  expect(screen.getByText("Question 3 of 6")).toBeInTheDocument();
});

spec(
  ["CFG-026.a", "CFG-026.b"],
  "the backup waits for the sign-in and shows the drive, or is skipped",
  async () => {
    withReachableModel();
    const user = await start();
    await answerYou(user);
    await notNow(user);
    await user.click(await screen.findByRole("button", { name: "Sign in at Google Drive" }));
    await waitFor(
      () => expect(screen.getByText(`Google Drive of ${world.user.email}.`)).toBeInTheDocument(),
      {
        timeout: 4000,
      },
    );
    expect(screen.getByText("Connected")).toBeInTheDocument();
    await next(user);
    await screen.findByRole("heading", { name: "Where shall I keep your papers?" });
    await user.click(screen.getByRole("button", { name: /Back/ }));
    expect(await screen.findByText("Connected")).toBeInTheDocument();
  },
  8000,
);

spec(
  ["CFG-030.a"],
  "the papers go to the drive after saying the copy is not locked",
  async () => {
    withReachableModel();
    const user = await start();
    await answerYou(user);
    await notNow(user);
    await user.click(await screen.findByRole("button", { name: "Sign in at Google Drive" }));
    await waitFor(() => expect(screen.getByText("Connected")).toBeInTheDocument(), { timeout: 4000 });
    await next(user);
    await user.click(await screen.findByRole("radio", { name: /In your Google Drive/ }));
    expect(screen.getByText(/This copy is not locked/)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Keep a copy there" }));
    expect(
      await screen.findByRole("heading", { name: "How much shall I do on my own?" }),
    ).toBeInTheDocument();
  },
  8000,
);

spec(
  ["CFG-030.b"],
  "without a folder mounted, the question shows the command",
  async () => {
    withReachableModel();
    const user = await start();
    await answerYou(user);
    await notNow(user);
    await notNow(user);
    await user.click(await screen.findByRole("radio", { name: /In a folder on this computer/ }));
    expect(screen.getByText("autodo papers ~/autodo-papers")).toBeInTheDocument();
    expect(screen.getByText(/It restarts autodo: log in again/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Keep a copy there" })).not.toBeInTheDocument();
    withPapersFolder("/home/alex/autodo-papers");
    expect(await screen.findByRole("button", { name: "Keep a copy there" }, { timeout: 5000 })).toBeVisible();
  },
  8000,
);

spec(["CFG-030.c"], "without a backup, the drive is only a way back to the backup question", async () => {
  withReachableModel();
  withPapersFolder("/home/alex/autodo-papers");
  const user = await start();
  await answerYou(user);
  await notNow(user);
  await notNow(user);
  await user.click(await screen.findByRole("radio", { name: /In online storage/ }));
  expect(await screen.findByRole("heading", { name: "Where shall I keep a backup?" })).toBeInTheDocument();
  await notNow(user);
  await notNow(user);
  expect(await screen.findByRole("heading", { name: "How much shall I do on my own?" })).toBeInTheDocument();
});

spec(["CFG-027.a"], "I act when I am sure is picked and marked as a good start", async () => {
  withReachableModel();
  const user = await start();
  await answerYou(user);
  await notNow(user);
  await notNow(user);
  await notNow(user);
  await screen.findByRole("heading", { name: "How much shall I do on my own?" });
  const sure = screen.getByRole("radio", { name: /I act when I am sure/ });
  expect(sure).toHaveAttribute("aria-checked", "true");
  expect(within(sure).getByText("A good start")).toBeInTheDocument();
  await next(user);
  expect(await screen.findByRole("heading", { name: "Shall I look for new versions?" })).toBeInTheDocument();
});

spec(["CFG-028.a", "CFG-028.b"], "the release check is explained with Keep on picked", async () => {
  withReachableModel();
  const user = await start();
  await answerYou(user);
  for (let i = 0; i < 3; i++) await notNow(user);
  await next(user);
  await screen.findByRole("heading", { name: "Shall I look for new versions?" });
  expect(screen.getByText(/autodo.now/)).toBeInTheDocument();
  expect(screen.getByRole("radio", { name: "Keep on" })).toHaveAttribute("aria-checked", "true");
  expect(screen.getByRole("radio", { name: "Turn off" })).toHaveAttribute("aria-checked", "false");
});

async function toReport(user: ReturnType<typeof userEvent.setup>, mailbox: boolean) {
  await answerYou(user);
  if (mailbox) {
    await connectMail(user);
    await next(user);
  } else {
    await notNow(user);
  }
  for (let i = 0; i < 2; i++) await notNow(user);
  await next(user);
  await next(user);
}

spec(
  ["CFG-029.a"],
  "the first report reads out three lines, then Today's weather word",
  async () => {
    withReachableModel();
    const user = await start();
    await toReport(user, true);
    await waitFor(
      () => expect(screen.getAllByText(/./, { selector: "[data-report-line]" })).toHaveLength(3),
      {
        timeout: 4000,
      },
    );
    const shown = screen.getAllByText(/./, { selector: "[data-report-line]" }).map((l) => l.textContent);
    expect(shown[0]).toMatch(/^Reading your mail\. \d+ mails\.$/);
    expect(shown[2]).toMatch(/things need you/);
    const word = await screen.findByRole("heading", { name: /Alex/ });
    expect(word).toHaveAttribute("data-weather", "rain");
    expect(screen.getByRole("link", { name: /Open Today/ })).toHaveAttribute("href", "/");
  },
  10000,
);

spec(
  ["CFG-029.b"],
  "without a mailbox the word is Foggy and the way back is the mail question",
  async () => {
    withReachableModel();
    const user = await start();
    await toReport(user, false);
    expect(
      await screen.findByText("Looking for mail. There is no mailbox yet.", {}, { timeout: 4000 }),
    ).toBeVisible();
    const word = await screen.findByRole("heading", { name: /Foggy/ }, { timeout: 4000 });
    expect(word).toHaveTextContent("Foggy, Alex.");
    expect(screen.getByRole("link", { name: /Open Today/ })).toHaveAttribute("href", "/");
    await user.click(screen.getByRole("button", { name: /Connect a mailbox first/ }));
    expect(await screen.findByRole("heading", { name: "Which mail shall I read?" })).toBeInTheDocument();
  },
  10000,
);

spec(["CFG-022.a", "CFG-022.b"], "First run opens at the next question, and only once", async () => {
  withReachableModel();
  const user = await start();
  await answerYou(user);
  await notNow(user);
  await screen.findByRole("heading", { name: "Where shall I keep a backup?" });
  const again = render(<TestApp at="/firstrun" />);
  expect(
    await within(again.container).findByRole("heading", { name: "Where shall I keep a backup?" }),
  ).toBeVisible();
});

spec(["CFG-021.a"], "the new login goes back to the page that was asked for", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/login?next=/money" />);
  await user.type(await screen.findByLabelText("Login name"), "alex");
  await user.type(screen.getByLabelText("Password"), "wrong");
  await user.click(screen.getByRole("button", { name: "Log in" }));
  expect(await screen.findByText("That name and password do not match.")).toBeInTheDocument();
  await user.type(screen.getByLabelText("Password"), "synthetic-password");
  await user.click(screen.getByRole("button", { name: "Log in" }));
  await waitFor(() => expect(assigned).toEqual(["/money"]));
});

spec(["CFG-020.a"], "setting up a fresh computer ends on First run", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/setup" />);
  await user.type(await screen.findByLabelText("Setup code"), "SYNTHETIC-TOKEN");
  await user.click(screen.getByRole("button", { name: /Go on/ }));
  await user.click(await screen.findByRole("radio", { name: /Start fresh/ }));
  await user.type(await screen.findByLabelText("Name of this computer"), "alex-laptop");
  await user.click(screen.getByRole("button", { name: /Go on/ }));
  await user.type(await screen.findByLabelText("Login name"), "alex");
  await user.type(screen.getByLabelText("Password"), "synthetic-password");
  await user.type(screen.getByLabelText("The password again"), "synthetic-password");
  await user.click(screen.getByRole("button", { name: /Go on/ }));
  await screen.findByRole("heading", { name: "Your recovery sheet" });
  await user.type(screen.getByLabelText(/Type the last group/), "H6YB");
  await user.click(screen.getByRole("button", { name: "I have it" }));
  await waitFor(() => expect(assigned).toEqual(["/firstrun"]));
});

spec(["CFG-020.e"], "picking Nederlands turns setting up Dutch at once", async () => {
  const user = userEvent.setup();
  render(<TestApp at="/setup" />);
  await user.type(await screen.findByLabelText("Setup code"), "SYNTHETIC-TOKEN");
  await user.click(screen.getByRole("button", { name: /Go on/ }));
  await user.click(await screen.findByRole("radio", { name: /Start fresh/ }));
  await screen.findByRole("heading", { name: "Name this computer" });
  await user.click(screen.getByRole("radio", { name: "Nederlands" }));
  expect(screen.getByRole("heading", { name: "Geef deze computer een naam" })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: /Terug/ })).toBeInTheDocument();
});

// ── passkeys (CFG-021, CFG-031) ─────────────────────────────────────────────
function openedAt(hostname: string) {
  Object.defineProperty(window, "location", {
    configurable: true,
    value: { ...window.location, hostname, pathname: "/login", assign: (to: string) => assigned.push(to) },
  });
}

afterEach(() => {
  withoutPasskeys();
  window.localStorage.clear();
});

async function passwordLogin(user: ReturnType<typeof userEvent.setup>) {
  await user.type(await screen.findByLabelText("Login name"), "alex");
  await user.type(screen.getByLabelText("Password"), "synthetic-password");
  await user.click(screen.getByRole("button", { name: "Log in" }));
}

spec(["CFG-021.b", "CFG-031.b"], "a passkey first: no name, no password, and no offer after it", async () => {
  const user = userEvent.setup();
  openedAt("localhost");
  const key = withPasskeys();
  render(<TestApp at="/login" />);
  await user.click(await screen.findByRole("button", { name: "Log in with a passkey" }));
  await waitFor(() => expect(assigned).toEqual(["/"]));
  expect(key.used).toBe(1);
  expect(screen.queryByLabelText("Login name")).not.toBeInTheDocument();
  expect(screen.queryByLabelText("Password")).not.toBeInTheDocument();
  expect(screen.queryByText("Log in faster next time?")).not.toBeInTheDocument();
});

spec(["CFG-021.b"], "name and password stay one link away, and a closed sheet says nothing", async () => {
  const user = userEvent.setup();
  openedAt("localhost");
  const key = withPasskeys();
  key.cancel = true;
  render(<TestApp at="/login" />);
  await user.click(await screen.findByRole("button", { name: "Log in with a passkey" }));
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Use name and password" }));
  expect(await screen.findByLabelText("Login name")).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Use a passkey" }));
  expect(await screen.findByRole("button", { name: "Log in with a passkey" })).toBeInTheDocument();
});

spec(
  ["CFG-021.a", "CFG-021.b"],
  "a wrong password from the instance stays on the form, and the right one leaves",
  async () => {
    const user = userEvent.setup();
    openedAt("localhost");
    withPasskeys();
    const answers: Record<string, () => [number, unknown]> = {
      "GET /api/firstrun/passkey/possible": () => [200, { possible: true, any: true, elsewhere: false }],
      "POST /api/firstrun/login": () => [401, { error: { code: "wrong_login" } }],
    };
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init?: RequestInit) => {
        const [status, body] = answers[`${init?.method ?? "GET"} ${url}`]?.() ?? [404, null];
        return new Response(JSON.stringify(body), { status });
      }),
    );
    useMocks(false);
    try {
      render(<TestApp at="/login" />);
      await user.click(await screen.findByRole("button", { name: "Use name and password" }));
      await passwordLogin(user);
      expect(await screen.findByText("That name and password do not match.")).toBeInTheDocument();
      expect(screen.getByLabelText("Login name")).toBeInTheDocument();
      expect(assigned).toEqual([]);
      answers["POST /api/firstrun/login"] = () => [200, { to: "/" }];
      answers["GET /api/office/profile"] = () => [
        200,
        { passkey_here: true, passkeys: [{ in_use: true, host: "localhost" }] },
      ];
      await user.type(screen.getByLabelText("Password"), "synthetic-password");
      await user.click(screen.getByRole("button", { name: "Log in" }));
      await waitFor(() => expect(assigned).toEqual(["/"]));
    } finally {
      useMocks(true);
      vi.unstubAllGlobals();
    }
  },
);

spec(["CFG-045.a"], "a server error or no answer is not shown as a wrong login", async () => {
  const user = userEvent.setup();
  openedAt("localhost");
  withPasskeys();
  const answers: Record<string, () => [number, unknown]> = {
    "GET /api/firstrun/passkey/possible": () => [200, { possible: true, any: true, elsewhere: false }],
    "POST /api/firstrun/passkey/options": () => [
      200,
      { options: { challenge: "c3ludGhldGlj", rpId: "localhost", userVerification: "required" } },
    ],
    "POST /api/firstrun/passkey": () => [500, null],
  };
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string, init?: RequestInit) => {
      const key = `${init?.method ?? "GET"} ${url}`;
      if (key === "POST /api/firstrun/login") throw new TypeError("Failed to fetch");
      const [status, body] = answers[key]?.() ?? [404, null];
      return new Response(body === null ? "Internal Server Error" : JSON.stringify(body), { status });
    }),
  );
  useMocks(false);
  const fault = "I could not check your login just now. It is not your mistake: try again in a moment.";
  try {
    render(<TestApp at="/login" />);
    await user.click(await screen.findByRole("button", { name: "Log in with a passkey" }));
    expect(await screen.findByText(fault)).toBeInTheDocument();
    expect(screen.queryByText(/didn't work/)).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Use name and password" }));
    await passwordLogin(user);
    expect(await screen.findByText(fault)).toBeInTheDocument();
    expect(screen.queryByText("That name and password do not match.")).not.toBeInTheDocument();
    expect(screen.getByLabelText("Password")).toHaveValue("synthetic-password");
    expect(assigned).toEqual([]);
  } finally {
    useMocks(true);
    vi.unstubAllGlobals();
  }
});

spec(["CFG-021.c"], "opened by an IP address: name and password, and why", async () => {
  openedAt("127.0.0.1");
  withPasskeys();
  passkeysAt({ possible: false, any: false, elsewhere: false });
  render(<TestApp at="/login" />);
  expect(await screen.findByLabelText("Login name")).toBeInTheDocument();
  expect(
    screen.getByText(/A passkey needs this computer's name in the address, not a number like 127.0.0.1/),
  ).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /passkey/ })).not.toBeInTheDocument();
});

test("a browser without passkeys opens on name and password, saying so", async () => {
  openedAt("localhost");
  render(<TestApp at="/login" />);
  expect(await screen.findByLabelText("Login name")).toBeInTheDocument();
  expect(screen.getByText(/This browser can't use passkeys/)).toBeInTheDocument();
});

spec(["CFG-021.d"], "opened at another address: the password, then the offer", async () => {
  const user = userEvent.setup();
  openedAt("autodo.example.com");
  withPasskeys();
  passkeysAt({ possible: true, any: false, elsewhere: true });
  render(<TestApp at="/login?next=/money" />);
  expect(await screen.findByText(/Your passkeys are for another address/)).toBeInTheDocument();
  await passwordLogin(user);
  expect(await screen.findByRole("heading", { name: "Log in faster next time?" })).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Not now" }));
  expect(assigned).toEqual(["/money"]);
});

spec(["CFG-031.a"], "the offer comes once per browser", async () => {
  const user = userEvent.setup();
  openedAt("localhost");
  withPasskeys();
  noPasskeys();
  passkeysAt({ possible: true, any: false, elsewhere: false });
  const first = render(<TestApp at="/login?next=/money" />);
  await passwordLogin(user);
  await user.click(await screen.findByRole("button", { name: "Not now" }));
  expect(assigned).toEqual(["/money"]);
  first.unmount();
  render(<TestApp at="/login?next=/money" />);
  await passwordLogin(user);
  await waitFor(() => expect(assigned).toEqual(["/money", "/money"]));
  expect(screen.queryByText("Log in faster next time?")).not.toBeInTheDocument();
});

spec(["CFG-031.a"], "adding a passkey from the offer", async () => {
  const user = userEvent.setup();
  openedAt("localhost");
  const key = withPasskeys();
  noPasskeys();
  passkeysAt({ possible: true, any: false, elsewhere: false });
  render(<TestApp at="/login" />);
  await passwordLogin(user);
  await user.click(await screen.findByRole("button", { name: "Add a passkey" }));
  expect(await screen.findByText(/Passkey added/)).toBeInTheDocument();
  expect(key.created).toBe(1);
  await user.click(screen.getByRole("button", { name: /Go on/ }));
  expect(assigned).toEqual(["/"]);
});

test("a passkey without PRF is not added from the offer", async () => {
  const user = userEvent.setup();
  openedAt("localhost");
  withPasskeys(false);
  noPasskeys();
  passkeysAt({ possible: true, any: false, elsewhere: false });
  render(<TestApp at="/login" />);
  await passwordLogin(user);
  await user.click(await screen.findByRole("button", { name: "Add a passkey" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("can't unlock autodo after a restart");
});

async function setUpTo(user: ReturnType<typeof userEvent.setup>) {
  render(<TestApp at="/setup" />);
  await user.type(await screen.findByLabelText("Setup code"), "SYNTHETIC-TOKEN");
  await user.click(screen.getByRole("button", { name: /Go on/ }));
  await user.click(await screen.findByRole("radio", { name: /Start fresh/ }));
  await user.type(await screen.findByLabelText("Name of this computer"), "alex-laptop");
  await user.click(screen.getByRole("button", { name: /Go on/ }));
  await user.type(await screen.findByLabelText("Login name"), "alex");
  await user.type(screen.getByLabelText("Password"), "synthetic-password");
  await user.type(screen.getByLabelText("The password again"), "synthetic-password");
  await user.click(screen.getByRole("button", { name: /Go on/ }));
  await screen.findByRole("heading", { name: "Your recovery sheet" });
  await user.type(screen.getByLabelText(/Type the last group/), "H6YB");
  await user.click(screen.getByRole("button", { name: "I have it" }));
  expect(await screen.findByRole("heading", { name: "Add a passkey?" })).toBeInTheDocument();
}

spec(["CFG-031.c"], "a passkey at the end of setting up, then First run", async () => {
  const user = userEvent.setup();
  openedAt("localhost");
  const key = withPasskeys();
  await setUpTo(user);
  expect(assigned).toEqual([]);
  await user.click(screen.getByRole("button", { name: "Add a passkey" }));
  expect(await screen.findByText(/Passkey added/)).toBeInTheDocument();
  expect(key.created).toBe(1);
  await user.click(screen.getByRole("button", { name: /Go on/ }));
  expect(assigned).toEqual(["/firstrun"]);
});

spec(["CFG-031.c"], "Not now at the end of setting up also lands on First run", async () => {
  const user = userEvent.setup();
  openedAt("localhost");
  const key = withPasskeys();
  await setUpTo(user);
  await user.click(screen.getByRole("button", { name: "Not now" }));
  expect(assigned).toEqual(["/firstrun"]);
  expect(key.created).toBe(0);
});
