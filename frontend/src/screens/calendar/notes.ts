import type { StampWord } from "../../ui/Stamp";

/** A done line on the Calendar: what changed, stamped, with Undo while it can be undone. */
export interface Note {
  key: string;
  /** The event it is about, so its sheet shows it too. */
  event: string | null;
  stamp: StampWord;
  text: string;
  undo?: () => void;
}
