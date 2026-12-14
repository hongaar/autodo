import { useLocation, useNavigate } from "react-router";
import { useT } from "../../app/i18n";
import type { ScreenRoute } from "../../app/routes";
import { FilterRow } from "../../ui/Pill";
import { Waiting } from "../../ui/Waiting";
import { OfficeFrame } from "../office/Office";
import { All } from "./All";
import { AsText } from "./AsText";
import { Short } from "./Short";
import styles from "./settings.module.css";
import { useSettings } from "./useSettings";

type View = "short" | "all" | "text";

/** Settings (screens.md 9): one store, three views of it; a change in one shows in the others. */
function Settings({ view }: { view: View }) {
  const t = useT();
  const navigate = useNavigate();
  const location = useLocation();
  const store = useSettings();
  return (
    <OfficeFrame current="settings">
      <div className={styles.screen} data-settings={view} key={location.pathname}>
        <h2 className={styles.title}>{t("settings.title")}</h2>
        <FilterRow
          label={t("settings.tabs")}
          value={view === "short" ? "short" : "all"}
          onChange={(chosen) => navigate(chosen === "short" ? "/settings" : "/settings/all")}
          choices={[
            { value: "short", label: t("settings.tab.short") },
            { value: "all", label: t("settings.tab.all") },
          ]}
        />
        {store.failed && <p role="alert">{t("settings.failed")}</p>}
        {!store.settings && !store.failed && <Waiting line={t("settings.loading")} />}
        {store.settings && view === "short" && <Short store={store} />}
        {store.settings && view === "all" && <All store={store} />}
        {store.settings && view === "text" && <AsText store={store} />}
      </div>
    </OfficeFrame>
  );
}

export const route: ScreenRoute[] = [
  { path: "/settings", element: <Settings view="short" />, chrome: "plain" },
  { path: "/settings/all", element: <Settings view="all" />, chrome: "plain" },
  { path: "/settings/text", element: <Settings view="text" />, chrome: "plain" },
];
