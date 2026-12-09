import { useT } from "../../app/i18n";
import type { ScreenRoute } from "../../app/routes";
import { Empty } from "../../app/Shell";

/** Office: an empty screen until its slice fills it (docs/redesign/screens.md). */
function Office() {
  const t = useT();
  return <Empty title={t("office.title")} />;
}

export const route: ScreenRoute = {
  path: "/office",
  element: <Office />,
  chrome: "plain",
};
