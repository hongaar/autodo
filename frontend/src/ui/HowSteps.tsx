import { useState } from "react";
import { Link } from "react-router";
import { useT } from "../app/i18n";
import { placePath } from "../app/places";
import { Out } from "./Button";
import copy from "./Copy.module.css";
import styles from "./HowSteps.module.css";
import { Icon } from "./Icon";

/** What a step offers (BRF-026): `label` is the site, the value or the paper's title it names. */
export interface StepAction {
  kind: "open" | "copy" | "call" | "write" | "paper";
  value: string;
  label: string;
  /** The sender's site, when a link goes to another one. */
  came_from: string | null;
}

export interface HowStep {
  text: string;
  actions: StepAction[];
}

/** One button; nothing opens, calls or is sent without a press. */
function Action({ action }: { action: StepAction }) {
  const t = useT();
  const [copied, setCopied] = useState(false);
  const { kind, value, label } = action;
  if (kind === "copy") {
    return (
      <button
        type="button"
        className={`${styles.action} ${copied ? copy.copied : ""}`}
        data-step-action={kind}
        onClick={() => {
          void navigator.clipboard?.writeText(value).catch(() => {});
          setCopied(true);
        }}
      >
        {copied ? t("action.copied") : t("step.copy", { name: label })}
      </button>
    );
  }
  if (kind === "paper") {
    return (
      <Link to={placePath("papers", value)} className={styles.action} data-step-action={kind}>
        {t("step.open", { name: label })}
        <Icon name="arrow-right" size={17} />
      </Link>
    );
  }
  const href = { open: value, call: `tel:${value.replace(/[^\d+]/g, "")}`, write: `mailto:${value}` }[kind];
  const words = { open: "step.open", call: "step.call", write: "step.write" }[kind];
  return (
    <a
      className={styles.action}
      href={href}
      data-step-action={kind}
      {...(kind === "open" ? { target: "_blank", rel: "noopener noreferrer" } : {})}
    >
      {t(words, { name: label })}
      <Out />
    </a>
  );
}

/** The steps under How to do it, each with its own buttons (prototype STEPACTS). */
export function HowSteps({ steps }: { steps: HowStep[] }) {
  const t = useT();
  return (
    <ol className={styles.steps}>
      {steps.map((step, i) => {
        const from = step.actions.find((a) => a.came_from)?.came_from;
        return (
          <li key={step.text}>
            <span className={styles.number} aria-hidden="true">
              {i + 1}.
            </span>
            <div className={styles.body}>
              <span>{step.text}</span>
              {step.actions.length > 0 && (
                <div className={styles.actions}>
                  {step.actions.map((action) => (
                    <Action key={`${action.kind}:${action.value}`} action={action} />
                  ))}
                </div>
              )}
              {from && (
                <p className={styles.from} data-came-from>
                  <Icon name="warning" size={18} />
                  <span>{t("step.came_from", { site: from })}</span>
                </p>
              )}
            </div>
          </li>
        );
      })}
    </ol>
  );
}
