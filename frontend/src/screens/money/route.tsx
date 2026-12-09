import { useT } from "../../app/i18n";
import type { ScreenRoute } from "../../app/routes";
import { Empty } from "../../app/Shell";

/** Money: an empty screen until its slice fills it (docs/redesign/screens.md). */
function Money() {
  const t = useT();
  return <Empty title={t("place.money")} />;
}

export const route: ScreenRoute = {
  path: "/money",
  element: <Money />,
  place: "money",
};
