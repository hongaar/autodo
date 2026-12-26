import { type ReactNode, useCallback, useState } from "react";
import { Link, useParams } from "react-router";
import { client } from "../../app/api";
import { useT } from "../../app/i18n";
import { useAnswer } from "../../app/useAnswer";
import { BackMark } from "../../ui/Button";
import { useDeal } from "../../ui/useDeal";
import { useHop } from "../../ui/useHop";
import { useWide } from "../../ui/useWide";
import { type Endpoints as SettingsEndpoints, endpoints as settingsEndpoints } from "../settings/contract";
import { Areas } from "./Areas";
import { Connections } from "./Connections";
import type { Home } from "./contract";
import { Installation } from "./Installation";
import { Know } from "./Know";
import { Logbook } from "./Logbook";
import { May, mayState } from "./May";
import styles from "./Office.module.css";
import { Privacy } from "./Privacy";
import { api, daysAgo, useFormat, wallClock } from "./parts";
import { Region } from "./Region";

const settingsApi = client<SettingsEndpoints>(settingsEndpoints);

export const SECTIONS = [
  "may",
  "know",
  "connections",
  "areas",
  "region",
  "privacy",
  "installation",
  "logbook",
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
  region: { language: string; time_format: string } | undefined,
) {
  const lines: Partial<Record<Section, string>> = {};
  if (home) {
    const { logbook, know, connections: c, privacy, installation, areas } = home;
    const last = logbook.last && wallClock(logbook.last);
    const ago = last && daysAgo(last);
    lines.logbook = t("office.state.logbook", {
      count: logbook.since_yesterday,
      last: last
        ? t(`office.state.logbook.last${ago === 0 ? "_today" : ago === 1 ? "_yesterday" : ""}`, {
            time: f.time(last),
            day: f.day(last),
          })
        : "",
    }).trim();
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
    lines.areas = areas.default
      ? t("office.state.areas", {
          names: new Intl.ListFormat(f.locale, { type: "conjunction" }).format(areas.names),
          default: areas.default,
        })
      : t("office.state.areas.none");
    lines.privacy = t(privacy.hide_names ? "office.state.privacy.on" : "office.state.privacy.off", {
      spent: f.money(privacy.spent),
    });
    if (privacy.recording) lines.privacy += ` ${t("office.state.privacy.recording")}`;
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
  if (region)
    lines.region = t("office.state.region", {
      language: t(`region.language.${region.language}`),
      time: t(`region.time_format.${region.time_format}`),
    });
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
  const row = useHop<HTMLElement>(wide ? current : undefined, "office");
  return (
    <nav ref={row} aria-label={t("office.sections")}>
      <ul className={styles.menu}>
        {SECTIONS.map((s) => (
          <li key={s}>
            <Link
              to={s === "settings" ? "/settings" : `/office/${s}`}
              className={styles.entry}
              aria-current={current === s ? "page" : undefined}
              data-section={s}
              data-hop={s}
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
    case "may":
      return <May onChange={changed} />;
    case "know":
      return <Know onChange={changed} />;
    case "connections":
      return <Connections onChange={changed} />;
    case "areas":
      return <Areas onChange={changed} />;
    case "region":
      return <Region />;
    case "privacy":
      return <Privacy />;
    case "installation":
      return <Installation onChange={changed} />;
    case "logbook":
      return <Logbook />;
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
  const value = (key: string) => String(settings.data?.settings.find((s) => s.key === key)?.value ?? "");
  const region = settings.data
    ? { language: value("region.language"), time_format: value("region.time_format") }
    : undefined;
  const dealt = useDeal<HTMLDivElement>(current ? SECTIONS.indexOf(current) : -1, "office");
  const lines = stateLines(t, f, home.data, may.data ? mayState(t, may.data) : undefined, differ, region);
  return (
    <div className={styles.office} data-office data-plain>
      <header className={styles.top}>
        <Link to="/" className={styles.back}>
          <BackMark />
          {t("office.back_today")}
        </Link>
        <h1 className={styles.title}>
          <span aria-hidden="true">{t("app.name")} · </span>
          {t("office.title")}
        </h1>
      </header>
      {wide ? (
        <div className={styles.wide}>
          <Menu current={current} lines={lines} wide />
          <div ref={dealt}>
            <main className={styles.section}>{children}</main>
          </div>
        </div>
      ) : (
        <div ref={dealt}>
          {current ? (
            <main className={styles.section} key="section">
              <p>
                <Link to="/office" className={styles.back}>
                  <BackMark />
                  {t("office.back_home")}
                </Link>
              </p>
              {children}
            </main>
          ) : (
            <main key="home">
              <Menu current={undefined} lines={lines} wide={false} />
            </main>
          )}
        </div>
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
  const shown: Section | undefined = section ?? (wide ? "may" : undefined);
  return (
    <OfficeFrame current={shown} round={round}>
      {shown && <Body section={shown} changed={changed} />}
    </OfficeFrame>
  );
}
