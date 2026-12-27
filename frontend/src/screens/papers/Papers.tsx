import { type ChangeEvent, type ReactNode, useContext, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router";
import { client } from "../../app/api";
import { LanguageContext, useT } from "../../app/i18n";
import { placePath } from "../../app/places";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { AreaMark } from "../../ui/AreaMark";
import { BackMark, Button } from "../../ui/Button";
import { DoneLine } from "../../ui/Done";
import type { IconName } from "../../ui/Icon";
import { Opened } from "../../ui/Opened";
import { FilterRow } from "../../ui/Pill";
import { Card, Sheet } from "../../ui/Sheet";
import { Asking, Correction, Goal, Improve, Related, Section, SheetFoot } from "../../ui/Side";
import { Stamp } from "../../ui/Stamp";
import { Swatch } from "../../ui/Swatch";
import { Label, Prose, Title } from "../../ui/Type";
import { useBusy } from "../../ui/useBusy";
import { useDeal } from "../../ui/useDeal";
import { SheetEvents } from "../calendar/SheetEvents";
import { WhatHappened } from "../history/History";
import { SheetCards, SheetQuestions, useSheetCards } from "../today/SheetCards";
import {
  type Added,
  type Endpoints,
  endpoints,
  type FolderChoice,
  type FolderTile,
  type InboxLook,
  type PaperDetail,
  type PaperRow,
} from "./contract";
import styles from "./Papers.module.css";
import { named } from "./unsorted";

const api = client<Endpoints>(endpoints);
const POLL_MS = 1000;
const ALL = "all";
const PLACE_ICON: Record<string, IconName> = { mail: "envelope-simple", money: "coins", papers: "file-text" };

/** The year in the address: `?year=all` for all years, none for the current year (ARC-018). */
function useYear(years: string[] | undefined): [string | null, (year: string | null) => void] {
  const [search, setSearch] = useSearchParams();
  const given = search.get("year");
  const year = given === ALL ? null : (given ?? years?.[0] ?? String(new Date().getFullYear()));
  const choose = (next: string | null) => {
    const found = new URLSearchParams(search);
    found.set("year", next ?? ALL);
    found.delete("paper");
    setSearch(found);
  };
  return [year, choose];
}

function Years({
  years,
  year,
  onChange,
}: {
  years: string[];
  year: string | null;
  onChange: (y: string | null) => void;
}) {
  const t = useT();
  return (
    <FilterRow
      label={t("papers.year")}
      value={year}
      onChange={onChange}
      clearable
      look="small"
      onClear={() => onChange(null)}
      choices={years.map((y) => ({
        value: y,
        label: y === "older" ? t("papers.older") : y,
      }))}
    />
  );
}

function Tiles({ tiles, outlined, year }: { tiles: FolderTile[]; outlined?: boolean; year: string | null }) {
  const t = useT();
  const suffix = `?year=${year ?? ALL}`;
  return (
    <ul className={styles.tiles}>
      {tiles.map((tile) => (
        <li key={tile.id}>
          <Link
            to={`/papers/folders/${tile.id}${suffix}`}
            className={`${styles.tile} ${outlined ? styles.outlined : ""} ${tile.count ? "" : styles.faded}`}
            data-folder={tile.id}
          >
            <span className={styles.tileName}>{named(t, tile.name)}</span>
            <span className={styles.tileCount}>{tile.count}</span>
          </Link>
        </li>
      ))}
    </ul>
  );
}

/** "Dec 9", with the year when it is not this year (prototype "9 DEC" in mono capitals). */
function shortDay(iso: string, language: string): string {
  const on = new Date(`${iso}T12:00:00`);
  const thisYear = on.getFullYear() === new Date().getFullYear();
  return on.toLocaleDateString(language, {
    day: "numeric",
    month: "short",
    year: thisYear ? undefined : "numeric",
  });
}

function longDay(iso: string, language: string): string {
  return new Date(`${iso}T12:00:00`).toLocaleDateString(language, {
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

function Rows({ rows }: { rows: PaperRow[] }) {
  const t = useT();
  const [search, setSearch] = useSearchParams();
  const shell = useShell();
  const language = useContext(LanguageContext);
  const open = search.get("paper");
  return (
    <ul className={styles.rows}>
      {rows.map((row) => (
        <li key={row.id}>
          <Card area={row.area} current={open === row.id}>
            <button
              type="button"
              className={styles.row}
              data-paper={row.id}
              onClick={() => {
                const found = new URLSearchParams(search);
                found.set("paper", row.id);
                setSearch(found);
              }}
            >
              <span className={styles.rowTop}>
                <strong className={styles.rowTitle}>{row.title}</strong>
                <span className={`${styles.meta} ${styles.day}`}>{shortDay(row.day, language)}</span>
              </span>
              {row.fact && <span>{row.fact}</span>}
              <span className={styles.meta}>
                {[named(t, row.folder), shell.several ? shell.areaById(row.area)?.name : undefined]
                  .filter(Boolean)
                  .join(" · ")}
              </span>
            </button>
          </Card>
        </li>
      ))}
    </ul>
  );
}

/** "Add a paper": the file goes into the inbox, and its state shows right under the button (ARC-020). */
function AddPaper({ onFiled }: { onFiled: () => void }) {
  const t = useT();
  const { area } = useShell();
  const input = useRef<HTMLInputElement>(null);
  const [state, setState] = useState<Added>();
  const [, setSearch] = useSearchParams();
  useEffect(() => {
    if (state?.state !== "reading") return;
    const timer = window.setTimeout(() => {
      api.call("papers.added", { params: { paper: state.id } }).then((next) => {
        setState(next);
        if (next.state === "filed") onFiled();
      });
    }, POLL_MS);
    return () => window.clearTimeout(timer);
  }, [state, onFiled]);
  const chosen = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.currentTarget.files?.[0];
    event.currentTarget.value = "";
    if (!file) return;
    try {
      setState(
        await api.call("papers.add", {
          query: { name: file.name, area },
          file,
        }),
      );
    } catch {
      setState({
        id: "",
        state: "failed",
        area: null,
        folder: null,
        paper: null,
        error: "failed",
      });
    }
  };
  const reading = state?.state === "reading";
  const paper = state?.paper;
  const openIt = paper ? (
    <Button kind="plain" onClick={() => setSearch({ paper })}>
      {t("papers.open_it")}
    </Button>
  ) : null;
  return (
    <div className={styles.add}>
      <input
        ref={input}
        type="file"
        accept="application/pdf,image/*"
        className="visually-hidden"
        tabIndex={-1}
        aria-hidden="true"
        onChange={chosen}
        data-add-file
      />
      <button
        type="button"
        className={styles.addButton}
        onClick={() => input.current?.click()}
        disabled={reading}
      >
        <span className={styles.addWhat}>
          <span aria-hidden="true">+ </span>
          <strong>{reading ? t("papers.reading") : t("papers.add")}</strong>
        </span>
        {!reading && <span className={styles.hint}>{t("papers.add_hint")}</span>}
      </button>
      <div role="status" className={styles.result} data-added={state?.state}>
        {state?.state === "filed" && (
          <>
            <Stamp word="filed" landing />
            <span>{t("papers.filed_in", { where: named(t, state.folder ?? "") })}</span>
            {openIt}
          </>
        )}
        {state?.state === "duplicate" && (
          <>
            <span>{t("papers.duplicate")}</span>
            {openIt}
          </>
        )}
        {state?.state === "failed" && <span>{t("papers.failed")}</span>}
      </div>
    </div>
  );
}

/** One Check answer, to undo it: the file, where it was, the mark it had, and where it went. */
interface Answered {
  file: InboxLook;
  from: number;
  mark: string;
  to: number;
}

/**
 * Files from the Inbox folder that need a look (ARC-026, ARC-029): not added, waiting, or Check, which asks
 * whether its area is right; another area is picked as an opened mail moves (MTR-029), at once.
 */
function InboxLooks({ looks, onChanged }: { looks: InboxLook[]; onChanged: () => void }) {
  const t = useT();
  const shell = useShell();
  const [, setSearch] = useSearchParams();
  const [asking, setAsking] = useState<string>();
  const [answered, setAnswered] = useState<Answered>();
  if (looks.length === 0 && !answered) return null;
  const answer = async (file: InboxLook, to: number) => {
    const done = await api.call("papers.inbox_area", { params: { file: file.id }, body: { area: to } });
    setAsking(undefined);
    setAnswered({ file, from: done.came_from, mark: done.mark, to });
    onChanged();
  };
  const undo = async (was: Answered) => {
    await api.call("papers.inbox_area", {
      params: { file: was.file.id },
      body: { area: was.from, undo: was.mark },
    });
    setAnswered(undefined);
    onChanged();
  };
  const areaName = (id: number | null) => (id === null ? "" : (shell.areaById(id)?.name ?? ""));
  return (
    <section className={styles.looks} aria-label={t("papers.inbox")} data-inbox-looks>
      <Label>{t("papers.inbox")}</Label>
      {answered && (
        <DoneLine
          key={answered.file.id}
          stamp={answered.to === answered.from ? "done" : "moved"}
          text={
            answered.to === answered.from
              ? t("papers.inbox.kept", { name: answered.file.name, area: areaName(answered.to) })
              : t("papers.inbox.moved", {
                  name: answered.file.name,
                  where: [areaName(answered.to), said(t, answered.file.folder ?? "")]
                    .filter(Boolean)
                    .join(", "),
                })
          }
          onUndo={() => void undo(answered)}
        />
      )}
      <ul className={styles.rows}>
        {looks.map((look) => {
          const area = areaName(look.area);
          const others = (shell.shell?.areas ?? []).filter((a) => a.id !== look.area);
          return (
            <li key={look.id}>
              <Card area={look.area} className={styles.look} data-look={look.kind}>
                <span className={styles.lookHead}>
                  <strong className={styles.lookName}>{look.name}</strong>
                  <Stamp word={look.kind} />
                </span>
                <span>
                  {look.kind === "not_added"
                    ? t(look.statement ? "papers.inbox.not_added.statement" : "papers.inbox.not_added")
                    : look.kind === "waiting"
                      ? t("papers.inbox.waiting")
                      : t("papers.inbox.check", { area, folder: said(t, look.folder ?? "") })}
                </span>
                <span className={styles.lookArea}>{area}</span>
                {look.kind === "check" &&
                  (asking === look.id ? (
                    <div role="group" aria-label={t("papers.inbox.move_to")} className={styles.lookMove}>
                      <Label>{t("papers.inbox.move_to")}</Label>
                      <div className={styles.lookActions}>
                        {others.map((a) => (
                          <Button
                            key={a.id}
                            kind="act"
                            onClick={() => void answer(look, a.id)}
                            data-move-to={a.name}
                          >
                            <Swatch stock={a.stock} />
                            {a.name}
                          </Button>
                        ))}
                        <Button kind="plain" onClick={() => setAsking(undefined)}>
                          {t("action.cancel")}
                        </Button>
                      </div>
                    </div>
                  ) : (
                    <div className={styles.lookActions}>
                      {look.area !== null && (
                        <Button
                          kind="act"
                          onClick={() => void answer(look, look.area as number)}
                          data-look-yes
                        >
                          {t("papers.inbox.yes", { area })}
                        </Button>
                      )}
                      {others.length > 0 && (
                        <Button
                          kind="plain"
                          className={styles.outline}
                          onClick={() => setAsking(look.id)}
                          data-move-start
                        >
                          {t("papers.inbox.move")}
                        </Button>
                      )}
                      {look.paper && (
                        <Button kind="plain" onClick={() => setSearch({ paper: look.paper as string })}>
                          {t("papers.open_it")}
                        </Button>
                      )}
                    </div>
                  ))}
              </Card>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

/** What changed on an opened paper, so the lists behind it load again, and a removal's done line. */
interface Changes {
  version: number;
  note: ReactNode;
}

function Home({ changes }: { changes: Changes }) {
  const t = useT();
  const { area } = useShell();
  const first = useAnswer(() => api.call("papers.home", { query: { area } }), [area, changes.version]);
  const [year, setYear] = useYear(first.data?.years);
  const home = useAnswer(
    () => api.call("papers.home", { query: { area, year } }),
    [area, year, changes.version],
  );
  const data = home.data ?? first.data;
  const dealt = useDeal<HTMLDivElement>(data && 0, "papers");
  const fresh = data?.just_in.length ?? 0;
  const looks = data?.inbox ?? [];
  const empty =
    first.data !== undefined &&
    first.data.folders.length === 0 &&
    first.data.just_in.length === 0 &&
    first.data.inbox.length === 0;
  const reload = () => {
    first.reload();
    home.reload();
  };
  return (
    <div className={styles.papers} ref={dealt}>
      <Title first>{t("place.papers")}</Title>
      <p className={styles.summary} data-summary>
        {empty
          ? t("papers.no_papers")
          : `${fresh ? t("papers.came_in", { count: fresh }) : t("papers.nothing_new")} ${
              looks.length ? t("papers.inbox.count", { count: looks.length }) : t("papers.all_filed")
            }`}
      </p>
      <AddPaper onFiled={reload} />
      {changes.note}
      <InboxLooks looks={looks} onChanged={reload} />
      {empty && (
        <Sheet className={styles.empty} data-nothing-filed>
          <p className={styles.emptyHead}>{t("papers.nothing_filed")}</p>
          <Prose>{t("papers.nothing_filed.how")}</Prose>
        </Sheet>
      )}
      {!empty && (
        <>
          <div className={styles.head}>
            <Label>{t("papers.folders")}</Label>
            {data && <Years years={data.years} year={year} onChange={setYear} />}
          </div>
          {data && <Tiles tiles={data.folders} year={year} />}
          {data && data.just_in.length > 0 && (
            <>
              <Label>{t("papers.just_in")}</Label>
              <Rows rows={data.just_in} />
            </>
          )}
        </>
      )}
    </div>
  );
}

function Folder({ id, changes }: { id: string; changes: Changes }) {
  const t = useT();
  const { area } = useShell();
  const years = useAnswer(() => api.call("papers.home", { query: { area } }), [area]);
  const [year, setYear] = useYear(years.data?.years);
  const found = useAnswer(
    () =>
      api.call("papers.folder", {
        params: { folder: id },
        query: { area, year },
      }),
    [id, area, year, changes.version],
  );
  const view = found.data;
  /** Deeper into the folders, or back out of them. */
  const dealt = useDeal<HTMLDivElement>(view?.id.split("/").length, "papers");
  const when = year === null ? t("papers.when.all") : year === "older" ? t("papers.when.older") : year;
  const total = view ? view.papers.length + view.more : 0;
  const back = view?.parent ? `/papers/folders/${view.parent.id}` : "/papers";
  return (
    <div className={styles.papers} ref={dealt}>
      <Link to={`${back}?year=${year ?? ALL}`} className={styles.back} data-back data-first-line>
        <BackMark />
        {view?.parent?.name ?? t("papers.all_folders")}
      </Link>
      {view && (
        <>
          <Title>{named(t, view.name)}</Title>
          <p className={styles.summary}>{t("papers.count", { count: total, when })}</p>
          {changes.note}
          {years.data && <Years years={years.data.years} year={year} onChange={setYear} />}
          {view.subfolders.length > 0 && (
            <>
              <Label>{t("papers.subfolders")}</Label>
              <Tiles tiles={view.subfolders} outlined year={year} />
            </>
          )}
          {view.papers.length ? <Rows rows={view.papers} /> : <p>{t("papers.none", { when })}</p>}
          {view.more > 0 && <p className={styles.meta}>{t("papers.more", { count: view.more })}</p>}
        </>
      )}
    </div>
  );
}

const KINDS = ["invoice", "receipt", "contract", "statement", "policy", "letter", "manual", "other"];

/** A paper's kind in the page's words; an unknown code as it is. */
function kindWord(t: ReturnType<typeof useT>, code: string): string {
  return KINDS.includes(code) ? t(`papers.kind.${code}`) : code;
}

/** The kind's code for words typed in the page's language, or the words as typed. */
function kindCode(t: ReturnType<typeof useT>, words: string): string {
  const typed = words.trim().toLowerCase();
  return KINDS.find((code) => t(`papers.kind.${code}`).toLowerCase() === typed) ?? typed;
}

type ReadFact = PaperDetail["read"][number];

/** Words with ``{name}`` holes, each hole filled with a node: a sentence whose values can be pressed. */
function fill(text: string, nodes: Record<string, ReactNode>): ReactNode[] {
  return text.split(/\{(\w+)\}/).map((part, i) => (i % 2 === 1 ? (nodes[part] ?? part) : part));
}

/**
 * In short (ARC-030), drawn as the paper itself: who it is from, its kind, date and amount, read from it.
 * Pressing a value corrects it (ARC-021); `Open the original` opens the file in a new tab (WEB-003.c).
 */
function PaperShort({ paper, onSaved }: { paper: PaperDetail; onSaved: (d: PaperDetail) => void }) {
  const t = useT();
  const language = useContext(LanguageContext);
  const [editing, setEditing] = useState<ReadFact>();
  const [value, setValue] = useState("");
  const read = Object.fromEntries(paper.read.map((f) => [f.key, f])) as Record<string, ReadFact | undefined>;
  // A paper's kind is a code; it is shown, and corrected, in the page's words (LNG-002.e).
  const shown = (fact: ReadFact) => (fact.key === "type" ? kindWord(t, fact.value) : fact.value);
  const value_ = (key: string, className?: string) => {
    const fact = read[key];
    if (!fact) return null;
    const corrected = paper.corrected.includes(key as PaperDetail["corrected"][number]);
    return (
      <button
        type="button"
        key={key}
        className={`${styles.value} ${className ?? ""}`}
        data-read={key}
        aria-label={`${t("papers.correct")}: ${t(`papers.read.${key}`)}, ${shown(fact)}${corrected ? ` · ${t("papers.corrected")}` : ""}`}
        onClick={() => {
          setEditing(fact);
          setValue(shown(fact));
        }}
      >
        {shown(fact)}
        {corrected && <span className={styles.corrected}> · {t("papers.corrected")}</span>}
      </button>
    );
  };
  const kind = read.type ? value_("type") : t("papers.short.paper");
  const sentence = [
    read.who ? t("papers.short.from") : "{kind}",
    read.date ? t("papers.short.dated") : "",
    ".",
    read.end_date ? t("papers.short.ends") : "",
  ].join("");
  const [saving, whileSaving] = useBusy();
  const save = async (fact: ReadFact) => {
    const saved = await api.call("papers.correct", {
      params: { paper: paper.row.id, key: fact.key },
      body: { value: fact.key === "type" ? kindCode(t, value) : value },
    });
    setEditing(undefined);
    onSaved(saved);
  };
  return (
    <Section icon="sparkle" label={t("side.in_short")} data-in-short>
      <div className={styles.shortPanel}>
        <div className={styles.shortPage} role="group" aria-label={t("papers.short.label")}>
          <span className={styles.shortTop}>
            <span className={styles.shortFrom}>{read.who ? value_("who") : paper.row.title}</span>
            {read.who && <span className={styles.meta}>{paper.row.title}</span>}
          </span>
          <span aria-hidden="true" className={styles.shortRule} />
          {paper.read.length > 0 ? (
            <span className={styles.shortText}>
              {fill(sentence, {
                kind,
                who: value_("who"),
                date: value_("date"),
                end: value_("end_date"),
              })}
            </span>
          ) : (
            <span className={styles.shortText}>{t("papers.not_read")}</span>
          )}
          {paper.warranty && (
            <span className={styles.shortText} data-warranty>
              {t(paper.warranty.by_law ? "papers.warranty.by_law" : "papers.warranty.until", {
                date: longDay(paper.warranty.until, language),
              })}
            </span>
          )}
          {read.amount && value_("amount", styles.shortBig)}
        </div>
        {editing && (
          <form
            className={styles.correct}
            onSubmit={(event) => {
              event.preventDefault();
              void whileSaving(() => save(editing));
            }}
          >
            <input
              value={value}
              onChange={(event) => setValue(event.currentTarget.value)}
              aria-label={t("papers.correct_label", { what: t(`papers.read.${editing.key}`).toLowerCase() })}
            />
            <Button kind="act" type="submit" busy={saving}>
              {t("action.save")}
            </Button>
            <Button kind="plain" onClick={() => setEditing(undefined)}>
              {t("action.cancel")}
            </Button>
          </form>
        )}
        <a href={paper.file} target="_blank" rel="noreferrer" className={styles.original}>
          {t("papers.open_original")}
          <span aria-hidden="true"> ↗</span>
        </a>
      </div>
    </Section>
  );
}

/** A path as the page says it: ``Bills / Energy`` becomes ``Bills, Energy``. */
function said(t: ReturnType<typeof useT>, path: string): string {
  return named(t, path.split(" / ").join(", "));
}

/** Where a paper went, as the page says it: ``Business, Receipts, Costs`` (ARC-027). */
export interface Moved {
  from: string;
  fromArea: number;
  to: string;
  toArea: number | null;
}

/** Moves a paper to a folder, or to another area where it keeps its folder, and says where it came from. */
async function moveTo(
  paper: PaperDetail,
  folder: string | null,
  area: number | null,
): Promise<[Moved, PaperDetail]> {
  const done = await api.call("papers.move", {
    params: { paper: paper.row.id },
    body: { folder, area, back: false },
  });
  return [
    { from: done.came_from, fromArea: done.came_from_area, to: done.paper.row.folder, toArea: area },
    done.paper,
  ];
}

/** Move to another folder (ARC-025): the folders of its area, a folder's subfolders, or a new folder in it. */
function FolderPicker({
  paper,
  onMoved,
  onCancel,
}: {
  paper: PaperDetail;
  onMoved: (moved: Moved, after: PaperDetail) => void;
  onCancel: () => void;
}) {
  const t = useT();
  const here = paper.row.folder;
  const [level, setLevel] = useState<FolderChoice | null>(null);
  const [choice, setChoice] = useState<string | null>(null);
  const [making, setMaking] = useState(false);
  const [name, setName] = useState("");
  const [refused, setRefused] = useState(false);
  const folders = paper.folders.filter((f) => f.area === paper.row.area);
  const inside = (parent: string | null) => folders.filter((f) => f.parent === parent);
  const holds = (f: FolderChoice) => here === f.path || here.startsWith(`${f.path} / `);
  const stepInto = (f: FolderChoice) => {
    setLevel(f);
    setChoice(here === f.path || inside(f.path).some((c) => holds(c)) ? null : f.path);
    setMaking(false);
    setName("");
    setRefused(false);
  };
  const back = () => {
    const parent = level?.parent ? folders.find((f) => f.path === level.parent) : undefined;
    if (parent) stepInto(parent);
    else setLevel(null);
  };
  const typed = name.trim();
  const target = level ? (making ? (typed ? `${level.path} / ${typed}` : null) : choice) : null;
  const ready = target !== null && target !== here;
  const move = async () => {
    if (!ready) return;
    try {
      onMoved(...(await moveTo(paper, target, null)));
    } catch {
      setRefused(true);
    }
  };
  return (
    <Asking
      label={t("papers.move")}
      line={t("papers.move.line", { folder: said(t, here) })}
      onCancel={onCancel}
    >
      {!level ? (
        <ul className={styles.moveList}>
          {inside(null).map((f) => (
            <li key={f.path}>
              <button
                type="button"
                className={styles.moveRow}
                onClick={() => stepInto(f)}
                data-move-folder={f.path}
              >
                <span className={styles.moveName}>
                  <span>
                    <strong>{f.name}</strong>
                    {holds(f) && <span className={styles.meta}> · {t("papers.now_here")}</span>}
                  </span>
                  {inside(f.path).length > 0 && (
                    <span className={styles.moveInside}>
                      {inside(f.path)
                        .map((c) => c.name)
                        .join(", ")}
                    </span>
                  )}
                </span>
                <span aria-hidden="true">›</span>
              </button>
            </li>
          ))}
        </ul>
      ) : (
        <div className={styles.moveInto}>
          <Button kind="plain" className={styles.moveBack} onClick={back} data-move-back>
            <BackMark />
            {level.parent ?? t("papers.every_folder")}
          </Button>
          <p className={styles.moveTitle}>{level.name}</p>
          <ul className={styles.moveList}>
            {[level, ...inside(level.path)].map((f) => (
              <li key={f.path} className={styles.moveChoice}>
                <label className={styles.moveRow}>
                  <input
                    type="radio"
                    name="move-to"
                    checked={!making && choice === f.path}
                    onChange={() => {
                      setChoice(f.path);
                      setMaking(false);
                    }}
                  />
                  <span className={styles.moveName}>
                    {f === level ? t("papers.straight_in", { name: level.name }) : f.name}
                  </span>
                  {here === f.path && <span className={styles.meta}>{t("papers.now_here")}</span>}
                </label>
                {f !== level && inside(f.path).length > 0 && (
                  <Button
                    kind="plain"
                    onClick={() => stepInto(f)}
                    aria-label={t("papers.inside", { name: f.name })}
                  >
                    ›
                  </Button>
                )}
              </li>
            ))}
            {level.roomy && (
              <li>
                {making ? (
                  <label className={styles.moveNew}>
                    <span>{t("papers.new_folder_in", { name: level.name })}</span>
                    <input
                      value={name}
                      placeholder={t("papers.new_folder_name")}
                      onChange={(event) => setName(event.currentTarget.value)}
                    />
                  </label>
                ) : (
                  <button type="button" className={styles.moveRow} onClick={() => setMaking(true)}>
                    <span aria-hidden="true">+</span>
                    <span className={styles.moveName}>{t("papers.new_folder_in", { name: level.name })}</span>
                  </button>
                )}
              </li>
            )}
          </ul>
        </div>
      )}
      {refused && (
        <p role="alert" className={styles.moveRefused}>
          {t("papers.move_refused")}
        </p>
      )}
      {ready && (
        <Button kind="act" onClick={() => void move()}>
          {t("papers.move_here", { where: said(t, target) })}
        </Button>
      )}
    </Asking>
  );
}

/** Move to another area (ARC-027): one press moves it, and it keeps its folder there. */
function AreaPicker({
  paper,
  onMoved,
  onCancel,
}: {
  paper: PaperDetail;
  onMoved: (moved: Moved, after: PaperDetail) => void;
  onCancel: () => void;
}) {
  const t = useT();
  const shell = useShell();
  const [refused, setRefused] = useState(false);
  const others = (shell.shell?.areas ?? []).filter((a) => a.id !== paper.row.area);
  const move = async (area: number) => {
    try {
      onMoved(...(await moveTo(paper, null, area)));
    } catch {
      setRefused(true);
    }
  };
  return (
    <Asking label={t("papers.move_area")} line={t("papers.move_area.line")} onCancel={onCancel}>
      {others.map((a) => (
        <Goal key={a.id} onClick={() => void move(a.id)} data-move-to={a.name}>
          <AreaMark stock={a.stock} />
          {a.name}
        </Goal>
      ))}
      {refused && (
        <p role="alert" className={styles.moveRefused}>
          {t("papers.move_area.refused")}
        </p>
      )}
    </Asking>
  );
}

function Paper({
  id,
  onChanged,
  onRemoved,
}: {
  id: string;
  onChanged: () => void;
  onRemoved: (action: string, title: string) => void;
}) {
  const t = useT();
  const shell = useShell();
  const language = useContext(LanguageContext);
  const [search, setSearch] = useSearchParams();
  const found = useAnswer(() => api.call("papers.get", { params: { paper: id } }), [id]);
  const [paper, setPaper] = useState<PaperDetail>();
  const [moving, setMoving] = useState<"folder" | "area">();
  const [moved, setMoved] = useState<Moved>();
  const pressed = () => {
    found.reload();
    onChanged();
  };
  const questions = useSheetCards(pressed);
  const todos = useSheetCards(pressed);
  useEffect(() => {
    setPaper(found.data);
    setMoving(undefined);
    setMoved(undefined);
  }, [found.data]);
  const placed = (done: Moved, after: PaperDetail) => {
    setPaper(after);
    setMoving(undefined);
    setMoved(done);
    onChanged();
  };
  const close = () => {
    const next = new URLSearchParams(search);
    next.delete("paper");
    setSearch(next);
  };
  if (!paper) return null;
  const openedTodo = todos.openedCard("paper", close);
  if (openedTodo) return openedTodo;
  return (
    <Opened
      title={paper.row.title}
      meta={[
        named(t, paper.row.folder),
        shell.several ? shell.areaById(paper.row.area)?.name : undefined,
        longDay(paper.row.day, language),
      ]
        .filter(Boolean)
        .join(" · ")}
      onClose={close}
      reading
    >
      <PaperShort paper={paper} onSaved={setPaper} />
      <SheetQuestions cards={paper.questions} sheet={questions} />
      <SheetCards
        cards={paper.todos}
        here={{ place: "papers", id: id }}
        sheet={todos}
        icon="check-circle"
        label={paper.todos.length > 1 ? t("side.todos", { count: paper.todos.length }) : t("side.todo")}
        data-paper-todos
      />
      <SheetEvents events={paper.events} onChange={() => found.reload()} />
      <Related
        items={[
          ...paper.linked.map((link) => ({
            key: `${link.place}-${link.id}`,
            icon: PLACE_ICON[link.place] ?? "file-text",
            label: link.title,
            where: t(`place.${link.place}`),
            to: placePath(link.place, link.id),
          })),
          // The thing it is the proof of purchase of, in What I know (WRT-003).
          ...(paper.warranty
            ? [
                {
                  key: "thing",
                  icon: "sparkle" as const,
                  label: paper.warranty.thing,
                  where: t("papers.what_i_know"),
                  to: "/office/know",
                },
              ]
            : []),
        ]}
      />
      <SheetFoot>
        <Improve>
          {moved && (
            <DoneLine
              stamp="filed"
              text={t("papers.moved", {
                where: [
                  moved.toArea === null ? "" : (shell.areaById(moved.toArea)?.name ?? ""),
                  said(t, moved.to),
                ]
                  .filter(Boolean)
                  .join(", "),
              })}
              onUndo={async () => {
                const back = await api.call("papers.move", {
                  params: { paper: paper.row.id },
                  body: { folder: moved.from, area: moved.fromArea, back: true },
                });
                setPaper(back.paper);
                setMoved(undefined);
                onChanged();
              }}
            />
          )}
          {moving === "folder" && (
            <FolderPicker paper={paper} onCancel={() => setMoving(undefined)} onMoved={placed} />
          )}
          {moving === "area" && (
            <AreaPicker paper={paper} onCancel={() => setMoving(undefined)} onMoved={placed} />
          )}
          {!moving && (
            <>
              <Correction
                label={t("papers.move")}
                line={t("papers.move.line", { folder: said(t, paper.row.folder) })}
                onClick={() => setMoving("folder")}
                data-move-start
              />
              {shell.several && (
                <Correction
                  label={t("papers.move_area")}
                  line={t("papers.move_area.line")}
                  onClick={() => setMoving("area")}
                  data-move-area-start
                />
              )}
              {paper.keep_until === null && (
                <Correction
                  label={t("papers.remove")}
                  line={t("papers.remove.line")}
                  onClick={async () => {
                    const removed = await api.call("papers.remove", { params: { paper: paper.row.id } });
                    onRemoved(removed.action, paper.row.title);
                    close();
                  }}
                />
              )}
            </>
          )}
          {!moving && paper.keep_until !== null && (
            <p className={styles.kept} data-kept>
              {t("papers.kept_until", { date: longDay(paper.keep_until, language) })}
            </p>
          )}
        </Improve>
        <WhatHappened
          item={paper.row.id}
          seen={paper}
          shown={paper.where.why}
          onChange={() => {
            found.reload();
            onChanged();
          }}
          where={
            <p data-where>
              <strong>{named(t, paper.where.where)}.</strong> {paper.where.why}
            </p>
          }
        />
      </SheetFoot>
    </Opened>
  );
}

/** Papers (screens.md 5, ARC-022): add a paper, the folders with a year switch, Just in, a paper opened. */
export function Papers() {
  const params = useParams();
  const [search] = useSearchParams();
  const folder = params["*"];
  const paper = search.get("paper");
  const navigate = useNavigate();
  const t = useT();
  const [version, setVersion] = useState(0);
  const [removed, setRemoved] = useState<{ action: string; title: string }>();
  const changed = () => setVersion((v) => v + 1);
  const note = removed && (
    <DoneLine
      key={removed.action}
      stamp="removed"
      text={t("papers.removed", { title: removed.title })}
      onUndo={async () => {
        await api.call("papers.undo_remove", { params: { action: removed.action } });
        setRemoved(undefined);
        changed();
      }}
    />
  );
  const changes = { version, note };
  useEffect(() => {
    if (folder === "") navigate("/papers", { replace: true });
  }, [folder, navigate]);
  return (
    <div className={styles.papers} data-screen="papers">
      {folder ? <Folder id={folder} changes={changes} /> : <Home changes={changes} />}
      {paper && (
        <Paper
          id={paper}
          onChanged={changed}
          onRemoved={(action, title) => {
            setRemoved({ action, title });
            changed();
          }}
        />
      )}
    </div>
  );
}
