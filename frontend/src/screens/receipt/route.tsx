import { useT } from "../../app/i18n";
import type { ScreenRoute } from "../../app/routes";
import { Empty } from "../../app/Shell";

/** Receipt: an empty screen until its slice fills it (docs/redesign/screens.md). */
function Receipt() {
  const t = useT();
  return <Empty title={t("receipt.title")} />;
}

export const route: ScreenRoute = {
  path: "/receipt",
  element: <Receipt />,
  place: "today",
};
