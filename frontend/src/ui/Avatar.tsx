import styles from "./Avatar.module.css";

/** A drawn stand-in for a photo, so the mocks and the gallery show a picture without a file (synthetic). */
export const DRAWN_PICTURE =
  "data:image/svg+xml," +
  encodeURIComponent(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" fill="#F4B183"/>' +
      '<circle cx="32" cy="25" r="12" fill="#7A3E1D"/><path d="M10 64c2-14 11-21 22-21s20 7 22 21z" fill="#2E6F6A"/></svg>',
  );

interface Props {
  /** What autodo calls the person; its first letter stands in when there is no picture (USR-011.c). */
  name: string;
  /** The picture's address, or nothing for the initial. */
  picture?: string | null;
  /** 72 px at the top of My profile; 44 px in a list. */
  big?: boolean;
}

/** A person's round picture, or their initial in a filled circle (CFG-013, CFG-032). */
export function Avatar({ name, picture, big = false }: Props) {
  const initial = Array.from(name.trim())[0]?.toUpperCase() ?? "?";
  return (
    <span
      className={`${styles.avatar} ${big ? styles.big : ""}`}
      aria-hidden="true"
      data-avatar={picture ? "picture" : "initial"}
    >
      {picture ? <img src={picture} alt="" className={styles.picture} /> : initial}
    </span>
  );
}
