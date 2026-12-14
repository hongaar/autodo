import { ICONS, type IconName } from "./icons";
import styles from "./Side.module.css";

export type { IconName };

/** An icon from the Phosphor set (MIT), its light layer in the highlight yellow (#323). One icon per
 * kind of thing, the same in every side sheet: see "Side sheets" in docs/ui.md. */
export function Icon({ name, size = 18 }: { name: IconName; size?: number }) {
  return (
    <svg
      aria-hidden="true"
      className={styles.icon}
      width={size}
      height={size}
      viewBox="0 0 256 256"
      fill="currentColor"
    >
      {ICONS[name].map((p: { d: string; tone?: boolean }) => (
        <path key={p.d.slice(0, 24)} d={p.d} className={p.tone ? styles.tone : undefined} />
      ))}
    </svg>
  );
}
