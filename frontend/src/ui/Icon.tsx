import { ICONS, type IconName } from "./icons";
import styles from "./Side.module.css";

export type { IconName };

/** An icon from the Phosphor set (MIT), duotone: its line and light layer follow the surface it sits on
 * (`--icon-line`, `--icon-tone`). One icon per kind of thing, the same in every side sheet: see "Side
 * sheets" in docs/ui.md. */
export function Icon({ name, size = 18 }: { name: IconName; size?: number }) {
  const paths: readonly { d: string; tone?: boolean }[] = ICONS[name];
  const duotone = paths.some((p) => p.tone);
  return (
    <svg
      aria-hidden="true"
      className={styles.icon}
      width={size}
      height={size}
      viewBox="0 0 256 256"
      fill="currentColor"
    >
      {paths.map((p) => (
        <path
          key={p.d.slice(0, 24)}
          d={p.d}
          className={p.tone ? styles.tone : duotone ? styles.line : undefined}
        />
      ))}
    </svg>
  );
}
