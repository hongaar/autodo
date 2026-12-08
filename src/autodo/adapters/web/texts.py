"""Every visible text of the web UI, in English and Dutch (LNG-002, design of `dutch-language`).

Each key maps to ``(English, Dutch)``. Keys are grouped by page or area (``login.*``,
``todos.*``, ``glossary.workload.*``). ``{name}`` marks a field that the caller fills in. A key
used with a count has the two forms ``<key>.one`` and ``<key>.other``. Keys under ``msg.*`` are the
English refusals and notices of core and the page modules, so they can be shown in Dutch.

The Dutch texts follow the Dutch glossary in ``docs/ui.md``. The gate fails on template text
written in place, on a key used that is missing here, on a key without both texts and on a key
nothing uses (LNG-002.a).
"""

from __future__ import annotations

TEXTS: dict[str, tuple[str, str]] = {
    # ── common ──────────────────────────────────────────────────────────────
    "common.never": ("never", "nooit"),
    "common.save": ("Save", "Opslaan"),
    "common.cancel": ("Cancel", "Annuleren"),
    "common.continue": ("Continue", "Doorgaan"),
    "common.back": ("Back", "Terug"),
    "common.remove": ("Remove", "Verwijderen"),
    "common.add": ("Add", "Toevoegen"),
    "common.edit": ("Edit", "Bewerken"),
    "common.close": ("Close", "Sluiten"),
    "common.on": ("On", "Aan"),
    "common.off": ("Off", "Uit"),
    "common.yes": ("Yes", "Ja"),
    "common.no": ("No", "Nee"),
    "common.none": ("none", "geen"),
    "common.saved": ("Saved.", "Opgeslagen."),
    "common.approve": ("Approve", "Goedkeuren"),
    "common.reject": ("Reject", "Afwijzen"),
    "common.undo": ("Undo", "Ongedaan maken"),
    # ── language (LNG-001, CFG-001, CFG-003) ────────────────────────────────
    "language.label": ("Language", "Taal"),
    "language.hint": (
        "The language of every page and of what the assistant writes, for everyone on this computer.",
        "De taal van elke pagina en van wat de assistent schrijft, voor iedereen op deze computer.",
    ),
    # ── scripts (static/*.js, read through T()) ─────────────────────────────
    "js.jump.nothing_found": (
        "Nothing found. Try another word.",
        "Niets gevonden. Probeer een ander woord.",
    ),
    "js.chat.review": ("Review", "Bekijken"),
    "js.chat.thinking": ("Thinking…", "Aan het nadenken…"),
    "js.chat.thinking_with": (
        "Thinking with {name} ({where})…",
        "Aan het nadenken met {name} ({where})…",
    ),
    "js.chat.asking_larger": (
        "Asking a larger model: {name} ({where})…",
        "Een groter model vragen: {name} ({where})…",
    ),
    "js.chat.on_this_computer": ("on this computer", "op deze computer"),
    "js.chat.in_the_cloud": ("in the cloud", "in de cloud"),
    "js.chat.hiding_names": (
        "Hiding names on this computer ({name})…",
        "Namen verbergen op deze computer ({name})…",
    ),
    "js.chat.working": ("Working…", "Bezig…"),
    "js.chat.not_sent": (
        "The message could not be sent. Try again.",
        "Het bericht kon niet worden verstuurd. Probeer het opnieuw.",
    ),
    "js.chat.stopping": ("Stopping after this step…", "Stoppen na deze stap…"),
    "js.chat.model": ("Model: {name}", "Model: {name}"),
    "msg.choose_language": ("choose Nederlands or English", "kies Nederlands of English"),
}

from autodo.adapters.web.texts_parts import assistant, messages, system, things, ui  # noqa: E402

for _part in (ui.TEXTS, system.TEXTS, assistant.TEXTS, things.TEXTS, messages.TEXTS):
    _clash = set(_part) & set(TEXTS)
    if _clash:
        raise RuntimeError(f"keys defined twice: {sorted(_clash)}")
    TEXTS.update(_part)
