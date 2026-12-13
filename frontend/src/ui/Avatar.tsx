import styles from "./Avatar.module.css";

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
