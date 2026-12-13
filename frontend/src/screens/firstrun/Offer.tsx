import { useState } from "react";
import { ApiError, client } from "../../app/api";
import { useT } from "../../app/i18n";
import { createPasskey, deviceLabel } from "../../app/passkeys";
import { Button } from "../../ui/Button";
import { type Endpoints as OfficeEndpoints, endpoints as officeEndpoints } from "../office/contract";
import styles from "./firstrun.module.css";

const office = client<OfficeEndpoints>(officeEndpoints);

type Step = "ask" | "busy" | "added" | "no_prf" | "failed";

/** Add a passkey on this device, or Not now (CFG-031): after a password login, and at the end of setting up. */
export function PasskeyOffer({
  to,
  setup = false,
  onLeave,
}: {
  to: string;
  setup?: boolean;
  onLeave: (to: string) => void;
}) {
  const t = useT();
  const [step, setStep] = useState<Step>("ask");
  const add = async () => {
    setStep("busy");
    try {
      const { options } = await office.call("office.passkey_options");
      const { credential, prf } = await createPasskey(options);
      await office.call("office.add_passkey", { body: { credential, prf, label: deviceLabel() } });
      setStep("added");
    } catch (error) {
      setStep(error instanceof ApiError && error.code === "no_prf" ? "no_prf" : "failed");
    }
  };
  return (
    <div data-view={setup ? "setup-passkey" : "passkey-offer"}>
      <h1 className={styles.question}>{t(setup ? "offer.setup_title" : "offer.title")}</h1>
      <p className={styles.big}>{t("offer.line")}</p>
      {step === "added" ? (
        <>
          <p className={styles.big} role="status">
            {t("offer.added")}
          </p>
          <Button kind="open" onClick={() => onLeave(to)}>
            {t("offer.go_on")}
          </Button>
        </>
      ) : (
        <>
          {(step === "no_prf" || step === "failed") && (
            <p className={styles.big} role="alert">
              {t(`offer.${step}`)}
            </p>
          )}
          <div className={styles.row}>
            <Button kind="open" onClick={() => void add()} disabled={step === "busy"}>
              {t("offer.add")}
            </Button>
            <Button kind="plain" onClick={() => onLeave(to)}>
              {t("offer.not_now")}
            </Button>
          </div>
        </>
      )}
    </div>
  );
}
