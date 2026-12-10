import { Fragment, type ReactNode } from "react";
import { client } from "../../app/api";
import { useT } from "../../app/i18n";
import { useAnswer } from "../../app/useAnswer";
import { Prose, Title } from "../../ui/Type";
import { type Endpoints, endpoints } from "./contract";
import styles from "./Tls.module.css";

const api = client<Endpoints>(endpoints);
const PEM = "/tls/autodo-ca.pem";
const CRT = "/tls/autodo-ca.crt";

/** A catalogue text with its `{name}` parts filled in by elements, such as a file name in code. */
function Parts({ text, parts }: { text: string; parts: Record<string, ReactNode> }) {
  const pieces = text.split(/\{(\w+)\}/);
  return (
    <>
      {pieces.map((piece, i) => (
        <Fragment key={i}>{i % 2 === 1 ? (parts[piece] ?? piece) : piece}</Fragment>
      ))}
    </>
  );
}

function Step({ id, children }: { id: string; children: ReactNode }) {
  return (
    <section className={styles.step} aria-labelledby={id}>
      <h2 id={id} className={styles.os}>
        {children}
      </h2>
    </section>
  );
}

/** How to trust this computer's certificate on another device (CTR-004.c). */
function Tls() {
  const t = useT();
  const answer = useAnswer(() => api.call("tls.get"), []);
  const raw = (key: string) => t(key);
  const em = (key: string) => <em>{t(key)}</em>;
  const code = (text: string) => <code>{text}</code>;
  const pem = code("autodo-ca.pem");
  const crt = code("autodo-ca.crt");
  return (
    <main className={styles.tls} data-screen="tls">
      <Title>{t("tls.title")}</Title>
      <Prose>{t("tls.intro")}</Prose>
      <Prose>{t("tls.check_fingerprint")}</Prose>
      <p>
        <code className={styles.fingerprint} data-testid="fingerprint">
          SHA-256 {answer.data?.fingerprint ?? ""}
        </code>
      </p>
      <Prose>
        <Parts
          text={raw("tls.download")}
          parts={{
            pem: (
              <a href={PEM} download>
                autodo-ca.pem
              </a>
            ),
            crt: (
              <a href={CRT} download>
                autodo-ca.crt
              </a>
            ),
          }}
        />
      </Prose>
      <Step id="windows">{t("tls.windows")}</Step>
      <ol className={styles.list}>
        <li>
          <Parts text={raw("tls.windows_open")} parts={{ file: pem, button: em("tls.windows_install") }} />
        </li>
        <li>
          <Parts
            text={raw("tls.windows_store")}
            parts={{
              user: em("tls.windows_current_user"),
              place: em("tls.windows_place"),
              store: em("tls.windows_root"),
            }}
          />
        </li>
        <li>{t("tls.windows_confirm")}</li>
      </ol>
      <Step id="macos">{t("tls.macos")}</Step>
      <ol className={styles.list}>
        <li>
          <Parts text={raw("tls.macos_open")} parts={{ file: pem, keychain: em("tls.macos_login") }} />
        </li>
        <li>
          <Parts
            text={raw("tls.macos_trust")}
            parts={{
              trust: em("tls.macos_trust_section"),
              setting: em("tls.macos_when_using"),
              value: em("tls.macos_always_trust"),
            }}
          />
        </li>
      </ol>
      <Step id="linux">{t("tls.linux")}</Step>
      <ul className={styles.list}>
        <li>
          <Parts
            text={raw("tls.linux_system")}
            parts={{
              path: code("/usr/local/share/ca-certificates/autodo-ca.crt"),
              command: code("sudo update-ca-certificates"),
            }}
          />
        </li>
        <li>
          <Parts text={raw("tls.linux_browsers")} parts={{ where: em("tls.linux_browsers_where") }} />
        </li>
      </ul>
      <Step id="android">{t("tls.android")}</Step>
      <ol className={styles.list}>
        <li>
          <Parts text={raw("tls.android_download")} parts={{ file: crt }} />
        </li>
        <li>
          <Parts text={raw("tls.android_install")} parts={{ where: em("tls.android_where") }} />
        </li>
      </ol>
      <Step id="ios">{t("tls.ios")}</Step>
      <ol className={styles.list}>
        <li>
          <Parts text={raw("tls.ios_open")} parts={{ file: code(CRT) }} />
        </li>
        <li>
          <Parts text={raw("tls.ios_install")} parts={{ where: em("tls.ios_install_where") }} />
        </li>
        <li>
          <Parts text={raw("tls.ios_trust")} parts={{ where: em("tls.ios_trust_where") }} />
        </li>
      </ol>
      <Prose>
        <Parts text={raw("tls.private_key")} parts={{ volume: code("/state") }} />
      </Prose>
    </main>
  );
}

export { Tls };
