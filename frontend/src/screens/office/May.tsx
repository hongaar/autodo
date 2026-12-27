import { useT } from "../../app/i18n";
import { useAnswer } from "../../app/useAnswer";
import { FilterRow, Tag } from "../../ui/Pill";
import type { Kind, May as MayAnswer } from "./contract";
import styles from "./Office.module.css";
import { api, Group, Row, SectionHead, TextButton } from "./parts";

type Trust = MayAnswer["trust"];
const PLACES = ["mail", "papers", "money"] as const;
/** The texts of the setting's three positions. */
const TRUST: Record<Trust, string> = { ask_first: "ask", when_sure: "sure", whenever_can: "always" };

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
  const free = may.kinds.filter((k) => k.lock === null);
  const mine = free.filter((k) => k.level === "do").length;
  const hand = free.filter((k) => k.by_hand).length;
  const line = t("office.state.may", {
    trust: t(`trust.${TRUST[may.trust]}`),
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
    onChange();
    return answer.reload();
  };
  const setTrust = async (trust: Trust) => {
    await api.call("office.trust", { body: { trust } });
    await changed();
  };
  const setLevel = async (kind: Kind, level: "ask" | "do" | null) => {
    await api.call("office.level", { params: { kind: kind.id }, body: { level } });
    await changed();
  };
  if (answer.error) return <p>{t("may.unavailable")}</p>;
  const may = answer.data;
  return (
    <>
      <SectionHead title={t("office.section.may")} intro={t("may.intro")} load={answer} />
      {may && (
        <>
          <div className={styles.filters}>
            <FilterRow<Trust>
              label={t("trust.question")}
              value={may.trust}
              onChange={setTrust}
              choices={(["ask_first", "when_sure", "whenever_can"] as const).map((v) => ({
                value: v,
                label: t(`trust.${TRUST[v]}`),
              }))}
            />
            <p data-trust-says>{t(`trust.${TRUST[may.trust]}.help`)}</p>
          </div>
          {PLACES.map((place) => (
            <Group key={place} name={t(`place.${place}`)}>
              {may.kinds
                .filter((k) => k.place === place)
                .map((k) => {
                  const name = t(`may.kind.${k.code}`);
                  const locked = k.lock !== null;
                  return (
                    <Row
                      key={k.id}
                      testId={k.id}
                      title={name}
                      line={locked && k.reason ? t(`may.reason.${k.reason}`) : undefined}
                      links={
                        locked ? (
                          <span className={styles.locked} data-locked>
                            <Lock />
                            <span className="visually-hidden">{t("may.locked")}: </span>
                            {t(k.lock === "never" ? "level.never" : "level.always_asks")}
                          </span>
                        ) : (
                          <>
                            <FilterRow<"ask" | "do">
                              label={t("may.level", { kind: name })}
                              value={k.level === "do" ? "do" : "ask"}
                              onChange={(level) => setLevel(k, level)}
                              choices={[
                                { value: "ask", label: t("level.ask") },
                                { value: "do", label: t("level.tell_after") },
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
