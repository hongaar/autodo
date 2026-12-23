import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { spec } from "../test/spec";
import { HowSteps, type StepAction } from "./HowSteps";

function action(kind: StepAction["kind"], value: string, more: Partial<StepAction> = {}): StepAction {
  return { kind, value, label: value, came_from: null, ...more };
}

function show(...actions: StepAction[]) {
  render(
    <MemoryRouter>
      <HowSteps steps={actions.map((a, i) => ({ text: `Step ${i}`, actions: [a] }))} />
    </MemoryRouter>,
  );
  return screen.getAllByRole("listitem");
}

spec(["BRF-026.a"], "a step opens its site in a new tab and copies its value", async () => {
  const user = userEvent.setup();
  const [open, copy] = show(
    action("open", "https://portal.example.com/a", { label: "portal.example.com" }),
    action("copy", "48-2210"),
  ) as [HTMLElement, HTMLElement];
  const link = within(open).getByRole("link", { name: "Open portal.example.com" });
  expect(link).toHaveAttribute("href", "https://portal.example.com/a");
  expect(link).toHaveAttribute("target", "_blank");
  expect(open.querySelector("[data-came-from]")).toBeNull();
  await user.click(within(copy).getByRole("button", { name: "Copy 48-2210" }));
  expect(within(copy).getByRole("button", { name: "Copied" })).toBeInTheDocument();
  expect(await navigator.clipboard.readText()).toBe("48-2210");
});

spec(["BRF-026.b"], "a link to another site says where the mail came from", () => {
  const [step] = show(
    action("open", "https://stem.example.net/v", {
      label: "stem.example.net",
      came_from: "club.example.com",
    }),
  ) as [HTMLElement];
  expect(within(step).getByRole("link", { name: "Open stem.example.net" })).toBeInTheDocument();
  expect(within(step).getByText("The mail came from club.example.com.")).toBeInTheDocument();
});

test("a step calls, writes and opens a paper", () => {
  show(
    action("call", "+31 20 555 0123"),
    action("write", "office@example.com"),
    action("paper", "7", { label: "Trip-form.pdf" }),
  );
  expect(screen.getByRole("link", { name: /^Call/ })).toHaveAttribute("href", "tel:+31205550123");
  expect(screen.getByRole("link", { name: /^Write to/ })).toHaveAttribute(
    "href",
    "mailto:office@example.com",
  );
  expect(screen.getByRole("link", { name: "Open Trip-form.pdf" }).getAttribute("href")).toContain("7");
});
