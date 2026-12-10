import { useT } from "../../app/i18n";
import { useAnswer } from "../../app/useAnswer";
import { FilterRow, Tag } from "../../ui/Pill";
import type { Kind, May as MayAnswer } from "./contract";
import styles from "./Office.module.css";
import { api, Group, Row, SectionHead, TextButton } from "./parts";

type Trust = MayAnswer["trust"];
const PLACES = ["mail", "papers", "money"] as const;

function Lock() {
  return (
    <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true" className={styles.lock}>
      <path
        d="M4.5 7V5a3.5 3.5 0 0 1 7 0v2M3 7h10v7H3z"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinejoin="round"
      />
    </svg>
  );
}

/** The state line of What I may do, from its own answer (CFG-007). */
export function mayState(t: (key: string, vars?: Record<string, string | number>) => string, may: MayAnswer) {
  const free = may.kinds.filter((k) => k.level === "ask" || k.level === "tell_after");
  const mine = free.filter((k) => k.level === "tell_after").length;
  const hand = free.filter((k) => k.by_hand).length;
  const line = t("office.state.may", {
    trust: t(`trust.${may.trust}`),
    mine,
    ask: free.length - mine,
    fixed: may.kinds.length - free.length,
  });
  return hand ? `${line} ${t("office.state.may.by_hand", { count: hand })}` : line;
}

/** What I may do (CFG-009): the setting on top, then every kind with its level. */
export function May({ onChange }: { onChange: () => void }) {
  const t = useT();
  const answer = useAnswer(() => api.call("office.may"), []);
  const changed = () => {
    answer.reload();
    onChange();
  };
  const setTrust = async (trust: Trust) => {
    await api.call("office.trust", { body: { trust } });
    changed();
  };
  const setLevel = async (kind: Kind, level: "ask" | "tell_after" | null) => {
    await api.call("office.level", { params: { kind: kind.id }, body: { level } });
    changed();
  };
  if (answer.error) return <p>{t("may.unavailable")}</p>;
  const may = answer.data;
  return (
    <>
      <SectionHead title={t("office.section.may")} intro={t("may.intro")} />
      {may && (
        <>
          <div className={styles.filters}>
            <FilterRow<Trust>
              label={t("trust.question")}
              value={may.trust}
              onChange={setTrust}
              choices={(["ask", "sure", "always"] as const).map((v) => ({
                value: v,
                label: t(`trust.${v}`),
              }))}
            />
            <p data-trust-says>{t(`trust.${may.trust}.help`)}</p>
          </div>
          {PLACES.map((place) => (
            <Group key={place} name={t(`place.${place}`)}>
              {may.kinds
                .filter((k) => k.place === place)
                .map((k) => {
                  const name = t(`may.kind.${k.id}`);
                  const locked = k.level === "always_asks" || k.level === "never";
                  return (
                    <Row
                      key={k.id}
                      testId={k.id}
                      title={name}
                      line={locked && k.reason ? t(`may.reason.${k.reason}`) : undefined}
                      links={
                        locked ? (
                          <span data-locked>
                            <Lock />
                            <span className="visually-hidden">{t("may.locked")}: </span>
                            {t(`level.${k.level}`)}
                          </span>
                        ) : (
                          <>
                            <FilterRow<"ask" | "tell_after">
                              label={t("may.level", { kind: name })}
                              value={k.level as "ask" | "tell_after"}
                              onChange={(level) => setLevel(k, level)}
                              choices={[
                                { value: "ask", label: t("level.ask") },
                                { value: "tell_after", label: t("level.tell_after") },
                              ]}
                            />
                            {k.by_hand && (
                              <>
                                <Tag>{t("level.by_hand")}</Tag>
                                <TextButton onClick={() => setLevel(k, null)}>{t("level.reset")}</TextButton>
                              </>
                            )}
                          </>
                        )
                      }
                    />
                  );
                })}
            </Group>
          ))}
        </>
      )}
    </>
  );
}
