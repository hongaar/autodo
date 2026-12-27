import type { ButtonHTMLAttributes, MouseEvent, ReactNode, Ref } from "react";
import styles from "./Press.module.css";
import { type OnPress, usePress } from "./usePress";
import { BusyMark } from "./Waiting";

export interface PressProps extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, "onClick"> {
  /** Returns its work when it waits on the server: the button is busy until that is done. */
  onClick?: OnPress<[MouseEvent<HTMLButtonElement>]>;
  /** Busy with work that did not start with a press on this button (a form being saved). */
  busy?: boolean;
  /** The mark after its words, which makes room for the scribble while it is busy. */
  end?: ReactNode;
  ref?: Ref<HTMLButtonElement>;
}

/**
 * The button under every button (UIX-037): from the press on it stays pressed in and faded and takes no second
 * press, and after 0.4s a small scribble follows its words, until its work is done.
 */
export function Press({
  onClick,
  busy: given,
  disabled,
  type = "button",
  className,
  children,
  end,
  ...rest
}: PressProps) {
  const [pressed, press] = usePress(onClick);
  const busy = given || pressed;
  return (
    <button
      type={type}
      className={`${styles.press} ${className ?? ""}`}
      disabled={disabled || busy}
      aria-busy={busy || undefined}
      onClick={press}
      {...rest}
    >
      {children}
      {busy ? <BusyMark /> : end}
    </button>
  );
}
