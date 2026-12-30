import { type ReactNode, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router";
import { useT } from "../../app/i18n";
import { AreaSwitch } from "../../app/Menus";
import { useShell } from "../../app/shell-state";
import type { EventLine, Week } from "../../screens/calendar/contract";
import { Switch } from "../../screens/calendar/FeedSheet";
import { SheetEvents } from "../../screens/calendar/SheetEvents";
import { DueChip, PhoneWeek, WideWeek } from "../../screens/calendar/Week";
import { WeekHead } from "../../screens/calendar/WeekHead";
import type { Step } from "../../screens/history/contract";
import { Story } from "../../screens/history/History";
import { AccountPicker, AccountView, Choices } from "../../screens/money/Accounts";
import type { Account } from "../../screens/money/contract";
import { CategoryFilter, CategoryPicks } from "../../screens/money/route";
import { CardView, type Presses } from "../../screens/today/CardView";
import type { Update as NewerUpdate, Card as TodayCard } from "../../screens/today/contract";
import { Later } from "../../screens/today/Later";
import { UpdateNotice } from "../../screens/today/UpdateNotice";
import { AreaMark } from "../AreaMark";
import { Avatar, DRAWN_PICTURE } from "../Avatar";
import { Back, Button, OpenLink } from "../Button";
import { CallText } from "../CallText";
import { CopyRow, GoLink } from "../Copy";
import { DoneLine } from "../Done";
import { FindField } from "../FindField";
import { Fold, type FoldState } from "../Fold";
import { type HowStep, HowSteps } from "../HowSteps";
import { Icon } from "../Icon";
import { after, LEAVE_MS, UNDO_MS } from "../motion";
import { Opened } from "../Opened";
import { FilterRow, Tag } from "../Pill";
import { Card, Sheet } from "../Sheet";
import { Asking, Correction, Goal, Improve, InShort, MailText, Related, Section, SheetFoot } from "../Side";
import { Stamp, type StampWord } from "../Stamp";
import { Steps } from "../Steps";
import { Swatch } from "../Swatch";
import { Headline, Label, Prose, Title } from "../Type";
import { useDeal } from "../useDeal";
import { Waiting } from "../Waiting";
import { type Forced, forcedCss } from "./force";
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
  "removed",
  "changed",
  "moved",
  "put_together",
  "not_added",
  "check",
  "waiting",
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

type State = "normal" | Forced;
type Size = "normal" | "large";

/** The account picker of Money's In and out (LED-022, LED-037): a pill with a menu of accounts by kind and their
 * balances; then the category filter beside its heading (LED-022.c), what an account by hand did (LED-036),
 * a difference before and after it asks what it is, interest from the balance (LED-039, LED-040), and the
 * outlined choices of its sheet, an area with its colour. */
function GalleryPicker({ areaId }: { areaId: (name: string) => number | null }) {
  const [chosen, setChosen] = useState<string | null>(null);
  const [category, setCategory] = useState<number | null>(null);
  const [picked, setPicked] = useState("Household");
  const bank = (id: string, area: string, number: string, minor: number, saving?: string) => ({
    id,
    kind: "bank" as const,
    area: areaId(area),
    name: saving ?? null,
    number,
    balance: { minor, currency: "EUR" },
    on: "2026-12-09",
    fetched_from: area === "Household" ? "Example Bank" : null,
    fetched_at: area === "Household" ? "2026-12-09T04:12:00Z" : null,
    account_kind: saving ? ("savings" as const) : ("everyday" as const),
    did: null,
    payees: [],
    difference: null,
    interest_in: null,
    interest: null,
    can_ask: false,
  });
  const eur = (minor: number) => ({ minor, currency: "EUR" });
  const investments: Account = {
    ...bank("holding:1", "Household", "", 1420000, "Investments"),
    kind: "holding",
    number: null,
    on: "2026-11-30",
    fetched_from: null,
    fetched_at: null,
    account_kind: "investments",
    did: {
      interest: eur(0),
      dividends: eur(0),
      moved: eur(20000),
      put_in: eur(1200000),
      up: eur(220000),
      earlier: null,
      given: eur(1400000),
      added: eur(20000),
    },
  };
  const off = (asks: boolean): Account => ({
    ...bank("bank:1", "Household", "4821", 98030),
    difference: { amount: eur(35), since: "2026-12-02", asks },
  });
  const grows: Account = {
    ...bank("bank:1", "Household", "4821", 98030),
    interest_in: "balance",
    interest: eur(30),
  };
  return (
    <div className={styles.line}>
      <AccountPicker
        accounts={[
          bank("bank:1", "Household", "4821", 341218),
          bank("bank:2", "Business", "7702", 791402),
          bank("bank:3", "Household", "0937", 2150000, "Savings"),
          investments,
        ]}
        chosen={chosen}
        onChoose={setChosen}
        onAdd={() => undefined}
      />
      <CategoryFilter
        spent={{
          amount: { minor: 25822, currency: "EUR" },
          lines: [
            {
              category: cat(2, "energy"),
              amount: { minor: 14210, currency: "EUR" },
              usual: null,
              left: null,
              areas: [],
            },
            {
              category: cat(4, "groceries"),
              amount: { minor: 11612, currency: "EUR" },
              usual: null,
              left: null,
              areas: [],
            },
          ],
          other: [],
        }}
        chosen={category}
        onChoose={setCategory}
      />
      {[investments, off(false), off(true), grows].map((account, i) => (
        <AccountView key={i} account={account} onAsk={() => undefined} onSay={() => undefined} />
      ))}
      <Choices
        one
        label="Area"
        options={(["Household", "Business"] as const).map((name) => ({
          id: name,
          name,
          on: picked === name,
          mark: name === "Household" ? "mint" : "sky",
        }))}
        onPick={setPicked}
      />
    </div>
  );
}

/** Every category of a payment as small pills, with New category and what is not spending (CAT-004). */
function GalleryCategories() {
  const [chosen, setChosen] = useState(4);
  return (
    <div className={styles.picks}>
      <CategoryPicks
        categories={[
          cat(1, "housing"),
          cat(2, "energy"),
          cat(4, "groceries"),
          cat(5, "eating_out"),
          cat(6, "transport"),
          cat(17, "income", false),
          cat(18, "own", false),
        ]}
        chosen={chosen}
        onChoose={(c) => setChosen(c.id)}
        onAdd={() => undefined}
      />
    </div>
  );
}

/** A fixed category for the gallery (CAT-001). */
function cat(id: number, key: string, spending = true) {
  return { id, key, name: key, fixed: true, new: false, spending };
}

function Pieces({ theme }: { theme: string }) {
  const t = useT();
  const { shell } = useShell();
  const [folder, setFolder] = useState<"needs_you" | "for_reading" | "put_away">("needs_you");
  const [year, setYear] = useState<"2026" | "2025" | "older" | null>("2026");
  const [paper, setPaper] = useState<(typeof STOCKS)[number]>("mint");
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
        <Button kind="go">Next</Button>
        <Button kind="open">How to sign</Button>
        <Button kind="plain">{t("action.later")}</Button>
        <Back>{t("action.back")}</Back>
        <OpenLink to="/gallery">All details</OpenLink>
      </div>
      <Label as="h3">Disabled</Label>
      <div className={styles.line}>
        <Button kind="act" disabled>
          I've paid it
        </Button>
        <Button kind="go" disabled>
          Next
        </Button>
        <Button kind="open" disabled>
          How to sign
        </Button>
        <Button kind="plain" disabled>
          {t("action.later")}
        </Button>
      </div>
      <Label as="h3">
        Busy: pressed in and faded at once, after 0.4s a small scribble, until the press is done
      </Label>
      <div className={styles.line}>
        <Button kind="act" busy>
          Add a passkey
        </Button>
        <Button kind="go" busy>
          Log in with a passkey
        </Button>
        <Button kind="open" busy>
          How to sign
        </Button>
        <Button kind="plain" busy>
          {t("today.checking")}
        </Button>
        <Button kind="act" onClick={() => new Promise((done) => window.setTimeout(done, 3000))}>
          Press me, I take three seconds
        </Button>
      </div>
      <Label as="h3">With an icon: yellow-lined on a solid button by day, ink-lined on a light one</Label>
      <div className={styles.line}>
        <Button kind="act">
          <Icon name="check-circle" />
          I've paid it
        </Button>
        <Button kind="open">
          <Icon name="calendar-blank" />
          Add to calendar
        </Button>
        <Button kind="plain">
          <Icon name="paperclip" size={17} />
          Link a paper
        </Button>
      </div>
      <Label as="h3">Later, opening Tomorrow, In three days and Next week</Label>
      <div className={styles.line}>
        <Later title={`On a card (${theme})`} onLater={() => {}} />
        <Later title={`In a bar (${theme})`} onLater={() => {}} inBar />
      </div>

      <Label as="h3">A newer version, under Today's cards</Label>
      {NEWER.map((update) => (
        <UpdateNotice key={update.way} update={update} onTonight={() => {}} onNotNow={() => {}} />
      ))}

      <Label as="h3">A picker on a heading line: an outlined pill, never a card</Label>
      <GalleryPicker areaId={areaId} />

      <Label as="h3">Many choices as small pills, one of them new</Label>
      <GalleryCategories />

      <Label>
        A todo with one thing to do: the whole card opens it, its done words and Later lie over it
      </Label>
      <CardView
        card={ONE_THING}
        today="2026-12-09"
        current={false}
        leaving={undefined}
        stillFails={false}
        presses={NO_PRESSES}
      />

      <Label>A rule autodo learned: yes, or Not now, which teaches nothing</Label>
      <CardView
        card={LEARNED}
        today="2026-12-09"
        current={false}
        leaving={undefined}
        stillFails={false}
        presses={NO_PRESSES}
      />

      <Label>What came into an account without a payment: is it interest?</Label>
      <CardView
        card={INTEREST}
        today="2026-12-09"
        current={false}
        leaving={undefined}
        stillFails={false}
        presses={NO_PRESSES}
      />

      <Label>A todo that asks for a choice: its answers and a link, and the card itself opens nothing</Label>
      <CardView
        card={CHOICE}
        today="2026-12-09"
        current={false}
        leaving={undefined}
        stillFails={false}
        presses={NO_PRESSES}
      />

      <Label>Side sheet parts</Label>
      <div className={styles.side}>
        <InShort>De Kleine Beer renews for 2027. Two days a week, same hours.</InShort>
        <Section icon="question" label={t("side.question")}>
          <CardView
            card={SHEET_QUESTION}
            today="2026-12-09"
            current={false}
            leaving={undefined}
            stillFails={false}
            presses={NO_PRESSES}
          />
        </Section>
        <SheetEvents events={SHEET_EVENTS} onChange={() => {}} />
        <GalleryStory />
        <Section icon="envelope-simple" label={t("side.mail_from")}>
          <MailText
            fold
            head={{ from: "De Kleine Beer", date: "2 Dec", subject: "Renewal 2027" }}
            blocks={[
              "Dear parents,",
              "The contract for 2027 is ready in the parent portal.",
              "Kind regards",
            ].map((text) => ({ kind: "paragraph", runs: [{ text, href: null }], label: "" }))}
          />
        </Section>
        <Related
          items={[
            {
              key: "paper",
              icon: "file-text",
              label: "Renewal-2027.pdf",
              where: t("place.papers"),
              to: "/gallery",
            },
            {
              key: "money",
              icon: "coins",
              label: "Payment of € 240,00",
              note: "The same amount and the same name.",
              where: t("place.money"),
              to: "/gallery",
            },
            {
              key: "answer",
              icon: "arrow-bend-up-left",
              label: t("side.answer.web", { name: "Proton Mail" }),
              href: "https://mail.proton.me/",
            },
          ]}
        />
        <Related
          label="Where I got this"
          items={[
            {
              key: "bill",
              icon: "file-text",
              label: "Eneco, bill for November",
              where: t("place.papers"),
              onOpen: () => undefined,
              current: true,
            },
            {
              key: "debit",
              icon: "coins",
              label: "Direct debit of € 142,10 to Eneco",
              where: t("place.money"),
              onOpen: () => undefined,
            },
          ]}
        />
        <div className={styles.line}>
          {(
            [
              "check-circle",
              "alarm",
              "envelope-simple",
              "file-text",
              "coins",
              "sparkle",
              "signpost",
              "article",
              "paperclip",
              "question",
              "folder-simple",
              "arrow-bend-up-left",
              "eye",
              "warning",
              "graduation-cap",
            ] as const
          ).map((name) => (
            <Icon key={name} name={name} size={24} />
          ))}
        </div>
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
        look="small"
        choices={[
          { value: "2026", label: "2026" },
          { value: "2025", label: "2025" },
          { value: "older", label: "Older" },
        ]}
      />
      <FilterRow
        label={`Tabs (${theme})`}
        value={folder}
        onChange={setFolder}
        look="tabs"
        choices={[
          { value: "needs_you", label: t("section.needs_you"), count: 3 },
          { value: "for_reading", label: "For reading", count: 4 },
          { value: "put_away", label: t("section.put_away"), count: 12 },
        ]}
      />
      <FilterRow
        label={`Paper (${theme})`}
        value={paper}
        onChange={setPaper}
        choices={STOCKS.map((s) => ({ value: s, label: s.charAt(0).toUpperCase() + s.slice(1), tint: s }))}
      />

      <Label>Stamps</Label>
      <div className={styles.line}>
        {STAMPS.map((word) => (
          <Stamp key={word} word={word} />
        ))}
        <Stamp word="done" big />
        <Tag marked>On Today</Tag>
        <Tag marked>On Today from 15 Jan</Tag>
        <Tag>Set by you</Tag>
      </div>

      <Label>Avatars</Label>
      <div className={styles.line} data-gallery="avatars">
        <Avatar big name="Alex" picture={DRAWN_PICTURE} />
        <Avatar big name="Sam" />
        <Avatar name="Alex" picture={DRAWN_PICTURE} />
        <Avatar name="Sam" />
        <Avatar small name="Alex" picture={DRAWN_PICTURE} />
        <Avatar small name="Sam" />
      </div>

      <Label>Paper swatches</Label>
      <div className={styles.line} data-gallery="swatches">
        {(["mint", "sky", "butter", "lilac"] as const).map((stock) => (
          <Swatch key={stock} stock={stock} />
        ))}
      </div>

      <Label>Area marks, on the buttons that pick an area</Label>
      <div className={styles.line} data-gallery="area-marks">
        {(["mint", "sky", "butter", "lilac"] as const).map((stock) => (
          <Button key={stock} kind="act">
            <AreaMark stock={stock} />
            {stock === "mint"
              ? "Household"
              : stock === "sky"
                ? "Business"
                : stock === "butter"
                  ? "Garden"
                  : "Club"}
          </Button>
        ))}
      </div>

      <Label>Cards with the area edge</Label>
      <ul className={styles.rows}>
        {ROWS.map((r) => (
          <li key={r.id}>
            <Card area={areaId(r.area)} edge={r.area === "Business" ? "sky" : "mint"} current={row === r.id}>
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

      <Label>A todo card: open first, done second, then a line with Undo</Label>
      {done ? (
        <DoneLine stamp="paid" text="Dentist bill paid." onUndo={() => setDone(false)} />
      ) : (
        <Sheet>
          <p className={styles.cardTitle}>The dentist bill is due today</p>
          <div className={styles.line}>
            <Button kind="open">Payment details</Button>
            <Button kind="plain" onClick={() => setDone(true)}>
              I've paid it
            </Button>
          </div>
        </Sheet>
      )}
      <DoneLine stamp="fixed" text="The mailbox works again." />

      <Label>
        The Calendar: the week header with its picker, a due chip (no tick box), events and a Maybe
      </Label>
      <CalendarPieces />

      <Label>
        How to do it: a step's buttons open, copy, call, write or open a paper; a line says so when a link
        leaves the sender's site
      </Label>
      <Section icon="signpost" label="How to do it">
        <HowSteps steps={HOW_STEPS} />
      </Section>

      <Label>
        A recorded AI call: hidden words are marked, and a press shows what one stands for and back
      </Label>
      <RecordedText />

      <Label>Values to copy and a way out of the app, as an opened event and a todo show them</Label>
      <Section icon="ticket" label="To have at hand">
        <CopyRow item={{ key: "Booking reference", value: "K7QX2M" }} />
        <CopyRow item={{ key: "Seats", value: "14A to 14D" }} />
        <GoLink href="https://airline.example.com/check-in">Check in</GoLink>
      </Section>

      <Label>Find or ask</Label>
      <FindField place="mail" />

      <Label>Find or ask on a phone: from a second area on, the area switch starts the field</Label>
      <FindField areas={<AreaSwitch inField />} />

      <Label>The steps of an answer, with the model's thinking folded</Label>
      <Steps
        lines={[
          { key: "a", text: "Searched for “energy bill 2026”: 11 found" },
          { key: "b", text: "Searched for “Eneco”: 11 found" },
        ]}
        thinking="The question is about this year, so only bills dated 2026 count."
      />

      <Label>
        Waiting: the one mark that loops, until the page is there (still when the page keeps still)
      </Label>
      <Waiting line="I'm adding it up." />
    </div>
  );
}

/** A stay over three days, one bar across them (EVT-013). */
const STAY = {
  id: "g0",
  title: "Hotel De Zwaan",
  day: "2026-12-08",
  all_day: true,
  start: null,
  end: null,
  end_day: null,
  last_day: "2026-12-10",
  place: "Utrecht",
  state: "planned" as const,
  area: null,
  link: null,
};

/** A short week for the gallery: a stay, one Maybe, one event, something due and an all-day event. */
const WEEK: Week = {
  year: 2026,
  number: 50,
  first: "2026-12-07",
  last: "2026-12-13",
  today: "2026-12-09",
  time_zone: "Europe/Amsterdam",
  days: [
    "2026-12-07",
    "2026-12-08",
    "2026-12-09",
    "2026-12-10",
    "2026-12-11",
    "2026-12-12",
    "2026-12-13",
  ].map((day) => ({
    day,
    events: [
      ...(day >= STAY.day && day <= STAY.last_day ? [STAY] : []),
      ...(day === "2026-12-09"
        ? [
            {
              id: "g1",
              title: "Washing machine delivery",
              day,
              all_day: false,
              start: "13:00",
              end: "17:00",
              end_day: null,
              last_day: null,
              place: "Home",
              state: "proposed" as const,
              area: null,
              link: null,
            },
            {
              id: "g2",
              title: "Parents' evening",
              day,
              all_day: false,
              start: "16:00",
              end: "16:30",
              end_day: null,
              last_day: null,
              place: "De Regenboog, room 5",
              state: "planned" as const,
              area: null,
              link: { place: "mail" as const, id: "1", title: "De Regenboog" },
            },
          ]
        : day === "2026-12-12"
          ? [
              {
                id: "g3",
                title: "Museum trip",
                day,
                all_day: true,
                start: null,
                end: null,
                end_day: null,
                last_day: null,
                place: null,
                state: "planned" as const,
                area: null,
                link: null,
              },
            ]
          : []),
    ],
    due:
      day === "2026-12-11"
        ? [
            {
              day,
              kind: "todo" as const,
              title: "Sign the daycare renewal",
              what: null,
              key: null,
              area: null,
              card: "todo:1",
              subject: null,
              vat: null,
              link: null,
            },
          ]
        : [],
  })),
};

/** The events of an opened mail (MTR-043.a): a past one dimmed, a Maybe, a cancelled one struck through. */
const sheetEvent = (id: string, title: string, day: string, place: string): EventLine => ({
  id,
  title,
  day,
  all_day: true,
  start: null,
  end: null,
  end_day: null,
  last_day: null,
  place,
  state: "planned",
  area: null,
  link: null,
});
const NO_PRESSES: Presses = {
  open: () => {},
  done: () => {},
  skip: () => {},
  answer: () => {},
  later: () => {},
};
/** A newer version on Today, as each install can get it (REL-024 to REL-026). */
const NEWER: NewerUpdate[] = (["link", "tonight", "steps"] as const).map((way) => ({
  version: "1.2.0",
  changelog: null,
  way,
  wanted: false,
  went_back: false,
}));

/** Today's question on the item it is about, right under In short (BRF-025). */
const SHEET_QUESTION: TodayCard = {
  id: "gallery-question",
  area: 1,
  kind: "question",
  problem: false,
  title: "",
  why: "They have free slots in January.",
  due: null,
  since: null,
  open_label: null,
  done_label: null,
  answers: [
    { id: "yes", label: null },
    { id: "no", label: null },
  ],
  stamp: "noted",
  can_later: true,
  can_drop: true,
  can_skip: false,
  goes_to: null,
  fix: null,
  cause: null,
  proposal: { code: "make_card", facts: { title: "Book the car inspection" } },
  asks: null,
  later: null,
};
/** A todo that asks for a choice: two answers and a link to what it is about (BRF-028). */
const CHOICE: TodayCard = {
  ...SHEET_QUESTION,
  id: "gallery-choice",
  title: "New subscription: Example Streaming. Keep it?",
  why: "€13.99 every month since October.",
  open_label: "Look at the payments",
  answers: [
    { id: "keep", label: "Keep it" },
    { id: "turn", label: "I'll cancel it" },
  ],
  goes_to: { place: "money", id: "plan-spotify" },
  proposal: null,
};
/** A rule autodo learned: yes, or Not now, which teaches nothing (BRF-031). */
const LEARNED: TodayCard = {
  ...SHEET_QUESTION,
  id: "gallery-learned",
  why: "You put the mail “Spring sale” and the mail “Summer sale” away.",
  answers: [
    { id: "yes", label: null },
    { id: "not_now", label: null },
  ],
  can_drop: false,
  proposal: {
    code: "memory_change",
    facts: {
      case: "add_rule",
      area: "Household",
      text: "I put newsletters from Example Shop away.",
    },
  },
};
/** Whether what came into an account without a payment is interest, asked once (LED-041). */
const INTEREST: TodayCard = {
  ...SHEET_QUESTION,
  id: "gallery-interest",
  why: null,
  can_drop: false,
  proposal: null,
  asks: {
    kind: "interest",
    one: "Euro balance",
    other: "Example Bank",
    amount: { minor: 35, currency: "EUR" },
  },
};
/** A todo with one thing to do: its done words, and Not needed once it is opened (BRF-030). */
const ONE_THING: TodayCard = {
  ...SHEET_QUESTION,
  id: "gallery-one-thing",
  kind: "do",
  title: "Fill in the intake form for Example Physio",
  why: null,
  due: "2026-12-14",
  done_label: "I've filled it in",
  answers: [],
  stamp: "done",
  can_skip: true,
  proposal: null,
};
const SHEET_EVENTS: EventLine[] = [
  {
    ...sheetEvent("tree", "Decorating the tree", "2026-12-08", "De Regenboog"),
    all_day: false,
    start: "08:30",
    end: "09:00",
  },
  {
    ...sheetEvent("dinner", "Christmas dinner at school", "2099-12-17", "De Regenboog"),
    all_day: false,
    start: "17:30",
    end: "19:00",
    state: "proposed",
  },
  { ...sheetEvent("museum", "Museum trip, group 5", "2099-12-18", "Rijksmuseum"), state: "cancelled" },
];

const step = (id: string, at: string, who: string, code: string, facts: Record<string, string>): Step => ({
  id,
  at,
  who,
  code,
  facts,
  reason: "",
  learned: 0,
  how: null,
  undo: "never",
  action: null,
});
const STORY: Step[] = [
  step("e1", "2026-12-10T10:02:00Z", "alex", "mail.put_away", {}),
  {
    ...step("a2", "2026-12-09T08:16:00Z", "autodo", "action", { name: "mail_mark_read" }),
    how: "own",
    undo: "done",
    action: 2,
  },
  {
    ...step("a1", "2026-12-09T08:15:00Z", "autodo", "action", { name: "mail_label", label: "Household" }),
    reason: "Newsletters from Gemeente get the label Household.",
    how: "own",
    undo: "can",
    action: 1,
  },
  {
    ...step("t1", "2026-12-09T08:15:00Z", "autodo", "triaged", { category: "fyi" }),
    reason: "A newsletter from the municipality.",
    learned: 3,
  },
  step("i1", "2026-12-09T08:14:00Z", "autodo", "came", { kind: "mail", area: "Household" }),
];

/**
 * What happened, the closed row in a sheet's foot (#461): in it the steps under their days, with every kind of
 * mark: a learned step, Put it back, and one put back.
 */
function GalleryStory() {
  const [steps, setSteps] = useState(STORY);
  const press = (pressed: Step, how: "put_back" | "undo") =>
    setSteps((now) =>
      now.map((s) => (s.id === pressed.id ? { ...s, undo: how === "put_back" ? "done" : "can" } : s)),
    );
  return (
    <SheetFoot>
      <Improve>
        <Correction
          label="Move to another area"
          line="I learn from it: mail like this goes there next time."
          onClick={() => {}}
        />
        <Asking
          label="Move to another area"
          line="With it: its paper, to the same folder."
          onCancel={() => {}}
        >
          <Goal onClick={() => {}}>
            <AreaMark stock="mint" />
            Household
          </Goal>
          <Goal onClick={() => {}}>
            <AreaMark stock="sky" />
            Business
          </Goal>
        </Asking>
      </Improve>
      <Story steps={steps} onPress={press} />
    </SheetFoot>
  );
}

const RECORDED = [
  { placeholder: "[NAME_1]", value: "Eneco" },
  { placeholder: "[AMOUNT_1]", value: "€ 142,10" },
];

function RecordedText() {
  const [shown, setShown] = useState<ReadonlySet<string>>(new Set(["[AMOUNT_1]"]));
  return (
    <CallText
      text='{"sender": "[NAME_1]", "body": "Your bill is ready.\\nThe amount is [AMOUNT_1]."}'
      hidden={RECORDED}
      shown={shown}
      onFlip={(p) => setShown(new Set(shown.has(p) ? [...shown].filter((x) => x !== p) : [...shown, p]))}
    />
  );
}

function CalendarPieces() {
  const presses = { event: () => {}, due: () => {}, keep: () => {}, notRight: () => {} };
  return (
    <div className={styles.calendar}>
      <WeekHead week={WEEK} wide onWeek={() => {}} />
      {WEEK.days
        .flatMap((d) => d.due)
        .map((due) => (
          <DueChip key={due.title} due={due} onOpen={() => {}} />
        ))}
      <div className={styles.calendarGrid}>
        <WideWeek week={WEEK} open={null} presses={presses} />
      </div>
      <PhoneWeek week={WEEK} presses={presses} />
      <FeedSwitches />
    </div>
  );
}

/** The feed's switches (CAL-005, CAL-007), off and on, as the Calendar app link sheet shows them. */
function FeedSwitches() {
  const [on, setOn] = useState(true);
  const [plain, setPlain] = useState(false);
  return (
    <div>
      <Switch
        testId="public"
        on={on}
        busy={false}
        label="Also for Proton or Google Calendar"
        onChange={setOn}
      />
      <Switch
        testId="plain"
        on={plain}
        busy={false}
        label='Show only "autodo" as the title'
        onChange={setPlain}
      />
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

/** A card finished, its line with Undo, and Undo: the real fold and stamp, with the app's timings. */
function CardFold() {
  const [card, setCard] = useState<{ state?: FoldState; stamp: boolean } | null>({ stamp: false });
  const [line, setLine] = useState<{ state?: FoldState; late: boolean } | null>(null);
  const finish = () => {
    setCard({ state: "shut", stamp: true });
    setLine({ state: "openLate", late: true });
    after(LEAVE_MS, () => {
      setCard(null);
      setLine({ late: false });
    });
  };
  const undo = () => {
    setCard({ state: "open", stamp: false });
    setLine({ state: "shutNow", late: false });
    after(UNDO_MS, () => {
      setLine(null);
      setCard({ stamp: false });
    });
  };
  return (
    <div className={styles.deck} data-motion-demo="fold">
      {card && (
        <Fold state={card.state}>
          <Sheet className={styles.demoCard}>
            {card.stamp && (
              <span className={styles.demoStamp}>
                <Stamp word="paid" landing big />
              </span>
            )}
            <p className={styles.cardTitle}>The dentist bill is due today</p>
            <Button kind="act" onClick={card.state === undefined ? finish : undefined}>
              I've paid it
            </Button>
          </Sheet>
        </Fold>
      )}
      {line && (
        <Fold state={line.state}>
          <DoneLine
            stamp="paid"
            text="Dentist bill paid."
            late={line.late}
            onUndo={line.state === undefined ? undo : undefined}
          />
        </Fold>
      )}
    </div>
  );
}

const DEALT = {
  needs: ["The dentist", "Daycare"],
  reading: ["Newsletter", "School"],
  away: ["Eneco", "Garage"],
};
type DealtFolder = keyof typeof DEALT;

/** Folder tabs whose marker hops and whose rows are dealt from the side you go to (UIX-033). */
function Dealt() {
  const [folder, setFolder] = useState<DealtFolder>("needs");
  const dealt = useDeal<HTMLDivElement>(Object.keys(DEALT).indexOf(folder));
  return (
    <>
      <FilterRow<DealtFolder>
        label="Dealt folder"
        look="tabs"
        value={folder}
        onChange={setFolder}
        choices={[
          { value: "needs", label: "Needs you" },
          { value: "reading", label: "For reading" },
          { value: "away", label: "Put away" },
        ]}
      />
      <div ref={dealt}>
        {DEALT[folder].map((name) => (
          <Sheet key={name}>
            <p className={styles.cardTitle}>{name}</p>
          </Sheet>
        ))}
      </div>
    </>
  );
}

/** Replay buttons for the motion of guidelines §4, each running the kit's own animation. */
function Motion() {
  const navigate = useNavigate();
  const [stamp, setStamp] = useState(0);
  const [sweep, setSweep] = useState(0);
  return (
    <div className={styles.motion}>
      <section className={styles.demo} aria-label="Card done and Undo">
        <Label as="h3">Card done, then Undo · stamp 0.34s, fold from 0.5s in 0.45s, Undo 0.4s</Label>
        <CardFold />
      </section>
      <section className={styles.demo} aria-label="Stamp thump">
        <Label as="h3">The stamp thumps · 0.34s after 0.05s</Label>
        <div className={styles.line}>
          <Stamp key={stamp} word="done" landing big />
          <Button kind="plain" onClick={() => setStamp((n) => n + 1)}>
            Replay the stamp
          </Button>
        </div>
      </section>
      <section className={styles.demo} aria-label="Headline sweep">
        <Label as="h3">A new headline · sweep 0.45s, sentence drops in 0.4s</Label>
        <div key={sweep}>
          <Headline sweep={sweep > 0}>Two things</Headline>
        </div>
        <Button kind="plain" onClick={() => setSweep((n) => n + 1)}>
          Replay the headline
        </Button>
      </section>
      <section className={styles.demo} aria-label="Sheet grows">
        <Label as="h3">An opened sheet · grows out of what was pressed in 0.45s, back in 0.3s</Label>
        <Button kind="plain" onClick={() => navigate("/gallery/vos")}>
          Open a sheet
        </Button>
      </section>
      <section className={styles.demo} aria-label="Folder change">
        <Label as="h3">
          Another folder · the ink hops in 0.32s, rows are dealt from that side in 0.22s each
        </Label>
        <Dealt />
      </section>
      <section className={styles.demo} aria-label="Page moves">
        <Label as="h3">
          The whole page · a sheet on the pile, or turned over to the Back office, in 0.42s
        </Label>
        <div className={styles.line}>
          <Button kind="plain" onClick={() => navigate("/mail")}>
            Go to Mail
          </Button>
          <Button kind="plain" onClick={() => navigate("/office")}>
            Turn to the Back office
          </Button>
        </div>
      </section>
    </div>
  );
}

/** Pointer and keyboard states forced on, and the text size, for as long as the page is open. */
function useLook(size: Size): void {
  // The shell puts the user's stored look back each time it loads (at the start, and on a live update), so the
  // forced size goes on again after every load.
  const { version } = useShell();
  useEffect(() => {
    // A constructed sheet, since the page's policy refuses inline styles.
    if (typeof CSSStyleSheet === "undefined" || !("replaceSync" in CSSStyleSheet.prototype)) return;
    const sheet = new CSSStyleSheet();
    sheet.replaceSync(forcedCss());
    document.adoptedStyleSheets = [...document.adoptedStyleSheets, sheet];
    return () => {
      document.adoptedStyleSheets = document.adoptedStyleSheets.filter((s) => s !== sheet);
    };
  }, []);
  useEffect(() => {
    const root = document.documentElement.dataset;
    const before = root.text;
    if (size === "large") root.text = "large";
    else delete root.text;
    return () => {
      if (before === undefined) delete root.text;
      else root.text = before;
    };
  }, [size, version]);
}

/**
 * The component page (UIX-024): every piece of the kit in its variants and states, both themes side by side,
 * ink on every stock, a switch that forces hover, focus or pressed on without a pointer, normal and large
 * text, and replay buttons for the motion.
 */
const HOW_STEPS: HowStep[] = [
  {
    text: "Open the online vote with the button in their mail.",
    actions: [
      { kind: "open", value: "https://stem.example/v", label: "stem.example", came_from: "delinde.example" },
    ],
  },
  {
    text: "Fill in your voting code.",
    actions: [{ kind: "copy", value: "48-2210", label: "48-2210", came_from: null }],
  },
  {
    text: "Can't get in? Call or write to the office before 17:00.",
    actions: [
      { kind: "call", value: "020 555 0123", label: "020 555 0123", came_from: null },
      { kind: "write", value: "office@delinde.example", label: "office@delinde.example", came_from: null },
    ],
  },
  {
    text: "Bring the signed form.",
    actions: [{ kind: "paper", value: "1", label: "Trip-form.pdf", came_from: null }],
  },
  { text: "Tell me when it is done.", actions: [] },
];

export function Gallery() {
  const { row } = useParams();
  const navigate = useNavigate();
  const [state, setState] = useState<State>("normal");
  const [size, setSize] = useState<Size>("normal");
  useLook(size);
  const opened = ROWS.find((r) => r.id === row);
  const force = state === "normal" ? undefined : state;
  return (
    <main className={styles.gallery}>
      <h1 className={styles.heading}>The kit</h1>
      <div className={styles.switches}>
        <FilterRow
          label="State"
          value={state}
          onChange={setState}
          look="small"
          choices={[
            { value: "normal", label: "Normal" },
            { value: "hover", label: "Hover" },
            { value: "focus", label: "Focus" },
            { value: "pressed", label: "Pressed" },
          ]}
        />
        <FilterRow
          label="Text size"
          value={size}
          onChange={setSize}
          look="small"
          choices={[
            { value: "normal", label: "Normal text" },
            { value: "large", label: "Large text" },
          ]}
        />
      </div>
      <div data-force={force} data-forced-states>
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
          {STOCKS.map((stock) =>
            (["light", "dark"] as const).map((theme) => (
              <Panel key={`${stock}-${theme}`} theme={theme} stock={stock}>
                <Label as="h3">{`${stock}, ${theme === "light" ? "light" : "night"}`}</Label>
                <Prose>Ink on {stock} paper.</Prose>
                <Sheet>
                  <p className={styles.sheetTitle}>A sheet on {stock}</p>
                </Sheet>
                <div className={styles.line}>
                  <Button kind="act">Act</Button>
                  <Button kind="open">Open</Button>
                  <Button kind="plain">Later</Button>
                  <Stamp word="filed" />
                </div>
              </Panel>
            )),
          )}
        </div>
      </div>
      <h2 className={styles.heading}>Motion</h2>
      <Panel theme="light" stock="pink">
        <Motion />
      </Panel>
      {opened && (
        <Opened
          title={opened.title}
          meta={`To do · ${opened.area}`}
          onClose={() => navigate("/gallery")}
          reading={opened.reading}
          actions={
            <>
              <Button kind="act">I've read it</Button>
              <Button kind="plain">Later</Button>
            </>
          }
        >
          <Prose>{opened.line}</Prose>
        </Opened>
      )}
    </main>
  );
}
