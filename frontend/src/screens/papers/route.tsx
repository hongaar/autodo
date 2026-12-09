import { useT } from "../../app/i18n";
import type { ScreenRoute } from "../../app/routes";
import { Empty } from "../../app/Shell";

/** Papers: an empty screen until its slice fills it (docs/redesign/screens.md). */
function Papers() {
  const t = useT();
  return <Empty title={t("place.papers")} />;
}

export const route: ScreenRoute = {
  path: "/papers",
  element: <Papers />,
  place: "papers",
};
