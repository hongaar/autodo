import { createContext, type ReactNode, useContext, useState } from "react";
import { createPortal } from "react-dom";
import { Link, Outlet, useLocation, useMatches } from "react-router";
import { FindField } from "../ui/FindField";
import { useWide } from "../ui/useWide";
import { useT } from "./i18n";
import { AreaSwitch, YourMenu } from "./Menus";
import type { PlaceName, ScreenRoute } from "./routes";
import styles from "./Shell.module.css";

/** The places; Calendar sits below Today in the rail only, the phone bar keeps its four tabs (UIX-025). */
const PLACES: { name: PlaceName; to: string; wideOnly?: boolean }[] = [
  { name: "today", to: "/" },
  { name: "calendar", to: "/calendar", wideOnly: true },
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
      {PLACES.filter((p) => wide || !p.wideOnly).map(({ name, to }) => (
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

/** Where a screen may put a short note on the right of the find field, on a wide screen (the date on Today). */
const TopNoteContext = createContext<HTMLElement | null>(null);

/** A note next to the find field on a wide screen; in place on a phone, where there is no room up there. */
export function TopNote({ children }: { children: ReactNode }) {
  const target = useContext(TopNoteContext);
  return target ? createPortal(children, target) : <>{children}</>;
}

/**
 * A screen fades in when you go to another place or section (guidelines §4 Motion); opening an item inside the
 * same place (a card, a mail) does not move the page under it.
 */
function Screen({ children }: { children: ReactNode }) {
  const { pathname } = useLocation();
  const route = useMatches().at(-1)?.handle as ScreenRoute | undefined;
  const office = pathname.match(/^\/(office|settings)(\/[^/]+)?/)?.[0];
  // An item opened in a screen changes the address below its first part (/gallery/vos, /mail/12): same screen.
  const key = route?.place ?? office ?? `/${pathname.split("/")[1] ?? ""}`;
  return (
    <div key={key} className={styles.screen} data-screen-change>
      {children}
    </div>
  );
}

/** The daily app's frame (UIX-025): a bottom bar on a phone, the rail on a wide screen. */
export function Shell() {
  const wide = useWide();
  const matches = useMatches();
  const route = matches.at(-1)?.handle as ScreenRoute | undefined;
  const place = route?.place;
  const findIn = place === "mail" || place === "papers" || place === "money" ? place : undefined;
  const [note, setNote] = useState<HTMLDivElement | null>(null);
  if (route?.chrome === "plain")
    return (
      <Screen>
        <Outlet />
      </Screen>
    );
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
        <div className={styles.page} data-fill={route?.fill || undefined}>
          {route?.path !== "/find" && (
            <div className={styles.findTop}>
              <FindField place={findIn} />
              <div ref={setNote} className={styles.topNote} />
            </div>
          )}
          <main className={styles.main}>
            <TopNoteContext.Provider value={note}>
              <Screen>
                <Outlet />
              </Screen>
            </TopNoteContext.Provider>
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
        <Screen>
          <Outlet />
        </Screen>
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
