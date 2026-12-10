/** Where one mail, paper or payment opens: Mail and Money take it in the path, Papers as `?paper=`. */
export function placePath(place: "mail" | "papers" | "money", id: string): string {
  const key = encodeURIComponent(id);
  return place === "papers" ? `/papers?paper=${key}` : `/${place}/${key}`;
}
