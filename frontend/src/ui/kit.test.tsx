import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { MemoryRouter } from "react-router";
import { spec } from "../test/spec";
import { Button } from "./Button";
import { DoneLine } from "./Done";
import { Opened } from "./Opened";
import { FilterRow } from "./Pill";

function Folders() {
  const [value, setValue] = useState<"a" | "b" | "c">("a");
  return (
    <FilterRow
      label="Folder"
      value={value}
      onChange={setValue}
      choices={[
        { value: "a", label: "Needs you", count: 3 },
        { value: "b", label: "For reading" },
        { value: "c", label: "Put away" },
      ]}
    />
  );
}

spec(["UIX-024.b"], "every piece of the kit works from the keyboard", async () => {
  const user = userEvent.setup();
  const pressed = vi.fn();
  const closed = vi.fn();
  render(
    <MemoryRouter>
      <Button onClick={pressed}>I've paid it</Button>
      <Folders />
      <DoneLine stamp="paid" text="Dentist bill paid." onUndo={pressed} />
      <Opened title="Studio Vos" onClose={closed}>
        <p>They ask whether the hours can be split.</p>
      </Opened>
    </MemoryRouter>,
  );
  expect(screen.getByRole("heading", { name: "Studio Vos" })).toHaveFocus();
  await user.keyboard("{Escape}");
  expect(closed).toHaveBeenCalledTimes(1);

  screen.getByRole("button", { name: "I've paid it" }).focus();
  await user.keyboard("{Enter}");
  await user.keyboard(" ");
  expect(pressed).toHaveBeenCalledTimes(2);

  await user.tab();
  const first = screen.getByRole("radio", { name: /Needs you/ });
  expect(first).toHaveFocus();
  await user.keyboard("{ArrowRight}");
  const second = screen.getByRole("radio", { name: "For reading" });
  expect(second).toHaveFocus();
  expect(second).toHaveAttribute("aria-checked", "true");
  await user.keyboard("{ArrowLeft}{ArrowLeft}");
  expect(screen.getByRole("radio", { name: "Put away" })).toHaveAttribute("aria-checked", "true");

  await user.tab();
  expect(screen.getByRole("button", { name: "Undo" })).toHaveFocus();
  await user.keyboard("{Enter}");
  expect(pressed).toHaveBeenCalledTimes(3);
});

test("pressing the chosen year again clears it", async () => {
  const user = userEvent.setup();
  const cleared = vi.fn();
  render(
    <FilterRow
      label="Year"
      value="2026"
      onChange={() => {}}
      clearable
      onClear={cleared}
      choices={[
        { value: "2026", label: "2026" },
        { value: "2025", label: "2025" },
      ]}
    />,
  );
  await user.click(screen.getByRole("radio", { name: "2026" }));
  expect(cleared).toHaveBeenCalled();
});

test("an opened item on a phone has Back, and gives focus back on close", async () => {
  const user = userEvent.setup();
  function Host() {
    const [open, setOpen] = useState(false);
    return (
      <>
        <button type="button" onClick={() => setOpen(true)}>
          Studio Vos row
        </button>
        {open && (
          <Opened title="Studio Vos" onClose={() => setOpen(false)}>
            <p>Text</p>
          </Opened>
        )}
      </>
    );
  }
  render(<Host />);
  await user.click(screen.getByRole("button", { name: "Studio Vos row" }));
  await user.click(screen.getByRole("button", { name: "Back" }));
  expect(screen.getByRole("button", { name: "Studio Vos row" })).toHaveFocus();
});
