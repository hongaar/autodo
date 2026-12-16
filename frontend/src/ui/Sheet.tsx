import type { HTMLAttributes, ReactNode } from "react";
import { useShell } from "../app/shell-state";
import styles from "./Sheet.module.css";

/** A sheet of paper on the paper: 18px corners, no shadow, no outline (guidelines §4, Shape). */
export function Sheet({
  children,
  className,
  ...rest
}: HTMLAttributes<HTMLElement> & { children: ReactNode }) {
  return (
    <section className={`${styles.sheet} ${className ?? ""}`} {...rest}>
      {children}
    </section>
  );
}

interface CardProps extends HTMLAttributes<HTMLElement> {
  /** The area the card belongs to; in All areas it gets that area's coloured left edge (UIX-026.b). */
  area?: number | null;
  /** The row is open in the side sheet: it gets an ink outline (UIX-028). */
  current?: boolean;
  /** The edge's paper, given outright instead of looked up from `area`: the gallery shows it in any area. */
  edge?: string;
  children: ReactNode;
}

/** A card or a row. In All areas it carries the coloured edge of its area, named for screen readers. A row that is
 * one link or button across the whole card shows a caret on its right (guidelines, Hover). */
export function Card({ area, current, edge, children, className, ...rest }: CardProps) {
  const shell = useShell();
  const found = shell.several && shell.area === null ? shell.areaById(area) : undefined;
  return (
    <article
      className={`${styles.sheet} ${styles.card} ${current ? styles.current : ""} ${className ?? ""}`}
      data-edge={edge ?? found?.stock}
      data-area={found?.name}
      {...rest}
    >
      {found && <span className="visually-hidden">{found.name}: </span>}
      {children}
    </article>
  );
}
