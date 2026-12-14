import { type ReactNode, useCallback, useState } from "react";
import { Link, useParams } from "react-router";
import { client } from "../../app/api";
import { useT } from "../../app/i18n";
import { useAnswer } from "../../app/useAnswer";
import { useWide } from "../../ui/useWide";
import { type Endpoints as SettingsEndpoints, endpoints as settingsEndpoints } from "../settings/contract";
import { Areas } from "./Areas";
import { Connections } from "./Connections";
import type { Home } from "./contract";
import { Did } from "./Did";
import { Installation } from "./Installation";
import { Know } from "./Know";
import { May, mayState } from "./May";
import styles from "./Office.module.css";
import { Privacy } from "./Privacy";
import { Profile } from "./Profile";
import { api, useFormat } from "./parts";

const settingsApi = client<SettingsEndpoints>(settingsEndpoints);

export const SECTIONS = [
  "did",
  "may",
  "know",
  "connections",
  "areas",
  "privacy",
  "installation",
  "profile",
  "settings",
] as const;
export type Section = (typeof SECTIONS)[number];

type T = ReturnType<typeof useT>;

/** Each section's line of state (CFG-007), from the home's answer and the sections' own answers. */
function stateLines(
  t: T,
  f: ReturnType<typeof useFormat>,
  home: Home | undefined,
  may: string | undefined,
  changed: number | undefined,
) {
  const lines: Partial<Record<Section, string>> = {};
  if (home) {
    const { did, know, connections: c, privacy, installation, areas } = home;
    lines.did = t("office.state.did", {
      count: did.since_yesterday,
      back: did.put_back
        ? t("office.state.did.back", { count: did.put_back })
        : t("office.state.did.nothing_back"),
    });
    lines.know = t("office.state.know", {
      facts: know.facts,
      rules: know.rules,
      learned: know.learned_this_week,
    });
    const backup = c.backup_at ? t("office.state.connections.backup", { time: f.time(c.backup_at) }) : "";
    lines.connections = [
      t("office.state.connections", {
        mailboxes: t("office.state.connections.mailboxes", { count: c.mailboxes }),
        services: t("office.state.connections.services", { count: c.services }),
        backup,
      }),
      c.needs_you ? t("office.state.connections.needs_you", { count: c.needs_you }) : "",
    ]
      .filter(Boolean)
      .join(" ");
    lines.areas = t("office.state.areas", {
      names: new Intl.ListFormat(f.locale, { type: "conjunction" }).format(areas.names),
      default: areas.default,
    });
    lines.privacy = t(privacy.hide_names ? "office.state.privacy.on" : "office.state.privacy.off", {
      spent: f.money(privacy.spent),
    });
    const update = installation.newer
      ? t("office.state.installation.newer", { newer: installation.newer })
      : t("office.state.installation.up_to_date");
    lines.installation = [
      t("office.state.installation", { name: installation.name, version: installation.version, update }),
      installation.needs_you
        ? t("office.state.installation.needs_you", { count: installation.needs_you })
        : "",
    ]
      .filter(Boolean)
      .join(" ");
  }
  if (may) lines.may = may;
  if (changed !== undefined) {
    lines.settings = changed
      ? t("office.state.settings", { count: changed })
      : t("office.state.settings.none");
  }
  return lines;
}

function Menu({
  current,
  lines,
  wide,
}: {
  current: Section | undefined;
  lines: Partial<Record<Section, string>>;
  wide: boolean;
}) {
  const t = useT();
  return (
    <nav aria-label={t("office.sections")}>
      <ul className={styles.menu}>
        {SECTIONS.map((s) => (
          <li key={s}>
            <Link
              to={s === "settings" ? "/settings" : `/office/${s}`}
              className={styles.entry}
              aria-current={current === s ? "page" : undefined}
              data-section={s}
            >
              <span className={styles.entryName}>{t(`office.section.${s}`)}</span>
              {(!wide || current === undefined) && lines[s] && (
                <span className={styles.entryState}>{lines[s]}</span>
              )}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}

function Body({ section, changed }: { section: Section; changed: () => void }): ReactNode {
  switch (section) {
    case "did":
      return <Did />;
    case "may":
      return <May onChange={changed} />;
    case "know":
      return <Know onChange={changed} />;
    case "connections":
      return <Connections onChange={changed} />;
    case "areas":
      return <Areas onChange={changed} />;
    case "privacy":
      return <Privacy />;
    case "installation":
      return <Installation onChange={changed} />;
    case "profile":
      return <Profile />;
    default:
      return null;
  }
}

/**
 * The Back office's frame (CFG-007): plain, apart from the daily app. On a phone the home is the list of
 * sections and a section is a page of its own; on a wide screen the sections are a menu on the left.
 */
export function OfficeFrame({
  current,
  round = 0,
  children,
}: {
  current: Section | undefined;
  round?: number;
  children?: ReactNode;
}) {
  const t = useT();
  const f = useFormat();
  const wide = useWide();
  const home = useAnswer(() => api.call("office.home"), [round]);
  const may = useAnswer(() => api.call("office.may"), [round]);
  const settings = useAnswer(() => settingsApi.call("settings.list"), [round]);
  const differ = settings.data?.settings.filter((s) => s.value !== s.default).length;
  const lines = stateLines(t, f, home.data, may.data ? mayState(t, may.data) : undefined, differ);
  return (
    <div className={styles.office} data-office data-plain>
      <header className={styles.top}>
        <h1 className={styles.title}>
          <span aria-hidden="true">{t("app.name")} · </span>
          {t("office.title")}
        </h1>
        <Link to="/" className={styles.back}>
          {t("office.back_today")}
        </Link>
      </header>
      {wide ? (
        <div className={styles.wide}>
          <Menu current={current} lines={lines} wide />
          <main className={styles.section}>{children}</main>
        </div>
      ) : current ? (
        <main className={styles.section}>
          <p>
            <Link to="/office" className={styles.back}>
              <span aria-hidden="true">‹ </span>
              {t("office.back_home")}
            </Link>
          </p>
          {children}
        </main>
      ) : (
        <main>
          <Menu current={undefined} lines={lines} wide={false} />
        </main>
      )}
    </div>
  );
}

/** The Back office at `/office` and `/office/<section>`; Settings has its own address. */
export function Office() {
  const wide = useWide();
  const params = useParams();
  const section = SECTIONS.find((s) => s === params.section && s !== "settings");
  const [round, setRound] = useState(0);
  const changed = useCallback(() => setRound((n) => n + 1), []);
  const shown: Section | undefined = section ?? (wide ? "did" : undefined);
  return (
    <OfficeFrame current={shown} round={round}>
      {shown && <Body section={shown} changed={changed} />}
    </OfficeFrame>
  );
}
