import type { ReactNode } from "react";
import { Link, Outlet, useMatches } from "react-router";
import { FindField } from "../ui/FindField";
import { useWide } from "../ui/useWide";
import { useT } from "./i18n";
import { AreaSwitch, YourMenu } from "./Menus";
import type { PlaceName, ScreenRoute } from "./routes";
import styles from "./Shell.module.css";

const PLACES: { name: PlaceName; to: string }[] = [
  { name: "today", to: "/" },
  { name: "mail", to: "/mail" },
  { name: "papers", to: "/papers" },
  { name: "money", to: "/money" },
];

/** Today's tab: a pen-drawn house, named for assistive technology (guidelines §4, Layout). */
function House() {
  return (
    <svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true" className={styles.house}>
      <path
        d="M3.5 11.2 12 4l8.6 7.3M6 9.6v9.7h4.6v-5.4h3v5.4H18V9.4"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function Places({ current, wide }: { current: PlaceName | undefined; wide: boolean }) {
  const t = useT();
  return (
    <nav aria-label={t("nav.label")} className={wide ? styles.railNav : styles.tabs}>
      {PLACES.map(({ name, to }) => (
        <Link
          key={name}
          to={to}
          aria-current={current === name ? "page" : undefined}
          className={`${wide ? styles.railPlace : styles.tab} ${current === name ? styles.currentPlace : ""}`}
        >
          {name === "today" && !wide ? (
            <>
              <House />
              <span className="visually-hidden">{t("place.today")}</span>
            </>
          ) : (
            t(`place.${name}`)
          )}
        </Link>
      ))}
    </nav>
  );
}

function Wordmark() {
  const t = useT();
  return (
    <Link to="/" className={styles.wordmark}>
      {t("app.name")}
    </Link>
  );
}

/** The daily app's frame (UIX-025): a bottom bar on a phone, the rail on a wide screen. */
export function Shell() {
  const wide = useWide();
  const matches = useMatches();
  const route = matches.at(-1)?.handle as ScreenRoute | undefined;
  const place = route?.place;
  const findIn = place === "mail" || place === "papers" || place === "money" ? place : undefined;
  if (route?.chrome === "plain") return <Outlet />;
  if (wide) {
    return (
      <div className={styles.wide}>
        <aside className={styles.rail}>
          <Wordmark />
          <Places current={place} wide />
          <div className={styles.railFoot}>
            <AreaSwitch />
            <YourMenu wide />
          </div>
        </aside>
        <div className={styles.page}>
          {route?.path !== "/find" && (
            <div className={styles.findTop}>
              <FindField place={findIn} />
            </div>
          )}
          <main className={styles.main}>
            <Outlet />
          </main>
        </div>
      </div>
    );
  }
  return (
    <div className={styles.phone}>
      <header className={styles.top}>
        <AreaSwitch />
        <YourMenu wide={false} />
      </header>
      <main className={styles.main}>
        <Outlet />
      </main>
      <footer className={styles.bar}>
        <Places current={place} wide={false} />
        {route?.path !== "/find" && <FindField place={findIn} />}
      </footer>
    </div>
  );
}

/** An empty screen that its slice fills: the place's name, so the chain is visible end to end. */
export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <section data-empty-screen>
      <h1 className={styles.emptyTitle}>{title}</h1>
      {children}
    </section>
  );
}
