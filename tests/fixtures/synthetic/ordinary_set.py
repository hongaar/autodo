"""Ordinary admin text for the name finder: what must stay readable (RED-013.b).

Made up. Each call is a list of texts sent together, with every name and place they hold.
"""

from __future__ import annotations

from dataclasses import dataclass

FOLDERS = (
    "Belastingen",
    "Contracten",
    "Financiën",
    "Garantie en handleidingen",
    "Overig",
    "Persoonlijk",
    "Persoonlijk / Abonnementen",
    "Verzekeringen",
    "Woning",
)


@dataclass(frozen=True)
class OrdinaryCall:
    texts: tuple[str, ...]
    holds: tuple[str, ...] = ()


ORDINARY_CALLS = (
    OrdinaryCall(
        (
            "je maandelijkse afschrijving komt eraan.txt",
            "Dit bedrag schrijven we binnenkort af.\n\n(https://www.voorbeeldmobiel.example/)\n\n"
            "je maandelijkse afschrijving\n\nHi Sanne,\n\nBinnen enkele werkdagen schrijven we "
            "automatisch 24,33 af voor je telefoonabonnement.\n\nDit is het maandbedrag van je "
            "abonnement.\n\nHeb je vragen? Check dan even onze app of neem contact op met onze "
            "klantenservice.\n\nGroet,\n\nvoorbeeldmobiel\n\nwat vind je van deze e-mail?\n\n"
            "algemene voorwaarden\n\nover ons",
            "Rules:\n- Mails die een concrete actie vragen, zoals een rekeningoverzicht betalen of "
            "een configuratie controleren, worden als actiepunt behandeld en niet als automatische "
            "melding.\n- Meldingen over verloren verbindingen worden als informatief behandeld.\n"
            "- Automatische beveiligingsmeldingen over toegevoegde applicaties worden als "
            "informatief behandeld.",
            *FOLDERS,
        ),
        ("Sanne",),
    ),
    OrdinaryCall(
        (
            "Je pakket is onderweg. Volg je zending in de app. Bezorging: dinsdag tussen 14:00 en "
            "16:00. Niet thuis? Kies een afhaalpunt. Let op: dit bericht is automatisch verstuurd.",
            *FOLDERS,
        )
    ),
    OrdinaryCall(
        (
            "Uw polis is verlengd. De nieuwe premie gaat in op 1 januari en wordt per maand "
            "afgeschreven. Bekijk de voorwaarden in uw account. Wilt u iets wijzigen? Dat kan tot "
            "en met 31 december. Daarna loopt de verzekering een jaar door.",
        )
    ),
    OrdinaryCall(
        (
            "Your monthly statement is ready. Please log in to view it. Payment will be taken "
            "automatically within five working days. Do not reply to this message. Notice: other "
            "terms apply when you move to another plan.",
        )
    ),
    OrdinaryCall(
        (
            "Your subscription renews next month. Nothing changes and there is nothing you need to "
            "do. To cancel, open your account settings before the renewal date. The amount for the "
            "coming year is on the invoice, together with the notice period.",
        )
    ),
)
