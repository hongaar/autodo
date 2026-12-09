import { useT } from "../../app/i18n";
import type { ScreenRoute } from "../../app/routes";
import { Empty } from "../../app/Shell";

/** Find: an empty screen until its slice fills it (docs/redesign/screens.md). */
function Find() {
  const t = useT();
  return <Empty title={t("find.title")} />;
}

export const route: ScreenRoute = {
  path: "/find",
  element: <Find />,
};
