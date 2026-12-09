import { useNavigate } from "react-router";
import { useT } from "../app/i18n";
import styles from "./FindField.module.css";

/**
 * The find-or-ask field (screens.md 7). Outside Find it opens Find, scoped to the place it is in
 * ("Find in mail, or ask"); Find itself replaces it with its own field.
 */
export function FindField({ place }: { place?: "mail" | "papers" | "money" }) {
  const t = useT();
  const navigate = useNavigate();
  const placeholder = t(place ? `find.placeholder.${place}` : "find.placeholder");
  return (
    <form
      role="search"
      className={styles.form}
      onSubmit={(event) => {
        event.preventDefault();
        const query = new URLSearchParams();
        const q = String(new FormData(event.currentTarget).get("q") ?? "").trim();
        if (q) query.set("q", q);
        if (place) query.set("in", place);
        const text = query.toString();
        navigate(text ? `/find?${text}` : "/find");
      }}
    >
      <input
        name="q"
        type="search"
        className={styles.field}
        placeholder={placeholder}
        aria-label={placeholder}
        autoComplete="off"
      />
    </form>
  );
}
