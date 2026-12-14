import { useLocation } from "react-router";
import { useT } from "../../app/i18n";
import type { ScreenRoute } from "../../app/routes";
import { Waiting } from "../../ui/Waiting";
import { OfficeFrame } from "../office/Office";
import { All } from "./All";
import { AsText } from "./AsText";
import styles from "./settings.module.css";
import { useSettings } from "./useSettings";

type View = "all" | "text";

/** Settings (screens.md 9): every setting raw, as a table or as text, from one store (CFG-017, CFG-018). */
function Settings({ view }: { view: View }) {
  const t = useT();
  const location = useLocation();
  const store = useSettings();
  return (
    <OfficeFrame current="settings">
      <div className={styles.screen} data-settings={view} key={location.pathname}>
        <h2 className={styles.title}>{t("settings.title")}</h2>
        <p className={styles.intro}>{t("settings.intro")}</p>
        {store.failed && <p role="alert">{t("settings.failed")}</p>}
        {!store.settings && !store.failed && <Waiting line={t("settings.loading")} />}
        {store.settings && view === "all" && <All store={store} />}
        {store.settings && view === "text" && <AsText store={store} />}
      </div>
    </OfficeFrame>
  );
}

export const route: ScreenRoute[] = [
  { path: "/settings", element: <Settings view="all" />, chrome: "plain" },
  { path: "/settings/text", element: <Settings view="text" />, chrome: "plain" },
];
