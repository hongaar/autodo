import { createContext, type ReactNode, useContext, useState } from "react";
import { createPortal } from "react-dom";
import { Link, Outlet, useLocation, useMatches, useNavigationType, useSearchParams } from "react-router";
import { FindField, FindFieldProvider } from "../ui/FindField";
import { Icon, type IconName } from "../ui/Icon";
import { StepsContext } from "../ui/useDeal";
import { useHop } from "../ui/useHop";
import { useWide } from "../ui/useWide";
import { useT } from "./i18n";
import { ScreenTopic, type Topic } from "./live";
import { AreaSwitch, YourMenu } from "./Menus";
import { Moves } from "./Moves";
import type { PlaceName, ScreenRoute } from "./routes";
import styles from "./Shell.module.css";
import { useShell } from "./shell-state";
import { useAway } from "./useAway";

/** The places. In the phone's bar the two you open most are words, and the others are their icon (UIX-025). */
const PLACES: { name: PlaceName; to: string; icon?: IconName }[] = [
  { name: "today", to: "/" },
  { name: "calendar", to: "/calendar" },
  { name: "mail", to: "/mail", icon: "envelope-simple" },
  { name: "papers", to: "/papers", icon: "file-text" },
  { name: "money", to: "/money", icon: "coins" },
];

function Places({ current, wide }: { current: PlaceName | undefined; wide: boolean }) {
  const t = useT();
  const row = useHop<HTMLElement>(current);
  return (
    <nav ref={row} aria-label={t("nav.label")} className={wide ? styles.railNav : styles.tabs}>
      {PLACES.map(({ name, to, icon }) => (
        <Link
          key={name}
          to={to}
          aria-current={current === name ? "page" : undefined}
          data-hop={name}
          className={`${wide ? styles.railPlace : styles.tab} ${current === name ? styles.currentPlace : ""}`}
        >
          {icon && !wide ? (
            <>
              <Icon name={icon} size={24} />
              <span className="visually-hidden">{t(`place.${name}`)}</span>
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
 * One screen; another place makes a new one, while opening an item inside the same place (a card, a mail) or another
 * section of the Back office does not. It remembers where its rows of choices were, so a step in it is dealt from the
 * side you go to and arriving is not (`useDeal`).
 */
function Screen({ children }: { children: ReactNode }) {
  const { pathname } = useLocation();
  const route = useMatches().at(-1)?.handle as ScreenRoute | undefined;
  const office = /^\/(office|settings)(\/|$)/.test(pathname) ? "office" : undefined;
  // An item opened in a screen changes the address below its first part (/gallery/vos, /mail/12): same screen.
  return (
    <Remembering key={route?.place ?? office ?? `/${pathname.split("/")[1] ?? ""}`}>{children}</Remembering>
  );
}

function Remembering({ children }: { children: ReactNode }) {
  const [steps] = useState(() => new Map<string, number | string>());
  return (
    <StepsContext.Provider value={steps}>
      <div data-screen-change>{children}</div>
    </StepsContext.Provider>
  );
}

/** The daily app's frame (UIX-025): a top row and a bottom bar on a phone, the rail on a wide screen. */
export function Shell() {
  return (
    <FindFieldProvider>
      <WithTopic>
        <Moving>
          <Frame />
        </Moving>
      </WithTopic>
    </FindFieldProvider>
  );
}

/** Tells the page where it is, so it moves when that changes (UIX-033). */
function Moving({ children }: { children: ReactNode }) {
  const { shell, area, stock } = useShell();
  const { pathname } = useLocation();
  return (
    <Moves
      path={pathname}
      pushed={useNavigationType() === "PUSH"}
      area={shell ? area : undefined}
      stock={stock}
    >
      {children}
    </Moves>
  );
}

/** What makes the answers of the screen on show stale (UIX-032): its place, Settings, or the Back office. */
function WithTopic({ children }: { children: ReactNode }) {
  const route = useMatches().at(-1)?.handle as ScreenRoute | undefined;
  const { pathname } = useLocation();
  const topic: Topic | undefined =
    route?.path === "/find"
      ? undefined
      : (route?.place ?? (pathname.startsWith("/settings") ? "settings" : "office"));
  return <ScreenTopic.Provider value={topic}>{children}</ScreenTopic.Provider>;
}

function Frame() {
  const wide = useWide();
  const { several } = useShell();
  const away = useAway();
  const matches = useMatches();
  const route = matches.at(-1)?.handle as ScreenRoute | undefined;
  const place = route?.place;
  const finding = route?.path === "/find";
  const [params] = useSearchParams();
  // In Find, the field names the place Find looks in, until "Everywhere" is pressed.
  const scope = finding ? params.get("in") : place;
  const findIn = scope === "mail" || scope === "papers" || scope === "money" ? scope : undefined;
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
        <aside className={styles.rail} data-rail>
          <Wordmark />
          <Places current={place} wide />
          <div className={styles.railFoot}>
            <AreaSwitch />
            <YourMenu wide />
          </div>
        </aside>
        <div className={styles.page} data-frame data-fill={route?.fill || undefined}>
          <div className={styles.findTop} data-strip>
            <FindField place={findIn} finding={finding} />
            <div ref={setNote} className={styles.topNote} />
          </div>
          <main className={styles.main} data-page>
            <span data-sheet-edge aria-hidden="true" />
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
    <div className={styles.phone} data-frame>
      <header className={styles.top} data-strip data-phone-top data-away={away || undefined}>
        <FindField place={findIn} finding={finding} areas={several ? <AreaSwitch inField /> : undefined} />
        <YourMenu wide={false} />
      </header>
      <main className={styles.main} data-page>
        <span data-sheet-edge aria-hidden="true" />
        <Screen>
          <Outlet />
        </Screen>
      </main>
      <footer className={styles.bar} data-strip data-phone-bar>
        <Places current={place} wide={false} />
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
