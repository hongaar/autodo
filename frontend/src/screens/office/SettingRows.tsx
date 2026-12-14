import { useId, useState } from "react";
import { useT } from "../../app/i18n";
import { Control } from "../settings/Control";
import { settingHelp, settingName } from "../settings/model";
import type { Store } from "../settings/useSettings";
import styles from "./Office.module.css";
import { Row } from "./parts";

/** One setting as a Back office row: its name, help and control, applied at once (CFG-037, CFG-039). */
export function SettingRow({ store, settingKey }: { store: Store; settingKey: string }) {
  const t = useT();
  const help = useId();
  const [refusal, setRefusal] = useState<string | null>(null);
  const setting = store.byKey(settingKey);
  if (!setting) return null;
  const name = settingName(t, setting);
  return (
    <Row testId={settingKey} title={name} line={<span id={help}>{settingHelp(t, setting)}</span>}>
      <div className={styles.setting}>
        <Control
          setting={setting}
          label={name}
          describedBy={help}
          onSet={(value) => store.set(setting.key, value)}
          onRefusal={setRefusal}
        />
        {refusal && (
          <p role="alert" className={styles.refusal} data-refusal>
            {refusal}
          </p>
        )}
      </div>
    </Row>
  );
}
