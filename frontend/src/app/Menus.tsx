import { type ReactNode, type RefObject, useEffect, useId, useRef, useState } from "react";
import { Link } from "react-router";
import { pictureOf } from "../screens/office/parts";
import { Avatar } from "../ui/Avatar";
import { Press } from "../ui/Press";
import { client } from "./api";
import { type Endpoints, endpoints } from "./contract";
import { useT } from "./i18n";
import { openThisPhone, phoneApp } from "./phoneApp";
import styles from "./Shell.module.css";
import { useShell } from "./shell-state";

const api = client<Endpoints>(endpoints);

/** Ends the session through the API, then shows the login screen (UIX-027.b). */
export async function logOut(): Promise<void> {
  await api.call("shell.logout", {}).catch(() => undefined);
  window.location.assign("/login");
}

/** A button that opens a small menu next to it; Escape or a choice closes it and returns focus. */
export function useMenu() {
  const [open, setOpen] = useState(false);
  const button = useRef<HTMLButtonElement>(null);
  const menu = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    menu.current?.querySelector<HTMLElement>("[role^=menuitem]")?.focus();
    const key = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        // It closes the menu only, not also the screen the menu is on (Find).
        event.preventDefault();
        setOpen(false);
        button.current?.focus();
      }
      if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        const items = [...(menu.current?.querySelectorAll<HTMLElement>("[role^=menuitem]") ?? [])];
        const at = items.indexOf(document.activeElement as HTMLElement);
        const next = items[(at + (event.key === "ArrowDown" ? 1 : -1) + items.length) % items.length];
        next?.focus();
        event.preventDefault();
      }
    };
    const outside = (event: MouseEvent) => {
      const target = event.target as Node;
      if (!menu.current?.contains(target) && !button.current?.contains(target)) setOpen(false);
    };
    window.addEventListener("keydown", key, true);
    window.addEventListener("mousedown", outside);
    return () => {
      window.removeEventListener("keydown", key, true);
      window.removeEventListener("mousedown", outside);
    };
  }, [open]);
  const close = () => {
    setOpen(false);
    button.current?.focus();
  };
  return { open, setOpen, button, menu, close };
}

export function Popup({
  id,
  label,
  menu,
  children,
  className,
}: {
  id: string;
  label: string;
  menu: RefObject<HTMLDivElement | null>;
  children: ReactNode;
  className?: string;
}) {
  return (
    <div id={id} role="menu" aria-label={label} className={`${styles.menu} ${className ?? ""}`} ref={menu}>
      {children}
    </div>
  );
}

/** The area switch (UIX-026): the area in view with its colour dot; opens All areas and the areas. `inField`: it starts
 * the phone's find field, where the dot stands for the area and its name is for assistive technology. */
export function AreaSwitch({ inField = false }: { inField?: boolean }) {
  const t = useT();
  const { shell, area, several, chooseArea, areaById, stock } = useShell();
  const { open, setOpen, button, menu, close } = useMenu();
  const id = useId();
  const current = areaById(area);
  if (!several) return null;
  return (
    <div className={`${styles.switch} ${inField ? styles.inField : ""}`} data-area-switch>
      <button
        type="button"
        ref={button}
        className={styles.switchButton}
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={open ? id : undefined}
        onClick={() => setOpen(!open)}
      >
        <span className={styles.dot} data-dot={stock} aria-hidden="true" />
        <span className="visually-hidden">{t("area.switch")}: </span>
        <span className={inField ? "visually-hidden" : undefined}>{current?.name ?? t("area.all")}</span>
        <svg
          aria-hidden="true"
          width="12"
          height="12"
          viewBox="0 0 12 12"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <path d="m2.5 4.5 3.5 3.5 3.5-3.5" />
        </svg>
      </button>
      {open && (
        <Popup id={id} label={t("area.switch")} menu={menu}>
          {[null, ...(shell?.areas.map((a) => a.id) ?? [])].map((choice) => {
            const found = areaById(choice);
            return (
              <button
                key={choice ?? "all"}
                type="button"
                role="menuitemradio"
                aria-checked={choice === area}
                className={styles.item}
                onClick={() => {
                  chooseArea(choice);
                  close();
                }}
              >
                <span className={styles.dot} data-dot={found?.stock ?? "pink"} aria-hidden="true" />
                {found?.name ?? t("area.all")}
              </button>
            );
          })}
        </Popup>
      )}
    </div>
  );
}

/** Your menu (UIX-027): your picture or initial opens Your profile, Back office and Log out, nothing else; inside
 * the autodo app also This phone (APP-007). */
export function YourMenu({ wide }: { wide: boolean }) {
  const t = useT();
  const { shell, version } = useShell();
  const { open, setOpen, button, menu, close } = useMenu();
  const id = useId();
  const name = shell?.name ?? "";
  const picture = shell?.picture ? pictureOf(shell.user, version) : null;
  return (
    <div className={styles.you}>
      <button
        type="button"
        ref={button}
        className={wide ? styles.youName : styles.avatar}
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={open ? id : undefined}
        aria-label={wide ? undefined : t("menu.open")}
        onClick={() => setOpen(!open)}
      >
        <Avatar name={name} picture={picture} small={wide} />
        {wide && (
          <>
            {name}
            <span className="visually-hidden">, {t("menu.open")}</span>
          </>
        )}
      </button>
      {open && (
        <Popup id={id} label={t("menu.open")} menu={menu}>
          <Link to="/profile" role="menuitem" className={styles.item} onClick={close}>
            {t("menu.profile")}
          </Link>
          {phoneApp() && (
            <button
              type="button"
              role="menuitem"
              className={styles.item}
              onClick={() => {
                close();
                openThisPhone();
              }}
            >
              {t("menu.this_phone")}
            </button>
          )}
          <Link to="/office" role="menuitem" className={styles.item} onClick={close}>
            {t("menu.back_office")}
          </Link>
          <Press role="menuitem" className={styles.item} onClick={() => logOut()}>
            {t("menu.log_out")}
          </Press>
        </Popup>
      )}
    </div>
  );
}
