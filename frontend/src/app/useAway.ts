import { useEffect, useState } from "react";

/** Less than this is a finger that rests, not one that scrolls. */
const NUDGE = 6;
/** Near the top the row is where it belongs, on top of the page. */
const TOP = 72;

/** Whether the phone's top row is away (UIX-038): it leaves as you scroll down, and is back as soon as you scroll up. */
export function useAway(): boolean {
  const [away, setAway] = useState(false);
  useEffect(() => {
    let was = window.scrollY;
    const scrolled = () => {
      // A phone lets a page bounce past its ends: that is no scrolling.
      const end = document.documentElement.scrollHeight - window.innerHeight;
      const at = Math.max(0, Math.min(window.scrollY, end));
      if (at > TOP && Math.abs(at - was) < NUDGE) return;
      setAway(at > TOP && at > was);
      was = at;
    };
    window.addEventListener("scroll", scrolled, { passive: true });
    return () => window.removeEventListener("scroll", scrolled);
  }, []);
  return away;
}
