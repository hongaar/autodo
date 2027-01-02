import { useState } from "react";
import { Link, useSearchParams } from "react-router";
import { client } from "../../app/api";
import { useT } from "../../app/i18n";
import type { ScreenRoute } from "../../app/routes";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { Button } from "../../ui/Button";
import { FilterRow } from "../../ui/Pill";
import { Card } from "../../ui/Sheet";
import { Stamp } from "../../ui/Stamp";
import { Label, Prose, Title } from "../../ui/Type";
import { useDeal } from "../../ui/useDeal";
import { type Endpoints, endpoints, type Line } from "./contract";
import styles from "./Receipt.module.css";

const api = client<Endpoints>(endpoints);
type Tab = "all" | "mail" | "papers" | "money";
type How = "either" | "own" | "asked";
const TABS: Tab[] = ["all", "mail", "papers", "money"];

/** autodo's sentence for a line, from its name code, count and titles (ADR 0018). */
export function sentence(
  t: ReturnType<typeof useT>,
  line: Pick<Line, "code" | "titles" | "count" | "payments">,
): string {
  const first = line.titles[0];
  if (line.code === "bank_fetch") {
    const bank =
      line.count > 1
        ? t("receipt.line.bank_fetch.banks", { count: line.count })
        : (first ?? t("receipt.untitled"));
    const count = line.payments ?? 0;
    return count
      ? t("receipt.line.bank_fetch", { count, bank })
      : t("receipt.line.bank_fetch.none", { bank });
  }
  const title = line.code === "stepped_down" && first ? t(`kind.${first}`) : (first ?? t("receipt.untitled"));
  const vars = { count: line.count, title };
  const key = `receipt.line.${line.code}`;
  const text = t(key, vars);
  return text === key ? t("receipt.line.other", vars) : text;
}

function time(at: string): string {
  return at.slice(11, 16);
}

function ReceiptLine({ line, onChange }: { line: Line; onChange: () => unknown }) {
  const t = useT();
  const shell = useShell();
  const [open, setOpen] = useState(false);
  const [why, setWhy] = useState(false);
  const [landing, setLanding] = useState(false);
  const [busy, setBusy] = useState(false);
  const [members, setMembers] = useState<Line[]>();
  const back = line.undo === "done";
  const area = shell.areaById(line.area);
  const place = line.place ? t(`place.${line.place}`) : t("receipt.place.none");
  const meta = [time(line.at), place, area?.name, t(`receipt.how.${line.how}`)].filter(Boolean).join(" · ");
  const press = (name: "receipt.put_back" | "receipt.undo") => {
    setBusy(true);
    return api
      .call(name, { params: { line: line.id } })
      .catch(() => undefined)
      .finally(async () => {
        setLanding(name === "receipt.put_back");
        await onChange();
        setBusy(false);
      });
  };
  const toggle = () => {
    if (!open && !members) {
      void api
        .call("receipt.members", { params: { line: line.id } })
        .then((found) => setMembers(found.lines));
    }
    setOpen(!open);
  };
  return (
    <Card area={line.area} className={styles.line} data-line={line.id} data-put-back={back || undefined}>
      <p className={styles.meta}>{meta}</p>
      <div className={styles.head}>
        <p className={`${styles.text} ${back ? styles.struck : ""}`}>{sentence(t, line)}</p>
        {back && <Stamp word="put_back" landing={landing} />}
      </div>
      {line.error && (
        <p className={styles.error} role="alert">
          {t(`receipt.error.${line.error}`)}
        </p>
      )}
      {why && line.reason && <p className={styles.why}>{line.reason}</p>}
      {open && members && (
        <ul className={styles.members}>
          {members.map((m) => (
            <li key={m.id}>{m.titles[0] ?? t("receipt.untitled")}</li>
          ))}
        </ul>
      )}
      <div className={styles.actions}>
        {line.undo === "never" && <span className={styles.nothing}>{t("undo.nothing")}</span>}
        {line.undo === "can" && (
          <Button kind="plain" busy={busy} onClick={() => press("receipt.put_back")}>
            {t("receipt.put_back", { count: line.count })}
          </Button>
        )}
        {back && (
          <Button kind="plain" busy={busy} onClick={() => press("receipt.undo")}>
            {t("action.undo")}
          </Button>
        )}
        {line.count > 1 && (
          <Button kind="plain" aria-expanded={open} onClick={toggle}>
            {open ? t("receipt.hide_them") : t("action.show_them")}
          </Button>
        )}
        {line.reason && (
          <Button kind="plain" aria-expanded={why} onClick={() => setWhy(!why)}>
            {t("receipt.why")}
          </Button>
        )}
      </div>
    </Card>
  );
}

function dayLabel(day: string, language: string): string {
  return new Date(`${day}T12:00:00`).toLocaleDateString(language, {
    weekday: "short",
    day: "numeric",
    month: "short",
  });
}

/** The receipt (screens.md 3, ACT-013): everything I put away, by day, with Put it back. */
function Receipt() {
  const t = useT();
  const shell = useShell();
  const [params, setParams] = useSearchParams();
  // The tab is in the address, so a link can open the receipt on a place (ACT-021).
  const tab = TABS.find((x) => x === params.get("place")) ?? "all";
  const setTab = (next: Tab) => setParams(next === "all" ? {} : { place: next }, { replace: true });
  const [how, setHow] = useState<How>("either");
  const area = shell.area;
  const answer = useAnswer(
    () =>
      api.call("receipt.list", {
        query: { area, place: tab === "all" ? null : tab, how: how === "either" ? null : how },
      }),
    [area, tab, how],
  );
  const dealt = useDeal<HTMLDivElement>(answer.of && TABS.indexOf(answer.of[1] as Tab));
  const counts = answer.data?.counts;
  const recent = answer.data?.since_yesterday;
  const days = answer.data?.days ?? [];
  const language = shell.shell?.language ?? "en";
  return (
    <section className={styles.receipt} data-screen="receipt">
      <div className={styles.lead}>
        <Link to="/" className={styles.back}>
          <svg
            aria-hidden="true"
            width="18"
            height="18"
            viewBox="0 0 18 18"
            fill="none"
            stroke="currentColor"
            strokeWidth="2.4"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M11 3L5 9l6 6" />
          </svg>
          {t("receipt.back")}
        </Link>
        <Title>{t("receipt.title")}</Title>
        {recent && (
          <Prose>
            {t("receipt.summary", {
              mail: t("receipt.summary.mail", { count: recent.mail }),
              papers: t("receipt.summary.papers", { count: recent.papers }),
              money: t("receipt.summary.money", { count: recent.money }),
            })}
          </Prose>
        )}
        <FilterRow<Tab>
          label={t("receipt.tabs")}
          look="tabs"
          value={tab}
          onChange={setTab}
          choices={[
            { value: "all", label: t("receipt.tab.all") },
            { value: "mail", label: t("place.mail"), count: counts?.mail },
            { value: "papers", label: t("place.papers"), count: counts?.papers },
            { value: "money", label: t("place.money"), count: counts?.money },
          ]}
        />
        <FilterRow<How>
          label={t("receipt.filter")}
          look="small"
          value={how}
          onChange={setHow}
          choices={[
            { value: "either", label: t("receipt.filter.either") },
            { value: "own", label: t("receipt.filter.own") },
            { value: "asked", label: t("receipt.filter.asked") },
          ]}
        />
        {answer.error && <p role="alert">{t(`error.${answer.error.code}`)}</p>}
        {answer.data && days.length === 0 && (
          <Prose>{t(tab === "all" && how === "either" ? "receipt.empty" : "receipt.none")}</Prose>
        )}
        <div className={styles.days} ref={dealt}>
          {days.map((day) => (
            <div key={day.day} className={styles.day}>
              <Label>{dayLabel(day.day, language)}</Label>
              {day.lines.map((line) => (
                <ReceiptLine key={line.id} line={line} onChange={answer.reload} />
              ))}
            </div>
          ))}
        </div>
      </div>
      {recent && (
        <aside className={styles.side} data-receipt-counts>
          <Label>{t("receipt.since")}</Label>
          {(["mail", "papers", "money"] as const).map((place) => (
            <p key={place} className={styles.count}>
              <span className={styles.big}>{recent[place]}</span>{" "}
              {t(`receipt.count.${place}`, { count: recent[place] })}
            </p>
          ))}
          <p className={styles.closing}>{t("receipt.closing")}</p>
        </aside>
      )}
    </section>
  );
}

export const route: ScreenRoute = {
  path: "/receipt",
  element: <Receipt />,
  place: "today",
};
