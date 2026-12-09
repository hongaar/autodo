import { useT } from "../../app/i18n";
import type { ScreenRoute } from "../../app/routes";
import { Empty } from "../../app/Shell";

/** Settings: an empty screen until its slice fills it (docs/redesign/screens.md). */
function Settings() {
  const t = useT();
  return <Empty title={t("settings.title")} />;
}

export const route: ScreenRoute = {
  path: "/settings",
  element: <Settings />,
  chrome: "plain",
};
