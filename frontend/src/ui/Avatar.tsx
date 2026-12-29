import styles from "./Avatar.module.css";
import drawnPicture from "./drawn-picture.svg?no-inline";

/** A drawn stand-in for a photo, so the mocks and the gallery show a picture without a file (synthetic). A file
 * of its own, because the content security policy allows pictures from autodo only (UIX-022). */
export const DRAWN_PICTURE: string = drawnPicture;

interface Props {
  /** What autodo calls the person; its first letter stands in when there is no picture (USR-011.c). */
  name: string;
  /** The picture's address, or nothing for the initial. */
  picture?: string | null;
  /** 72 px at the top of Your profile; 44 px in a list; the phone's menu button stretches it to 48 px, the find field's height. */
  big?: boolean;
  /** 32 px, next to your name at the foot of the rail (UIX-027). */
  small?: boolean;
}

/** A person's round picture, or their initial in a filled circle (CFG-013, CFG-032). */
export function Avatar({ name, picture, big = false, small = false }: Props) {
  const initial = Array.from(name.trim())[0]?.toUpperCase() ?? "?";
  return (
    <span
      className={`${styles.avatar} ${big ? styles.big : small ? styles.small : ""}`}
      aria-hidden="true"
      data-avatar={picture ? "picture" : "initial"}
    >
      {picture ? <img src={picture} alt="" className={styles.picture} /> : initial}
    </span>
  );
}
