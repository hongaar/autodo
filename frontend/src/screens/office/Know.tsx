import { type FormEvent, useState } from "react";
import { Link } from "react-router";
import { useT } from "../../app/i18n";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { Button } from "../../ui/Button";
import { Opened } from "../../ui/Opened";
import { FilterRow } from "../../ui/Pill";
import type { StampWord } from "../../ui/Stamp";
import { useBusy } from "../../ui/useBusy";
import type { OnPress } from "../../ui/usePress";
import type { IdPaper, KnownItem, Subject, Summary, Warranty } from "./contract";
import styles from "./Office.module.css";
import { api, Group, Row, SectionHead, TextButton, useFormat } from "./parts";

/** How a mail can be sorted: each has its own line, in the Mail page's names (LNG-013). */
const SORTS = new Set(["noise", "fyi", "action", "document"]);

type List = "subjects" | "rules" | "facts";
type Sheet = { item: KnownItem } | { subject: Subject } | { summary: Summary };
/** A person or thing put together with another one here, until Undo (CFG-036). */
type Merged = { into: string; action: string };

/**
 * What I know (CFG-010, CFG-035, CFG-036): people and things, rules with the examples I learned, and facts. Each
 * says where it comes from; facts and rules can be changed or forgotten, people and things put together or moved.
 */
export function Know({ onChange }: { onChange: () => void }) {
  const t = useT();
  const f = useFormat();
  const shell = useShell();
  const [picked, setList] = useState<List>();
  const [text, setText] = useState("");
  const [gone, setGone] = useState<Set<string>>(new Set());
  const [fresh, setFresh] = useState<KnownItem[]>([]);
  const [stamps, setStamps] = useState<Record<string, StampWord>>({});
  const [merged, setMerged] = useState<Record<string, Merged>>({});
  const [apart, setApart] = useState<Record<string, string>>({});
  const [sheet, setSheet] = useState<Sheet>();
  const answer = useAnswer(() => api.call("office.know", { query: { area: shell.area } }), [shell.area]);

  const stamp = (id: string, word: StampWord) => setStamps((s) => ({ ...s, [id]: word }));
  const unstamp = (id: string) =>
    setStamps((s) => {
      const { [id]: _, ...rest } = s;
      return rest;
    });
  const reload = () => {
    onChange();
    return answer.reload();
  };

  // With All areas chosen, the API puts it in the default area.
  const [saving, whileSaving] = useBusy();
  const remember = async () => {
    const said = text.trim();
    if (!said) return;
    const made = await api.call("office.remember", { body: { text: said, area: shell.area } });
    setFresh((x) => [made, ...x]);
    setText("");
    setList("facts");
    onChange();
  };
  const forget = async (item: KnownItem) => {
    await api.call("office.forget", { params: { item: item.id } });
    setGone((g) => new Set(g).add(item.id));
  };
  const undo = async (item: KnownItem) => {
    await api.call("office.unforget", { params: { item: item.id } });
    setGone((g) => {
      const next = new Set(g);
      next.delete(item.id);
      return next;
    });
  };
  const sameAs = async (subject: Subject, into: Subject) => {
    const done = await api.call("office.same_as", {
      params: { subject: subject.id },
      body: { into: into.id },
    });
    setSheet(undefined);
    setMerged((m) => ({ ...m, [subject.id]: { into: into.name, action: done.action } }));
    stamp(subject.id, "put_together");
    onChange();
  };
  const unmerge = async (subject: Subject) => {
    const was = merged[subject.id];
    if (!was) return;
    await api.call("office.undo_subject_change", { params: { action: was.action } });
    await reload();
    setMerged(({ [subject.id]: _, ...rest }) => rest);
    unstamp(subject.id);
  };
  const notSame = async (subject: Subject) => {
    const done = await api.call("office.not_same", { params: { subject: subject.id } });
    setApart((a) => ({ ...a, [subject.id]: done.other }));
    onChange();
  };
  const sameAgain = async (subject: Subject) => {
    const other = apart[subject.id];
    if (!other) return;
    await api.call("office.same_again", { params: { subject: subject.id }, body: { into: other } });
    await reload();
    setApart(({ [subject.id]: _, ...rest }) => rest);
  };

  const area = (id: number | null | undefined) => shell.areaById(id)?.name;
  const withArea = (said: string, id: number | null | undefined) =>
    shell.several && area(id) ? `${said} · ${area(id)}` : said;
  const source = (item: KnownItem) => {
    const s = item.source;
    if (fresh.some((x) => x.id === item.id)) return t("know.source.just_now");
    if (s.kind === "paper") return `${t("know.source.paper")} “${s.title ?? ""}”`;
    if (s.kind === "learned") return t("know.source.learned");
    if (s.kind === "came_like_this") return t("know.source.came_like_this");
    if (s.kind === "did") return t("know.source.did", { day: f.day(s.at) });
    return t("know.source.you", { day: f.day(s.at) });
  };
  // A learned example says what I learned from it: the mail it was and what I do with mail like it (TUN-006).
  const title = (item: KnownItem) => {
    const e = item.example;
    if (!e) return item.text;
    const said = { subject: e.subject, sender: e.sender, value: e.value };
    if (e.value === "None") return t("know.example.none", said);
    return t(SORTS.has(e.value) ? `know.example.${e.value}` : "know.example.value", said);
  };

  const data = answer.data;
  const freshIds = new Set(fresh.map((x) => x.id));
  const facts = data ? [...fresh, ...data.facts.filter((x) => !freshIds.has(x.id))] : fresh;
  const subjects = data?.subjects ?? [];
  const counts = {
    subjects: subjects.length,
    rules: data?.rules.length ?? 0,
    facts: facts.length,
  };
  // Until a list is picked, the first one with something in it (an empty Facts list is no way in).
  const list: List =
    picked ?? (["subjects", "rules", "facts"] as const).find((v) => counts[v] > 0) ?? "subjects";
  const items = list === "rules" ? (data?.rules ?? []) : facts;
  const empty = data && (list === "subjects" ? counts.subjects === 0 : items.length === 0);
  const byId = new Map(subjects.map((s) => [s.id, s]));

  const subjectRow = (s: Subject) => {
    const was = merged[s.id];
    if (was)
      return (
        <Row
          key={s.id}
          testId={s.id}
          title={s.name}
          line={t("know.now_one", { name: was.into })}
          struck
          stamp="put_together"
          links={<TextButton onClick={() => unmerge(s)}>{t("action.undo")}</TextButton>}
        />
      );
    const maybe = s.maybe_same && !apart[s.id] && !merged[s.maybe_same.id] ? s.maybe_same : undefined;
    const other = maybe ? byId.get(maybe.id) : undefined;
    return (
      <Row
        key={s.id}
        testId={s.id}
        title={s.name}
        line={[
          s.warranty &&
            t(s.warranty.ended ? "know.warranty.ended_on" : "know.warranty.until", {
              date: longDate(f.locale, s.warranty.until),
            }),
          ...s.facts,
        ]
          .filter(Boolean)
          .join(" · ")}
        meta={withArea(s.kind, s.area)}
        stateText={maybe ? t("know.maybe_same", { name: maybe.name }) : undefined}
        stamp={stamps[s.id]}
        act={
          maybe &&
          other && (
            <Button kind="act" onClick={() => sameAs(s, other)}>
              {t("know.same_as", { name: maybe.name })}
            </Button>
          )
        }
        links={
          <>
            <TextButton onClick={() => setSheet({ subject: s })}>{t("know.change")}</TextButton>
            {maybe && <TextButton onClick={() => notSame(s)}>{t("know.not_same")}</TextButton>}
            {apart[s.id] && <TextButton onClick={() => sameAgain(s)}>{t("action.undo")}</TextButton>}
          </>
        }
      />
    );
  };

  // An area's summary, used when everything doesn't fit (CFG-044, SCP-018). Read-only.
  const summaries = data?.summaries ?? [];
  const summaryRow = (summary: Summary) => (
    <Row
      key={`summary-${summary.area ?? ""}`}
      testId={`summary-${summary.area ?? ""}`}
      title={summary.text}
      meta={withArea(
        t("know.summary.made_from", {
          facts: t("know.summary.facts", { count: summary.facts }),
          rules: t("know.summary.rules", { count: summary.rules }),
        }),
        summary.area,
      )}
      links={<TextButton onClick={() => setSheet({ summary })}>{t("know.summary.sources")}</TextButton>}
    />
  );

  const knownRow = (item: KnownItem) => {
    const isGone = gone.has(item.id);
    return (
      <Row
        key={item.id}
        testId={item.id}
        title={title(item)}
        meta={withArea(source(item), item.area)}
        struck={isGone}
        stamp={isGone ? "forgotten" : (stamps[item.id] ?? (freshIds.has(item.id) ? "remembered" : undefined))}
        links={
          isGone ? (
            <TextButton onClick={() => undo(item)}>{t("action.undo")}</TextButton>
          ) : (
            <>
              {item.kind !== "example" && (
                <TextButton onClick={() => setSheet({ item })}>{t("know.change")}</TextButton>
              )}
              <TextButton onClick={() => forget(item)}>{t("know.forget")}</TextButton>
            </>
          )
        }
      />
    );
  };

  return (
    <>
      <SectionHead title={t("office.section.know")} intro={t("know.intro")} load={answer} />
      <form
        className={styles.tell}
        onSubmit={(event) => {
          event.preventDefault();
          void whileSaving(() => remember());
        }}
      >
        <label className="visually-hidden" htmlFor="tell">
          {t("know.tell")}
        </label>
        <input
          id="tell"
          className={styles.field}
          value={text}
          placeholder={t("know.tell")}
          onChange={(e) => setText(e.target.value)}
        />
        <Button type="submit" kind="act" disabled={!text.trim()} busy={saving}>
          {t("know.remember")}
        </Button>
      </form>
      <div className={styles.filters}>
        <FilterRow<List>
          label={t("know.what")}
          value={list}
          onChange={setList}
          choices={(["subjects", "rules", "facts"] as const).map((v) => ({
            value: v,
            label: t(`know.${v}`),
            count: counts[v],
          }))}
        />
      </div>
      {empty && <p className={styles.intro}>{t(`know.none.${list}`)}</p>}
      {list === "facts" && summaries.length > 0 && (
        <Group name={t("know.summary.group")}>{summaries.map(summaryRow)}</Group>
      )}
      <Group name={list === "facts" && summaries.length > 0 ? t("know.facts") : undefined}>
        {list === "subjects" ? subjects.map(subjectRow) : items.map(knownRow)}
      </Group>
      {sheet && "item" in sheet && (
        <ItemSheet
          item={sheet.item}
          onClose={() => setSheet(undefined)}
          onDone={(saved) => {
            setSheet(undefined);
            setFresh((x) => x.map((y) => (y.id === saved.id ? saved : y)));
            stamp(saved.id, "changed");
            reload();
          }}
        />
      )}
      {sheet && "summary" in sheet && (
        <SummarySheet
          summary={sheet.summary}
          area={area(sheet.summary.area) ?? ""}
          onClose={() => setSheet(undefined)}
        />
      )}
      {sheet && "subject" in sheet && (
        <SubjectSheet
          subject={sheet.subject}
          others={subjects.filter(
            (o) =>
              o.id !== sheet.subject.id &&
              o.kind === sheet.subject.kind &&
              o.area === sheet.subject.area &&
              !merged[o.id],
          )}
          onClose={() => setSheet(undefined)}
          onSame={(into) => sameAs(sheet.subject, into)}
          onMoved={() => {
            setSheet(undefined);
            stamp(sheet.subject.id, "moved");
            reload();
          }}
        />
      )}
    </>
  );
}

/** The areas to choose from in a sheet, with the one in use marked Here (CFG-035, CFG-036). */
function AreaChoice({ current, onPick }: { current: number | null; onPick: OnPress<[number]> }) {
  const t = useT();
  const shell = useShell();
  if (!shell.several) return null;
  return (
    <Group name={t("know.area")}>
      {(shell.shell?.areas ?? []).map((a) => (
        <Row
          key={a.id}
          testId={`know-area-${a.id}`}
          title={a.name}
          stateText={a.id === current ? t("know.here") : undefined}
          act={
            a.id !== current && (
              <Button
                kind="act"
                aria-label={t("know.move_here_name", { area: a.name })}
                onClick={() => onPick(a.id)}
              >
                {t("know.move_here")}
              </Button>
            )
          }
        />
      ))}
    </Group>
  );
}

/** Change a fact or rule: its text and its area, saved together (CFG-035). */
/** What a summary is made from: its facts and rules, read-only (CFG-044). */
function SummarySheet({ summary, area, onClose }: { summary: Summary; area: string; onClose: () => void }) {
  const t = useT();
  const kinds = [
    ["fact", t("know.facts"), summary.facts],
    ["rule", t("know.rules"), summary.rules],
  ] as const;
  return (
    <Opened title={t("know.summary.title")} onClose={onClose}>
      <div className={styles.form} data-summary-sheet={summary.area ?? ""}>
        <p>{t("know.summary.line", { area, count: summary.facts + summary.rules })}</p>
        {kinds.map(
          ([kind, name, count]) =>
            count > 0 && (
              <Group key={kind} name={`${name} (${count})`}>
                {summary.items
                  .filter((x) => x.kind === kind)
                  .map((x, i) => (
                    <Row key={`${kind}-${i}`} title={x.text} />
                  ))}
              </Group>
            ),
        )}
        <div className={styles.links}>
          <TextButton onClick={onClose}>{t("know.summary.close")}</TextButton>
        </div>
      </div>
    </Opened>
  );
}

function ItemSheet({
  item,
  onClose,
  onDone,
}: {
  item: KnownItem;
  onClose: () => void;
  onDone: (saved: KnownItem) => void;
}) {
  const t = useT();
  const [text, setText] = useState(item.text);
  const [area, setArea] = useState(item.area);
  const [refused, setRefused] = useState(false);
  const [saving, whileSaving] = useBusy();
  const save = async (event: FormEvent) => {
    event.preventDefault();
    if (area === null) return;
    try {
      onDone(await api.call("office.change_known", { params: { item: item.id }, body: { text, area } }));
    } catch {
      setRefused(true);
    }
  };
  const fact = item.kind === "fact";
  return (
    <Opened title={t(fact ? "know.change.fact" : "know.change.rule")} onClose={onClose}>
      <form
        className={styles.form}
        onSubmit={(e) => void whileSaving(() => save(e))}
        data-know-sheet={item.id}
      >
        <label>
          {t(fact ? "know.field.fact" : "know.field.rule")}
          <textarea
            className={styles.area}
            name="text"
            rows={3}
            value={text}
            onChange={(e) => setText(e.target.value)}
          />
        </label>
        <AreaChoice current={area} onPick={setArea} />
        {refused && <p role="alert">{t("know.refused")}</p>}
        <div className={styles.links}>
          <Button type="submit" kind="act" disabled={!text.trim()} busy={saving}>
            {t("know.save")}
          </Button>
          <TextButton onClick={onClose}>{t("know.cancel")}</TextButton>
        </div>
      </form>
    </Opened>
  );
}

/** ``2 November 2028``, in the page's language. */
function longDate(locale: string, iso: string): string {
  return new Date(iso).toLocaleDateString(locale, {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
}

/**
 * The warranty of a person or thing (CFG-042): until when, or that it ended, with "2 years by law" when it was
 * counted, and the day it was bought with the paper it came from. Without one, one line offers Add one.
 */
function WarrantyPart({ subject, onPick }: { subject: Subject; onPick: (w: Warranty | null) => void }) {
  const t = useT();
  const f = useFormat();
  const answer = useAnswer(
    () => api.call("office.warranty", { params: { subject: subject.id } }),
    [subject.id],
  );
  if (!answer.data) return null;
  const w = answer.data.warranty;
  if (!w)
    return (
      <Group name={t("know.warranty")}>
        <Row
          testId="warranty-none"
          title={t("know.warranty.none")}
          links={<TextButton onClick={() => onPick(null)}>{t("know.papers.add_one")}</TextButton>}
        />
      </Group>
    );
  const ended = w.until !== null && w.until < new Date().toISOString().slice(0, 10);
  return (
    <Group name={t("know.warranty")}>
      <Row
        testId="warranty-until"
        title={t(ended ? "know.warranty.ended" : "know.warranty.under")}
        line={[
          w.until &&
            t(ended ? "know.warranty.on" : "know.warranty.to", { date: longDate(f.locale, w.until) }),
          w.by_law && t("know.warranty.by_law"),
        ]
          .filter(Boolean)
          .join(" · ")}
        links={<TextButton onClick={() => onPick(w)}>{t("know.change")}</TextButton>}
      />
      <Row
        testId="warranty-bought"
        title={t("know.warranty.bought")}
        line={[w.bought_on ? longDate(f.locale, w.bought_on) : t("know.paper.unknown"), w.shop, w.amount]
          .filter(Boolean)
          .join(" · ")}
        links={
          w.paper && (
            <Link className={styles.link} to={`/papers?paper=${encodeURIComponent(w.paper)}`}>
              {t("know.warranty.open")}
            </Link>
          )
        }
      />
    </Group>
  );
}

/** Change or Add on a warranty: the day it was bought and the day it ends; empty is 2 years by law (CFG-043). */
function WarrantySheet({
  subject,
  warranty,
  onBack,
}: {
  subject: Subject;
  warranty: Warranty | null;
  onBack: () => void;
}) {
  const t = useT();
  const [bought, setBought] = useState(warranty?.bought_on ?? "");
  const [until, setUntil] = useState(warranty && !warranty.by_law ? (warranty.until ?? "") : "");
  const [refused, setRefused] = useState(false);
  const [saving, whileSaving] = useBusy();
  const save = async (event: FormEvent) => {
    event.preventDefault();
    try {
      await api.call("office.change_warranty", {
        params: { subject: subject.id },
        body: { bought_on: bought, until: until || null },
      });
      onBack();
    } catch {
      setRefused(true);
    }
  };
  return (
    <Opened title={t("know.warranty.title", { name: subject.name })} onClose={onBack}>
      <form className={styles.form} onSubmit={(e) => void whileSaving(() => save(e))} data-warranty-sheet>
        <p>{t("know.warranty.line", { name: subject.name })}</p>
        <label>
          {t("know.warranty.bought_on")}
          <input
            className={styles.field}
            type="date"
            name="bought_on"
            required
            value={bought}
            onChange={(e) => setBought(e.target.value)}
          />
        </label>
        <label>
          {t("know.warranty.until_field")}
          <input
            className={styles.field}
            type="date"
            name="until"
            value={until}
            onChange={(e) => setUntil(e.target.value)}
          />
        </label>
        <p className={styles.meta}>{t("know.warranty.foot")}</p>
        {refused && <p role="alert">{t("know.refused")}</p>}
        <div className={styles.links}>
          <Button type="submit" kind="act" disabled={!bought} busy={saving}>
            {t("know.save")}
          </Button>
          <TextButton onClick={onBack}>{t("know.cancel")}</TextButton>
        </div>
      </form>
    </Opened>
  );
}

/** A paper's words: `Passport`, `ID card`, `Driving licence`. */
const PAPER_WORDS = {
  passport: "know.paper.passport",
  id_card: "know.paper.id_card",
  driving_licence: "know.paper.driving_licence",
} as const;

/**
 * ID papers of a person or thing (CFG-040): each with the date it runs out and its number masked to the last two
 * characters, Show number for the whole one. Without any, one line offers Add one. No kind is asked about (P11).
 */
function IdPapers({ subject, onPick }: { subject: Subject; onPick: (paper: IdPaper) => void }) {
  const t = useT();
  const f = useFormat();
  const [adding, setAdding] = useState(false);
  const [shown, setShown] = useState<Record<string, string>>({});
  const answer = useAnswer(
    () => api.call("office.id_papers", { params: { subject: subject.id } }),
    [subject.id],
  );
  const papers = answer.data?.papers ?? [];
  if (!answer.data) return null;
  const all: IdPaper[] =
    papers.length > 0 || !adding
      ? papers
      : (["passport", "id_card", "driving_licence"] as const).map((p) => ({
          paper: p,
          expiry: null,
          last: null,
        }));
  if (all.length === 0)
    return (
      <Group name={t("know.papers")}>
        <Row
          testId="papers-none"
          title={t("know.papers.none")}
          links={<TextButton onClick={() => setAdding(true)}>{t("know.papers.add_one")}</TextButton>}
        />
      </Group>
    );
  const date = (iso: string) =>
    new Date(iso).toLocaleDateString(f.locale, {
      day: "numeric",
      month: "long",
      year: "numeric",
      timeZone: "UTC",
    });
  const show = async (p: IdPaper) => {
    const got = await api.call("office.paper_number", { params: { subject: subject.id, paper: p.paper } });
    setShown((s) => ({ ...s, [p.paper]: got.number }));
  };
  const hide = (p: IdPaper) => setShown(({ [p.paper]: _, ...rest }) => rest);
  return (
    <Group name={t("know.papers")}>
      {all.map((p) => {
        const whole = shown[p.paper];
        const number = whole
          ? t("know.paper.number_is", { number: whole })
          : p.last && t("know.paper.masked", { last: p.last });
        const line = p.expiry
          ? [t("know.paper.runs_out", { date: date(p.expiry) }), number].filter(Boolean).join(" · ")
          : t("know.paper.unknown");
        return (
          <Row
            key={p.paper}
            testId={`paper-${p.paper}`}
            title={t(PAPER_WORDS[p.paper])}
            line={line}
            links={
              <>
                <TextButton onClick={() => onPick(p)}>
                  {t(p.expiry ? "know.change" : "know.paper.add")}
                </TextButton>
                {p.last && (
                  <TextButton onClick={() => (whole ? hide(p) : show(p))}>
                    {t(whole ? "know.paper.hide" : "know.paper.show")}
                  </TextButton>
                )}
              </>
            }
          />
        );
      })}
    </Group>
  );
}

/** Change or Add on an ID paper: the date it runs out and, optionally, its number (CFG-041). */
function PaperSheet({ subject, paper, onBack }: { subject: Subject; paper: IdPaper; onBack: () => void }) {
  const t = useT();
  const [expiry, setExpiry] = useState(paper.expiry ?? "");
  const [number, setNumber] = useState("");
  const [refused, setRefused] = useState(false);
  const [saving, whileSaving] = useBusy();
  const save = async (event: FormEvent) => {
    event.preventDefault();
    try {
      await api.call("office.change_paper", {
        params: { subject: subject.id, paper: paper.paper },
        body: { expiry, number: number.trim() || null },
      });
      onBack();
    } catch {
      setRefused(true);
    }
  };
  const name = t(PAPER_WORDS[paper.paper]);
  return (
    <Opened title={t("know.paper.title", { paper: name, name: subject.name })} onClose={onBack}>
      <form
        className={styles.form}
        onSubmit={(e) => void whileSaving(() => save(e))}
        data-paper-sheet={paper.paper}
      >
        <p>{t(paper.paper === "driving_licence" ? "know.paper.line_licence" : "know.paper.line")}</p>
        <label>
          {t("know.paper.expiry")}
          <input
            className={styles.field}
            type="date"
            name="expiry"
            required
            value={expiry}
            onChange={(e) => setExpiry(e.target.value)}
          />
        </label>
        <label>
          {t("know.paper.number")}
          <input
            className={styles.field}
            name="number"
            autoComplete="off"
            placeholder={paper.last ? `•••••• ${paper.last}` : undefined}
            value={number}
            onChange={(e) => setNumber(e.target.value)}
          />
        </label>
        <p className={styles.meta}>{t("know.paper.foot", { name: subject.name })}</p>
        {refused && <p role="alert">{t("know.refused")}</p>}
        <div className={styles.links}>
          <Button type="submit" kind="act" disabled={!expiry} busy={saving}>
            {t("know.save")}
          </Button>
          <TextButton onClick={onBack}>{t("know.cancel")}</TextButton>
        </div>
      </form>
    </Opened>
  );
}

/**
 * Change a person or thing: its warranty, its ID papers, the same as another one here, or another area (CFG-036,
 * CFG-040, CFG-042).
 */
function SubjectSheet({
  subject,
  others,
  onClose,
  onSame,
  onMoved,
}: {
  subject: Subject;
  others: Subject[];
  onClose: () => void;
  onSame: OnPress<[Subject]>;
  onMoved: () => void;
}) {
  const t = useT();
  const [refused, setRefused] = useState(false);
  const move = async (area: number) => {
    try {
      await api.call("office.move_subject", { params: { subject: subject.id }, body: { area } });
      onMoved();
    } catch {
      setRefused(true);
    }
  };
  const [paper, setPaper] = useState<IdPaper>();
  const [warranty, setWarranty] = useState<{ w: Warranty | null }>();
  if (paper) return <PaperSheet subject={subject} paper={paper} onBack={() => setPaper(undefined)} />;
  if (warranty)
    return <WarrantySheet subject={subject} warranty={warranty.w} onBack={() => setWarranty(undefined)} />;
  return (
    <Opened title={t("know.change.subject", { name: subject.name })} onClose={onClose}>
      <div className={styles.form} data-know-sheet={subject.id}>
        <WarrantyPart subject={subject} onPick={(w) => setWarranty({ w })} />
        <IdPapers subject={subject} onPick={setPaper} />
        <p>{t("know.same_line")}</p>
        <Group name={t("know.the_same_as")}>
          {others.length === 0 && <Row title={t("know.none_same")} />}
          {others.map((o) => (
            <Row
              key={o.id}
              testId={`same-${o.id}`}
              title={o.name}
              line={o.kind}
              act={
                <Button kind="act" onClick={() => onSame(o)}>
                  {t("know.same_as", { name: o.name })}
                </Button>
              }
            />
          ))}
        </Group>
        <AreaChoice current={subject.area} onPick={(a) => move(a)} />
        {refused && <p role="alert">{t("know.refused")}</p>}
        <p className={styles.meta}>{t("know.move_foot", { name: subject.name })}</p>
      </div>
    </Opened>
  );
}
