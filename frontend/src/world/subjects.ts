import type { WorldSubject } from "./types";

/** The people and things autodo knows about (Find, SRH-015), from the prototype's find board. */
export const subjects: WorldSubject[] = [
  {
    key: "eneco",
    name: "Eneco",
    kind: "Energy supplier",
    area: "household",
    facts: [
      { text: "Customer number 55 20 183", sensitive: false },
      { text: "Contract fixed until 1 Feb 2027", sensitive: false },
      { text: "Usually about € 147 a month", sensitive: false },
      { text: "Portal password hint: the blue mug", sensitive: true },
    ],
  },
  {
    key: "vos",
    name: "Studio Vos",
    kind: "Client",
    area: "business",
    facts: [
      { text: "Contact: Sam, by mail", sensitive: false },
      { text: "Usually pays within 3 weeks", sensitive: false },
    ],
  },
  {
    key: "beer",
    name: "De Kleine Beer",
    kind: "Daycare",
    area: "household",
    facts: [
      { text: "Daycare for Noor", sensitive: false },
      { text: "2 days a week, until 31 Dec 2026", sensitive: false },
    ],
  },
  {
    key: "noor",
    name: "Noor",
    kind: "Family",
    area: "household",
    facts: [
      { text: "Passport runs out 18 Apr 2027", sensitive: false },
      { text: "School: De Regenboog, group 5", sensitive: false },
    ],
  },
  {
    key: "car",
    name: "The car",
    kind: "Thing",
    area: "household",
    facts: [
      { text: "Inspection runs out 14 Feb 2027", sensitive: false },
      { text: "Garage: Garage Smit", sensitive: false },
    ],
  },
];
