"""The synthetic redaction set of the name finder (RED-009.d, LNG-011.a).

Generated from fixed templates and a fixed seed, so it is the same on every run. Every value is
made up: names from short lists, example.* mail domains, streets and places that do not exist
together. Each text lists what the name finder must find in it.
"""

from __future__ import annotations

import random
from typing import Any

R = random.Random(20261213)  # noqa: S311 - a fixed, repeatable fixture, not a secret
NL_F = [
    "Sanne",
    "Daan",
    "Femke",
    "Bram",
    "Lotte",
    "Thijs",
    "Noor",
    "Jesse",
    "Eva",
    "Ruben",
    "Anouk",
    "Joris",
    "Ilse",
    "Wouter",
    "Marieke",
    "Pieter",
    "Floor",
    "Koen",
    "Esther",
    "Hidde",
]
NL_L = [
    "de Vries",
    "Jansen",
    "Bakker",
    "Visser",
    "Smit",
    "Meijer",
    "van den Berg",
    "Mulder",
    "de Boer",
    "Dekker",
    "van Leeuwen",
    "Hendriks",
    "Peters",
    "Kramer",
    "Brouwer",
    "Vermeulen",
    "van Dijk",
    "Bos",
]
EN_F = [
    "Emily",
    "James",
    "Olivia",
    "Thomas",
    "Grace",
    "Daniel",
    "Chloe",
    "Samuel",
    "Hannah",
    "Oliver",
    "Lucy",
    "Henry",
    "Sophie",
    "Jack",
    "Amelia",
    "William",
]
EN_L = [
    "Thompson",
    "Walker",
    "Harris",
    "Clarke",
    "Robinson",
    "Wright",
    "Hughes",
    "Edwards",
    "Turner",
    "Parker",
    "Collins",
    "Bennett",
    "Morgan",
    "Cooper",
]
NL_ST = [
    "Dorpsstraat",
    "Kerkweg",
    "Molenlaan",
    "Stationsplein",
    "Lindengracht",
    "Havenkade",
    "Beukenlaan",
    "Schoolstraat",
    "Wilhelminasingel",
    "Zeedijk",
]
NL_CI = ["Voorhout", "Lindendam", "Bergwijk", "Zandvoort aan den Rijn", "Oosterveen", "Hoogkerk"]
EN_ST = [
    "High Street",
    "Mill Road",
    "Church Lane",
    "Station Road",
    "Park Avenue",
    "Queen Street",
    "Elm Grove",
]
EN_CI = ["Ashford", "Oakham", "Lindfield", "Bramley", "Easton"]


PC = "ABCDEFGHJKLMNPRSTVWXZ"


def amt(cur: str) -> str:

    v = R.randint(5, 4800) + R.randint(0, 99) / 100
    if cur == "nl":
        return R.choice(
            [
                f"€ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
                f"EUR {v:.2f}".replace(".", ","),
                f"€{int(v)},-",
            ]
        )
    return R.choice([f"£{v:,.2f}", f"${v:,.2f}", f"€{v:.2f}"])


def email(first: str, last: str) -> str:
    return (first + "." + last.split()[-1]).lower() + "@example." + R.choice(["com", "org", "net"])


NL_T = [
    "Beste {P1},\n\nHierbij ontvangt u de factuur van november. Het bedrag van {A1} wordt op "
    "22 december afgeschreven. Met vriendelijke groet, {P2}",
    "Hoi {F1}, kun je vrijdag de sleutel ophalen bij {P2}, {ADDR}? Groetjes, {F3}",
    "Geachte heer {L1},\n\nUw aanslag bedraagt {A1}. Vragen? Mail naar {E1}.",
    "Van: {P1} <{E1}>\nOnderwerp: zwemles\n\nDag {F2}, de les van woensdag gaat niet door. "
    "Groet, {F1}",
    "Bevestiging: uw bestelling van {A1} wordt bezorgd op {ADDR}. Contact: {E2}",
    "Lieve {F1}, gefeliciteerd! Op zaterdag vieren we het bij {P2} thuis, {ADDR}.",
    "Herinnering: de huur van {A1} voor {ADDR} is nog niet ontvangen. {P1}, verhuurder",
    "Mevrouw {P1} heeft {A1} overgemaakt voor de schoolreis van {F2}.",
    "Afspraak met dokter {L1} op dinsdag om 10:00. Neem contact op via {E1} als u verhindert bent.",
    "{P1} en {P2} nodigen je uit voor de opening op {ADDR}. Toegang {A1}.",
    "Notulen ouderraad: {P1} (voorzitter) opent de vergadering. {F2} meldt dat de kas {A1} bevat.",
    "Graag ontvangen wij {A1} op onze rekening. Bij vragen kunt u {P2} bereiken via {E2}.",
    "Pakketje voor {P1} afgeleverd bij de buren op {ADDR}.",
    "Wij hebben uw verzoek ontvangen, {F1}. Uw adviseur is {P2}.",
    "Contract tussen {P1} en Studio Voorbeeld, ingangsdatum 1 januari. Maandbedrag {A1}.",
]
EN_T = [
    "Dear {P1},\n\nPlease find attached the invoice for November. The amount of {A1} is due "
    "on 22 December. Kind regards, {P2}",
    "Hi {F1}, could you pick up the keys from {P2} at {ADDR} on Friday? Thanks, {F3}",
    "Dear Mr {L1},\n\nYour bill comes to {A1}. Questions? Write to {E1}.",
    "From: {P1} <{E1}>\nSubject: swimming\n\nHello {F2}, Wednesday's lesson is cancelled. "
    "Best, {F1}",
    "Your order of {A1} will be delivered to {ADDR}. Contact us at {E2}.",
    "Dear {F1}, happy birthday! We're celebrating at {P2}'s place, {ADDR}, on Saturday.",
    "Reminder: the rent of {A1} for {ADDR} has not been received. {P1}, landlord",
    "Mrs {P1} paid {A1} for {F2}'s school trip.",
    "Appointment with Dr {L1} on Tuesday at 10:00. Email {E1} if you cannot make it.",
    "{P1} and {P2} invite you to the opening at {ADDR}. Entry {A1}.",
    "Minutes: {P1} (chair) opened the meeting. {F2} reported a balance of {A1}.",
    "Please transfer {A1} to our account. Questions can go to {P2} at {E2}.",
    "A parcel for {P1} was left with the neighbours at {ADDR}.",
    "We have received your request, {F1}. Your adviser is {P2}.",
    "Agreement between {P1} and Example Studio, starting 1 January. Monthly fee {A1}.",
]


def make(lang: str, n: int) -> list[dict[str, Any]]:
    out = []
    F, L, ST, CI, T = (
        (NL_F, NL_L, NL_ST, NL_CI, NL_T) if lang == "nl" else (EN_F, EN_L, EN_ST, EN_CI, EN_T)
    )
    for i in range(n):
        t = T[i % len(T)]
        f = [R.choice(F) for _ in range(4)]
        surnames = [R.choice(L) for _ in range(4)]
        if lang == "nl":
            letters = R.choice(PC) + R.choice(PC)
            postcode = f"{R.randint(1000, 9999)} {letters}"
            addr = f"{R.choice(ST)} {R.randint(1, 180)}, {postcode} {R.choice(CI)}"
        else:
            addr = f"{R.randint(1, 180)} {R.choice(ST)}, {R.choice(CI)}"
        vals = {
            "P1": f"{f[0]} {surnames[0]}",
            "P2": f"{f[1]} {surnames[1]}",
            "F1": f[0],
            "F2": f[2],
            "F3": f[3],
            "L1": surnames[2],
            "A1": amt(lang),
            "E1": email(f[0], surnames[0]),
            "E2": email(f[1], surnames[1]),
            "ADDR": addr,
        }
        text = t.format(**vals)
        exp = []
        for k, v in vals.items():
            if "{" + k + "}" in t:
                kind = {
                    "P": "name",
                    "F": "name",
                    "L": "name",
                    "A": "amount",
                    "E": "email",
                    "ADDR": "address",
                }[k if k == "ADDR" else k[0]]
                exp.append({"kind": kind, "text": v})
        out.append({"lang": lang, "text": text, "expect": exp})
    return out


REDACTION_SET: list[dict[str, Any]] = make("nl", 60) + make("en", 60)
