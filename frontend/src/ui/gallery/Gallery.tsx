import { type ReactNode, useState } from "react";
import { useNavigate, useParams } from "react-router";
import { useT } from "../../app/i18n";
import { useShell } from "../../app/shell-state";
import { Button, OpenLink } from "../Button";
import { DoneLine } from "../Done";
import { FindField } from "../FindField";
import { Opened } from "../Opened";
import { FilterRow, Tag } from "../Pill";
import { Card, Sheet } from "../Sheet";
import { Stamp, type StampWord } from "../Stamp";
import { Headline, Label, Prose, Title } from "../Type";
import styles from "./Gallery.module.css";

const STAMPS: StampWord[] = [
  "done",
  "paid",
  "filed",
  "put_away",
  "put_back",
  "later",
  "noted",
  "fixed",
  "connected",
  "saved",
];
const STOCKS = ["pink", "mint", "sky", "butter", "lilac"] as const;
const ROWS = [
  {
    id: "beer",
    title: "De Kleine Beer",
    line: "The daycare contract for 2027 is ready to sign.",
    area: "Household",
  },
  { id: "vos", title: "Studio Vos", line: "They ask whether the hours can be split.", area: "Business" },
  { id: "eneco", title: "Eneco", line: "The bill for November, paid by direct debit.", area: "Household" },
  {
    id: "letter",
    title: "Weekly letter, group 5",
    line: "The museum trip is on 17 December. Opens as a sheet for reading.",
    area: "Household",
    reading: true,
  },
];

function Pieces({ theme }: { theme: string }) {
  const t = useT();
  const { shell } = useShell();
  const [folder, setFolder] = useState<"needs_you" | "for_reading" | "put_away">("needs_you");
  const [year, setYear] = useState<"2026" | "2025" | "older" | null>("2026");
  const [done, setDone] = useState(false);
  const navigate = useNavigate();
  const { row } = useParams();
  const areaId = (name: string) => shell?.areas.find((a) => a.name === name)?.id ?? null;
  return (
    <div className={styles.pieces}>
      <Headline>{t("weather.mostly_clear")}</Headline>
      <Prose>Two small things today, then you're free.</Prose>
      <Title>Mail</Title>

      <Label>Buttons</Label>
      <div className={styles.line}>
        <Button kind="act">I've paid it</Button>
        <Button kind="open">How to sign</Button>
        <Button kind="plain">{t("action.tomorrow")}</Button>
        <OpenLink to="/gallery">All details</OpenLink>
      </div>

      <Label>Filter row</Label>
      <FilterRow
        label={`Folder (${theme})`}
        value={folder}
        onChange={setFolder}
        choices={[
          { value: "needs_you", label: t("section.needs_you"), count: 3 },
          { value: "for_reading", label: "For reading", count: 4 },
          { value: "put_away", label: t("section.put_away"), count: 12 },
        ]}
      />
      <FilterRow
        label={`Year (${theme})`}
        value={year}
        onChange={setYear}
        clearable
        onClear={() => setYear(null)}
        choices={[
          { value: "2026", label: "2026" },
          { value: "2025", label: "2025" },
          { value: "older", label: "Older" },
        ]}
      />

      <Label>Stamps</Label>
      <div className={styles.line}>
        {STAMPS.map((word) => (
          <Stamp key={word} word={word} />
        ))}
        <Tag>On Today</Tag>
      </div>

      <Label>Cards with the area edge</Label>
      <ul className={styles.rows}>
        {ROWS.map((r) => (
          <li key={r.id}>
            <Card area={areaId(r.area)} current={row === r.id}>
              <button
                type="button"
                className={styles.rowButton}
                onClick={() => navigate(`/gallery/${r.id}`)}
                data-row={r.id}
              >
                <strong>{r.title}</strong>
                <span>{r.line}</span>
              </button>
            </Card>
          </li>
        ))}
      </ul>

      <Label>Done, with Undo</Label>
      {done ? (
        <DoneLine stamp="paid" text="Dentist bill paid." onUndo={() => setDone(false)} />
      ) : (
        <Sheet>
          <p className={styles.cardTitle}>The dentist bill is due today</p>
          <Button kind="act" onClick={() => setDone(true)}>
            I've paid it
          </Button>
        </Sheet>
      )}

      <Label>Find or ask</Label>
      <FindField place="mail" />
    </div>
  );
}

function Panel({ theme, stock, children }: { theme: "light" | "dark"; stock: string; children: ReactNode }) {
  return (
    <section data-theme={theme} data-stock={stock} className={styles.panel} aria-label={`${theme}, ${stock}`}>
      {children}
    </section>
  );
}

/** The kit's gallery (UIX-024): every piece, both themes side by side, and ink on every stock. */
export function Gallery() {
  const { row } = useParams();
  const navigate = useNavigate();
  const opened = ROWS.find((r) => r.id === row);
  return (
    <main className={styles.gallery}>
      <h1 className={styles.heading}>The kit</h1>
      <div className={styles.themes}>
        <Panel theme="light" stock="pink">
          <Pieces theme="light" />
        </Panel>
        <Panel theme="dark" stock="pink">
          <Pieces theme="night" />
        </Panel>
      </div>
      <h2 className={styles.heading}>Paper stocks</h2>
      <div className={styles.stocks}>
        {STOCKS.map((stock) => (
          <Panel key={stock} theme="light" stock={stock}>
            <Label as="h3">{stock}</Label>
            <Prose>Ink on {stock} paper.</Prose>
            <Sheet>
              <p className={styles.cardTitle}>A sheet on {stock}</p>
            </Sheet>
            <div className={styles.line}>
              <Button kind="act">Act</Button>
              <Button kind="open">Open</Button>
              <Stamp word="filed" />
            </div>
          </Panel>
        ))}
      </div>
      {opened && (
        <Opened
          title={opened.title}
          onClose={() => navigate("/gallery")}
          reading={opened.reading}
          actions={
            <>
              <Button kind="act">I've read it</Button>
              <Button kind="plain">Tomorrow</Button>
            </>
          }
        >
          <Prose>{opened.line}</Prose>
        </Opened>
      )}
    </main>
  );
}
