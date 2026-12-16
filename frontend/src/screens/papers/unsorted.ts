/** The API calls the place of papers in no folder `Unsorted`; the page says it in its own
 * language, also inside a path like `Household, Unsorted`. */
export function named(t: (key: string) => string, text: string): string {
  return text.replace(
    /(^|, | \/ )Unsorted(?=$|,| \/ )/g,
    (_whole, before: string) => before + t("papers.unsorted"),
  );
}
