import { useT } from "../../app/i18n";
import type { ScreenRoute } from "../../app/routes";
import { Empty } from "../../app/Shell";

/** Mail: an empty screen until its slice fills it (docs/redesign/screens.md). */
function Mail() {
  const t = useT();
  return <Empty title={t("place.mail")} />;
}

export const route: ScreenRoute = {
  path: "/mail",
  element: <Mail />,
  place: "mail",
};
