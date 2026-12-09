import { useT } from "../../app/i18n";
import type { ScreenRoute } from "../../app/routes";
import { Empty } from "../../app/Shell";

/** Today: an empty screen until its slice fills it (docs/redesign/screens.md). */
function Today() {
  const t = useT();
  return <Empty title={t("place.today")} />;
}

export const route: ScreenRoute = {
  path: "/",
  element: <Today />,
  place: "today",
};
