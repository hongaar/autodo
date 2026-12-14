import { useLocation, useNavigate } from "react-router";
import { useT } from "../app/i18n";
import styles from "./FindField.module.css";

/**
 * The find-or-ask field (screens.md 7). Outside Find, focusing it opens Find, scoped to the place it is in
 * ("Find in mail, or ask"); Find itself replaces it with its own field.
 */
export function FindField({ place }: { place?: "mail" | "papers" | "money" }) {
  const t = useT();
  const navigate = useNavigate();
  const location = useLocation();
  const placeholder = t(place ? `find.placeholder.${place}` : "find.placeholder");
  // Focusing the field opens Find at once, with the recent chats and things to try; Find's own field takes over
  // with the caret at the end, so typing never stops. Find's Close goes back to this screen (SRH-017).
  const go = (q: string) => {
    const query = new URLSearchParams();
    if (q) query.set("q", q);
    if (place) query.set("in", place);
    const text = query.toString();
    navigate(text ? `/find?${text}` : "/find", { state: { from: `${location.pathname}${location.search}` } });
  };
  return (
    <form
      role="search"
      className={styles.form}
      onSubmit={(event) => {
        event.preventDefault();
        go(String(new FormData(event.currentTarget).get("q") ?? "").trim());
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
        name="q"
        type="search"
        className={styles.field}
        placeholder={placeholder}
        aria-label={placeholder}
        autoComplete="off"
        onFocus={(event) => go(event.target.value.trim())}
        onChange={(event) => {
          if (event.target.value.trim()) go(event.target.value);
        }}
      />
    </form>
  );
}
