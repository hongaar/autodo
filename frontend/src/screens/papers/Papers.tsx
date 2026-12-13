import { type ChangeEvent, useContext, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router";
import { client } from "../../app/api";
import { LanguageContext, useT } from "../../app/i18n";
import { placePath } from "../../app/places";
import { useShell } from "../../app/shell-state";
import { useAnswer } from "../../app/useAnswer";
import { Button } from "../../ui/Button";
import { Opened } from "../../ui/Opened";
import { FilterRow } from "../../ui/Pill";
import { Card, Sheet } from "../../ui/Sheet";
import { Stamp } from "../../ui/Stamp";
import { Label, Prose, Title } from "../../ui/Type";
import {
  type Added,
  type Endpoints,
  endpoints,
  type FolderTile,
  type PaperDetail,
  type PaperRow,
} from "./contract";
import styles from "./Papers.module.css";

const api = client<Endpoints>(endpoints);
const POLL_MS = 1000;
const ALL = "all";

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
            <span className={styles.tileName}>{tile.name}</span>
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
                {[row.folder, shell.several ? shell.areaById(row.area)?.name : undefined]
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
        <span aria-hidden="true">+ </span>
        <strong>{reading ? t("papers.reading") : t("papers.add")}</strong>
        {!reading && <span className={styles.hint}>{t("papers.add_hint")}</span>}
      </button>
      <div role="status" className={styles.result} data-added={state?.state}>
        {state?.state === "filed" && (
          <>
            <Stamp word="filed" landing />
            <span>{t("papers.filed_in", { where: state.folder ?? "" })}</span>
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

function Home() {
  const t = useT();
  const { area } = useShell();
  const first = useAnswer(() => api.call("papers.home", { query: { area } }), [area]);
  const [year, setYear] = useYear(first.data?.years);
  const home = useAnswer(() => api.call("papers.home", { query: { area, year } }), [area, year]);
  const data = home.data ?? first.data;
  const fresh = data?.just_in.length ?? 0;
  const empty =
    first.data !== undefined && first.data.folders.length === 0 && first.data.just_in.length === 0;
  return (
    <>
      <Title>{t("place.papers")}</Title>
      <p className={styles.summary}>
        {empty
          ? t("papers.no_papers")
          : fresh
            ? t("papers.came_in", { count: fresh })
            : t("papers.nothing_new")}
      </p>
      <AddPaper
        onFiled={() => {
          first.reload();
          home.reload();
        }}
      />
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
    </>
  );
}

function Folder({ id }: { id: string }) {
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
    [id, area, year],
  );
  const view = found.data;
  const when = year === null ? t("papers.when.all") : year === "older" ? t("papers.when.older") : year;
  const total = view ? view.papers.length + view.more : 0;
  const back = view?.parent ? `/papers/folders/${view.parent.id}` : "/papers";
  return (
    <>
      <Link to={`${back}?year=${year ?? ALL}`} className={styles.back} data-back>
        <span aria-hidden="true">‹ </span>
        {view?.parent?.name ?? t("papers.all_folders")}
      </Link>
      {view && (
        <>
          <Title>{view.name}</Title>
          <p className={styles.summary}>{t("papers.count", { count: total, when })}</p>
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
    </>
  );
}

const KINDS = ["invoice", "receipt", "contract", "statement", "policy", "letter", "other"];

/** A paper's kind in the page's words; an unknown code as it is. */
function kindWord(t: ReturnType<typeof useT>, code: string): string {
  return KINDS.includes(code) ? t(`papers.kind.${code}`) : code;
}

/** The kind's code for words typed in the page's language, or the words as typed. */
function kindCode(t: ReturnType<typeof useT>, words: string): string {
  const typed = words.trim().toLowerCase();
  return KINDS.find((code) => t(`papers.kind.${code}`).toLowerCase() === typed) ?? typed;
}

function ReadLine({
  paper,
  fact,
  onSaved,
}: {
  paper: PaperDetail;
  fact: PaperDetail["read"][number];
  onSaved: (d: PaperDetail) => void;
}) {
  const t = useT();
  // A paper's kind is a code; it is shown, and corrected, in the page's words (LNG-002.e).
  const kind = fact.key === "type";
  const shown = kind ? kindWord(t, fact.value) : fact.value;
  const [editing, setEditing] = useState(false);
  const [value, setValue] = useState(shown);
  const what = t(`papers.read.${fact.key}`);
  const corrected = paper.corrected.includes(fact.key as PaperDetail["corrected"][number]);
  return (
    <div className={styles.fact} data-read={fact.key}>
      <dt>{what}</dt>
      <dd>
        {editing ? (
          <form
            className={styles.correct}
            onSubmit={async (event) => {
              event.preventDefault();
              const saved = await api.call("papers.correct", {
                params: { paper: paper.row.id, key: fact.key },
                body: { value: kind ? kindCode(t, value) : value },
              });
              setEditing(false);
              onSaved(saved);
            }}
          >
            <input
              value={value}
              onChange={(event) => setValue(event.currentTarget.value)}
              aria-label={t("papers.correct_label", {
                what: what.toLowerCase(),
              })}
            />
            <Button kind="act" type="submit">
              {t("action.save")}
            </Button>
          </form>
        ) : (
          <>
            <span>{shown}</span>
            {corrected && <span className={styles.meta}> · {t("papers.corrected")}</span>}{" "}
            <Button
              kind="plain"
              onClick={() => setEditing(true)}
              aria-label={`${t("papers.correct")}: ${what}`}
            >
              {t("papers.correct")}
            </Button>
          </>
        )}
      </dd>
    </div>
  );
}

function Paper({ id }: { id: string }) {
  const t = useT();
  const shell = useShell();
  const language = useContext(LanguageContext);
  const [search, setSearch] = useSearchParams();
  const found = useAnswer(() => api.call("papers.get", { params: { paper: id } }), [id]);
  const [paper, setPaper] = useState<PaperDetail>();
  useEffect(() => setPaper(found.data), [found.data]);
  const close = () => {
    const next = new URLSearchParams(search);
    next.delete("paper");
    setSearch(next);
  };
  if (!paper) return null;
  return (
    <Opened
      title={paper.row.title}
      meta={[
        paper.row.folder,
        shell.several ? shell.areaById(paper.row.area)?.name : undefined,
        longDay(paper.row.day, language),
      ]
        .filter(Boolean)
        .join(" · ")}
      onClose={close}
      reading
    >
      <Label>{t("papers.the_page")}</Label>
      <Sheet className={styles.page}>
        {paper.kind === "image" ? (
          <img src={paper.file} alt={paper.row.title} className={styles.pageView} />
        ) : paper.kind === "pdf" ? (
          <iframe src={paper.file} title={paper.row.title} className={styles.pageView} />
        ) : null}
        <a href={paper.file} target="_blank" rel="noreferrer">
          {t("papers.open_page")}
        </a>
      </Sheet>
      <Label>{t("section.what_i_read")}</Label>
      {paper.read.length ? (
        <dl className={styles.facts}>
          {paper.read.map((fact) => (
            <ReadLine key={fact.key} paper={paper} fact={fact} onSaved={setPaper} />
          ))}
        </dl>
      ) : (
        <p>{t("papers.not_read")}</p>
      )}
      {paper.linked.length > 0 && (
        <>
          <Label>{t("papers.linked")}</Label>
          <ul className={styles.links}>
            {paper.linked.map((link) => (
              <li key={`${link.place}-${link.id}`}>
                <Link to={placePath(link.place, link.id)}>{link.title}</Link>
              </li>
            ))}
          </ul>
        </>
      )}
      <Label>{t("papers.where")}</Label>
      <p data-where>
        <strong>{paper.where.where}.</strong> {paper.where.why}
      </p>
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
  useEffect(() => {
    if (folder === "") navigate("/papers", { replace: true });
  }, [folder, navigate]);
  return (
    <div className={styles.papers} data-screen="papers">
      {folder ? <Folder id={folder} /> : <Home />}
      {paper && <Paper id={paper} />}
    </div>
  );
}
