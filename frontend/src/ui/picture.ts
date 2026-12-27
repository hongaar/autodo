/**
 * A picture of something on the page as it is now: a still copy that nobody can press, read out or focus. Every move
 * (`ui/moves.css`) is a picture of what was there and the real thing that is there now, so the real thing can be
 * used from the first moment and what arrives in it later simply shows.
 */
export interface Picture {
  box: HTMLElement;
  /** Put it on the page. A copy scrolls back to where the real one was only once it has a size. */
  hang: () => void;
}

/** Whether things on this page can move at all: component tests have no animations. */
export function canAnimate(): boolean {
  return typeof Element !== "undefined" && typeof Element.prototype.animate === "function";
}

export function picture(of: HTMLElement): Picture {
  const copy = of.cloneNode(true) as HTMLElement;
  const copies = copy.querySelectorAll<HTMLElement>("*");
  const scrolled: [HTMLElement, number, number][] = [];
  of.querySelectorAll<HTMLElement>("*").forEach((node, i) => {
    const twin = copies[i] as HTMLElement;
    if (node.scrollTop || node.scrollLeft) scrolled.push([twin, node.scrollLeft, node.scrollTop]);
    if (node instanceof HTMLInputElement || node instanceof HTMLTextAreaElement) {
      // A page may not write the name of a chosen file, only hand over the file itself.
      if (node instanceof HTMLInputElement && node.type === "file")
        (twin as HTMLInputElement).files = node.files;
      else (twin as HTMLInputElement).value = node.value;
      // Two radio buttons with one name cannot both be chosen: the copy would take the choice.
      twin.removeAttribute("name");
    }
  });
  const box = document.createElement("div");
  box.dataset.picture = "";
  box.setAttribute("aria-hidden", "true");
  box.inert = true;
  box.append(copy);
  return {
    box,
    hang: () => {
      document.body.append(box);
      for (const [twin, left, top] of scrolled) twin.scrollTo({ left, top, behavior: "instant" });
    },
  };
}
