import styles from "./Swatch.module.css";

export type Paper = "mint" | "sky" | "butter" | "lilac";

/** A square of an area's paper, beside its name where the paper is chosen (CFG-033). */
export function Swatch({ stock }: { stock: Paper }) {
  return <span className={styles.swatch} data-swatch={stock} aria-hidden="true" />;
}
