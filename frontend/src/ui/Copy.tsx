import { type ReactNode, useState } from "react";
import { useT } from "../app/i18n";
import { Out } from "./Button";
import styles from "./Copy.module.css";

/** A value to copy, its key above it; `wrote` marks a key autodo wrote itself, in the language it wrote in. */
export function CopyRow({ item, wrote = false }: { item: { key: string; value: string }; wrote?: boolean }) {
  const t = useT();
  const [copied, setCopied] = useState(false);
  return (
    <div className={styles.copyRow} data-copy={item.key}>
      <div className={styles.copyText}>
        <span className={styles.copyKey} data-autodo-wrote={wrote || undefined}>
          {item.key}
        </span>
        <span className={styles.copyValue}>{item.value}</span>
      </div>
      <button
        type="button"
        className={`${styles.copy} ${copied ? styles.copied : ""}`}
        aria-label={`${t("action.copy")}: ${item.key}`}
        onClick={() => {
          void navigator.clipboard?.writeText(item.value).catch(() => {});
          setCopied(true);
        }}
      >
        {copied ? t("action.copied") : t("action.copy")}
      </button>
    </div>
  );
}

/** A Copy button for a value shown elsewhere on the screen; `label` names it for screen readers. */
export function CopyButton({ text, label }: { text: string; label: string }) {
  const t = useT();
  const [copied, setCopied] = useState(false);
  return (
    <button
      type="button"
      className={`${styles.copy} ${copied ? styles.copied : ""}`}
      aria-label={`${t("action.copy")}: ${label}`}
      data-copy-button
      onClick={() => {
        void navigator.clipboard?.writeText(text).catch(() => {});
        setCopied(true);
      }}
    >
      {copied ? t("action.copied") : t("action.copy")}
    </button>
  );
}

/** An ink-edged button that leaves the app (prototype GO); `newTab` opens a web page beside autodo. */
export function GoLink({
  href,
  newTab = true,
  children,
}: {
  href: string;
  newTab?: boolean;
  children: ReactNode;
}) {
  return (
    <a
      className={styles.go}
      href={href}
      target={newTab ? "_blank" : undefined}
      rel={newTab ? "noopener noreferrer" : undefined}
    >
      {children}
      <Out />
    </a>
  );
}
