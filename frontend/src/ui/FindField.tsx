import {
  createContext,
  type ReactNode,
  type RefObject,
  useContext,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { useLocation, useNavigate } from "react-router";
import { useT } from "../app/i18n";
import styles from "./FindField.module.css";

/** What Find does with the field while it is open: typing, Enter and Clear (SRH-017). */
export type FindDriver = {
  change: (text: string) => void;
  submit: () => void;
  clear: () => void;
};

type Field = {
  text: string;
  setText: (text: string) => void;
  driver: RefObject<FindDriver | null>;
  input: RefObject<HTMLInputElement | null>;
};

const FieldContext = createContext<Field | null>(null);

/**
 * The one find field of the frame. It stays where it is when Find opens, and Find drives it from then on, so
 * the field never jumps and typing never stops.
 */
export function FindFieldProvider({ children }: { children: ReactNode }) {
  const location = useLocation();
  // Opened at Find's address with words in it (a reload, a link): the field shows them from the first frame.
  const [text, setText] = useState(() =>
    location.pathname === "/find" ? (new URLSearchParams(location.search).get("q") ?? "") : "",
  );
  const driver = useRef<FindDriver | null>(null);
  const input = useRef<HTMLInputElement | null>(null);
  const field = useMemo(() => ({ text, setText, driver, input }), [text]);
  return <FieldContext.Provider value={field}>{children}</FieldContext.Provider>;
}

/** Find takes over the frame's field while it is open: its text, what typing and Enter do, and the caret. */
export function useFindField(driver: FindDriver): Pick<Field, "text" | "setText" | "input"> {
  const field = useContext(FieldContext);
  if (!field) throw new Error("Find needs the frame's find field");
  const latest = useRef(driver);
  useLayoutEffect(() => {
    latest.current = driver;
  });
  const { driver: slot, setText } = field;
  useLayoutEffect(() => {
    slot.current = {
      change: (text) => latest.current.change(text),
      submit: () => latest.current.submit(),
      clear: () => latest.current.clear(),
    };
    return () => {
      slot.current = null;
      setText("");
    };
  }, [slot, setText]);
  return field;
}

/**
 * The find-or-ask field (screens.md 7). Outside Find, focusing it opens Find, scoped to the place it is in
 * ("Find in mail, or ask"); in Find, the same field stays put and Find drives it.
 */
export function FindField({
  place,
  finding = false,
}: {
  place?: "mail" | "papers" | "money";
  finding?: boolean;
}) {
  const t = useT();
  const navigate = useNavigate();
  const location = useLocation();
  const shared = useContext(FieldContext);
  const [own, setOwn] = useState("");
  const text = shared ? shared.text : own;
  const setText = shared ? shared.setText : setOwn;
  const placeholder = t(place ? `find.placeholder.${place}` : "find.placeholder");
  // The field holds what is typed itself. While Find opens, the page moves in a view transition and React holds
  // its commits until it ends; a controlled value would put the old text back and lose the first keys (SRH-017).
  // So the field shows `text` only when it changes from elsewhere: Clear, a link with words in it.
  const box = useRef<HTMLInputElement | null>(null);
  const typed = useRef(new Set<string>());
  useLayoutEffect(() => {
    const input = box.current;
    if (!input) return;
    if (input.value === text)
      typed.current.clear(); // caught up with the typing
    else if (!typed.current.has(text)) {
      input.value = text;
      typed.current.clear();
    }
  }, [text]);
  // React hears no events while the browser takes its picture for that view transition, so keys pressed then are
  // in the field only. Once Find is open, the text catches up with the field.
  useLayoutEffect(() => {
    const held = box.current?.value;
    if (finding && held && held !== text) setText(held);
  }, [finding]);
  // Focusing the field opens Find at once, with the recent chats and things to try. The field stays focused, with
  // the caret where it was. Find's Close goes back to this screen (SRH-017).
  const go = (q: string) => {
    const query = new URLSearchParams();
    if (q) query.set("q", q);
    if (place) query.set("in", place);
    const search = query.toString();
    navigate(search ? `/find?${search}` : "/find", {
      state: { from: `${location.pathname}${location.search}` },
    });
  };
  // Find hands its driver over once it is open; read it when the field is used, not when it is drawn.
  const driver = () => (finding ? (shared?.driver.current ?? null) : null);
  return (
    <form
      role="search"
      className={styles.form}
      data-find-field
      onSubmit={(event) => {
        event.preventDefault();
        const find = driver();
        if (find) find.submit();
        else go(text.trim());
      }}
    >
      <svg
        className={styles.icon}
        aria-hidden="true"
        width="18"
        height="18"
        viewBox="0 0 20 20"
        fill="none"
        stroke="currentColor"
        strokeWidth="2.4"
        strokeLinecap="round"
      >
        <circle cx="9" cy="9" r="5.5" />
        <path d="M13.5 13.5 17 17" />
      </svg>
      <input
        ref={(input) => {
          box.current = input;
          if (shared) shared.input.current = input;
        }}
        name="q"
        type="search"
        className={styles.field}
        placeholder={placeholder}
        aria-label={finding ? t("find.field") : placeholder}
        autoComplete="off"
        defaultValue={text}
        onFocus={() => {
          if (!finding) go(text.trim());
        }}
        onChange={(event) => {
          const next = event.target.value;
          typed.current.add(next);
          const find = driver();
          if (find) find.change(next);
          else setText(next);
        }}
      />
      {finding && text && (
        <button type="button" className={styles.clear} onClick={() => driver()?.clear()}>
          {t("find.clear")}
        </button>
      )}
    </form>
  );
}
