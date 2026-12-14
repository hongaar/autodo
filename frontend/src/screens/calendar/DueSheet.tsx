import { useContext } from "react";
import { LanguageContext, useT } from "../../app/i18n";
import { placePath } from "../../app/places";
import { useShell } from "../../app/shell-state";
import { Opened } from "../../ui/Opened";
import { InShort, PLACE_ICON, Related } from "../../ui/Side";
import styles from "./Calendar.module.css";
import type { DueLine } from "./contract";
import { noon } from "./dates";
import { useDueTitle } from "./Week";

/** A deadline or a VAT period's end, opened in the side sheet: what it is and the place it belongs to (EVT-011). */
export function DueSheet({ due, onClose }: { due: DueLine; onClose: () => void }) {
  const t = useT();
  const language = useContext(LanguageContext);
  const title = useDueTitle()(due);
  const { areaById, several } = useShell();
  const day = noon(due.day).toLocaleDateString(language, { weekday: "long", day: "numeric", month: "long" });
  const area = several ? areaById(due.area)?.name : undefined;
  const money = due.vat
    ? new Intl.NumberFormat(language, { style: "currency", currency: due.vat.currency }).format(
        due.vat.minor / 100,
      )
    : null;
  const meta = [t(`calendar.due.kind.${due.kind}`), area].filter(Boolean).join(" · ");
  const items =
    due.kind === "vat"
      ? [
          {
            key: "money",
            icon: PLACE_ICON.money,
            label: t("calendar.due.vat_open"),
            where: t("place.money"),
            to: "/money",
          },
        ]
      : due.link
        ? [
            {
              key: `${due.link.place}:${due.link.id}`,
              icon: PLACE_ICON[due.link.place],
              label: due.link.title,
              where: t(`place.${due.link.place}`),
              to: placePath(due.link.place, due.link.id),
            },
          ]
        : [];
  return (
    <Opened title={title} meta={meta} onClose={onClose}>
      <div className={styles.sheet} data-due-sheet={due.kind}>
        <InShort>
          {due.kind === "vat"
            ? t("calendar.due.in_short.vat", { day, amount: money ?? "" })
            : t("calendar.due.in_short.deadline", { day })}
        </InShort>
        <Related items={items} />
      </div>
    </Opened>
  );
}
