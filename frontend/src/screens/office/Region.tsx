import { useT } from "../../app/i18n";
import { Waiting } from "../../ui/Waiting";
import { useSettings } from "../settings/useSettings";
import { Group, SectionHead } from "./parts";
import { SettingRow } from "./SettingRows";

/** Regional settings (CFG-037): the language (LNG-001) and the time format (LNG-012), for everyone here. */
export function Region() {
  const t = useT();
  const store = useSettings();
  return (
    <>
      <SectionHead title={t("office.section.region")} intro={t("region.intro")} />
      {store.failed && <p role="alert">{t("settings.failed")}</p>}
      {!store.settings && !store.failed && <Waiting line={t("settings.loading")} />}
      {store.settings && (
        <>
          <Group name={t("region.group.language")}>
            <SettingRow store={store} settingKey="region.language" />
          </Group>
          <Group name={t("region.group.time")}>
            <SettingRow store={store} settingKey="region.time_format" />
          </Group>
        </>
      )}
    </>
  );
}
