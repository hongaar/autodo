import styles from "./AreaMark.module.css";

export type MarkStock = "pink" | "mint" | "sky" | "butter" | "lilac";

/** A small rounded square in an area's colour, beside its name on a button that picks the area
 * (MTR-034, the Move buttons): the same mark as in the area menu. */
export function AreaMark({ stock }: { stock: MarkStock }) {
  return <span className={styles.mark} data-area-mark={stock} aria-hidden="true" />;
}
