import { useT } from "../../app/i18n";
import type { ScreenRoute } from "../../app/routes";
import { Empty } from "../../app/Shell";

/** Firstrun: an empty screen until its slice fills it (docs/redesign/screens.md). */
function Firstrun() {
  const t = useT();
  return <Empty title={t("firstrun.title")} />;
}

export const route: ScreenRoute = {
  path: "/firstrun",
  element: <Firstrun />,
  chrome: "plain",
};
