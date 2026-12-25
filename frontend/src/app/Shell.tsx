import {
  createContext,
  type ReactNode,
  useContext,
  useEffect,
  useRef,
  useState,
  ViewTransition,
} from "react";
import { createPortal } from "react-dom";
import { Link, Outlet, useLocation, useMatches, useSearchParams } from "react-router";
import { FindField, FindFieldProvider } from "../ui/FindField";
import { useHop } from "../ui/useHop";
import { useWide } from "../ui/useWide";
import { useT } from "./i18n";
import { ScreenTopic, type Topic } from "./live";
import { AreaSwitch, YourMenu } from "./Menus";
import { canMove, isMoving } from "./moves";
import type { PlaceName, ScreenRoute } from "./routes";
import styles from "./Shell.module.css";
import { useShell } from "./shell-state";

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
  const row = useHop<HTMLElement>(current);
  return (
    <nav ref={row} aria-label={t("nav.label")} className={wide ? styles.railNav : styles.tabs}>
      {PLACES.filter((p) => wide || !p.wideOnly).map(({ name, to }) => (
        <Link
          key={name}
          to={to}
          aria-current={current === name ? "page" : undefined}
          data-hop={name}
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
 * One screen; another place or section makes a new one, while opening an item inside the same place (a card, a
 * mail) does not. It keeps still when the page moves as a whole (`moves.ts`, and `Moving` for Find) and in the Back
 * office, which deals its sections out itself; otherwise it fades in (guidelines §4 Motion).
 */
function Screen({ children, moving = false }: { children: ReactNode; moving?: boolean }) {
  const { pathname } = useLocation();
  const route = useMatches().at(-1)?.handle as ScreenRoute | undefined;
  const office = pathname.match(/^\/(office|settings)(\/[^/]+)?/)?.[0];
  // An item opened in a screen changes the address below its first part (/gallery/vos, /mail/12): same screen.
  const key = route?.place ?? office ?? `/${pathname.split("/")[1] ?? ""}`;
  return (
    <Page key={key} calm={moving || isMoving() || (office !== undefined && canMove())}>
      {children}
    </Page>
  );
}

/** Whether it fades in is settled when it is made, so it never fades again when a move ends. */
function Page({ calm, children }: { calm: boolean; children: ReactNode }) {
  const [still] = useState(calm);
  return (
    <div className={still ? undefined : styles.screen} data-screen-change>
      {children}
    </div>
  );
}

/** Whether this render opens or leaves Find. */
function useFindMove(finding: boolean): boolean {
  const last = useRef(finding);
  const moving = last.current !== finding;
  useEffect(() => {
    last.current = finding;
  });
  return moving;
}

/**
 * The page under the find field (SRH-017). Opening or leaving Find, the page you were on leaves and the next one
 * comes in, while the field stays where it is: it is outside this boundary. Without view transitions in the
 * browser, or when the page is to keep still, the change is instant.
 */
function Moving({ finding, children }: { finding: boolean; children: ReactNode }) {
  const moving = useFindMove(finding) && typeof document !== "undefined" && "startViewTransition" in document;
  return (
    <ViewTransition default="none" update={moving ? "find-move" : "none"}>
      <div className={styles.moving}>
        <Screen moving={moving}>{children}</Screen>
      </div>
    </ViewTransition>
  );
}

/** The daily app's frame (UIX-025): a bottom bar on a phone, the rail on a wide screen. */
export function Shell() {
  return (
    <FindFieldProvider>
      <WithTopic>
        <Frame />
      </WithTopic>
    </FindFieldProvider>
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
        <div className={styles.page} data-fill={route?.fill || undefined}>
          <div className={styles.findTop}>
            <FindField place={findIn} finding={finding} />
            <div ref={setNote} className={styles.topNote} />
          </div>
          <main className={styles.main} data-page>
            <TopNoteContext.Provider value={note}>
              <Moving finding={finding}>
                <Outlet />
              </Moving>
            </TopNoteContext.Provider>
          </main>
        </div>
      </div>
    );
  }
  return (
    <div className={`${styles.phone} ${several ? "" : styles.oneArea}`}>
      <header className={styles.top} data-top>
        <AreaSwitch />
        <YourMenu wide={false} />
      </header>
      <main className={styles.main} data-page>
        <Moving finding={finding}>
          <Outlet />
        </Moving>
      </main>
      <footer className={styles.bar} data-phone-bar>
        <Places current={place} wide={false} />
        <FindField place={findIn} finding={finding} />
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
