import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";
import { TestApp } from "../../app/App";
import { setWide } from "../../test/setup";
import { spec } from "../../test/spec";
import { world } from "../../world";
import { resetOfficeMock } from "../office/mock";
import { mailboxConnects, resetFirstRunMock, withPapersFolder, withReachableModel } from "./mock";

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

spec(["CFG-023.a"], "Next stays faded until there is a name, and the next question is in Dutch", async () => {
  const user = await start();
  await screen.findByRole("heading", { name: "What shall I call you?" });
  const nextButton = screen.getByRole("button", { name: /Next/ });
  expect(nextButton).toHaveAttribute("aria-disabled", "true");
  await user.click(nextButton);
  expect(heading()).toHaveTextContent("What shall I call you?");
  await user.type(screen.getByLabelText("Your name"), "Alex");
  await user.click(screen.getByRole("radio", { name: "Nederlands" }));
  await next(user);
  expect(await screen.findByRole("heading", { name: "Welke mail zal ik lezen?" })).toBeInTheDocument();
});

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
  expect(screen.getByRole("radio", { name: "English" })).toHaveAttribute("aria-checked", "true");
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

spec(["CFG-030.b"], "without a folder mounted, the question shows the command", async () => {
  withReachableModel();
  const user = await start();
  await answerYou(user);
  await notNow(user);
  await notNow(user);
  await user.click(await screen.findByRole("radio", { name: /In a folder on this computer/ }));
  expect(screen.getByText("autodo papers ~/autodo-papers")).toBeInTheDocument();
  expect(screen.getByText(/It restarts autodo/)).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Keep a copy there" })).not.toBeInTheDocument();
});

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
