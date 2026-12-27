import type { Mocks } from "../../app/mocks";
import type { Endpoints, Step } from "./contract";

/** The steps put back in this session of the mocks, by item and action. */
const back = new Set<string>();

function step(
  id: string,
  at: string,
  who: string,
  code: string,
  facts: Record<string, string>,
  more: Partial<Step> = {},
): Step {
  return {
    id,
    at,
    who,
    code,
    facts,
    reason: "",
    learned: 0,
    how: null,
    undo: "never",
    action: null,
    ...more,
  };
}

/** One synthetic story for any item, newest first: it came in, was triaged from what you taught, and put away. */
function story(item: string): Step[] {
  const away = back.has(`${item}:1`) ? "done" : "can";
  return [
    step(
      "a1",
      "2026-12-09T08:15:00Z",
      "autodo",
      "action",
      { name: "mail_move", folder: "Archive" },
      {
        reason: "You put the last 3 mails from this sender away.",
        how: "own",
        undo: away,
        action: 1,
      },
    ),
    step(
      "t1",
      "2026-12-09T08:15:00Z",
      "autodo",
      "triaged",
      { category: "fyi" },
      {
        reason: "A newsletter.",
        learned: 3,
      },
    ),
    step(`i${item}`, "2026-12-09T08:14:00Z", "autodo", "came", { kind: "mail", area: "Household" }),
  ];
}

export const mock: Mocks<Endpoints> = {
  "history.get": ({ params }) => ({ steps: story(String(params.item)) }),
  "history.put_back": ({ params }) => {
    back.add(`${params.item}:${params.action}`);
    return { ok: true };
  },
  "history.undo": ({ params }) => {
    back.delete(`${params.item}:${params.action}`);
    return { ok: true };
  },
};
