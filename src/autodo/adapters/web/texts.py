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
    "js.jump.search_everything": (
        'Search everything for "{text}"',
        'Alles doorzoeken op "{text}"',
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
    # ══ shell, navigation and glossary (ui.py, base.html, ui.html) ──────────────
    # ── ui.py: navigation ──
    "nav.home": ("Home", "Overzicht"),
    "nav.home_keywords": (
        "briefing start overview since last visit",
        "samenvatting begin start sinds laatste bezoek",
    ),
    "nav.proposals": ("Waiting for you", "Wacht op jou"),
    "nav.proposals_keywords": (
        "proposals approve suggestions to do",
        "voorstellen goedkeuren suggesties te doen",
    ),
    "nav.mail": ("Mail", "Mail"),
    "nav.mail_keywords": ("email inbox messages imported", "e-mail inbox berichten geïmporteerd"),
    "nav.todos": ("Todos", "Taken"),
    "nav.todos_keywords": (
        "tasks to do due follow up",
        "taken todo te doen vervaldatum opvolgen",
    ),
    "nav.documents": ("Documents", "Documenten"),
    "nav.documents_keywords": (
        "archive invoices contracts letters receipts files inbox upload scans",
        "archief facturen contracten brieven bonnen bestanden inbox uploaden scans",
    ),
    "nav.ledger": ("Ledger", "Grootboek"),
    "nav.ledger_keywords": (
        "bank accounts transactions statements balance money camt mt940",
        "bank rekeningen transacties afschriften saldo geld",
    ),
    "nav.net_worth": ("Net worth", "Vermogen"),
    "nav.net_worth_keywords": (
        "assets liabilities owe own mortgage savings investments pensions wealth",
        "bezittingen schulden hypotheek spaargeld beleggingen pensioenen",
    ),
    "nav.subjects": ("People and things", "Personen en dingen"),
    "nav.subjects_keywords": (
        "subjects people organisations cars houses things",
        "personen mensen organisaties auto's huizen dingen",
    ),
    "nav.areas": ("Areas", "Gebieden"),
    "nav.areas_keywords": ("scopes household business", "huishouden bedrijf zaak"),
    "nav.assistant": ("Assistant", "Assistent"),
    "nav.assistant_keywords": (
        "what it did what it may do what it knows ai trust",
        "wat hij deed wat hij mag doen wat hij weet ai vertrouwen",
    ),
    "nav.settings": ("Settings", "Instellingen"),
    "nav.settings_keywords": (
        "preferences set up configuration",
        "voorkeuren instellen configuratie",
    ),
    "nav.group.you": ("You", "Jij"),
    "nav.account": ("Your account", "Je account"),
    "nav.account_keywords": (
        "theme dark mode light mode appearance colours password",
        "thema donker donkere modus licht lichte modus weergave kleuren wachtwoord",
    ),
    "nav.group.people": ("People", "Personen"),
    "nav.users": ("Who can log in", "Wie kan inloggen"),
    "nav.users_keywords": (
        "people users add person log in",
        "personen gebruikers persoon toevoegen inloggen",
    ),
    "nav.group.connections": ("Connections", "Verbindingen"),
    "nav.connections": ("AI models", "AI-modellen"),
    "nav.connections_keywords": (
        "connections llm ollama lm studio claude openai key provider",
        "verbindingen sleutel aanbieder",
    ),
    "nav.mailboxes": ("Mailboxes", "Mailboxen"),
    "nav.mailboxes_keywords": (
        "imap proton bridge gmail mail connection password backfill interval",
        "mail verbinding wachtwoord ophalen",
    ),
    "nav.exchange_rates": ("Exchange rates", "Wisselkoersen"),
    "nav.exchange_rates_keywords": (
        "ecb currency currencies convert exchange rates reporting currency euro",
        "valuta omrekenen koersen rapportagevaluta",
    ),
    "nav.group.safety": ("Safety", "Veiligheid"),
    "nav.cloud": ("Cloud storage", "Cloudopslag"),
    "nav.cloud_keywords": (
        "backup restore sync proton google drive recovery key sheet forgot password",
        "back-up herstellen synchroniseren herstelsleutel herstelblad wachtwoord vergeten",
    ),
    "nav.audit": ("Activity", "Activiteit"),
    "nav.audit_keywords": ("audit log who did what", "logboek wie deed wat"),
    "nav.group.computer": ("This computer", "Deze computer"),
    "nav.computer": ("Name and home network", "Naam en thuisnetwerk"),
    "nav.computer_keywords": (
        "instance name lan wifi phone network other devices storage",
        "naam computer thuisnetwerk wifi telefoon netwerk andere apparaten opslag",
    ),
    "nav.tls": ("Security certificate", "Beveiligingscertificaat"),
    "nav.tls_keywords": (
        "tls certificate trust https warning",
        "certificaat vertrouwen waarschuwing",
    ),
    "nav.health": ("System status", "Systeemstatus"),
    "nav.health_keywords": (
        "health checks jobs background tasks",
        "status controles taken achtergrondtaken",
    ),
    "nav.group.did": ("What it did", "Wat hij deed"),
    "nav.actions": ("What the assistant did", "Wat de assistent deed"),
    "nav.actions_keywords": ("action log undo why", "actielog ongedaan maken waarom"),
    "nav.egress": ("Sent to AI services", "Verstuurd naar AI-diensten"),
    "nav.egress_keywords": (
        "egress privacy what left cloud cost",
        "privacy wat ging weg cloud kosten",
    ),
    "nav.group.may_do": ("What it may do", "Wat hij mag doen"),
    "nav.tools": ("Every kind of action", "Alle soorten acties"),
    "nav.tools_keywords": (
        "tools autonomy permissions what the assistant may do",
        "acties zelfstandigheid rechten wat de assistent mag doen",
    ),
    "nav.trust": ("How it earns trust", "Hoe hij vertrouwen verdient"),
    "nav.trust_keywords": (
        "assistant behaviour graduation autonomy undo step down",
        "assistent gedrag zelfstandigheid ongedaan maken terugschakelen",
    ),
    "nav.group.knows": ("What it knows", "Wat hij weet"),
    "nav.keys": ("Kinds of facts and links", "Soorten feiten en koppelingen"),
    "nav.keys_keywords": (
        "fact types and links keys well-known facts deadlines link types",
        "feitsoorten koppelingen bekende feiten deadlines soorten koppelingen",
    ),
    "nav.group.which_ai": ("Which AI it uses", "Welke AI hij gebruikt"),
    "nav.workloads": ("Privacy and cost", "Privacy en kosten"),
    "nav.workloads_keywords": (
        "ai tasks workloads policy privacy local cloud budget spending limit",
        "ai-taken beleid privacy lokaal cloud budget bestedingslimiet",
    ),
    "nav.scores": ("How well each model does", "Hoe goed elk model werkt"),
    "nav.scores_keywords": ("scores evals accuracy", "scores tests nauwkeurigheid"),
    # ── ui.py: glossary ──
    "glossary.mode.local_only.label": ("Only on this computer", "Alleen op deze computer"),
    "glossary.mode.local_only.desc": (
        "Most private. Needs an AI model on this computer.",
        "Meest privé. Heeft een AI-model op deze computer nodig.",
    ),
    "glossary.mode.local_first.label": ("This computer first", "Eerst deze computer"),
    "glossary.mode.local_first.desc": (
        "Private when possible. Uses cloud AI only when the local AI isn't sure.",
        "Privé waar het kan. Gebruikt cloud-AI alleen als de lokale AI het niet zeker weet.",
    ),
    "glossary.mode.cloud_only.label": ("Cloud AI", "Cloud-AI"),
    "glossary.mode.cloud_only.desc": (
        "Best answers. Sends a copy to the AI service, with private details hidden first.",
        "Beste antwoorden. Stuurt een kopie naar de AI-dienst, met privégegevens eerst verborgen.",
    ),
    "glossary.class.local": ("Runs on this computer", "Draait op deze computer"),
    "glossary.class.cloud_small": ("Fast and cheap", "Snel en goedkoop"),
    "glossary.class.cloud_large": ("Most capable", "Meest capabel"),
    "glossary.profile.identifiers": (
        "Hide account and ID numbers",
        "Rekening- en ID-nummers verbergen",
    ),
    "glossary.profile.identifiers_and_entities": (
        "Hide numbers, names, addresses and amounts",
        "Nummers, namen, adressen en bedragen verbergen",
    ),
    "glossary.thinking.off.label": ("Answer straight away", "Meteen antwoorden"),
    "glossary.thinking.off.desc": (
        "Fast. Recommended for everyday tasks.",
        "Snel. Aanbevolen voor alledaagse taken.",
    ),
    "glossary.thinking.on.label": ("Think first", "Eerst nadenken"),
    "glossary.thinking.on.desc": (
        "Slower, and cloud AI costs more. Can help with harder questions.",
        "Langzamer, en cloud-AI kost meer. Kan helpen bij moeilijkere vragen.",
    ),
    "glossary.hide_names.on.label": ("Hide names first", "Eerst namen verbergen"),
    "glossary.hide_names.on.desc": (
        "An AI on this computer replaces names, addresses and amounts before anything goes to "
        "cloud AI. Recommended.",
        "Een AI op deze computer vervangt namen, adressen en bedragen voordat er iets naar "
        "cloud-AI gaat. Aanbevolen.",
    ),
    "glossary.hide_names.off.label": ("Don't hide names", "Namen niet verbergen"),
    "glossary.hide_names.off.desc": (
        "Faster. Account and ID numbers, and people and things you know, are still hidden.",
        "Sneller. Rekening- en ID-nummers, en personen en dingen die je kent, blijven verborgen.",
    ),
    "glossary.without_redaction.wait.label": ("Wait", "Wachten"),
    "glossary.without_redaction.wait.desc": (
        "Nothing is sent until the local AI is back. Recommended.",
        "Er wordt niets verstuurd tot de lokale AI terug is. Aanbevolen.",
    ),
    "glossary.without_redaction.send.label": ("Send anyway", "Toch versturen"),
    "glossary.without_redaction.send.desc": (
        "Account and ID numbers are still hidden; names may not be.",
        "Rekening- en ID-nummers blijven verborgen; namen misschien niet.",
    ),
    "glossary.level.off.label": ("Never", "Nooit"),
    "glossary.level.off.desc": ("The assistant doesn't do this.", "De assistent doet dit niet."),
    "glossary.level.suggest.label": ("Ask me first", "Eerst vragen"),
    "glossary.level.suggest.desc": (
        "It suggests; nothing happens until you approve.",
        "Hij stelt voor; er gebeurt niets tot jij goedkeurt.",
    ),
    "glossary.level.act_with_undo.label": ("Do it, I can undo", "Doe het, ik kan het terugdraaien"),
    "glossary.level.act_with_undo.desc": (
        "It acts and Home offers Undo.",
        "Hij doet het en Overzicht biedt Ongedaan maken aan.",
    ),
    "glossary.level.act.label": ("Just do it", "Doe het gewoon"),
    "glossary.level.act.desc": (
        "It acts without asking. It still shows up in the log.",
        "Hij doet het zonder te vragen. Het staat nog steeds in het logboek.",
    ),
    "glossary.effect.internal": (
        "Changes only what autodo keeps",
        "Verandert alleen wat autodo bewaart",
    ),
    "glossary.effect.external_reversible": (
        "Changes something outside autodo; can be undone",
        "Verandert iets buiten autodo; kan ongedaan worden",
    ),
    "glossary.effect.external_irreversible": (
        "Changes something outside autodo; can't be undone",
        "Verandert iets buiten autodo; kan niet ongedaan worden",
    ),
    "glossary.state.approved": ("Approved", "Goedgekeurd"),
    "glossary.state.applied": ("Done", "Gedaan"),
    "glossary.state.failed": ("Failed", "Mislukt"),
    "glossary.state.rejected": ("Rejected", "Afgewezen"),
    "glossary.state.undone": ("Undone", "Ongedaan gemaakt"),
    "glossary.state.stale": ("Out of date", "Verouderd"),
    "glossary.outcome.corrected": ("Corrected", "Gecorrigeerd"),
    "glossary.outcome.ignored": ("Ignored", "Genegeerd"),
    "glossary.workload.chat.respond.label": ("Answer in chat", "Antwoorden in de chat"),
    "glossary.workload.chat.respond.desc": (
        "Answers your messages in chat, and acts only within what the area allows.",
        "Beantwoordt je berichten in de chat, en doet alleen wat het gebied toestaat.",
    ),
    "glossary.workload.archive.taxonomy.label": (
        "Suggest an area's first folders",
        "De eerste mappen van een gebied voorstellen",
    ),
    "glossary.workload.archive.taxonomy.desc": (
        "Proposes top-level document folders from the area's description, once.",
        "Stelt eenmalig de bovenste documentmappen voor, op basis van de beschrijving van het "
        "gebied.",
    ),
    "glossary.workload.document.extract_fields.label": (
        "Read a document's fields",
        "De velden van een document lezen",
    ),
    "glossary.workload.document.extract_fields.desc": (
        "Finds its type, title, date, who it is from, the amount, the end date, its folder and "
        "what it replaces.",
        "Vindt het type, de titel, de datum, van wie het komt, het bedrag, de einddatum, de map "
        "en wat het vervangt.",
    ),
    "glossary.workload.mail.extract_actions.label": ("Find todos in mail", "Taken in mail vinden"),
    "glossary.workload.mail.extract_actions.desc": (
        "One to three todos, with a due date when the mail implies one.",
        "Een tot drie taken, met een vervaldatum als de mail er een noemt.",
    ),
    "glossary.workload.mail.triage.label": ("Sort new mail", "Nieuwe mail sorteren"),
    "glossary.workload.mail.triage.desc": (
        "Into noise, for your information, to do, or a document to keep.",
        "In ruis, ter informatie, te doen, of een document om te bewaren.",
    ),
    "glossary.workload.memory.update.label": (
        "Learn from what happened",
        "Leren van wat er gebeurde",
    ),
    "glossary.workload.memory.update.desc": (
        "Suggests changes to what it knows from your approvals, rejections and corrections.",
        "Stelt wijzigingen voor in wat hij weet, op basis van je goedkeuringen, afwijzingen en "
        "correcties.",
    ),
    "glossary.workload.redact.entities.label": (
        "Hide names before sending",
        "Namen verbergen voor het versturen",
    ),
    "glossary.workload.index.embed.label": (
        "Prepare search by meaning",
        "Zoeken op betekenis voorbereiden",
    ),
    "glossary.workload.index.embed.desc": (
        "Turns your documents, todos and facts into numbers, so search finds them by meaning too.",
        "Zet je documenten, taken en feiten om in getallen, zodat zoeken ze ook op betekenis vindt.",
    ),
    "glossary.workload.redact.entities.desc": (
        "Finds names, addresses and amounts so they are hidden before anything goes to cloud AI.",
        "Vindt namen, adressen en bedragen, zodat ze verborgen zijn voordat er iets naar cloud-AI "
        "gaat.",
    ),
    "glossary.term.scope": ("area", "gebied"),
    "glossary.term.scopes": ("areas", "gebieden"),
    "glossary.workload.scope.assign.label": (
        "Put new items in the right area",
        "Nieuwe items in het juiste gebied zetten",
    ),
    "glossary.workload.scope.assign.desc": (
        "Picks the area from each area's description, rules and facts.",
        "Kiest het gebied op basis van de beschrijving, regels en feiten van elk gebied.",
    ),
    "glossary.workload.scope.draft_charter.label": (
        "Draft an area's description",
        "Een beschrijving van een gebied opstellen",
    ),
    "glossary.workload.scope.draft_charter.desc": (
        "Writes a first description from your answers to the questions.",
        "Schrijft een eerste beschrijving op basis van je antwoorden op de vragen.",
    ),
    "glossary.workload.archive.file.label": ("Filing documents", "Documenten archiveren"),
    "glossary.workload.archive.file.desc": (
        "Files an item's attachment as a document.",
        "Archiveert de bijlage van een item als document.",
    ),
    "glossary.workload.judge.label": ("Quality spot check", "Kwaliteitssteekproef"),
    "glossary.workload.judge.desc": (
        "A stronger AI checks an answer now and then.",
        "Een sterkere AI controleert af en toe een antwoord.",
    ),
    "glossary.workload.connection.test.label": ("Test an AI model", "Een AI-model testen"),
    "glossary.workload.connection.test.desc": (
        "Checks that an AI model answers.",
        "Controleert of een AI-model antwoordt.",
    ),
    "glossary.tool.archive.file.label": ("File a document", "Een document archiveren"),
    "glossary.tool.archive.file.desc": (
        "Keeps one file of an item as a document in a folder, with the details read from it.",
        "Bewaart één bestand van een item als document in een map, met de gegevens die eruit "
        "gelezen zijn.",
    ),
    "glossary.tool.archive.folders.label": (
        "Create an area's first folders",
        "De eerste mappen van een gebied maken",
    ),
    "glossary.tool.archive.folders.desc": (
        "When an area's archive has no folders yet. Undo removes them.",
        "Als het archief van een gebied nog geen mappen heeft. Ongedaan maken verwijdert ze.",
    ),
    "glossary.tool.archive.remove.label": ("Remove a document", "Een document verwijderen"),
    "glossary.tool.archive.remove.desc": (
        "Business records stay until their keep-until date. Undo brings it back.",
        "Zakelijke stukken blijven tot hun bewaardatum. Ongedaan maken haalt het terug.",
    ),
    "glossary.tool.archive.supersede.label": (
        "Mark a document as replacing another",
        "Een document markeren als vervanging van een ander",
    ),
    "glossary.tool.archive.supersede.desc": (
        "The older one is hidden from the list but kept.",
        "Het oudere wordt verborgen in de lijst, maar bewaard.",
    ),
    "glossary.tool.ledger.import_statement.label": (
        "Import a bank statement",
        "Een bankafschrift importeren",
    ),
    "glossary.tool.ledger.import_statement.desc": (
        "Adds a statement file's new transactions to the ledger. Undo takes them out again.",
        "Zet de nieuwe transacties van een afschriftbestand in het grootboek. Ongedaan maken "
        "haalt ze er weer uit.",
    ),
    "glossary.tool.net_worth.add_holding.label": (
        "Add an asset, a debt or a pension",
        "Een bezitting, schuld of pensioen toevoegen",
    ),
    "glossary.tool.net_worth.add_holding.desc": (
        "Adds it to an area's net worth. Undo takes it out again once its values are undone.",
        "Voegt het toe aan het vermogen van een gebied. Ongedaan maken haalt het er weer uit "
        "zodra de waarden ongedaan zijn gemaakt.",
    ),
    "glossary.tool.net_worth.record_valuation.label": ("Record a value", "Een waarde vastleggen"),
    "glossary.tool.net_worth.record_valuation.desc": (
        "Notes what something is worth, or what is owed, on a date. Undo takes the value out.",
        "Noteert wat iets waard is, of wat er verschuldigd is, op een datum. Ongedaan maken haalt "
        "de waarde weg.",
    ),
    "glossary.tool.reconciliation.match.label": (
        "Match payments to invoices",
        "Betalingen aan facturen koppelen",
    ),
    "glossary.tool.reconciliation.match.desc": (
        "Links bank transactions to the invoices and receipts with the same amount. Undo"
        " removes the links.",
        "Koppelt banktransacties aan de facturen en bonnen met hetzelfde bedrag. Ongedaan maken "
        "verwijdert de koppelingen.",
    ),
    "glossary.tool.reconciliation.dismiss.label": (
        "Dismiss a proposed match",
        "Een voorgestelde koppeling afwijzen",
    ),
    "glossary.tool.reconciliation.dismiss.desc": (
        "Removes a proposed match of a payment and an invoice; it is not proposed again.",
        "Verwijdert een voorgestelde koppeling van een betaling en een factuur; die wordt niet "
        "opnieuw voorgesteld.",
    ),
    "glossary.tool.vat.set_lines.label": (
        "Set an invoice's VAT lines",
        "De btw-regels van een factuur instellen",
    ),
    "glossary.tool.vat.set_lines.desc": (
        "Records whether it is a sale or a purchase and its VAT per rate, for the VAT return."
        " Undo restores the lines it had before.",
        "Legt vast of het een verkoop of een inkoop is en de btw per tarief, voor de "
        "btw-aangifte. Ongedaan maken zet de vorige regels terug.",
    ),
    "glossary.tool.autonomy.raise.label": ("Ask for more freedom", "Om meer vrijheid vragen"),
    "glossary.tool.autonomy.raise.desc": (
        "Suggests that it may do a kind of action with less asking.",
        "Stelt voor dat hij een soort actie met minder vragen mag doen.",
    ),
    "glossary.tool.inbox.archive.label": ("Tidy the inbox folder", "De inboxmap opruimen"),
    "glossary.tool.inbox.archive.desc": (
        "Moves a picked-up file to the archive folder inside it. Undo moves it back.",
        "Verplaatst een opgehaald bestand naar de archiefmap erin. Ongedaan maken zet het terug.",
    ),
    "glossary.tool.link.create.label": ("Link two things", "Twee dingen koppelen"),
    "glossary.tool.link.create.desc": (
        "Notes that one thing is about or belongs to another.",
        "Noteert dat het ene ding over het andere gaat of erbij hoort.",
    ),
    "glossary.tool.link.remove.label": ("Remove a link", "Een koppeling verwijderen"),
    "glossary.tool.link.remove.desc": (
        "Removes a link between two things.",
        "Verwijdert een koppeling tussen twee dingen.",
    ),
    "glossary.tool.mail.create_mailbox.label": (
        "Create a label or folder in a mailbox",
        "Een label of map in een mailbox maken",
    ),
    "glossary.tool.mail.create_mailbox.desc": (
        "Adds a label mailbox or the noise folder to your mailbox.",
        "Voegt een labelmap of de ruismap toe aan je mailbox.",
    ),
    "glossary.tool.mail.label.label": ("Label a mail", "Een mail labelen"),
    "glossary.tool.mail.label.desc": (
        "Adds a label in your mailbox. Undo removes it.",
        "Voegt een label toe in je mailbox. Ongedaan maken verwijdert het.",
    ),
    "glossary.tool.mail.mark_read.label": ("Mark a mail as read", "Een mail als gelezen markeren"),
    "glossary.tool.mail.mark_read.desc": (
        "Undo marks it unread again.",
        "Ongedaan maken markeert hem weer als ongelezen.",
    ),
    "glossary.tool.mail.move.label": (
        "Move a mail out of the inbox",
        "Een mail uit de inbox verplaatsen",
    ),
    "glossary.tool.mail.move.desc": (
        "To the done folder or the noise folder. Undo moves it back.",
        "Naar de map voor afgehandeld of de ruismap. Ongedaan maken zet hem terug.",
    ),
    "glossary.tool.memory.change.label": ("Change what it knows", "Wijzigen wat hij weet"),
    "glossary.tool.memory.change.desc": (
        "Adds, changes or removes a fact, a rule or an area's description.",
        "Voegt een feit, een regel of de beschrijving van een gebied toe, of wijzigt of "
        "verwijdert die.",
    ),
    "glossary.tool.fact.add.label": ("Note a fact", "Een feit noteren"),
    "glossary.tool.fact.add.desc": (
        "About an area or a person or thing. Undo removes it.",
        "Over een gebied of een persoon of ding. Ongedaan maken verwijdert het.",
    ),
    "glossary.tool.fact.remove.label": ("Forget a fact", "Een feit vergeten"),
    "glossary.tool.fact.remove.desc": (
        "Removes a fact it knows. Undo brings it back.",
        "Verwijdert een feit dat hij kent. Ongedaan maken haalt het terug.",
    ),
    "glossary.tool.memory.search.label": ("Look up what it knows", "Opzoeken wat hij weet"),
    "glossary.tool.memory.search.desc": (
        "Searches the facts and rules of every area.",
        "Doorzoekt de feiten en regels van elk gebied.",
    ),
    "glossary.tool.search.find.label": ("Search everything", "Alles doorzoeken"),
    "glossary.tool.search.find.desc": (
        "Searches documents, todos, deadlines, facts and people and things.",
        "Doorzoekt documenten, taken, deadlines, feiten en mensen en dingen.",
    ),
    "glossary.tool.scope.set_charter.label": (
        "Rewrite an area's description",
        "De beschrijving van een gebied herschrijven",
    ),
    "glossary.tool.scope.set_charter.desc": (
        "Saves a new version; earlier versions are kept.",
        "Slaat een nieuwe versie op; eerdere versies blijven bewaard.",
    ),
    "glossary.tool.subject.create.label": (
        "Add a person or thing",
        "Een persoon of ding toevoegen",
    ),
    "glossary.tool.subject.create.desc": (
        "With what it knows about them.",
        "Met wat hij erover weet.",
    ),
    "glossary.tool.subject.merge.label": (
        "Merge two people or things",
        "Twee personen of dingen samenvoegen",
    ),
    "glossary.tool.subject.merge.desc": (
        "When they turn out to be the same; the old name stays as another name.",
        "Als ze hetzelfde blijken te zijn; de oude naam blijft als andere naam.",
    ),
    "glossary.tool.subject.move_scope.label": (
        "Move a person or thing to another area",
        "Een persoon of ding naar een ander gebied verplaatsen",
    ),
    "glossary.tool.subject.move_scope.desc": (
        "What it knows about them moves along.",
        "Wat hij erover weet, gaat mee.",
    ),
    "glossary.tool.subject.find.label": ("Find a person or thing", "Een persoon of ding vinden"),
    "glossary.tool.subject.find.desc": (
        "By name or another name, in every area.",
        "Op naam of een andere naam, in elk gebied.",
    ),
    "glossary.tool.subject.read.label": (
        "Look up a person or thing",
        "Een persoon of ding opzoeken",
    ),
    "glossary.tool.subject.read.desc": (
        "Reads their name, facts and who or what they relate to.",
        "Leest de naam, de feiten en met wie of wat er een verband is.",
    ),
    "glossary.tool.todo.create.label": ("Add a todo", "Een taak toevoegen"),
    "glossary.tool.todo.create.desc": (
        "Optionally with a due date and what it follows up.",
        "Eventueel met een vervaldatum en wat de taak opvolgt.",
    ),
    "glossary.tool.todo.done.label": ("Mark a todo done", "Een taak als gedaan markeren"),
    "glossary.tool.todo.done.desc": (
        "For example when a deadline's date was renewed.",
        "Bijvoorbeeld als de datum van een deadline is verlengd.",
    ),
    "glossary.feature.vat": ("VAT returns", "Btw-aangiftes"),
    "glossary.feature.autonomy": ("Its own freedom", "Zijn eigen vrijheid"),
    "glossary.job.sync": ("Sync to cloud storage", "Synchroniseren met cloudopslag"),
    "glossary.job.drill": ("Restore drill", "Hersteloefening"),
    "glossary.job.restore_drill": ("Test restore", "Herstel testen"),
    "glossary.job.mail_sweep": ("Fetch new mail", "Nieuwe mail ophalen"),
    "glossary.job.deadlines": ("Turn deadlines into todos", "Deadlines omzetten in taken"),
    "glossary.job.fx_rates_fetch": ("Fetch exchange rates", "Wisselkoersen ophalen"),
    "glossary.job.release_check": ("Check for a new release", "Controleren op een nieuwe versie"),
    "glossary.job.evals": ("Model tests", "Modeltests"),
    "glossary.job.search_reindex": ("Rebuild the search index", "De zoekindex opnieuw opbouwen"),
    "glossary.job.search_embed": ("Prepare search by meaning", "Zoeken op betekenis voorbereiden"),
    "glossary.fix.fix_this": ("Fix this", "Oplossen"),
    "glossary.fix.model_tests": ("See model tests", "Modeltests bekijken"),
    "glossary.fix.mailboxes": ("Check your mailboxes", "Je mailboxen controleren"),
    "glossary.fix.exchange_rates": ("Check exchange rates", "Wisselkoersen controleren"),
    "glossary.fix.release_check": ("See the release check", "Versiecontrole bekijken"),
    "glossary.fix.what_happened": ("See what happened", "Bekijken wat er gebeurde"),
    "glossary.source.user": ("You added it", "Jij hebt het toegevoegd"),
    "glossary.source.memory": ("Learned from what happened", "Geleerd van wat er gebeurde"),
    "glossary.source.interview": ("From the interview", "Uit het interview"),
    "glossary.level_does.off": ("never does", "doet nooit"),
    "glossary.level_does.suggest": ("asks you first for", "vraagt je eerst bij"),
    "glossary.level_does.act_with_undo": (
        "acts, and you can undo,",
        "doet het, en jij kunt het ongedaan maken, bij",
    ),
    "glossary.level_does.act": ("just does", "doet gewoon"),
    "glossary.summary.off.one": ("It never does its one action.", "Hij doet zijn ene actie nooit."),
    "glossary.summary.off.other": (
        "It never does all {n} actions.",
        "Hij doet alle {n} acties nooit.",
    ),
    "glossary.summary.suggest.one": (
        "It asks you first for its one action.",
        "Hij vraagt het je eerst bij zijn ene actie.",
    ),
    "glossary.summary.suggest.other": (
        "It asks you first for all {n} actions.",
        "Hij vraagt het je eerst bij alle {n} acties.",
    ),
    "glossary.summary.act_with_undo.one": (
        "It acts for its one action, and you can undo it.",
        "Hij voert zijn ene actie uit, en jij kunt die ongedaan maken.",
    ),
    "glossary.summary.act_with_undo.other": (
        "It acts for all {n} actions, and you can undo them.",
        "Hij voert alle {n} acties uit, en jij kunt ze ongedaan maken.",
    ),
    "glossary.summary.act.one": ("It just does its one action.", "Hij doet zijn ene actie gewoon."),
    "glossary.summary.act.other": (
        "It just does all {n} actions.",
        "Hij doet alle {n} acties gewoon.",
    ),
    "glossary.summary.unknown.one": ("It {level} its one action.", "Hij: {level}, zijn ene actie."),
    "glossary.summary.unknown.other": (
        "It {level} all {n} actions.",
        "Hij: {level}, alle {n} acties.",
    ),
    "glossary.summary.mixed": ("Actions here: {parts}.", "Acties hier: {parts}."),
    "glossary.actor.job": ("Background task: {name}", "Achtergrondtaak: {name}"),
    "glossary.actor.assistant": ("The assistant", "De assistent"),
    "glossary.actor.assistant_for": ("The assistant (for {name})", "De assistent (voor {name})"),
    "glossary.actor.system": ("autodo", "autodo"),
    "glossary.actor.setup": ("Setup", "Installatie"),
    "glossary.actor.recovery": ("Recovery", "Herstel"),
    "glossary.driver.local_dir": ("a folder on this computer", "een map op deze computer"),
    "glossary.check.storage": ("Where your data is kept", "Waar je gegevens staan"),
    "glossary.check.jobs": ("Background jobs", "Achtergrondtaken"),
    "glossary.check.disk_space": ("Free disk space", "Vrije schijfruimte"),
    "glossary.result.worked": ("Worked", "Gelukt"),
    "glossary.result.skipped": ("Skipped", "Overgeslagen"),
    "glossary.result.running": ("Running", "Bezig"),
    "glossary.result.not_run": ("Not run yet", "Nog niet uitgevoerd"),
    "glossary.quoted": ("“{label}”", "“{label}”"),
    # ── ui.py: help inventory ──
    "help.theme.label": ("Appearance", "Weergave"),
    "help.theme.hint": (
        "Only for you. It follows you to every browser you log in from.",
        "Alleen voor jou. Het gaat mee naar elke browser waarin je inlogt.",
    ),
    "help.theme.explain": (
        "Match my device follows the light or dark setting of your computer or phone, and "
        "switches with it. Pick Light or Dark to keep one look all the time.",
        "Zoals mijn apparaat volgt de lichte of donkere instelling van je computer of telefoon, "
        "en wisselt mee. Kies Licht of Donker om altijd dezelfde weergave te houden.",
    ),
    "help.theme.keywords": (
        "dark mode light mode theme colours",
        "donker donkere modus licht lichte modus thema kleuren",
    ),
    "help.instance_name.label": ("Name of this computer", "Naam van deze computer"),
    "help.instance_name.hint": (
        "Shown in the activity list, so you can tell computers apart.",
        "Staat in de activiteitenlijst, zodat je computers uit elkaar kunt houden.",
    ),
    "help.instance_name.explain": (
        "If you use autodo on more than one computer, for example a laptop and a desktop, each "
        "one has its own name. The activity list then shows where each change was made.",
        "Als je autodo op meer dan één computer gebruikt, bijvoorbeeld een laptop en een "
        "desktop, heeft elke computer een eigen naam. De activiteitenlijst laat dan zien waar "
        "elke wijziging is gedaan.",
    ),
    "help.lan.label": (
        "Use autodo from other devices at home",
        "autodo gebruiken vanaf andere apparaten thuis",
    ),
    "help.lan.hint": (
        "Lets phones and laptops on your home network open autodo.",
        "Laat telefoons en laptops op je thuisnetwerk autodo openen.",
    ),
    "help.lan.explain": (
        "Normally only this computer can open autodo. Turn this on to use it from a phone or "
        "another laptop on the same Wi-Fi. Everyone still has to log in, and the connection is "
        "encrypted. It never makes autodo reachable from the internet. The first time, each "
        "device asks you to trust this computer's security certificate; the Security certificate "
        "page shows how.",
        "Normaal kan alleen deze computer autodo openen. Zet dit aan om het te gebruiken vanaf "
        "een telefoon of een andere laptop op hetzelfde wifi-netwerk. Iedereen moet nog steeds "
        "inloggen, en de verbinding is versleuteld. autodo wordt hiermee nooit bereikbaar vanaf "
        "internet. De eerste keer vraagt elk apparaat je om het beveiligingscertificaat van deze "
        "computer te vertrouwen; de pagina Beveiligingscertificaat laat zien hoe.",
    ),
    "help.lan.keywords": ("lan wifi phone network", "wifi telefoon netwerk thuis"),
    "help.hostnames.label": (
        "Other addresses for this computer",
        "Andere adressen voor deze computer",
    ),
    "help.hostnames.hint": (
        "One per line, for example autodo.example.com or 192.168.1.20.",
        "Eén per regel, bijvoorbeeld autodo.example.com of 192.168.1.20.",
    ),
    "help.hostnames.explain": (
        "Only needed if you open autodo by a name or address that isn't listed already, for "
        "example a fixed address your router gives this computer. Takes effect after a restart.",
        "Alleen nodig als je autodo opent via een naam of adres dat nog niet in de lijst staat, "
        "bijvoorbeeld een vast adres dat je router aan deze computer geeft. Werkt na een "
        "herstart.",
    ),
    "help.cloud_storage.hint": (
        "Keeps an encrypted copy of your data in your own Proton Drive or Google Drive.",
        "Bewaart een versleutelde kopie van je gegevens in je eigen Proton Drive of Google Drive.",
    ),
    "help.cloud_storage.explain": (
        "autodo keeps your data in its volume on this computer. With cloud storage connected, it "
        "also keeps an encrypted copy in your own cloud storage, synced every 15 minutes, so you "
        "can get everything back when this computer breaks or gets lost. Nobody can open the "
        "copy without a password or the recovery key, not even the cloud provider.",
        "autodo bewaart je gegevens in zijn volume op deze computer. Met cloudopslag gekoppeld "
        "bewaart het ook een versleutelde kopie in je eigen cloudopslag, elke 15 minuten "
        "gesynchroniseerd, zodat je alles terugkrijgt als deze computer kapotgaat of zoekraakt. "
        "Niemand kan de kopie openen zonder een wachtwoord of de herstelsleutel, zelfs de "
        "cloudaanbieder niet.",
    ),
    "help.cloud_storage.keywords": (
        "backup restore sync proton google drive",
        "back-up herstellen synchroniseren",
    ),
    "help.recovery_key.label": ("Recovery key", "Herstelsleutel"),
    "help.recovery_key.hint": (
        "Make a new one if the printed sheet is lost; the old key stops working.",
        "Maak een nieuwe als het geprinte blad kwijt is; de oude sleutel werkt dan niet meer.",
    ),
    "help.recovery_key.explain": (
        "The printed recovery sheet is the only way back in if everyone forgets their password. "
        "Keep it somewhere safe and offline, like with your passports.",
        "Het geprinte herstelblad is de enige weg terug als iedereen zijn wachtwoord vergeet. "
        "Bewaar het veilig en offline, bijvoorbeeld bij je paspoorten.",
    ),
    "help.recovery_key.keywords": ("forgot password sheet", "wachtwoord vergeten herstelblad"),
    "help.mode.label": ("Where may it run?", "Waar mag het draaien?"),
    "help.mode.hint": ("Choose how private this task is.", "Kies hoe privé deze taak is."),
    "help.mode.explain": (
        "“This computer” uses an AI model running on your own machine: nothing leaves it, but it "
        "can be slower and less clever. “Cloud AI” uses an online service: better answers, but a "
        "copy of the text is sent there, with private details hidden first. Unsure? “This computer "
        "first” is a good balance.",
        "“Deze computer” gebruikt een AI-model op je eigen machine: er gaat niets weg, maar het "
        "kan trager en minder slim zijn. “Cloud-AI” gebruikt een online dienst: betere "
        "antwoorden, maar er gaat een kopie van de tekst heen, met privégegevens eerst verborgen. "
        "Twijfel je? “Eerst deze computer” is een goede balans.",
    ),
    "help.mode.keywords": ("local cloud privacy", "lokaal cloud privacy"),
    "help.thinking.label": ("Let the AI think first", "De AI eerst laten nadenken"),
    "help.thinking.hint": (
        "Some AI models can reason step by step before they answer.",
        "Sommige AI-modellen kunnen stap voor stap redeneren voordat ze antwoorden.",
    ),
    "help.thinking.explain": (
        "Thinking can help with harder questions, but an answer takes much longer, and cloud AI "
        "charges for the thinking too. Hiding names on this computer never thinks, so it stays "
        "fast. Models that can't switch thinking off use their own setting.",
        "Nadenken kan helpen bij moeilijkere vragen, maar een antwoord duurt veel langer, en "
        "cloud-AI rekent het nadenken ook af. Namen verbergen op deze computer denkt nooit na, "
        "zodat het snel blijft. Modellen die nadenken niet kunnen uitzetten, gebruiken hun eigen "
        "instelling.",
    ),
    "help.thinking.keywords": ("thinking reasoning speed", "nadenken redeneren snelheid"),
    "help.profile.label": (
        "Hide names first (local redaction)",
        "Eerst namen verbergen (lokaal anonimiseren)",
    ),
    "help.profile.hint": (
        "When it's on, an AI on this computer hides names, addresses and amounts before "
        "anything goes to cloud AI.",
        "Als dit aan staat, verbergt een AI op deze computer namen, adressen en bedragen voordat "
        "er iets naar cloud-AI gaat.",
    ),
    "help.profile.explain": (
        "Account and ID numbers are always hidden, and so are the people and things you know. "
        "Hiding names first also hides the rest of the personal details in the text, but needs an "
        "AI model on this computer and takes a little longer.",
        "Rekening- en ID-nummers worden altijd verborgen, net als de personen en dingen die je "
        "kent. Eerst namen verbergen verbergt ook de rest van de persoonsgegevens in de tekst, "
        "maar heeft een AI-model op deze computer nodig en duurt iets langer.",
    ),
    "help.profile.keywords": ("redaction privacy names", "anonimiseren privacy namen"),
    "help.without_local_redaction.label": (
        "If names can't be hidden first",
        "Als namen niet eerst verborgen kunnen worden",
    ),
    "help.without_local_redaction.hint": (
        "Names, addresses and amounts are hidden by the AI on this computer first. Choose what "
        "happens when it isn't available.",
        "Namen, adressen en bedragen worden eerst verborgen door de AI op deze computer. Kies "
        "wat er gebeurt als die er niet is.",
    ),
    "help.without_local_redaction.explain": (
        "Before anything goes to cloud AI, a local AI replaces names, addresses and amounts with "
        "placeholders. When no local AI is reachable, Wait keeps the request until it is back; "
        "Send anyway sends it with only account and ID numbers hidden.",
        "Voordat er iets naar cloud-AI gaat, vervangt een lokale AI namen, adressen en bedragen "
        "door plaatshouders. Als er geen lokale AI bereikbaar is, houdt Wachten het verzoek vast "
        "tot die terug is; Toch versturen verstuurt het met alleen rekening- en ID-nummers "
        "verborgen.",
    ),
    "help.budget.label": ("Monthly spending limit", "Maandelijkse bestedingslimiet"),
    "help.budget.hint": (
        "One limit for all tasks together. Empty means no limit.",
        "Eén limiet voor alle taken samen. Leeg betekent geen limiet.",
    ),
    "help.budget.explain": (
        "Online AI services charge per use. When all tasks together have spent the limit in a "
        "month, they only use the AI on this computer, or wait, until the next month. AI on this "
        "computer is always free. Unsure? Leave it empty and look at what it costs after a month.",
        "Online AI-diensten rekenen per gebruik. Als alle taken samen de limiet in een maand "
        "hebben uitgegeven, gebruiken ze tot de volgende maand alleen de AI op deze computer, of "
        "wachten ze. AI op deze computer is altijd gratis. Twijfel je? Laat het leeg en kijk na "
        "een maand wat het kost.",
    ),
    "help.budget.keywords": ("budget cost money", "budget kosten geld limiet"),
    "help.threshold.label": ("How sure the local AI must be", "Hoe zeker de lokale AI moet zijn"),
    "help.threshold.hint": (
        "From 0 to 1. Below this, the question goes to cloud AI.",
        "Van 0 tot 1. Daaronder gaat de vraag naar cloud-AI.",
    ),
    "help.threshold.explain": (
        "The local AI says how sure it is of each answer. When it is less sure than this, autodo "
        "asks cloud AI instead. Higher means more questions go to the cloud.",
        "De lokale AI zegt hoe zeker hij is van elk antwoord. Is hij minder zeker dan dit, dan "
        "vraagt autodo het aan cloud-AI. Hoger betekent dat meer vragen naar de cloud gaan.",
    ),
    "help.cloud_start.label": ("Which cloud AI to start with", "Met welke cloud-AI beginnen"),
    "help.cloud_start.hint": (
        "Only used when the task runs on cloud AI.",
        "Alleen gebruikt als de taak op cloud-AI draait.",
    ),
    "help.cloud_start.explain": (
        "Fast and cheap models answer most everyday questions well. Most capable models cost more "
        "but handle hard cases.",
        "Snelle en goedkope modellen beantwoorden de meeste alledaagse vragen goed. De meest "
        "capabele modellen kosten meer, maar kunnen moeilijke gevallen aan.",
    ),
    "help.judge_rate.label": ("Quality spot checks", "Kwaliteitssteekproeven"),
    "help.judge_rate.hint": (
        "How often a second, stronger AI checks an answer, from 0 to 1. Costs a little extra.",
        "Hoe vaak een tweede, sterkere AI een antwoord controleert, van 0 tot 1. Kost iets extra.",
    ),
    "help.judge_rate.explain": (
        "Spot checks tell autodo which model does best for each task, so it can pick well. 0.05 "
        "checks one answer in twenty.",
        "Steekproeven vertellen autodo welk model het best werkt voor elke taak, zodat het goed "
        "kan kiezen. 0,05 controleert één op de twintig antwoorden.",
    ),
    "help.graduation.label": (
        "Stop asking the cloud while the local AI agrees with you",
        "Niet meer de cloud vragen zolang de lokale AI het met je eens is",
    ),
    "help.graduation.hint": (
        "Saves money and keeps more on this computer once the local AI has proved itself.",
        "Bespaart geld en houdt meer op deze computer zodra de lokale AI zich heeft bewezen.",
    ),
    "help.graduation.explain": (
        "autodo compares the local AI's answers with your approvals and corrections. While it "
        "agrees with you often enough over the last answers, it stops asking cloud AI to "
        "double-check, and starts again when agreement drops.",
        "autodo vergelijkt de antwoorden van de lokale AI met je goedkeuringen en correcties. "
        "Zolang die het over de laatste antwoorden vaak genoeg met je eens is, vraagt autodo "
        "cloud-AI niet meer om te controleren, en begint het weer als de overeenstemming daalt.",
    ),
    "help.currency.label": ("Currency", "Valuta"),
    "help.currency.hint": (
        "Prices, costs and spending limits are in this currency, for example EUR.",
        "Prijzen, kosten en bestedingslimieten zijn in deze valuta, bijvoorbeeld EUR.",
    ),
    "help.currency.explain": (
        "Use the three-letter code of the currency your AI services bill you in. It only changes "
        "how amounts are labelled; nothing is converted.",
        "Gebruik de code van drie letters van de valuta waarin je AI-diensten je factureren. Het "
        "verandert alleen hoe bedragen worden aangeduid; er wordt niets omgerekend.",
    ),
    "help.connection_kind.label": ("Where does it run?", "Waar draait het?"),
    "help.connection_kind.hint": (
        "Pick the service or app. The address is filled in for you.",
        "Kies de dienst of app. Het adres wordt voor je ingevuld.",
    ),
    "help.connection_kind.explain": (
        "An AI on this computer (Ollama or LM Studio) is free and keeps everything here, but needs "
        "a reasonably fast computer. An online service gives better answers and costs a little "
        "per use. You can add both: autodo then uses this computer first.",
        "Een AI op deze computer (Ollama of LM Studio) is gratis en houdt alles hier, maar heeft "
        "een redelijk snelle computer nodig. Een online dienst geeft betere antwoorden en kost "
        "een beetje per gebruik. Je kunt beide toevoegen: autodo gebruikt dan eerst deze "
        "computer.",
    ),
    "help.api_key.label": ("Key", "Sleutel"),
    "help.api_key.hint": (
        "Stored encrypted. Only used to talk to this service.",
        "Versleuteld opgeslagen. Alleen gebruikt om met deze dienst te praten.",
    ),
    "help.api_key.explain": (
        "Online AI services give you a key, a long code that works like a password for your "
        "account there. You create it on the service's website, usually under “API keys”. The "
        "service bills you for what autodo uses; you can set a monthly limit per AI task.",
        "Online AI-diensten geven je een sleutel, een lange code die werkt als een wachtwoord "
        "voor je account daar. Je maakt hem aan op de website van de dienst, meestal onder "
        "“API keys”. De dienst brengt je in rekening wat autodo gebruikt; je kunt per AI-taak "
        "een maandlimiet instellen.",
    ),
    "help.model.label": ("Model", "Model"),
    "help.model.hint": (
        "The model's name at the service, as its website or app lists it.",
        "De naam van het model bij de dienst, zoals de website of app het noemt.",
    ),
    "help.model.explain": (
        "A service usually offers several models. Copy the exact name from its website or, for "
        "Ollama and LM Studio, from the list of models you downloaded.",
        "Een dienst biedt meestal meerdere modellen. Kopieer de exacte naam van de website of, "
        "bij Ollama en LM Studio, uit de lijst met modellen die je hebt gedownload.",
    ),
    "help.model_class.label": ("Speed and cost", "Snelheid en kosten"),
    "help.model_class.hint": (
        "autodo uses this to choose a model for each task.",
        "autodo gebruikt dit om voor elke taak een model te kiezen.",
    ),
    "help.model_class.explain": (
        "Fast and cheap models answer everyday questions; most capable ones handle hard cases. A "
        "model that runs on this computer is always private.",
        "Snelle en goedkope modellen beantwoorden alledaagse vragen; de meest capabele kunnen "
        "moeilijke gevallen aan. Een model dat op deze computer draait, is altijd privé.",
    ),
    "help.base_url.label": ("Address of the service", "Adres van de dienst"),
    "help.base_url.hint": (
        "Filled in from the provider you picked.",
        "Ingevuld op basis van de aanbieder die je koos.",
    ),
    "help.base_url.explain": (
        "The internet address autodo sends requests to. autodo talks only to this address for "
        "this model.",
        "Het internetadres waar autodo verzoeken naartoe stuurt. autodo praat voor dit model "
        "alleen met dit adres.",
    ),
    "help.prices.label": ("Prices", "Prijzen"),
    "help.prices.hint": (
        "Per million tokens (about 750,000 words). Leave empty for a free model.",
        "Per miljoen tokens (ongeveer 750.000 woorden). Laat leeg voor een gratis model.",
    ),
    "help.prices.explain": (
        "Used to show costs and to enforce your spending limits.",
        "Gebruikt om kosten te tonen en je bestedingslimieten te bewaken.",
    ),
    "help.charter.label": ("Description", "Beschrijving"),
    "help.charter.hint": (
        "Describe it in your own words. The assistant reads this to understand what belongs here.",
        "Beschrijf het in je eigen woorden. De assistent leest dit om te begrijpen wat hier hoort.",
    ),
    "help.charter.explain": (
        "Write it like you would explain it to a new helper: who is involved, what you own or "
        "rent, which companies you deal with. Areas inside this one read it too. You can change it "
        "any time; earlier versions are kept.",
        "Schrijf het zoals je het aan een nieuwe hulp zou uitleggen: wie erbij betrokken is, wat "
        "je bezit of huurt, met welke bedrijven je te maken hebt. Gebieden hierbinnen lezen het "
        "ook. Je kunt het altijd wijzigen; eerdere versies blijven bewaard.",
    ),
    "help.charter.keywords": ("charter description", "beschrijving"),
    "help.modules.label": ("Features", "Functies"),
    "help.modules.hint": (
        "Which parts of autodo this area uses.",
        "Welke onderdelen van autodo dit gebied gebruikt.",
    ),
    "help.modules.explain": (
        "Features add things like mail, todos or documents. An area inside another one uses the "
        "same features unless you set its own here.",
        "Functies voegen dingen toe zoals mail, taken of documenten. Een gebied binnen een ander "
        "gebied gebruikt dezelfde functies, tenzij je hier eigen functies instelt.",
    ),
    "help.redaction.label": ("Privacy filter", "Privacyfilter"),
    "help.redaction.hint": (
        "What is hidden before anything about this area goes to cloud AI.",
        "Wat er verborgen wordt voordat er iets over dit gebied naar cloud-AI gaat.",
    ),
    "help.redaction.explain": (
        "Before text goes to an online AI service, autodo replaces private details with "
        "placeholders like “Person 1”. Hiding more is more private, but the AI may understand "
        "less. Account and ID numbers are always hidden. Unsure? Keep “Same as the AI task”.",
        "Voordat tekst naar een online AI-dienst gaat, vervangt autodo privégegevens door "
        "plaatshouders zoals “Person 1”. Meer verbergen is meer privé, maar de AI begrijpt dan "
        "misschien minder. Rekening- en ID-nummers worden altijd verborgen. Twijfel je? Houd "
        "“Zelfde als de AI-taak”.",
    ),
    "help.autonomy.label": ("What the assistant may do here", "Wat de assistent hier mag doen"),
    "help.autonomy.hint": (
        "For each action: never, ask first, do it with undo, or just do it.",
        "Per actie: nooit, eerst vragen, doen met ongedaan maken, of gewoon doen.",
    ),
    "help.autonomy.explain": (
        "“Ask me first” is the safe choice: the assistant suggests and waits under Waiting for "
        "you. “Do it, I can undo” lets it act and offers Undo on Home. Actions that can't be "
        "undone outside autodo always ask first. Areas inside this one follow it unless you "
        "change them.",
        "“Eerst vragen” is de veilige keuze: de assistent stelt voor en wacht onder Wacht op "
        "jou. “Doe het, ik kan het terugdraaien” laat hem handelen en biedt Ongedaan maken aan "
        "op Overzicht. Acties buiten autodo die niet ongedaan kunnen worden, vragen altijd "
        "eerst. Gebieden hierbinnen volgen dit, tenzij je ze wijzigt.",
    ),
    "help.sensitive.label": ("Private", "Privé"),
    "help.sensitive.hint": (
        "Private facts are shown here but never sent to any AI, not even on this computer.",
        "Privéfeiten staan hier, maar gaan nooit naar een AI, ook niet op deze computer.",
    ),
    "help.sensitive.explain": (
        "Mark things as private that the assistant doesn't need to know to help you, like a "
        "medical detail. You can still read and change them here.",
        "Markeer dingen als privé die de assistent niet hoeft te weten om je te helpen, zoals "
        "een medisch detail. Je kunt ze hier nog steeds lezen en wijzigen.",
    ),
    "help.pinned.label": ("Pinned", "Vastgezet"),
    "help.pinned.hint": (
        "Pinned facts are always given to the assistant, even when space is tight.",
        "Vastgezette feiten krijgt de assistent altijd, ook als de ruimte krap is.",
    ),
    "help.pinned.explain": (
        "The assistant can only read a limited amount at once. Normally it picks the most "
        "relevant facts; pin the few it should never forget.",
        "De assistent kan maar een beperkte hoeveelheid tegelijk lezen. Normaal kiest hij de "
        "belangrijkste feiten; zet de paar vast die hij nooit mag vergeten.",
    ),
    "help.assistant_numbers.label": (
        "When the assistant asks for more freedom, or takes some back",
        "Wanneer de assistent om meer vrijheid vraagt, of wat teruggeeft",
    ),
    "help.assistant_numbers.hint": (
        "Fine-tune how quickly the assistant suggests doing things on its own.",
        "Stel bij hoe snel de assistent voorstelt om dingen zelf te doen.",
    ),
    "help.assistant_numbers.explain": (
        "After a run of actions you kept, the assistant asks whether it may do that kind of action "
        "without asking. After several undos it goes back to asking first by itself.",
        "Na een reeks acties die je hebt behouden, vraagt de assistent of hij dat soort actie "
        "zonder vragen mag doen. Na een paar keer ongedaan maken gaat hij zelf weer eerst vragen.",
    ),
    # ── ui.py: quick jump ──
    "jump.where_page": ("Page", "Pagina"),
    "jump.where_assistant": ("Assistant: {group}", "Assistent: {group}"),
    "jump.where_settings": ("Settings: {group}", "Instellingen: {group}"),
    "jump.where_area": ("Area", "Gebied"),
    "jump.where_setting": ("Setting", "Instelling"),
    # ── jump.html ──
    "jump.title": ("Find a page or setting", "Zoek een pagina of instelling"),
    "jump.search_everything": ("Search everything", "Alles doorzoeken"),
    # ── search.html (SRH-005) ──
    "search.title": ("Search everything", "Alles doorzoeken"),
    "search.label": (
        "Search documents, todos, deadlines, facts and people and things",
        "Zoek in documenten, taken, deadlines, feiten en mensen en dingen",
    ),
    "search.button": ("Find", "Vinden"),
    "search.filters": ("Filters", "Filters"),
    "search.searched_all": ("Searched all areas.", "Gezocht in alle gebieden."),
    "search.searched_area": (
        "Searched {area} and the areas inside it.",
        "Gezocht in {area} en de gebieden daarbinnen.",
    ),
    "search.about": ("about {name}", "over {name}"),
    "search.nothing": ("Nothing found for “{text}”.", "Niets gevonden voor “{text}”."),
    "search.everywhere": (
        "Search all kinds and all areas",
        "Zoek in alle soorten en alle gebieden",
    ),
    "search.sensitive": ("Sensitive", "Gevoelig"),
    "search.meaning_unavailable": (
        "Searching by meaning is unavailable: {reason}. These results match your words.",
        "Zoeken op betekenis is niet beschikbaar: {reason}. Deze resultaten bevatten je woorden.",
    ),
    "search.add_model": ("Add a model for it", "Voeg er een model voor toe"),
    "search.meaning.no_model": (
        "no model for it is set up",
        "er is geen model voor ingesteld",
    ),
    "search.meaning.unreachable": (
        "the model for it can't be reached",
        "het model ervoor is niet bereikbaar",
    ),
    "search.meaning.budget": (
        "the monthly AI budget is used up",
        "het maandbudget voor AI is op",
    ),
    "search.meaning.no_redaction": (
        "names couldn't be hidden on this computer first",
        "namen konden niet eerst op deze computer verborgen worden",
    ),
    "search.kind.document": ("Document", "Document"),
    "search.kind.todo": ("Todo", "Taak"),
    "search.kind.deadline": ("Deadline", "Deadline"),
    "search.kind.fact": ("Known fact", "Bekend feit"),
    "search.kind.rule": ("Rule", "Regel"),
    "search.kind.subject": ("Person or thing", "Persoon of ding"),
    "search.kind.mail": ("Mail", "Mail"),
    "search.kind.episode": ("History", "Geschiedenis"),
    "search.kind.conversation": ("Conversation", "Gesprek"),
    "search.kind.transaction": ("Payment", "Betaling"),
    # ── ui.html ──
    "ui.explain_more": ("Explain more", "Meer uitleg"),
    "ui.advanced": ("Advanced", "Geavanceerd"),
    "ui.changed": ("{n} changed", "{n} gewijzigd"),
    "ui.technical_details": ("Technical details", "Technische details"),
    "ui.full_message": ("Show the full message", "Toon het hele bericht"),
    "ui.brand": ("autodo", "autodo"),
    "ui.please_fix.one": ("Please fix this:", "Los dit op:"),
    "ui.please_fix.other": ("Please fix these {n} things:", "Los deze {n} dingen op:"),
    "ui.breadcrumb": ("Breadcrumb", "Kruimelpad"),
    "ui.cannot_undo": ("Can't be undone", "Kan niet ongedaan worden"),
    "ui.once_approved": (
        "Once approved, this can't be taken back.",
        "Na goedkeuring kan dit niet worden teruggedraaid.",
    ),
    "ui.change_details": ("Change the details first", "Eerst de details wijzigen"),
    "ui.details_json": ("Details (JSON)", "Details (JSON)"),
    "ui.note_optional": ("Note (optional)", "Notitie (optioneel)"),
    "ui.why_not": ("Why not? (optional)", "Waarom niet? (optioneel)"),
    # ── base.html ──
    "base.skip": ("Skip to content", "Naar de inhoud"),
    "base.show_menu": ("Show the menu", "Het menu tonen"),
    "base.open_menu": ("Open the menu", "Het menu openen"),
    "base.jump_title": ("Find a page, area or setting", "Zoek een pagina, gebied of instelling"),
    "base.search": ("Search", "Zoeken"),
    "base.ctrl_k": ("Ctrl K", "Ctrl K"),
    "base.health_ok": ("All good", "Alles in orde"),
    "base.health_warn": ("Needs attention", "Aandacht nodig"),
    "base.health_fail": ("Problem", "Probleem"),
    "base.chat": ("Chat", "Chat"),
    "base.chat_title": ("Chat (Ctrl+.)", "Chat (Ctrl+.)"),
    "base.your_menu": ("Your menu", "Jouw menu"),
    "base.appearance": ("Appearance", "Weergave"),
    "base.theme_light": ("Light", "Licht"),
    "base.theme_dark": ("Dark", "Donker"),
    "base.theme_auto": ("Auto", "Automatisch"),
    "base.log_out": ("Log out", "Uitloggen"),
    "base.all_settings": ("All settings", "Alle instellingen"),
    "base.main_nav": ("Main", "Hoofdmenu"),
    "base.waiting.one": ("{n} waiting", "{n} wacht op jou"),
    "base.waiting.other": ("{n} waiting", "{n} wachten op jou"),
    "base.your_things": ("Your things", "Jouw zaken"),
    "base.new_area": ("New area", "Nieuw gebied"),
    "base.version": ("autodo {version}", "autodo {version}"),
    "base.your_conversations": ("Your conversations", "Je gesprekken"),
    "base.conversations_prefix": ("Conversations: ", "Gesprekken: "),
    "base.new_chat": ("New chat", "Nieuwe chat"),
    "base.open_in_conversations": ("Open in Conversations", "Openen in Gesprekken"),
    "base.close_chat": ("Close chat", "Chat sluiten"),
    "base.close_esc": ("Close (Esc)", "Sluiten (Esc)"),
    "base.search_conversations": ("Search conversations", "Gesprekken zoeken"),
    "base.jump_label": ("Jump to a page or setting", "Naar een pagina of instelling gaan"),
    "base.jump_placeholder": (
        "Search pages, areas and settings…",
        "Zoek pagina's, gebieden en instellingen…",
    ),
    "base.jump_aria": (
        "Search pages, areas and settings",
        "Zoek pagina's, gebieden en instellingen",
    ),
    "base.esc": ("Esc", "Esc"),
    "base.close_backdrop": ("close", "sluiten"),
    "base.dismiss": ("Dismiss", "Sluiten"),
    # ── _messages.html ──
    "chat_messages.no_answer": ("No answer yet", "Nog geen antwoord"),
    "chat_messages.used_tools.one": ("Used {n} tool", "{n} tool gebruikt"),
    "chat_messages.used_tools.other": ("Used {n} tools", "{n} tools gebruikt"),
    "chat_messages.review": ("Review", "Bekijken"),
    "chat_messages.local": ("Local", "Lokaal"),
    "chat_messages.cloud": ("Cloud", "Cloud"),
    "chat_messages.copy_reply": ("Copy the reply", "Het antwoord kopiëren"),
    "chat_messages.copy": ("Copy", "Kopiëren"),
    "chat_messages.good": ("Good answer", "Goed antwoord"),
    "chat_messages.bad": ("Bad answer", "Slecht antwoord"),
    "chat_messages.send_again": ("Send again", "Opnieuw versturen"),
    "chat_messages.switch_auto": ("Switch to Auto", "Naar Auto overschakelen"),
    # ── _filters.html ──
    "filters.filter": ("Filter", "Filter"),
    "filters.on": ("on", "aan"),
    "filters.area": ("Area", "Gebied"),
    "filters.all_areas": ("All areas", "Alle gebieden"),
    "filters.descendants": ("and the areas inside it", "en de gebieden daarbinnen"),
    "filters.action": ("Action", "Actie"),
    "filters.all": ("All", "Alle"),
    "filters.state": ("State", "Status"),
    "filters.showing": ("Showing:", "Getoond:"),
    # ── error.html ──
    "error.not_found": ("Page not found", "Pagina niet gevonden"),
    "error.went_wrong": ("Something went wrong", "Er ging iets mis"),
    "error.not_found_body": (
        "This page doesn't exist, or it was moved.",
        "Deze pagina bestaat niet, of is verplaatst.",
    ),
    "error.failed_body": (
        "autodo could not finish this (error {status}). Nothing was changed.",
        "autodo kon dit niet afmaken (fout {status}). Er is niets gewijzigd.",
    ),
    "error.back_home": ("Back to Home", "Terug naar Overzicht"),
    # ── _scope_tabs.html ──
    "scope_tabs.label": ("In this area", "In dit gebied"),
    "scope_tabs.overview": ("Overview", "Overzicht"),
    # ── tuning.html, tuning_preview.html (TUN) ──
    "tuning.tab": ("How it sorts", "Hoe het sorteert"),
    "tuning.title": ("How it sorts in {name}", "Hoe het sorteert in {name}"),
    "tuning.intro": (
        "How sure the assistant must be before it sorts something a certain way, what it learned "
        "from your corrections, and what a change would do before you save it.",
        "Hoe zeker de assistent moet zijn voordat hij iets op een bepaalde manier sorteert, wat hij "
        "leerde van je correcties, en wat een wijziging zou doen voordat je die opslaat.",
    ),
    "tuning.at_defaults": (
        "Uses the default settings.",
        "Gebruikt de standaardinstellingen.",
    ),
    "tuning.change": ("Change how it sorts", "Wijzigen hoe het sorteert"),
    "tuning.how_sure": ("How sure before {value}", "Hoe zeker voor {value}"),
    "tuning.stop.eager": ("Eager", "Gretig"),
    "tuning.stop.balanced": ("Balanced", "Gebalanceerd"),
    "tuning.stop.strict": ("Strict", "Streng"),
    "tuning.stop_hint.eager": (
        "{value} whenever it may apply.",
        "{value} zodra het van toepassing kan zijn.",
    ),
    "tuning.stop_hint.balanced": (
        "{value} only when it clearly applies; otherwise {fallback}.",
        "{value} alleen als het duidelijk van toepassing is; anders {fallback}.",
    ),
    "tuning.stop_hint.strict": (
        "{value} only when it is sure; otherwise {fallback}.",
        "{value} alleen als het zeker is; anders {fallback}.",
    ),
    "tuning.origin_default": ("default", "standaard"),
    "tuning.origin_here": ("set here", "hier ingesteld"),
    "tuning.origin_from": ("from {name}", "van {name}"),
    "tuning.use_inherited": (
        "Use the inherited setting for {value}",
        "De overgenomen instelling gebruiken voor {value}",
    ),
    "tuning.saving_hint": (
        "Saving changes only what comes in from now on.",
        "Opslaan verandert alleen wat vanaf nu binnenkomt.",
    ),
    "tuning.preview": ("Preview", "Voorbeeld"),
    "tuning.preview_over": ("Try it on the last", "Proberen op de laatste"),
    "tuning.items.one": ("{n} item", "{n} item"),
    "tuning.items.other": ("{n} items", "{n} items"),
    "tuning.preview_title": ("Preview", "Voorbeeld"),
    "tuning.preview_heading": ("Preview: {label}", "Voorbeeld: {label}"),
    "tuning.preview_calls.one": ("This makes {n} call.", "Dit doet {n} aanvraag."),
    "tuning.preview_calls.other": (
        "This makes {n} calls, one per item.",
        "Dit doet {n} aanvragen, één per item.",
    ),
    "tuning.preview_cloud": (
        "They may go to a cloud model.",
        "Ze kunnen naar een cloudmodel gaan.",
    ),
    "tuning.preview_local": (
        "They stay on this computer.",
        "Ze blijven op deze computer.",
    ),
    "tuning.preview_start": ("Run the preview", "Voorbeeld uitvoeren"),
    "tuning.preview_running": (
        "Running: {done} of {total} done.",
        "Bezig: {done} van {total} klaar.",
    ),
    "tuning.preview_done": ("Done.", "Klaar."),
    "tuning.preview_cancelled": ("Cancelled.", "Geannuleerd."),
    "tuning.preview_changes_nothing": (
        "A preview changes nothing and teaches the assistant nothing.",
        "Een voorbeeld verandert niets en leert de assistent niets.",
    ),
    "tuning.preview_none_yet": ("No results yet.", "Nog geen resultaten."),
    "tuning.preview_changed": ("What would change", "Wat zou veranderen"),
    "tuning.preview_no_changes": ("Nothing would change.", "Er zou niets veranderen."),
    "tuning.no_value": ("needs review", "nakijken"),
    "tuning.back": ("Back to how it sorts", "Terug naar hoe het sorteert"),
    "tuning.lines": ("Guidance", "Richtlijnen"),
    "tuning.lines_intro": (
        "Plain lines only this task reads, for example “Parcel updates are noise”.",
        "Gewone zinnen die alleen deze taak leest, bijvoorbeeld “Pakketberichten zijn ruis”.",
    ),
    "tuning.no_lines": ("No guidance yet.", "Nog geen richtlijnen."),
    "tuning.new_line": ("New line", "Nieuwe regel"),
    "tuning.label_title": ("Recent items", "Recente items"),
    "tuning.label_intro": (
        "What it did with the latest items. Say it was right, or choose what it should have been.",
        "Wat het met de laatste items deed. Zeg dat het klopte, of kies wat het had moeten zijn.",
    ),
    "tuning.model_answered": ("the model said {value}", "het model zei {value}"),
    "tuning.right": ("Right", "Klopt"),
    "tuning.other_value": ("What it should have been", "Wat het had moeten zijn"),
    "tuning.change_to": ("Change", "Wijzigen"),
    "tuning.nothing_sorted": ("Nothing sorted yet.", "Nog niets gesorteerd."),
    "tuning.examples": ("What it learned", "Wat het leerde"),
    "tuning.examples_intro": (
        "Your corrections and approvals. Up to 8 of them go with each new item.",
        "Je correcties en goedkeuringen. Er gaan er tot 8 mee met elk nieuw item.",
    ),
    "tuning.the_item": ("the item", "het item"),
    "tuning.forget": ("Forget", "Vergeten"),
    "tuning.no_examples": ("Nothing learned yet.", "Nog niets geleerd."),
    "tuning.empty_title": ("Nothing to tune yet", "Nog niets af te stellen"),
    "tuning.empty_text": (
        "Once a feature that sorts things is on, you can tune it here.",
        "Zodra een functie die dingen sorteert aan staat, kun je die hier afstellen.",
    ),
    "tuning.mail_link": ("How mail is sorted", "Hoe mail wordt gesorteerd"),
    "tuning.mail_sorted_in": (
        "Sorting mail in {area}",
        "Mail sorteren in {area}",
    ),
    "tuning.for_workload": ("for {label}", "voor {label}"),
    "tuning.value.mail.triage.noise": ("Noise", "Ruis"),
    "tuning.value.mail.triage.fyi": ("FYI", "Ter info"),
    "tuning.value.mail.triage.action": ("Action", "Actie"),
    "tuning.value.mail.triage.document": ("Document", "Document"),
    "tuning.value.mail.extract_actions.todos": ("Todos", "Taken"),
    "tuning.section.mail.extract_actions": (
        "How todos are made from mail",
        "Hoe taken uit mail worden gemaakt",
    ),
    "tuning.todo_link": ("How todos are made from mail", "Hoe taken uit mail worden gemaakt"),
    "tuning.choice.mail.extract_actions.todos": ("Todos from mail", "Taken uit mail"),
    "tuning.choice.mail.extract_actions.max": ("At most per mail", "Hoogstens per mail"),
    "tuning.option.todos.clear": ("Only clear requests", "Alleen duidelijke verzoeken"),
    "tuning.option.todos.every": ("Every action mail", "Elke actiemail"),
    "tuning.option.todos.never": ("Never", "Nooit"),
    "tuning.use_inherited_choice": (
        "Use the inherited setting for {name}",
        "De overgenomen instelling gebruiken voor {name}",
    ),
    "tuning.none": ("None", "Geen"),
    "tuning.none_needed": ("None needed", "Niet nodig"),
    "tuning.preview_gone.dismissed": (
        "{n} of {total} dismissed would no longer be made",
        "{n} van {total} genegeerde zouden niet meer worden gemaakt",
    ),
    "tuning.preview_gone.done": (
        "{n} of {total} done would no longer be made",
        "{n} van {total} afgeronde zouden niet meer worden gemaakt",
    ),
    # ── presets.py ──
    "presets.ollama.title": ("Ollama on this computer", "Ollama op deze computer"),
    "presets.ollama.description": (
        "Free and private: the AI runs on this computer. Install Ollama first.",
        "Gratis en privé: de AI draait op deze computer. Installeer eerst Ollama.",
    ),
    "presets.ollama.model_hint": (
        "As Ollama lists it, for example llama3.2.",
        "Zoals Ollama het noemt, bijvoorbeeld llama3.2.",
    ),
    "presets.lmstudio.title": ("LM Studio on this computer", "LM Studio op deze computer"),
    "presets.lmstudio.description": (
        "Free and private: the AI runs on this computer. Start LM Studio's server first.",
        "Gratis en privé: de AI draait op deze computer. Start eerst de server van LM Studio.",
    ),
    "presets.lmstudio.model_hint": ("As LM Studio lists it.", "Zoals LM Studio het noemt."),
    "presets.anthropic.title": ("Anthropic (Claude)", "Anthropic (Claude)"),
    "presets.anthropic.description": (
        "Online AI. Needs an account and a key from Anthropic; you pay per use.",
        "Online AI. Heeft een account en een sleutel van Anthropic nodig; je betaalt per gebruik.",
    ),
    "presets.anthropic.model_hint": (
        "As Anthropic's website lists it.",
        "Zoals de website van Anthropic het noemt.",
    ),
    "presets.openai.title": ("OpenAI", "OpenAI"),
    "presets.openai.description": (
        "Online AI. Needs an account and a key from OpenAI; you pay per use.",
        "Online AI. Heeft een account en een sleutel van OpenAI nodig; je betaalt per gebruik.",
    ),
    "presets.openai.model_hint": (
        "As OpenAI's website lists it.",
        "Zoals de website van OpenAI het noemt.",
    ),
    "presets.other.title": ("Another compatible service", "Een andere compatibele dienst"),
    "presets.other.description": (
        "Any service or app that speaks the OpenAI or Anthropic protocol. You enter its address.",
        "Elke dienst of app die het OpenAI- of Anthropic-protocol spreekt. Je vult zelf het adres "
        "in.",
    ),
    "presets.mail.proton.title": ("Proton Bridge", "Proton Bridge"),
    "presets.mail.proton.description": (
        "Proton Mail through the Bridge app on this computer.",
        "Proton Mail via de Bridge-app op deze computer.",
    ),
    "presets.mail.proton.help": (
        "Use the password Bridge shows for this account, not your Proton password. autodo finds "
        "Bridge on this computer by itself, and you confirm Bridge's certificate in one step "
        "when you test the connection.",
        "Gebruik het wachtwoord dat Bridge voor dit account toont, niet je Proton-wachtwoord. "
        "autodo vindt Bridge zelf op deze computer, en je bevestigt het certificaat van Bridge "
        "in één stap als je de verbinding test.",
    ),
    "presets.mail.proton.missing": (
        "Bridge isn't running, or isn't logged in, on this computer. Start Bridge and "
        "log in, then choose Proton Bridge again.",
        "Bridge draait niet, of is niet ingelogd, op deze computer. Start Bridge en log in, en "
        "kies dan opnieuw Proton Bridge.",
    ),
    "presets.mail.gmail.title": ("Gmail", "Gmail"),
    "presets.mail.gmail.description": (
        "A Google account, with an app password.",
        "Een Google-account, met een app-wachtwoord.",
    ),
    "presets.mail.gmail.help": (
        "Use an app password, not your Google password. App passwords need 2-Step Verification "
        "on the Google account.",
        "Gebruik een app-wachtwoord, niet je Google-wachtwoord. Voor app-wachtwoorden is "
        "verificatie in 2 stappen nodig op het Google-account.",
    ),
    "presets.mail.other.title": ("Other IMAP server", "Andere IMAP-server"),
    "presets.mail.other.description": (
        "Any mail server that offers IMAP with TLS.",
        "Elke mailserver die IMAP met TLS aanbiedt.",
    ),
    "presets.mail.other.help": (
        "Your mail provider's help pages list the server's address and port.",
        "De hulppagina's van je mailprovider noemen het adres en de poort van de server.",
    ),
    # ── app.py ──
    "app.host_encryption_advice": (
        "Encrypting this computer's disk (BitLocker, FileVault or LUKS) is recommended. autodo "
        "encrypts its own data, but cannot check the host's disk from inside the container.",
        "Het is aan te raden de schijf van deze computer te versleutelen (BitLocker, FileVault "
        "of LUKS). autodo versleutelt zijn eigen gegevens, maar kan de schijf van de host niet "
        "controleren vanuit de container.",
    ),
    # ══ settings, login and setup ───────────────────────────────────────────────
    # ── shared by the login, recovery and setup pages ──
    "auth.user_name": ("User name", "Gebruikersnaam"),
    "auth.password": ("Password", "Wachtwoord"),
    "auth.password_12": ("Password (at least 12 characters)", "Wachtwoord (minstens 12 tekens)"),
    "auth.password_again": ("Password again", "Wachtwoord herhalen"),
    "auth.recovery_key": ("Recovery key", "Herstelsleutel"),
    # ── login.html ──
    "login.log_in": ("Log in", "Inloggen"),
    "login.forgot": ("Forgot your password?", "Wachtwoord vergeten?"),
    "login.use_recovery_key": ("Use the recovery key", "Gebruik de herstelsleutel"),
    # ── recovery.html ──
    "recovery.title": ("Recovery", "Herstel"),
    "recovery.heading": ("Use the recovery key", "Herstelsleutel gebruiken"),
    "recovery.intro": (
        "Enter the recovery key from the printed recovery sheet, and choose a new password for a user.",
        "Voer de herstelsleutel van het geprinte herstelblad in en kies een nieuw wachtwoord voor een gebruiker.",
    ),
    "recovery.new_password": (
        "New password (at least 12 characters)",
        "Nieuw wachtwoord (minstens 12 tekens)",
    ),
    "recovery.new_password_again": ("New password again", "Nieuw wachtwoord herhalen"),
    "recovery.submit": ("Set the new password", "Nieuw wachtwoord instellen"),
    "recovery.back_to_login": ("Back to the login page", "Terug naar de inlogpagina"),
    # ── recovery_sheet.html ──
    "recovery_sheet.title": ("Your new recovery sheet", "Je nieuwe herstelblad"),
    "recovery_sheet.intro": (
        "Print this page or copy the key by hand, then type its last group. Until you confirm, the old recovery key keeps working.",
        "Print deze pagina of schrijf de sleutel over, en typ dan de laatste groep. Tot je bevestigt, blijft de oude herstelsleutel werken.",
    ),
    "recovery_sheet.confirm": (
        "I have saved the new recovery sheet",
        "Ik heb het nieuwe herstelblad bewaard",
    ),
    # ── _sheet.html ──
    "sheet.heading": ("autodo recovery sheet", "autodo-herstelblad"),
    "sheet.instance": ("Instance", "Instantie"),
    "sheet.vault": ("Vault", "Kluis"),
    "sheet.created": ("Created", "Gemaakt"),
    "sheet.recovery_key": ("Recovery key:", "Herstelsleutel:"),
    "sheet.restore_heading": ("To restore from cloud storage", "Herstellen vanuit cloudopslag"),
    "sheet.restore_install": (
        "Install autodo on a computer, open it and enter the setup token from the container log.",
        "Installeer autodo op een computer, open het en voer het setuptoken uit het containerlog in.",
    ),
    "sheet.restore_choose": (
        "Choose to use the data in your cloud storage, sign in to it, and enter this recovery key.",
        "Kies ervoor de gegevens in je cloudopslag te gebruiken, log daar in en voer deze herstelsleutel in.",
    ),
    "sheet.restore_log_in": (
        "Log in with your usual password. If you forgot it, use this key on the login page.",
        "Log in met je gewone wachtwoord. Ben je het vergeten, gebruik dan deze sleutel op de inlogpagina.",
    ),
    "sheet.keep_safe": (
        "Keep this sheet somewhere safe and offline. Anyone with this key and your cloud storage copy can read your data.",
        "Bewaar dit blad op een veilige plek, offline. Iedereen met deze sleutel en de kopie in je cloudopslag kan je gegevens lezen.",
    ),
    "sheet.last_group": ("Last group of the recovery key", "Laatste groep van de herstelsleutel"),
    # ── setup.html, setup_token.html ──
    "setup.title": ("Set up", "Installeren"),
    "setup.heading": ("Set up autodo", "autodo installeren"),
    "setup.token": ("Setup token", "Setuptoken"),
    "setup.no_users": (
        "This instance has no users yet. Enter the setup token and choose the first user's name and password. To print the token, run {command}, or look in the container log with {alternative} and the container's name if you run the container yourself.",
        "Deze instantie heeft nog geen gebruikers. Voer het setuptoken in en kies de naam en het wachtwoord van de eerste gebruiker. Het token zie je met {command}, of in het containerlog met {alternative} en de naam van de container als je die zelf draait.",
    ),
    "setup.create_user": ("Create user", "Gebruiker maken"),
    "setup.trust_link": ("Trust this instance", "Deze instantie vertrouwen"),
    "setup.certificate_warning": (
        "Your browser warns about the certificate until you trust this instance's certificate authority: see {link}.",
        "Je browser waarschuwt voor het certificaat tot je de certificaatautoriteit van deze instantie vertrouwt: zie {link}.",
    ),
    "setup_token.intro": (
        "Enter the setup token. To print it, run {command}, or look in the container log with {alternative} and the container's name if you run the container yourself.",
        "Voer het setuptoken in. Het token zie je met {command}, of in het containerlog met {alternative} en de naam van de container als je die zelf draait.",
    ),
    # ── setup_user.html ──
    "setup_user.title": ("Set up: first user", "Installeren: eerste gebruiker"),
    "setup_user.heading": ("The first user", "De eerste gebruiker"),
    # ── setup_sheet.html ──
    "setup_sheet.title": ("Set up: recovery sheet", "Installeren: herstelblad"),
    "setup_sheet.heading": (
        "Print or write down your recovery sheet",
        "Print je herstelblad of schrijf het over",
    ),
    "setup_sheet.intro": (
        "This is the only time the recovery key is shown. Print this page (Ctrl+P or Cmd+P) or copy the key by hand. Then type its last group below.",
        "Dit is de enige keer dat de herstelsleutel wordt getoond. Print deze pagina (Ctrl+P of Cmd+P) of schrijf de sleutel over. Typ daarna hieronder de laatste groep.",
    ),
    "setup_sheet.confirm": ("I have saved the recovery sheet", "Ik heb het herstelblad bewaard"),
    # ── setup_machine.html ──
    "setup_machine.title": ("Set up: this machine", "Installeren: deze computer"),
    "setup_machine.heading": ("This machine", "Deze computer"),
    "setup_machine.name": ("Name of this instance", "Naam van deze instantie"),
    "setup_machine.encrypted": (
        "autodo keeps its data encrypted in its own volume on this computer. After setup you can keep a copy in your cloud storage.",
        "autodo bewaart zijn gegevens versleuteld in een eigen volume op deze computer. Na de installatie kun je een kopie in je cloudopslag bewaren.",
    ),
    # ── welcome_updates.html ──
    "welcome_updates.title": ("Set up: updates", "Installeren: updates"),
    "welcome_updates.heading": ("Hear about new releases", "Hoor over nieuwe versies"),
    "welcome_updates.intro": (
        "autodo can ask {host} once a day which version is newest, and tell you on Home when a newer one is out. It sends nothing about you, this computer or your data, and never installs anything itself: you upgrade with {command} when it suits you.",
        "autodo kan {host} één keer per dag vragen welke versie de nieuwste is, en je op het Overzicht laten weten wanneer er een nieuwere is. Het stuurt niets over jou, deze computer of je gegevens, en installeert nooit zelf iets: je werkt bij met {command} wanneer het jou uitkomt.",
    ),
    "welcome_updates.legend": ("Check for new releases", "Op nieuwe versies controleren"),
    "welcome_updates.keep_on": ("Keep on", "Aan laten"),
    "welcome_updates.turn_off": ("Turn off", "Uitzetten"),
    "welcome_updates.change_later": (
        "You can change this later under Settings › Name and home network.",  # noqa: RUF001
        "Je kunt dit later wijzigen onder Instellingen › Naam en thuisnetwerk.",  # noqa: RUF001
    ),
    # ── welcome_cloud.html ──
    "welcome_cloud.title": ("Set up: cloud storage", "Installeren: cloudopslag"),
    "welcome_cloud.heading": (
        "Keep a copy in your cloud storage",
        "Bewaar een kopie in je cloudopslag",
    ),
    "welcome_cloud.intro": (
        "autodo keeps your data in its volume on this computer. We strongly recommend also keeping an encrypted copy in your own cloud storage, so you can get everything back when this computer breaks or gets lost.",
        "autodo bewaart je gegevens in zijn volume op deze computer. We raden je sterk aan ook een versleutelde kopie in je eigen cloudopslag te bewaren, zodat je alles terugkrijgt als deze computer kapotgaat of zoekraakt.",
    ),
    "welcome_cloud.not_now": ("Not now", "Nu niet"),
    "welcome_cloud.without": ("Without cloud storage", "Zonder cloudopslag"),
    "welcome_cloud.skip": ("Skip for now", "Nu overslaan"),
    # ── whats_new.html ──
    "whats_new.title": ("What's new", "Wat is er nieuw"),
    "whats_new.intro": (
        "Every autodo release, newest first. This instance runs autodo {version}.",
        "Elke versie van autodo, de nieuwste eerst. Deze instantie draait autodo {version}.",
    ),
    "whats_new.empty_title": ("No releases yet", "Nog geen versies"),
    "whats_new.empty_text": (
        "This build has no released versions in its changelog.",
        "Deze build heeft geen uitgebrachte versies in zijn changelog.",
    ),
    # ── _cloud_connect.html ──
    "cloud_connect.waiting": ("Waiting", "Wachten"),
    "cloud_connect.sign_in": (
        "Sign in to {name} in a browser, on this or any other device:",
        "Log in bij {name} in een browser, op dit of een ander apparaat:",
    ),
    "cloud_connect.enter_code": ("Enter this code there:", "Voer daar deze code in:"),
    "cloud_connect.never_sees_password": (
        "autodo never sees your password. This page checks every few seconds whether you have signed in.",
        "autodo ziet je wachtwoord nooit. Deze pagina controleert om de paar seconden of je bent ingelogd.",
    ),
    "cloud_connect.connect": ("Connect {name}", "{name} koppelen"),
    # ── login, recovery and setup notices (auth.py, wizard.py) ──
    "login.invalid": ("Invalid user name or password", "Ongeldige gebruikersnaam of wachtwoord"),
    "login.locked": (
        "Too many failed logins for this user name. Try again later.",
        "Te veel mislukte inlogpogingen voor deze gebruikersnaam. Probeer het later opnieuw.",
    ),
    "login.recovered": (
        "The new password is set. Log in with it.",
        "Het nieuwe wachtwoord is ingesteld. Log ermee in.",
    ),
    "recovery.invalid": (
        "That recovery key is not right. Check your recovery sheet.",
        "Die herstelsleutel klopt niet. Kijk op je herstelblad.",
    ),
    "recovery.locked": (
        "Too many wrong recovery keys. Try again later.",
        "Te veel verkeerde herstelsleutels. Probeer het later opnieuw.",
    ),
    "setup_token.invalid": (
        "That setup token is not valid. Use the latest one in the container log.",
        "Dat setuptoken is niet geldig. Gebruik het nieuwste uit het containerlog.",
    ),
    "setup_token.locked": (
        "Too many wrong setup tokens. Try again later.",
        "Te veel verkeerde setuptokens. Probeer het later opnieuw.",
    ),
    "sheet.wrong_group": (
        "That is not the last group of the recovery key. Check the sheet and try again.",
        "Dat is niet de laatste groep van de herstelsleutel. Kijk op het blad en probeer het opnieuw.",
    ),
    # ── settings.html ──
    "settings.title": ("Name and home network", "Naam en thuisnetwerk"),
    "settings.this_computer": ("This computer", "Deze computer"),
    "settings.lan": (
        "Allow phones and laptops on my home network",
        "Telefoons en laptops op mijn thuisnetwerk toestaan",
    ),
    "settings.instance_id": ("Instance id", "Instantie-id"),
    "settings.updates": ("Updates", "Updates"),
    "settings.updates_intro": (
        "While on, autodo asks {host} once a day, and when it starts, which version is newest, and tells everyone on Home when a newer one is out. It sends nothing about you, this computer or your data, and never installs anything: you upgrade with {command}.",
        "Als dit aan staat, vraagt autodo {host} één keer per dag, en bij het starten, welke versie de nieuwste is, en laat het iedereen op het Overzicht weten wanneer er een nieuwere is. Het stuurt niets over jou, deze computer of je gegevens, en installeert nooit iets: je werkt bij met {command}.",
    ),
    "settings.switch_on": ("Switch on", "Aanzetten"),
    "settings.switch_off": ("Switch off", "Uitzetten"),
    "settings.check_now": ("Check now", "Nu controleren"),
    "settings.this_is": ("This is autodo {version}.", "Dit is autodo {version}."),
    "settings.unreleased": (
        "A development build is not checked.",
        "Een ontwikkelversie wordt niet gecontroleerd.",
    ),
    "settings.not_checked": ("Not checked yet.", "Nog niet gecontroleerd."),
    "settings.failed": ("Failed", "Mislukt"),
    "settings.last_check_failed": (
        "The last check, {when}, failed:",
        "De laatste controle, {when}, is mislukt:",
    ),
    "settings.available": ("autodo {version} is available.", "autodo {version} is beschikbaar."),
    "settings.what_changed": ("What changed", "Wat er veranderd is"),
    "settings.up_to_date": ("Up to date", "Bijgewerkt"),
    "settings.as_of": ("as of {when}", "op {when}"),
    "settings.checked": ("Checked {when}.", "Gecontroleerd op {when}."),
    "settings.nothing_sent": (
        "Nothing has been sent: no one has switched it on yet.",
        "Er is niets verstuurd: niemand heeft het nog aangezet.",
    ),
    "settings.follow": ("Follow", "Volgen"),
    "settings.stable": ("Stable releases", "Stabiele versies"),
    "settings.next": ("Release candidates (next)", "Releasekandidaten (next)"),
    "settings.install_page": ("the install page", "de installatiepagina"),
    "settings.channel_hint": (
        "This only chooses what autodo tells you about. {command} follows the channel you installed with; to switch it, see {link}.",
        "Dit kiest alleen waarover autodo je iets vertelt. {command} volgt het kanaal waarmee je hebt geïnstalleerd; om dat te wisselen, zie {link}.",
    ),
    "settings.address": ("Address", "Adres"),
    "settings.credentials": ("Credentials", "Inloggegevens"),
    "settings.default_channel": ("Default channel", "Standaardkanaal"),
    "settings.storage": ("Where your data is kept", "Waar je gegevens staan"),
    "settings.cloud_storage_link": ("cloud storage", "cloudopslag"),
    "settings.storage_intro": (
        "Everything is stored encrypted in this computer's autodo volume, and only this computer writes to it. An encrypted copy can be kept in your {link}.",
        "Alles wordt versleuteld opgeslagen in het autodo-volume van deze computer, en alleen deze computer schrijft erin. Een versleutelde kopie kan in je {link} worden bewaard.",
    ),
    "settings.technical_details": ("Technical details", "Technische details"),
    "settings.driver": ("Driver", "Stuurprogramma"),
    "settings.folder": ("Folder", "Map"),
    "settings.write_lease": ("Write lease", "Schrijfslot"),
    "settings.about": ("About", "Over"),
    "settings.about_text": (
        "autodo's screens use daisyUI, Tailwind CSS, Lucide icons and the Inter font.",
        "De schermen van autodo gebruiken daisyUI, Tailwind CSS, Lucide-iconen en het lettertype Inter.",
    ),
    "settings.licences": ("Their licences", "Hun licenties"),
    "settings.cloud_storage_page": ("Cloud storage", "Cloudopslag"),
    "settings.settings_page": ("Settings", "Instellingen"),
    "settings.looking_for_backups": (
        "Looking for backups? Keep a copy in {cloud}. Everything else is on {settings}.",
        "Op zoek naar back-ups? Bewaar een kopie in {cloud}. Al het andere staat bij {settings}.",
    ),
    "settings.saved_name": (
        "Saved. This computer is called {name}.",
        "Opgeslagen. Deze computer heet {name}.",
    ),
    "settings.saved_restart": (
        "Saved. This computer is called {name}. The new addresses are used after a restart.",
        "Opgeslagen. Deze computer heet {name}. De nieuwe adressen worden na een herstart gebruikt.",
    ),
    # ── settings_home.html ──
    "settings_home.title": ("Settings", "Instellingen"),
    "settings_home.model_off": ("off", "uit"),
    "settings_home.model_reachable": ("reachable", "bereikbaar"),
    "settings_home.model_unusable": ("answer not usable", "antwoord niet bruikbaar"),
    "settings_home.model_unreachable": ("not reachable", "niet bereikbaar"),
    "settings_home.model_untested": ("not tested yet", "nog niet getest"),
    "settings_home.intro": (
        "Things you set up once and rarely change. What the assistant may do, and what was sent to AI services, are on the Assistant page.",
        "Dingen die je één keer instelt en zelden wijzigt. Wat de assistent mag doen, en wat er naar AI-diensten is verstuurd, staat op de pagina Assistent.",
    ),
    "settings_home.to_assistant": ("Go to the Assistant", "Naar de assistent"),
    "settings_home.appearance": ("Appearance: {theme}", "Weergave: {theme}"),
    "settings_home.theme_light": ("light", "licht"),
    "settings_home.theme_dark": ("dark", "donker"),
    "settings_home.theme_device": ("matches your device", "zoals je apparaat"),
    "settings_home.no_models": (
        "None yet. The assistant needs one before it can do anything.",
        "Nog geen. De assistent heeft er een nodig voordat hij iets kan doen.",
    ),
    "settings_home.no_mailboxes": ("None yet", "Nog geen"),
    "settings_home.no_cloud": ("No cloud storage connected", "Geen cloudopslag gekoppeld"),
    "settings_home.cloud_synced": (
        "{name} · last synced {when}",
        "{name} · laatst gesynchroniseerd {when}",
    ),
    "settings_home.cloud_not_synced": (
        "{name} · not synced yet",
        "{name} · nog niet gesynchroniseerd",
    ),
    "settings_home.audit": ("Who changed what, and when", "Wie wat heeft gewijzigd, en wanneer"),
    "settings_home.lan_on": (
        "phones and laptops at home can open autodo",
        "telefoons en laptops thuis kunnen autodo openen",
    ),
    "settings_home.lan_off": (
        "only this computer can open autodo",
        "alleen deze computer kan autodo openen",
    ),
    "settings_home.release_checked": (
        "release check on, last checked {when}",
        "versiecontrole aan, laatst gecontroleerd {when}",
    ),
    "settings_home.release_unchecked": (
        "release check on, not checked yet",
        "versiecontrole aan, nog niet gecontroleerd",
    ),
    "settings_home.release_off": ("release check off", "versiecontrole uit"),
    "settings_home.tls": ("For phones and laptops at home", "Voor telefoons en laptops thuis"),
    "settings_home.health_ok": ("All good", "Alles in orde"),
    "settings_home.health_warn": ("Needs attention", "Aandacht nodig"),
    "settings_home.health_fail": ("Problem", "Probleem"),
    # ── account.html ──
    "account.title": ("Your account", "Je account"),
    "account.theme_device": ("Match my device", "Zoals mijn apparaat"),
    "account.theme_device_desc": (
        "Light by day, dark by night, as your device is set.",
        "Licht overdag, donker 's avonds, zoals je apparaat is ingesteld.",
    ),
    "account.theme_light": ("Light", "Licht"),
    "account.theme_light_desc": ("Always light.", "Altijd licht."),
    "account.theme_dark": ("Dark", "Donker"),
    "account.theme_dark_desc": (
        "Always dark. Easier on the eyes at night.",
        "Altijd donker. Prettiger voor je ogen 's avonds.",
    ),
    "account.save_appearance": ("Save appearance", "Weergave opslaan"),
    "account.calendar": ("Your calendar", "Je agenda"),
    "account.calendar_intro": (
        "Show your todos and deadlines in a calendar app on this computer or, when home network access is on, on your phone. The calendar fetches them from this app, so it only updates while the app is running and the device can reach it.",
        "Toon je taken en deadlines in een agenda-app op deze computer of, als toegang via het thuisnetwerk aan staat, op je telefoon. De agenda haalt ze op bij deze app, dus hij werkt alleen bij zolang de app draait en het apparaat hem kan bereiken.",
    ),
    "account.calendar_url": (
        "Calendar URL: copy it now, it is shown only once",
        "Agenda-URL: kopieer hem nu, hij wordt maar één keer getoond",
    ),
    "account.security_certificate": ("security certificate", "beveiligingscertificaat"),
    "account.calendar_url_hint": (
        "Add it in your calendar app as a subscription (“Subscribe to calendar” or “New calendar from URL”). Your device must trust this app's {link}. Anyone with the URL who can reach this app can read your todos' titles, so keep it to yourself.",
        "Voeg hem in je agenda-app toe als abonnement („Abonneren op agenda” of „Nieuwe agenda via URL”). Je apparaat moet het {link} van deze app vertrouwen. Iedereen met de URL die deze app kan bereiken, kan de titels van je taken lezen, dus houd hem voor jezelf.",
    ),
    "account.last_fetched": (
        "Last fetched {when} by {client}.",
        "Laatst opgehaald op {when} door {client}.",
    ),
    "account.not_fetched": ("Not fetched yet.", "Nog niet opgehaald."),
    "account.calendar_areas": (
        "Areas in the calendar (none ticked: all areas)",
        "Gebieden in de agenda (niets aangevinkt: alle gebieden)",
    ),
    "account.save_areas": ("Save areas", "Gebieden opslaan"),
    "account.new_url": ("New URL", "Nieuwe URL"),
    "account.turn_off": ("Turn off", "Uitzetten"),
    "account.turn_on": ("Turn on", "Aanzetten"),
    "account.download_calendar": ("download the calendar", "de agenda downloaden"),
    "account.new_url_hint": (
        "A new URL stops the old one from working. For a calendar that can't reach this app, such as one on the internet, {link} and import it.",
        "Een nieuwe URL zet de oude buiten werking. Kan een agenda deze app niet bereiken, zoals een agenda op internet, dan kun je {link} en hem importeren.",
    ),
    "account.password": ("Your password", "Je wachtwoord"),
    "account.new_password": ("New password", "Nieuw wachtwoord"),
    "account.new_password_hint": (
        "At least 12 characters. A short sentence is easy to remember.",
        "Minstens 12 tekens. Een korte zin is makkelijk te onthouden.",
    ),
    "account.change_password": ("Change password", "Wachtwoord wijzigen"),
    "account.saved_theme": ("Appearance saved.", "Weergave opgeslagen."),
    "account.saved_password": ("Your password is changed.", "Je wachtwoord is gewijzigd."),
    "account.saved_calendar_off": (
        "The calendar feed is off. Its URL no longer works.",
        "De agendafeed staat uit. De URL werkt niet meer.",
    ),
    "account.saved_calendar_areas": (
        "The calendar feed's areas are saved.",
        "De gebieden van de agendafeed zijn opgeslagen.",
    ),
    "account.copy_url_notice": ("Copy the calendar URL now.", "Kopieer de agenda-URL nu."),
    # ── users.html ──
    "users.title": ("Who can log in", "Wie kan inloggen"),
    "users.intro": (
        "Everyone who can log in to autodo on this computer. Everyone sees the same things; the activity list shows who did what.",
        "Iedereen die op deze computer bij autodo kan inloggen. Iedereen ziet hetzelfde; de activiteitenlijst laat zien wie wat deed.",
    ),
    "users.name": ("Name", "Naam"),
    "users.added": ("Added", "Toegevoegd"),
    "users.actions": ("Actions", "Acties"),
    "users.you": ("you", "jij"),
    "users.added_by": ("{when} by {who}", "{when} door {who}"),
    "users.new_password": ("New password", "Nieuw wachtwoord"),
    "users.new_password_for": ("New password for {name}", "Nieuw wachtwoord voor {name}"),
    "users.again": ("Again", "Nogmaals"),
    "users.set_password": ("Set password", "Wachtwoord instellen"),
    "users.remove_title": ("Remove {name}?", "{name} verwijderen?"),
    "users.remove_body": (
        "{name} can no longer log in and is logged out everywhere. {note}",
        "{name} kan niet meer inloggen en wordt overal uitgelogd. {note}",
    ),
    "users.remove_confirm_body": (
        "{name} will no longer be able to log in, and is logged out everywhere right away. Everything they did stays in the activity list. {note}",
        "{name} kan dan niet meer inloggen en wordt meteen overal uitgelogd. Alles wat diegene deed blijft in de activiteitenlijst staan. {note}",
    ),
    "users.remove_ok": ("Remove {name}", "{name} verwijderen"),
    "users.removed_note": (
        "The data key is not rotated: a removed user who kept a copy of the data could still read it.",
        "De gegevenssleutel wordt niet vervangen: een verwijderde gebruiker die een kopie van de gegevens heeft gehouden, kan die nog lezen.",
    ),
    "users.add_heading": ("Add a person", "Iemand toevoegen"),
    "users.user_name_hint": (
        "Lowercase letters, digits or hyphens, for example sam.",
        "Kleine letters, cijfers of streepjes, bijvoorbeeld sam.",
    ),
    "users.password_hint": ("At least 12 characters.", "Minstens 12 tekens."),
    "users.add_person": ("Add person", "Persoon toevoegen"),
    "users.user_name_rule": (
        "Use 1 to 32 lowercase letters, digits or hyphens, starting with a letter or digit, for example sam or alex-2.",
        "Gebruik 1 tot 32 kleine letters, cijfers of streepjes, beginnend met een letter of cijfer, bijvoorbeeld sam of alex-2.",
    ),
    "users.added_notice": (
        "Added {name}. They can log in now.",
        "{name} is toegevoegd en kan nu inloggen.",
    ),
    "users.password_notice": (
        "Set a new password for {name}.",
        "Nieuw wachtwoord ingesteld voor {name}.",
    ),
    "users.removed_notice": ("Removed {name}.", "{name} is verwijderd."),
    # ── cloud.html ──
    "cloud.title": ("Cloud storage", "Cloudopslag"),
    "cloud.connected": ("Connected", "Gekoppeld"),
    "cloud.kept_in": (
        "An encrypted copy of your data is kept in {name} ({account}).",
        "Een versleutelde kopie van je gegevens staat in {name} ({account}).",
    ),
    "cloud.last_synced": ("Last synced {when}.", "Laatst gesynchroniseerd {when}."),
    "cloud.not_synced": ("Not synced yet.", "Nog niet gesynchroniseerd."),
    "cloud.sync_now": ("Sync now", "Nu synchroniseren"),
    "cloud.file_inbox": ("file inbox", "bestandeninbox"),
    "cloud.inbox_folder": (
        "Files you put in {folder} go to the {link}.",
        "Bestanden die je in {folder} zet, gaan naar de {link}.",
    ),
    "cloud.no_inbox_folder": (
        "{name} has no inbox folder: add files on the {link} page.",
        "{name} heeft geen inboxmap: voeg bestanden toe op de pagina {link}.",
    ),
    "cloud.one_driver": (
        "One cloud storage at a time: to switch, disconnect this one first.",
        "Eén cloudopslag tegelijk: ontkoppel eerst deze om te wisselen.",
    ),
    "cloud.disconnect_title": ("Disconnect {name}?", "{name} ontkoppelen?"),
    "cloud.disconnect_body": (
        "Nothing in its folder is deleted, but autodo stops syncing, and your data then exists only on this computer.",
        "Er wordt niets in de map verwijderd, maar autodo stopt met synchroniseren en je gegevens staan dan alleen op deze computer.",
    ),
    "cloud.disconnect": ("Disconnect", "Ontkoppelen"),
    "cloud.not_connected": ("Not connected", "Niet gekoppeld"),
    "cloud.only_here": (
        "Your data exists only on this computer. If this computer or its autodo volume is lost, so is your data.",
        "Je gegevens staan alleen op deze computer. Raakt deze computer of zijn autodo-volume kwijt, dan ben je ook je gegevens kwijt.",
    ),
    "cloud.kept_in_label": ("Kept in", "Bewaard in"),
    "cloud.kept_in_value": (
        "this computer's autodo volume ({path}), with no control to move it",
        "het autodo-volume van deze computer ({path}), zonder mogelijkheid om het te verplaatsen",
    ),
    "cloud.cloud_folder": ("Cloud folder", "Cloudmap"),
    "cloud.new_recovery_key": ("Make a new recovery key", "Nieuwe herstelsleutel maken"),
    "cloud.acknowledgement": (
        "I understand that without cloud storage, my data is lost if this computer or its autodo volume is lost",
        "Ik begrijp dat ik zonder cloudopslag mijn gegevens kwijt ben als deze computer of zijn autodo-volume kwijtraakt",
    ),
    "cloud.missing_acknowledgement": (
        "Tick the box to confirm you understand the risk, or connect cloud storage.",
        "Vink het vakje aan om te bevestigen dat je het risico begrijpt, of koppel cloudopslag.",
    ),
    "cloud.connected_notice": (
        "{name} is connected. The first sync has started.",
        "{name} is gekoppeld. De eerste synchronisatie is begonnen.",
    ),
    "cloud.recovery_notice": (
        "The new recovery key is in use. The old one no longer works.",
        "De nieuwe herstelsleutel is in gebruik. De oude werkt niet meer.",
    ),
    "cloud.sync_started": ("The sync has started.", "De synchronisatie is begonnen."),
    "cloud.disconnected_notice": (
        "{name} is disconnected. Nothing in its folder was deleted.",
        "{name} is ontkoppeld. Er is niets in de map verwijderd.",
    ),
    # ── health.html ──
    "health.title": ("System status", "Systeemstatus"),
    "mail_state.reachable": ("reachable", "bereikbaar"),
    "mail_state.not_checked": ("not checked yet", "nog niet gecontroleerd"),
    "mail_state.not_here": ("not reachable here", "hier niet bereikbaar"),
    "health.checks": ("Checks", "Controles"),
    "health.checks_ran": (
        "Checks ran at {when}: {counts}.",
        "Controles gedaan op {when}: {counts}.",
    ),
    "health.counts": ("{ok} ok, {warnings}, {failures}", "{ok} ok, {warnings}, {failures}"),
    "health.warnings.one": ("{n} warning", "{n} waarschuwing"),
    "health.warnings.other": ("{n} warnings", "{n} waarschuwingen"),
    "health.failures.one": ("{n} failure", "{n} fout"),
    "health.failures.other": ("{n} failures", "{n} fouten"),
    "health.status_ok": ("OK", "OK"),
    "health.status_warn": ("WARN", "LET OP"),
    "health.status_fail": ("FAIL", "FOUT"),
    "health.how_to_fix": ("How to fix", "Zo los je het op"),
    "health.check": ("Check", "Controle"),
    "health.as_recorded": ("As recorded", "Zoals vastgelegd"),
    "health.hint": ("Hint", "Tip"),
    "health.no_checks": (
        "The checks are not available right now. Reload this page in a minute.",
        "De controles zijn nu niet beschikbaar. Laad deze pagina over een minuut opnieuw.",
    ),
    "health.jobs": ("Background jobs", "Achtergrondtaken"),
    "health.jobs_intro": (
        "Things autodo does on its own, such as syncing to cloud storage. You can start one now.",
        "Dingen die autodo zelf doet, zoals synchroniseren met cloudopslag. Je kunt er nu een starten.",
    ),
    "health.job_meta": ("Last run: {last} · Next: {next}", "Laatst: {last} · Volgende: {next}"),
    "health.running_now": ("running now", "loopt nu"),
    "health.due_on_demand": ("when there is something to do", "zodra er iets te doen is"),
    "health.due_asap": ("as soon as possible", "zo snel mogelijk"),
    "health.run_now": ("Run now", "Nu uitvoeren"),
    "health.same_reason": (
        "Failed for the same reason as {job}.",
        "Mislukt om dezelfde reden als {job}.",
    ),
    "health.mailboxes": ("Mailboxes", "Mailboxen"),
    "health.behind": ("Behind", "Achter"),
    "health.mail_meta.one": (
        "{state} · last checked {when} · {n} mail",
        "{state} · laatst gecontroleerd {when} · {n} mail",
    ),
    "health.mail_meta.other": (
        "{state} · last checked {when} · {n} mails",
        "{state} · laatst gecontroleerd {when} · {n} mails",
    ),
    "health.behind_since": (
        "Behind: no successful check since {when}.",
        "Achter: geen geslaagde controle sinds {when}.",
    ),
    "health.version": (
        "This instance runs autodo {version}.",
        "Deze instantie draait autodo {version}.",
    ),
    # ── Getting started and decisions on Home (admin.py) ──
    "admin.step_model": ("Add an AI model", "Voeg een AI-model toe"),
    "admin.step_model_why": (
        "The assistant needs one before it can do anything.",
        "De assistent heeft er een nodig voordat hij iets kan doen.",
    ),
    "admin.step_area": ("Create an area", "Maak een gebied"),
    "admin.step_area_why": (
        "For example your household or your business.",
        "Bijvoorbeeld je huishouden of je bedrijf.",
    ),
    "admin.step_cloud": ("Connect cloud storage", "Koppel cloudopslag"),
    "admin.step_cloud_why": (
        "So you can get everything back when this computer breaks.",
        "Zodat je alles terugkrijgt als deze computer kapotgaat.",
    ),
    "admin.step_mailbox": ("Connect a mailbox", "Koppel een mailbox"),
    "admin.step_mailbox_why": (
        "The assistant sorts new mail and suggests what to do with it.",
        "De assistent sorteert nieuwe mail en stelt voor wat je ermee doet.",
    ),
    "admin.decided_approved": ("Approved: {what}.", "Goedgekeurd: {what}."),
    "admin.decided_rejected": ("Rejected: {what}.", "Afgewezen: {what}."),
    "admin.decided_undone": ("Undone: {what}.", "Ongedaan gemaakt: {what}."),
    # ── mailboxes.html ──
    "mailboxes.title": ("Mailboxes", "Mailboxen"),
    "mailboxes.intro": (
        "The mailboxes autodo reads mail from. Each one only ever talks to its own server. With tidying on, the assistant may mark mail as read, label it and move it out of the inbox, as far as each area allows in its settings; it never deletes or sends mail.",
        "De mailboxen waaruit autodo mail leest. Elke mailbox praat alleen met zijn eigen server. Met opruimen aan mag de assistent mail als gelezen markeren, labelen en uit de inbox verplaatsen, voor zover elk gebied dat in zijn instellingen toestaat; hij verwijdert of verstuurt nooit mail.",
    ),
    "mailboxes.inbox_and_sent": ("Inbox and Sent", "Inbox en Verzonden"),
    "mailboxes.inbox": ("Inbox", "Inbox"),
    "mailboxes.this_computer": ("this computer", "deze computer"),
    "mailboxes.tidy_on": (
        "Tidying on: done mail goes to {folder}",
        "Opruimen aan: afgehandelde mail gaat naar {folder}",
    ),
    "mailboxes.labels_as": (", labels as {mode}", ", labels als {mode}"),
    "mailboxes.tidy_off": (
        "Tidying off: autodo only reads this mailbox",
        "Opruimen uit: autodo leest deze mailbox alleen",
    ),
    "mailboxes.keywords_warning": (
        "This server can't keep labels as keywords, so mail is not labelled. Choose label mailboxes on the Edit page if the server has them.",
        "Deze server kan geen labels als trefwoorden bewaren, dus mail krijgt geen label. Kies labelmailboxen op de pagina Bewerken als de server die heeft.",
    ),
    "mailboxes.trusts": (
        "Trusts the certificate {fingerprint}…",
        "Vertrouwt het certificaat {fingerprint}…",
    ),
    "mailboxes.tested": ("{message}, tested {when}", "{message}, getest {when}"),
    "mailboxes.last_checked": ("Last checked {when}", "Laatst gecontroleerd {when}"),
    "mailboxes.certificate": ("Certificate", "Certificaat"),
    "mailboxes.fingerprint": ("Fingerprint (SHA-256)", "Vingerafdruk (SHA-256)"),
    "mailboxes.issued_to": ("Issued to", "Uitgegeven aan"),
    "mailboxes.valid_from": ("Valid from", "Geldig vanaf"),
    "mailboxes.valid_until": ("Valid until", "Geldig tot"),
    "mailboxes.trust_certificate": ("Trust this certificate", "Dit certificaat vertrouwen"),
    "mailboxes.estimate": ("Mail of the last {days} days:", "Mail van de afgelopen {days} dagen:"),
    "mailboxes.also_tidy": ("Also tidy these", "Deze ook opruimen"),
    "mailboxes.also_tidy_hint": (
        "(sort and file older inbox mail too)",
        "(ook oudere inboxmail sorteren en opbergen)",
    ),
    "mailboxes.import_them": ("Import them", "Importeren"),
    "mailboxes.server": ("Server", "Server"),
    "mailboxes.security": ("Security", "Beveiliging"),
    "mailboxes.user": ("User", "Gebruiker"),
    "mailboxes.state": ("State", "Status"),
    "mailboxes.binding": ("Binding", "Koppeling"),
    "mailboxes.not_checked_lower": ("not checked yet", "nog niet gecontroleerd"),
    "mailboxes.tied_here": ("tied to this instance", "gebonden aan deze instantie"),
    "mailboxes.not_here": ("Not here", "Niet hier"),
    "mailboxes.reachable": ("Reachable", "Bereikbaar"),
    "mailboxes.not_checked": ("Not checked yet", "Nog niet gecontroleerd"),
    "mailboxes.test": ("Test", "Testen"),
    "mailboxes.days_label": ("Days of older mail to import", "Dagen oudere mail om te importeren"),
    "mailboxes.import_older": ("Import older mail", "Oudere mail importeren"),
    "mailboxes.remove_title": ("Remove {name}?", "{name} verwijderen?"),
    "mailboxes.remove_body": (
        "New mail is no longer fetched from it. Mail imported so far stays.",
        "Er wordt geen nieuwe mail meer uit opgehaald. Mail die al is geïmporteerd, blijft.",
    ),
    "mailboxes.remove_ok": ("Remove mailbox", "Mailbox verwijderen"),
    "mailboxes.interval": ("How often to check", "Hoe vaak controleren"),
    "mailboxes.minutes": ("Minutes between checks", "Minuten tussen controles"),
    "mailboxes.minutes_hint": ("From {min} to {max} minutes.", "Van {min} tot {max} minuten."),
    "mailboxes.empty_title": ("No mailbox yet", "Nog geen mailbox"),
    "mailboxes.empty_text": (
        "Connect a mailbox and autodo keeps a copy of new mail here and sorts it. Nothing changes in your mailbox until you turn tidying on.",
        "Koppel een mailbox en autodo bewaart hier een kopie van nieuwe mail en sorteert die. Er verandert niets in je mailbox tot je opruimen aanzet.",
    ),
    "mailboxes.connect_first": ("Connect your first mailbox", "Je eerste mailbox koppelen"),
    "mailboxes.connect_heading": ("Connect a mailbox", "Een mailbox koppelen"),
    "mailboxes.service": ("Mail service", "Maildienst"),
    "mailboxes.name": ("Name", "Naam"),
    "mailboxes.name_hint": (
        "Any name that tells you which mailbox this is, for example home-mail.",
        "Een naam waaraan je ziet welke mailbox dit is, bijvoorbeeld thuis-mail.",
    ),
    "mailboxes.user_hint": ("Usually your mail address.", "Meestal je e-mailadres."),
    "mailboxes.scope": ("New mail goes to", "Nieuwe mail gaat naar"),
    "mailboxes.scope_hint": (
        "The area mail from this mailbox belongs to.",
        "Het gebied waar mail uit deze mailbox bij hoort.",
    ),
    "mailboxes.choose_area": ("Choose an area", "Kies een gebied"),
    "mailboxes.sweep_sent": ("Also keep mail you send", "Ook mail bewaren die je verstuurt"),
    "mailboxes.sweep_sent_hint": ("(the Sent mailbox)", "(de map Verzonden)"),
    "mailboxes.advanced_server": ("server, port and security", "server, poort en beveiliging"),
    "mailboxes.server_hint": (
        "Only the name or address, for example imap.example.com or 127.0.0.1. Leave empty to use the service's.",
        "Alleen de naam of het adres, bijvoorbeeld imap.example.com of 127.0.0.1. Laat leeg om die van de dienst te gebruiken.",
    ),
    "mailboxes.port": ("Port", "Poort"),
    "mailboxes.as_service_needs": ("As the service needs", "Zoals de dienst het wil"),
    "mailboxes.advanced_tidy": (
        "labels and folders, for tidying later",
        "labels en mappen, om later op te ruimen",
    ),
    "mailboxes.tidy_stays_off": (
        "Tidying stays off until you turn it on. Leave these empty to use the service's settings.",
        "Opruimen blijft uit tot je het aanzet. Laat deze leeg om de instellingen van de dienst te gebruiken.",
    ),
    "mailboxes.labels": ("Labels", "Labels"),
    "mailboxes.label_prefix": ("Label prefix", "Labelvoorvoegsel"),
    "mailboxes.completed_folder": ("Completed folder", "Map voor afgehandelde mail"),
    "mailboxes.folder_prefix": ("Folder prefix", "Mapvoorvoegsel"),
    "mailboxes.connect_button": ("Connect mailbox", "Mailbox koppelen"),
    # ── mailbox_edit.html, connection_edit.html ──
    "mailbox_edit.title": ("Edit {name}", "{name} bewerken"),
    "mailbox_edit.password_placeholder": (
        "Leave empty to keep the saved password",
        "Laat leeg om het opgeslagen wachtwoord te houden",
    ),
    "mailbox_edit.password_set": (
        "A password is set. Leave the field empty to keep it.",
        "Er is een wachtwoord ingesteld. Laat het veld leeg om het te houden.",
    ),
    "mailbox_edit.server_change": (
        "Changing the server or port forgets the trusted certificate.",
        "Als je de server of poort wijzigt, wordt het vertrouwde certificaat vergeten.",
    ),
    "mailbox_edit.tidying": ("Tidying", "Opruimen"),
    "mailbox_edit.tidying_intro": (
        "With tidying on, the assistant may mark sorted mail as read, label it with its area and move done mail out of the inbox, as far as each area allows in its settings. It never deletes or sends mail.",
        "Met opruimen aan mag de assistent gesorteerde mail als gelezen markeren, labelen met zijn gebied en afgehandelde mail uit de inbox verplaatsen, voor zover elk gebied dat in zijn instellingen toestaat. Hij verwijdert of verstuurt nooit mail.",
    ),
    "mailbox_edit.tidy": ("Tidy this mailbox", "Deze mailbox opruimen"),
    "mailbox_edit.completed_hint": (
        "A folder name, or \\Archive or \\All for the server's own archive.",
        "Een mapnaam, of \\Archive of \\All voor het eigen archief van de server.",
    ),
    "mailbox_edit.noise_folder": ("Noise folder", "Map voor ruis"),
    "mailbox_edit.save_tidying": ("Save tidying", "Opruimen opslaan"),
    "connection_edit.key_placeholder": (
        "Leave empty to keep the saved key",
        "Laat leeg om de opgeslagen sleutel te houden",
    ),
    "connection_edit.no_key_saved": ("No key saved", "Geen sleutel opgeslagen"),
    "connection_edit.key_set": (
        "A key is set. Leave the field empty to keep it.",
        "Er is een sleutel ingesteld. Laat het veld leeg om hem te houden.",
    ),
    "connection_edit.no_key": ("No key is set.", "Er is geen sleutel ingesteld."),
    "connection_edit.advanced": ("address, protocol and prices", "adres, protocol en prijzen"),
    # ── connections.html ──
    "connections.title": ("AI models", "AI-modellen"),
    "connections.intro": (
        "The AI models the assistant may use. Each one only ever talks to its own address.",
        "De AI-modellen die de assistent mag gebruiken. Elk model praat alleen met zijn eigen adres.",
    ),
    "connections.model": ("model {name}", "model {name}"),
    "connections.key_saved": ("key saved", "sleutel opgeslagen"),
    "connections.embedding_model": ("for searching by meaning", "om op betekenis te zoeken"),
    "connections.embedding": (
        "Use for searching by meaning",
        "Gebruiken om op betekenis te zoeken",
    ),
    "connections.embedding_hint": (
        "An embedding model, such as nomic-embed-text in Ollama. It is used only to search by "
        "meaning, never to chat or to read mail.",
        "Een embeddingmodel, zoals nomic-embed-text in Ollama. Het wordt alleen gebruikt om op "
        "betekenis te zoeken, nooit om te chatten of mail te lezen.",
    ),
    "connections.every_computer": ("every computer", "elke computer"),
    "connections.protocol": ("Protocol", "Protocol"),
    "connections.class": ("Class", "Klasse"),
    "connections.price_in_tech": ("Price in per million tokens", "Prijs in per miljoen tokens"),
    "connections.price_out_tech": ("Price out per million tokens", "Prijs uit per miljoen tokens"),
    "connections.unusable": ("Answer not usable", "Antwoord niet bruikbaar"),
    "connections.unreachable": ("Not reachable", "Niet bereikbaar"),
    "connections.untested": ("Not tested yet", "Nog niet getest"),
    "connections.switch_title_on": (
        "The assistant may use this model. Switch it off to keep it without using it.",
        "De assistent mag dit model gebruiken. Zet het uit om het te bewaren zonder het te gebruiken.",
    ),
    "connections.switch_title_off": (
        "Switched off: the assistant does not use this model.",
        "Uitgezet: de assistent gebruikt dit model niet.",
    ),
    "connections.scores": ("How well it does", "Hoe goed het werkt"),
    "connections.remove_body": (
        "AI tasks that use this model switch to another one, or wait until you add one. Its usage history stays.",
        "AI-taken die dit model gebruiken, gaan over op een ander model, of wachten tot je er een toevoegt. De gebruiksgeschiedenis blijft.",
    ),
    "connections.remove_ok": ("Remove AI model", "AI-model verwijderen"),
    "connections.empty_title": ("No AI model yet", "Nog geen AI-model"),
    "connections.empty_text": (
        "The assistant needs an AI model before it can do anything. Add one that runs on this computer for the most privacy, or an online one for the best answers.",
        "De assistent heeft een AI-model nodig voordat hij iets kan doen. Voeg er een toe dat op deze computer draait voor de meeste privacy, of een online model voor de beste antwoorden.",
    ),
    "connections.add_first": ("Add your first AI model", "Je eerste AI-model toevoegen"),
    "connections.addresses": ("Addresses in use", "Adressen in gebruik"),
    "connections.mail_connections": ("Mail connections", "Mailkoppelingen"),
    "connections.mail": ("Mail", "Mail"),
    "connections.exchange_rates": ("Exchange rates", "Wisselkoersen"),
    "connections.fx_meta": (
        "Euro reference rates for converted net worth totals",
        "Referentiekoersen van de euro voor omgerekende vermogenstotalen",
    ),
    "connections.add_heading": ("Add an AI model", "Een AI-model toevoegen"),
    "connections.other_url": ("Address of the service", "Adres van de dienst"),
    "connections.other_url_hint": (
        "For example https://llm.example.com/v1, as the service's documentation gives it.",
        "Bijvoorbeeld https://llm.example.com/v1, zoals de documentatie van de dienst het noemt.",
    ),
    "connections.openai_compatible": ("OpenAI-compatible", "OpenAI-compatibel"),
    "connections.anthropic": ("Anthropic", "Anthropic"),
    "connections.name_hint": (
        "Any name that tells you which one this is, for example laptop-ollama.",
        "Een naam waaraan je ziet welk model dit is, bijvoorbeeld laptop-ollama.",
    ),
    "connections.advanced": ("address and prices", "adres en prijzen"),
    "connections.url_placeholder": (
        "Filled in from the service you picked",
        "Ingevuld vanuit de dienst die je koos",
    ),
    "connections.price_in": (
        "Price per million tokens sent ({currency})",
        "Prijs per miljoen verstuurde tokens ({currency})",
    ),
    "connections.price_out": (
        "Price per million tokens received ({currency})",
        "Prijs per miljoen ontvangen tokens ({currency})",
    ),
    "connections.add_button": ("Add AI model", "AI-model toevoegen"),
    # ── keys.html ──
    "keys.title": ("Kinds of facts and links", "Soorten feiten en koppelingen"),
    "keys.intro": (
        "Some facts have a known type, so the assistant can use their value: dates become deadlines, identifying values find the same person or thing again, and hidden values are never sent to cloud AI.",
        "Sommige feiten hebben een bekend type, zodat de assistent hun waarde kan gebruiken: datums worden deadlines, identificerende waarden vinden dezelfde persoon of hetzelfde ding terug, en verborgen waarden worden nooit naar cloud-AI verstuurd.",
    ),
    "keys.facts": ("Kinds of facts", "Soorten feiten"),
    "keys.a": ("a", "een"),
    "keys.private": ("private:", "privé:"),
    "keys.always": ("always", "altijd"),
    "keys.yes": ("yes", "ja"),
    "keys.no": ("no", "nee"),
    "keys.identifies": ("identifies:", "identificeert:"),
    "keys.hidden": ("hidden from cloud AI:", "verborgen voor cloud-AI:"),
    "keys.deadline": ("deadline:", "deadline:"),
    "keys.days_ahead.one": ("{n} days ahead", "{n} dag vooruit"),
    "keys.days_ahead.other": ("{n} days ahead", "{n} dagen vooruit"),
    "keys.from": ("from", "uit"),
    "keys.empty": (
        "No kinds of facts yet. Features add them.",
        "Nog geen soorten feiten. Functies voegen ze toe.",
    ),
    "keys.links": ("Kinds of links", "Soorten koppelingen"),
    "keys.from_to": ("from {source} to {target}", "van {source} naar {target}"),
    "keys.any": ("any", "elk"),
    # ── audit.html ──
    "audit.title": ("Activity", "Activiteit"),
    "audit.intro": (
        "Everything people and the assistant changed, newest first. Times are in UTC.",
        "Alles wat mensen en de assistent hebben gewijzigd, het nieuwste eerst. Tijden zijn in UTC.",
    ),
    "audit.when": ("When", "Wanneer"),
    "audit.who": ("Who", "Wie"),
    "audit.what": ("What", "Wat"),
    "audit.computer": ("Computer", "Computer"),
    "audit.newer": ("Newer", "Nieuwer"),
    "audit.older": ("Older", "Ouder"),
    # ── tls.html ──
    "tls.title": ("Security certificate", "Beveiligingscertificaat"),
    "tls.intro": (
        "To open autodo from another device without a browser warning, install this computer's certificate on that device once. It proves the connection really goes to this computer.",
        "Om autodo zonder browserwaarschuwing vanaf een ander apparaat te openen, installeer je het certificaat van deze computer één keer op dat apparaat. Het bewijst dat de verbinding echt naar deze computer gaat.",
    ),
    "tls.check_fingerprint": (
        "Before you install it, check that this fingerprint matches the one in the container log:",
        "Controleer voor het installeren of deze vingerafdruk overeenkomt met die in het containerlog:",
    ),
    "tls.download": (
        "Download: {pem} (Windows, macOS, Linux) or {crt} (Android, iOS).",
        "Downloaden: {pem} (Windows, macOS, Linux) of {crt} (Android, iOS).",
    ),
    "tls.windows": ("Windows", "Windows"),
    "tls.windows_open": (
        "Open the downloaded {file} and choose {button}.",
        "Open het gedownloade {file} en kies {button}.",
    ),
    "tls.windows_install": ("Install Certificate…", "Certificaat installeren…"),
    "tls.windows_store": (
        "Choose {user}, then {place}, and pick {store}.",
        "Kies {user}, dan {place}, en kies {store}.",
    ),
    "tls.windows_current_user": ("Current User", "Huidige gebruiker"),
    "tls.windows_place": (
        "Place all certificates in the following store",
        "Alle certificaten in het onderstaande archief opslaan",
    ),
    "tls.windows_root": (
        "Trusted Root Certification Authorities",
        "Vertrouwde basiscertificeringsinstanties",
    ),
    "tls.windows_confirm": (
        "Confirm the security warning after checking the fingerprint, then restart the browser.",
        "Bevestig de beveiligingswaarschuwing nadat je de vingerafdruk hebt gecontroleerd, en start de browser opnieuw.",
    ),
    "tls.macos_open": (
        "Open {file}; Keychain Access adds it to the {keychain} keychain.",
        "Open {file}; Sleutelhangertoegang zet het in de sleutelhanger {keychain}.",
    ),
    "tls.macos_login": ("login", "inloggen"),
    "tls.macos_trust": (
        "Double-click the certificate, open {trust}, and set {setting} to {value}.",
        "Dubbelklik op het certificaat, open {trust} en zet {setting} op {value}.",
    ),
    "tls.macos_trust_section": ("Trust", "Vertrouw"),
    "tls.macos_when_using": ("When using this certificate", "Bij gebruik van dit certificaat"),
    "tls.macos_always_trust": ("Always Trust", "Altijd vertrouwen"),
    "tls.linux": ("Linux", "Linux"),
    "tls.linux_system": (
        "System-wide (Debian, Ubuntu): copy it to {path} and run {command}.",
        "Voor het hele systeem (Debian, Ubuntu): kopieer het naar {path} en voer {command} uit.",
    ),
    "tls.linux_browsers": (
        "Firefox and Chromium keep their own store: import it under {where} and allow it to identify websites.",
        "Firefox en Chromium hebben een eigen archief: importeer het onder {where} en sta toe dat het websites identificeert.",
    ),
    "tls.linux_browsers_where": (
        "Settings → Certificates → Authorities",
        "Instellingen → Certificaten → Certificaatautoriteiten",
    ),
    "tls.android": ("Android", "Android"),
    "tls.android_download": ("Download {file}.", "Download {file}."),
    "tls.android_install": ("Open {where} and pick the file.", "Open {where} en kies het bestand."),
    "tls.android_where": (
        "Settings → Security → Encryption & credentials → Install a certificate → CA certificate",
        "Instellingen → Beveiliging → Versleuteling en inloggegevens → Een certificaat installeren → CA-certificaat",
    ),
    "tls.ios": ("iOS and iPadOS", "iOS en iPadOS"),
    "tls.ios_open": (
        "Open {file} in Safari and allow the profile download.",
        "Open {file} in Safari en sta het downloaden van het profiel toe.",
    ),
    "tls.ios_install": ("Install it under {where}.", "Installeer het onder {where}."),
    "tls.ios_install_where": (
        "Settings → General → VPN & Device Management",
        "Instellingen → Algemeen → VPN en apparaatbeheer",
    ),
    "tls.ios_trust": ("Turn it on under {where}.", "Zet het aan onder {where}."),
    "tls.ios_trust_where": (
        "Settings → General → About → Certificate Trust Settings",
        "Instellingen → Algemeen → Info → Certificaatvertrouwen",
    ),
    "tls.private_key": (
        "The CA can only vouch for this instance's own certificate. Its private key stays in the instance's {volume} volume and is never served.",
        "De CA kan alleen instaan voor het eigen certificaat van deze instantie. De privésleutel blijft in het {volume}-volume van de instantie en wordt nooit uitgeleverd.",
    ),
    # ══ assistant, areas and AI pages ───────────────────────────────────────────
    # ── assistant.html ──
    "assistant.title": ("Assistant", "Assistent"),
    "assistant.intro": (
        "The assistant reads your things, such as mail. In each area it asks you first, or acts on "
        "its own when that area allows it. What it did is listed, and most of it can be undone.",
        "De assistent leest jouw zaken, zoals mail. In elk gebied vraagt hij je eerst, of doet hij "
        "het zelf als dat gebied dat toestaat. Wat hij deed staat in een lijst, en het meeste kun "
        "je ongedaan maken.",
    ),
    "assistant.how_label": ("How the assistant works", "Hoe de assistent werkt"),
    "assistant.step_reads": ("It reads your things", "Hij leest jouw zaken"),
    "assistant.step_asks": (
        "It asks first, or acts where an area allows it",
        "Hij vraagt eerst, of doet het zelf waar een gebied dat toestaat",
    ),
    "assistant.step_undo": (
        "You can see and undo what it did",
        "Je ziet wat hij deed en kunt het ongedaan maken",
    ),
    "assistant.how_caption": (
        "How the assistant works: it reads your things, asks first or acts within what each area "
        "allows, and you can see and undo what it did.",
        "Hoe de assistent werkt: hij leest jouw zaken, vraagt eerst of doet het zelf binnen wat elk "
        "gebied toestaat, en je ziet wat hij deed en kunt het ongedaan maken.",
    ),
    "assistant.did_title": ("What it did", "Wat hij deed"),
    "assistant.did_state.one": ("{n} action in the log", "{n} actie in het logboek"),
    "assistant.did_state.other": ("{n} actions in the log", "{n} acties in het logboek"),
    "assistant.nothing_yet": ("Nothing yet.", "Nog niets."),
    "assistant.did_row": ("What the assistant did", "Wat de assistent deed"),
    "assistant.did_meta": (
        "Every action, with why it did it, and Undo",
        "Elke actie, met waarom hij het deed, en Ongedaan maken",
    ),
    "assistant.sent_title": ("Sent to AI services", "Verstuurd naar AI-diensten"),
    "assistant.sent_state.one": (
        "{n} request sent · {spent} {currency} this month",
        "{n} verzoek verstuurd · {spent} {currency} deze maand",
    ),
    "assistant.sent_state.other": (
        "{n} requests sent · {spent} {currency} this month",
        "{n} verzoeken verstuurd · {spent} {currency} deze maand",
    ),
    "assistant.sent_none": (
        "Nothing has been sent to an AI service yet.",
        "Er is nog niets naar een AI-dienst verstuurd.",
    ),
    "assistant.sent_meta": (
        "What left this computer, to which service, with what hidden",
        "Wat deze computer verliet, naar welke dienst, en wat verborgen was",
    ),
    "assistant.may_title": ("What it may do", "Wat hij mag doen"),
    "assistant.may_state": (
        "Set per area. Actions that can't be undone always ask first.",
        "Per gebied ingesteld. Bij acties die niet ongedaan kunnen worden, vraagt hij altijd eerst.",
    ),
    "assistant.in_area": ("In {name}", "In {name}"),
    "assistant.kinds_meta": (
        "{n} kinds of action and what they do",
        "{n} soorten acties en wat ze doen",
    ),
    "assistant.trust_meta": (
        "When it asks for more freedom, and when it takes some back",
        "Wanneer hij om meer vrijheid vraagt, en wanneer hij er wat van inlevert",
    ),
    "assistant.knows_title": ("What it knows", "Wat hij weet"),
    "assistant.knows_state": (
        "Facts, rules and descriptions per area. Private facts are never sent to any AI.",
        "Feiten, regels en beschrijvingen per gebied. Privéfeiten gaan nooit naar een AI.",
    ),
    "assistant.keys_row": ("Kinds of facts and links", "Soorten feiten en koppelingen"),
    "assistant.ai_title": ("Which AI it uses", "Welke AI hij gebruikt"),
    "assistant.ai_state": ("Normally: {mode}", "Normaal: {mode}"),
    "assistant.privacy_meta": (
        "Where it may run, what is hidden, the spending limit",
        "Waar hij mag draaien, wat verborgen wordt, de bestedingslimiet",
    ),
    "assistant.talk_state.one": ("{n} conversation", "{n} gesprek"),
    "assistant.talk_state.other": ("{n} conversations", "{n} gesprekken"),
    "assistant.talk_meta": (
        "What you asked, per area, with search",
        "Wat je vroeg, per gebied, met zoeken",
    ),
    "assistant.models_row": ("AI models", "AI-modellen"),
    "assistant.models_none": ("None yet", "Nog geen"),
    # ── action.html ──
    "action.what": ("What", "Wat"),
    "action.area": ("Area", "Gebied"),
    "action.state": ("State", "Status"),
    "action.edited": ("changed before approval", "gewijzigd vóór goedkeuring"),
    "action.level": ("Allowed as", "Toegestaan als"),
    "action.who": ("Who", "Wie"),
    "action.decided": ("Decided", "Besloten"),
    "action.undone": ("Undone", "Ongedaan gemaakt"),
    "action.about": ("About", "Over"),
    "action.problem": ("Problem", "Probleem"),
    "action.out_of_date": ("Out of date", "Verouderd"),
    "action.only_reject": ("It can only be rejected.", "Je kunt het alleen afwijzen."),
    "action.why": ("Why?", "Waarom?"),
    "action.no_reason": ("No reason given.", "Geen reden gegeven."),
    "action.looked_at": ("What it looked at", "Waar hij naar keek"),
    "action.nothing_else": ("Nothing else.", "Verder niets."),
    "action.tech": ("Technical details", "Technische details"),
    "action.tech_line": (
        "Tool {tool}, effect {effect}, level {level}, state {state}.",
        "Tool {tool}, effect {effect}, niveau {level}, status {state}.",
    ),
    "action.tech_tool": ("Tool", "Tool"),
    "action.inputs": ("Inputs", "Invoer"),
    "action.proposed_inputs": ("Inputs as suggested", "Invoer zoals voorgesteld"),
    "action.result": ("Result", "Resultaat"),
    "action.ai_requests": ("AI requests", "AI-verzoeken"),
    "action.ai_task": ("AI task", "AI-taak"),
    "action.model": ("Model", "Model"),
    "action.kind": ("Kind", "Soort"),
    "action.outcome": ("Outcome", "Uitkomst"),
    "action.how_sure": ("How sure", "Hoe zeker"),
    "action.passed_on": (", passed on", ", doorgegeven"),
    "action.no_ai": ("No AI was asked for this.", "Hiervoor is geen AI gevraagd."),
    # ── actions.html ──
    "actions.intro": (
        "Everything the assistant did or suggested, newest first. {total} in this view.",
        "Alles wat de assistent deed of voorstelde, nieuwste eerst. {total} in deze weergave.",
    ),
    "actions.empty": (
        "Nothing here yet. What the assistant does will be listed here, so you can always check "
        "and undo.",
        "Hier staat nog niets. Wat de assistent doet komt hier te staan, zodat je het altijd kunt "
        "controleren en ongedaan maken.",
    ),
    "actions.older": ("Older", "Ouder"),
    # ── _chat_panel.html, _chat_history.html, conversations.html ──
    "chat.new_chat": ("New chat", "Nieuwe chat"),
    "chat.ask_about": ("Ask about {scope}", "Vraag iets over {scope}"),
    "chat.choose_to_start": ("Choose an area to start", "Kies een gebied om te beginnen"),
    "chat.start_interview": ("Start the onboarding interview", "Start het intakegesprek"),
    "chat.message": ("Message", "Bericht"),
    "chat.ask_anything_about": ("Ask anything about {scope}…", "Vraag wat je wilt over {scope}…"),
    "chat.ask_anything": ("Ask anything…", "Vraag wat je wilt…"),
    "chat.area_is": ("Area: {scope}", "Gebied: {scope}"),
    "chat.area": ("Area", "Gebied"),
    "chat.choose_area": ("Choose an area", "Kies een gebied"),
    "chat.new_chat_in": ("New chat in", "Nieuwe chat in"),
    "chat.new_chat_in_menu": ("New chat in…", "Nieuwe chat in…"),
    "chat.model_is": ("Model: {model}", "Model: {model}"),
    "chat.model": ("Model", "Model"),
    "chat.auto": ("Auto", "Automatisch"),
    "chat.auto_note": ("· follows your settings", "· volgt je instellingen"),
    "chat.local_head": ("On this computer", "Op deze computer"),
    "chat.cloud_head": (
        "Cloud · personal details hidden, every call logged",
        "Cloud · persoonlijke gegevens verborgen, elke aanroep vastgelegd",
    ),
    "chat.stop": ("Stop", "Stoppen"),
    "chat.send": ("Send", "Versturen"),
    "chat.send_enter": ("Send (Enter)", "Versturen (Enter)"),
    "chat.today": ("Today", "Vandaag"),
    "chat.earlier": ("Earlier", "Eerder"),
    "chat.no_match": ("No conversation matches “{query}”.", "Geen gesprek past bij “{query}”."),
    "chat.no_conversations": ("No conversations yet.", "Nog geen gesprekken."),
    "chat.all_conversations": ("All conversations", "Alle gesprekken"),
    "chat.conversations": ("Conversations", "Gesprekken"),
    "chat.your_conversations": ("Your conversations", "Je gesprekken"),
    "chat.search": ("Search conversations", "Gesprekken zoeken"),
    "chat.conversation": ("Conversation", "Gesprek"),
    "chat.suggest_attention": ("What needs my attention?", "Wat heeft mijn aandacht nodig?"),
    "chat.suggest_week": ("Summarize this week", "Vat deze week samen"),
    # ── context.html ──
    "context.title": ("What the assistant sees", "Wat de assistent ziet"),
    "context.intro": (
        "This is exactly what the assistant is told about {name} before it answers. Private facts "
        "are never part of it.",
        "Dit is precies wat de assistent over {name} te horen krijgt voordat hij antwoordt. "
        "Privéfeiten horen er nooit bij.",
    ),
    "context.for_task": ("For the AI task", "Voor de AI-taak"),
    "context.show": ("Show", "Tonen"),
    "context.budget": (
        "Uses {tokens} of {budget} tokens (a token is about four letters).",
        "Gebruikt {tokens} van {budget} tokens (een token is ongeveer vier letters).",
    ),
    "context.over_budget": (
        "The descriptions and pinned items alone are more than fits; they are sent anyway.",
        "Alleen de beschrijvingen en vastgezette items passen al niet; ze worden toch verstuurd.",
    ),
    "context.left_out": ("Left out because it didn't fit", "Weggelaten omdat het niet paste"),
    "context.none_left_out": ("Nothing was left out.", "Er is niets weggelaten."),
    # ── interview.html ──
    "interview.title": ("Set up {name}", "{name} instellen"),
    "interview.intro": (
        "Answer what you like. The assistant drafts a description from your answers; nothing is "
        "saved until you save it.",
        "Beantwoord wat je wilt. De assistent maakt een opzet voor de beschrijving uit je "
        "antwoorden; er wordt niets bewaard tot je het opslaat.",
    ),
    "interview.skip": ("Skip this", "Overslaan"),
    "interview.purpose": ("What is this area for?", "Waar is dit gebied voor?"),
    "interview.form": (
        "What is its legal or household form (for example a Dutch BV, a household)?",
        "Wat is de rechts- of huishoudvorm (bijvoorbeeld een bv, een huishouden)?",
    ),
    "interview.people": (
        "Who is involved, and in what role?",
        "Wie zijn erbij betrokken, en in welke rol?",
    ),
    "interview.counterparties": (
        "Which counterparties matter (accountant, bank, suppliers, schools)?",
        "Welke partijen zijn belangrijk (boekhouder, bank, leveranciers, scholen)?",
    ),
    "interview.draft": ("Draft the description", "Beschrijving opstellen"),
    # ── proposals.html ──
    "proposals.title": ("Waiting for you", "Wacht op jou"),
    "proposals.intro": (
        "What the assistant would like to do. Nothing happens until you approve. You can change "
        "the details first.",
        "Wat de assistent graag wil doen. Er gebeurt niets tot je goedkeurt. Je kunt de details "
        "eerst aanpassen.",
    ),
    "proposals.when_by": ("{when}, by {who}", "{when}, door {who}"),
    "proposals.looked_at": ("Looked at:", "Bekeken:"),
    "proposals.tech_action": ("Action", "Actie"),
    "proposals.empty_title": ("Nothing is waiting for you", "Er wacht niets op jou"),
    "proposals.empty_text": (
        "When the assistant wants to do something it may not do on its own, it asks here first.",
        "Als de assistent iets wil doen wat hij niet zelf mag, vraagt hij het hier eerst.",
    ),
    "proposals.more": ("More", "Meer"),
    # ── tools.html ──
    "tools.title": ("Every kind of action", "Alle soorten acties"),
    "tools.intro": (
        "Everything the assistant knows how to do, by feature. Looking things up never changes "
        "anything. For actions that change something, each area sets how far the assistant may "
        "go, in the area's settings.",
        "Alles wat de assistent kan, per functie. Iets opzoeken verandert nooit iets. Voor acties "
        "die iets veranderen bepaalt elk gebied in zijn instellingen hoe ver de assistent mag gaan.",
    ),
    "tools.looks_up": ("Only looks things up", "Zoekt alleen dingen op"),
    "tools.normally": ("normally", "normaal"),
    "tools.undoable": ("can be undone", "kan ongedaan worden"),
    "tools.not_undoable": ("can't be undone", "kan niet ongedaan worden"),
    "tools.tech_kind": ("Kind", "Soort"),
    "tools.tech_effect": ("Effect", "Effect"),
    "tools.tech_default_level": ("Default level", "Standaardniveau"),
    "tools.tech_module": ("Module", "Module"),
    "tools.tech_description": ("Description", "Beschrijving"),
    # ── assistant_settings.html ──
    "assistant_settings.title": ("How it earns trust", "Hoe hij vertrouwen verdient"),
    "assistant_settings.two_ways": (
        "Two ways the assistant earns trust",
        "Twee manieren waarop de assistent vertrouwen verdient",
    ),
    "assistant_settings.freedom": ("More freedom, step by step", "Stap voor stap meer vrijheid"),
    "assistant_settings.freedom_text": (
        "After a run of actions you kept, it asks whether it may do that kind of action with less "
        "asking. After several undos it goes back to asking first on its own. The numbers below "
        "set how quickly.",
        "Na een reeks acties die je liet staan, vraagt hij of hij dat soort actie met minder "
        "vragen mag doen. Na een paar keer ongedaan maken gaat hij vanzelf weer eerst vragen. De "
        "getallen hieronder bepalen hoe snel.",
    ),
    "assistant_settings.fewer_checks": (
        "Fewer cloud double-checks",
        "Minder dubbelchecks in de cloud",
    ),
    "assistant_settings.fewer_checks_text": (
        "While the AI on this computer agrees with your approvals and corrections, it stops "
        "asking cloud AI to double-check. That is set per AI task.",
        "Zolang de AI op deze computer het eens is met je goedkeuringen en correcties, vraagt hij "
        "de cloud-AI niet meer om te controleren. Dat stel je per AI-taak in.",
    ),
    # ── egress.html ──
    "egress.intro": (
        "Every request that left this computer for an AI model, newest first. The text itself is "
        "never stored here; a fingerprint identifies exactly what was sent.",
        "Elk verzoek dat deze computer verliet voor een AI-model, nieuwste eerst. De tekst zelf "
        "wordt hier nooit bewaard; een vingerafdruk geeft precies aan wat er is verstuurd.",
    ),
    "egress.all": ("All", "Alle"),
    "egress.ai_model": ("AI model", "AI-model"),
    "egress.filter": ("Filter", "Filter"),
    "egress.when": ("When", "Wanneer"),
    "egress.cost": ("Cost ({currency})", "Kosten ({currency})"),
    "egress.names_hidden": ("Names hidden", "Namen verborgen"),
    "egress.details": ("Details", "Details"),
    "egress.removed": ("removed", "verwijderd"),
    "egress.ok": ("ok", "ok"),
    "egress.not_hidden": ("No: names were not hidden", "Nee: namen waren niet verborgen"),
    "egress.computer": ("Computer", "Computer"),
    "egress.fields_sent": ("Fields sent", "Verstuurde velden"),
    "egress.fingerprint": ("Fingerprint (SHA-256)", "Vingerafdruk (SHA-256)"),
    "egress.tokens": ("Tokens", "Tokens"),
    "egress.tokens_value": ("{tokens_in} in, {tokens_out} out", "{tokens_in} in, {tokens_out} uit"),
    "egress.duration": ("Duration", "Duur"),
    "egress.empty": (
        "Nothing has left this computer yet.",
        "Er heeft nog niets deze computer verlaten.",
    ),
    "egress.newer": ("Newer", "Nieuwer"),
    # ── scores.html ──
    "scores.title": ("How well each model does", "Hoe goed elk model het doet"),
    "scores.intro": (
        "How each AI model did on each task over the last 30 days. autodo uses this to pick the "
        "best model of each kind.",
        "Hoe elk AI-model het de afgelopen 30 dagen deed per taak. autodo kiest hiermee het beste "
        "model van elke soort.",
    ),
    "scores.no_scores": ("No scores for {name} yet.", "Nog geen scores voor {name}."),
    "scores.test_score": ("Test score", "Testscore"),
    "scores.uses": ("Uses", "Gebruik"),
    "scores.valid": ("Valid answers", "Geldige antwoorden"),
    "scores.typical_time": ("Typical time", "Gebruikelijke tijd"),
    "scores.passed_on": ("Passed on", "Doorgegeven"),
    "scores.spot_checks": ("Spot checks", "Steekproeven"),
    "scores.agrees": ("Agrees with you", "Eens met jou"),
    "scores.your_cases": ("Your cases", "Jouw gevallen"),
    "scores.cost_month": ("Cost this month ({currency})", "Kosten deze maand ({currency})"),
    "scores.ms": ("{n} ms", "{n} ms"),
    "scores.personal": ("{score} over {n}", "{score} over {n}"),
    "scores.empty": (
        "Nothing measured yet. Scores appear once the assistant has used a model, or after you "
        "run the tests below.",
        "Nog niets gemeten. Scores verschijnen zodra de assistent een model heeft gebruikt, of "
        "nadat je de tests hieronder hebt gedraaid.",
    ),
    "scores.test_title": ("Test a model", "Een model testen"),
    "scores.test_text": (
        "Runs made-up example questions for every task this model may do. Only made-up data is "
        "sent.",
        "Stelt verzonnen voorbeeldvragen voor elke taak die dit model mag doen. Alleen verzonnen "
        "gegevens worden verstuurd.",
    ),
    "scores.test_button": ("Test {name}", "{name} testen"),
    "scores.add_model_first": ("Add an AI model first.", "Voeg eerst een AI-model toe."),
    "scores.recent_runs": ("Recent test runs", "Recente testrondes"),
    "scores.cases_title": ("Your corrections as test cases", "Je correcties als testgevallen"),
    "scores.cases_text": (
        "When you correct the assistant, the correction becomes a test case (at most 200). They "
        "are only sent to models the task's settings allow.",
        "Als je de assistent corrigeert, wordt de correctie een testgeval (hooguit 200). Ze gaan "
        "alleen naar modellen die de instellingen van de taak toestaan.",
    ),
    "scores.delete": ("Delete", "Verwijderen"),
    "scores.no_cases": ("No corrections yet.", "Nog geen correcties."),
    # ── scope_overview.html ──
    "scope_overview.answer_four": ("Answer four questions", "Beantwoord vier vragen"),
    "scope_overview.write_yourself": ("write it yourself", "schrijf hem zelf"),
    "scope_overview.new_area": (
        "New area. {answer} and the assistant drafts its description, or {write}.",
        "Nieuw gebied. {answer} en de assistent stelt de beschrijving op, of {write}.",
    ),
    "scope_overview.no_description": (
        "No description yet. The assistant reads it to understand what belongs in {name}.",
        "Nog geen beschrijving. De assistent leest hem om te begrijpen wat bij {name} hoort.",
    ),
    "scope_overview.proposals.one": ("{n} proposal", "{n} voorstel"),
    "scope_overview.proposals.other": ("{n} proposals", "{n} voorstellen"),
    "scope_overview.nothing_waits": ("Nothing waits", "Er wacht niets"),
    "scope_overview.module_in": ("{label} in {name}", "{label} in {name}"),
    "scope_overview.knows_meta": (
        "Facts, rules and earlier events",
        "Feiten, regels en eerdere gebeurtenissen",
    ),
    "scope_overview.assistant_in": ("The assistant in {name}", "De assistent in {name}"),
    "scope_overview.change": ("Change", "Wijzigen"),
    "scope_overview.changed_here": ("{n} changed here.", "{n} hier gewijzigd."),
    "scope_overview.lately": ("What it did here lately", "Wat hij hier onlangs deed"),
    "scope_overview.all_of_it": ("All of it", "Alles"),
    "scope_overview.areas_inside": ("Areas inside {name}", "Gebieden binnen {name}"),
    # ── subject.html ──
    "subject.aliases": ("Also known as", "Ook bekend als"),
    "subject.added": ("Added", "Toegevoegd"),
    "subject.merged_into": ("Merged into", "Samengevoegd met"),
    "subject.this_one": ("this person or thing", "deze persoon of dit ding"),
    "subject.since": ("since {when}", "sinds {when}"),
    "subject.no_facts": ("No facts yet.", "Nog geen feiten."),
    "subject.earlier_values": ("Earlier values", "Eerdere waarden"),
    "subject.until_replaced": ("until replaced, {when}", "tot vervangen, {when}"),
    "subject.which_types": ("which types", "welke types"),
    "subject.type_label": ("Type (optional, {link})", "Type (optioneel, {link})"),
    "subject.no_type": ("None", "Geen"),
    "subject.value": ("Value", "Waarde"),
    "subject.merge_or_move": ("Merge or move", "Samenvoegen of verplaatsen"),
    "subject.merge_into": ("Merge into", "Samenvoegen met"),
    "subject.merge": ("Merge", "Samenvoegen"),
    "subject.move_to": ("Move to", "Verplaatsen naar"),
    # ── subjects.html ──
    "subjects.title": ("People and things", "Personen en dingen"),
    "subjects.intro": (
        "The people, organisations, cars, houses and other things your areas are about.",
        "De personen, organisaties, auto's, huizen en andere dingen waar je gebieden over gaan.",
    ),
    "subjects.add_title": ("Add a person or thing", "Persoon of ding toevoegen"),
    "subjects.also": ("also {aliases}", "ook {aliases}"),
    "subjects.new_from_assistant": ("new from the assistant", "nieuw van de assistent"),
    "subjects.possibly_same": ("possibly the same as {name}", "misschien dezelfde als {name}"),
    "subjects.merged": ("merged", "samengevoegd"),
    "subjects.empty": (
        "No people or things yet. Add one below, or the assistant adds them as it learns.",
        "Nog geen personen of dingen. Voeg er hieronder een toe, of de assistent voegt ze toe "
        "terwijl hij leert.",
    ),
    "subjects.name": ("Name", "Naam"),
    "subjects.what_is_it": ("What is it?", "Wat is het?"),
    "subjects.kind_placeholder": ("person, car, house", "persoon, auto, huis"),
    # ── scopes.html ──
    "scopes.title": ("Areas", "Gebieden"),
    "scopes.intro": (
        "Areas are the parts of your life autodo keeps apart: a business, a household, a person, a "
        "project. Everything belongs to exactly one area, and an area inside another shares what "
        "the assistant knows about it.",
        "Gebieden zijn de delen van je leven die autodo gescheiden houdt: een bedrijf, een "
        "huishouden, een persoon, een project. Alles hoort bij precies één gebied, en een gebied "
        "binnen een ander deelt wat de assistent daarover weet.",
    ),
    "scopes.empty_title": ("No areas yet", "Nog geen gebieden"),
    "scopes.empty_text": (
        "An area is a part of your life you want help with, for example your household or your "
        "business; the assistant keeps each area's things separate.",
        "Een gebied is een deel van je leven waarbij je hulp wilt, bijvoorbeeld je huishouden of "
        "je bedrijf; de assistent houdt de zaken van elk gebied gescheiden.",
    ),
    "scopes.create_first": ("Create your first area", "Maak je eerste gebied"),
    "scopes.new_area": ("New area", "Nieuw gebied"),
    "scopes.name_hint": (
        "For example Household or Bakery.",
        "Bijvoorbeeld Huishouden of Bakkerij.",
    ),
    "scopes.inside": ("Inside", "Binnen"),
    "scopes.inside_hint": (
        "Put it inside another area to share what the assistant knows about that one.",
        "Zet het binnen een ander gebied om te delen wat de assistent daarover weet.",
    ),
    "scopes.top_level": ("Nowhere (top level)", "Nergens (bovenste niveau)"),
    "scopes.create": ("Create area", "Gebied maken"),
    # ── _links.html ──
    "links.remove_title": ("Remove this link?", "Deze koppeling verwijderen?"),
    "links.remove_body": (
        "The two stay, but are no longer shown as related.",
        "Beide blijven bestaan, maar worden niet meer als gerelateerd getoond.",
    ),
    "links.remove_ok": ("Remove link", "Koppeling verwijderen"),
    "links.related": ("Related", "Gerelateerd"),
    "links.none": ("Nothing related yet.", "Nog niets gerelateerd."),
    "links.incoming": ("{type} this", "{type} dit"),
    "links.suggested": ("Suggested by the assistant", "Voorgesteld door de assistent"),
    "links.scope_sure": ("{scope}, {ratio} sure", "{scope}, {ratio} zeker"),
    "links.confirm": ("Confirm", "Bevestigen"),
    "links.did_with_it": ("What the assistant did with it", "Wat de assistent ermee deed"),
    # ── item.html ──
    "item.source": ("Where from", "Herkomst"),
    # ── memory.html ──
    "memory.title": ("What it knows about {name}", "Wat hij weet over {name}"),
    "memory.showing": ("Showing:", "Getoond:"),
    "memory.only": ("Show {name} only", "Alleen {name} tonen"),
    "memory.also_inside": ("Also show the areas inside it", "Ook de gebieden erbinnen tonen"),
    "memory.suggestion": ("suggestion {id}", "voorstel {id}"),
    "memory.text": ("Text", "Tekst"),
    "memory.pin": ("Pin", "Vastzetten"),
    "memory.unpin": ("Unpin", "Losmaken"),
    "memory.mark_private": ("Mark private", "Privé maken"),
    "memory.not_private": ("Not private", "Niet privé"),
    "memory.move_to_area": ("Move to area", "Naar gebied verplaatsen"),
    "memory.move": ("Move", "Verplaatsen"),
    "memory.delete": ("Delete", "Verwijderen"),
    "memory.delete_title": ("Delete this from memory?", "Dit uit het geheugen verwijderen?"),
    "memory.delete_body": (
        "The assistant forgets it. The activity list keeps a record that it was deleted.",
        "De assistent vergeet het. De activiteitenlijst houdt bij dat het is verwijderd.",
    ),
    "memory.facts": ("Facts", "Feiten"),
    "memory.facts_intro": (
        "Things the assistant knows about {name}.",
        "Wat de assistent weet over {name}.",
    ),
    "memory.pinned": ("pinned", "vastgezet"),
    "memory.private": ("private", "privé"),
    "memory.private_never_sent": ("private, never sent to any AI", "privé, gaat nooit naar een AI"),
    "memory.sure": ("{ratio} sure", "{ratio} zeker"),
    "memory.no_facts": (
        "No facts yet. Add one below, or let the assistant learn them as you go.",
        "Nog geen feiten. Voeg er hieronder een toe, of laat de assistent ze gaandeweg leren.",
    ),
    "memory.new_fact": ("New fact", "Nieuw feit"),
    "memory.fact_placeholder": (
        "For example: the bins go out on Tuesday",
        "Bijvoorbeeld: de containers gaan dinsdag aan de straat",
    ),
    "memory.private_box": ("Private", "Privé"),
    "memory.add_fact": ("Add fact", "Feit toevoegen"),
    "memory.preview": (
        "Preview what the assistant is told",
        "Bekijk wat de assistent te horen krijgt",
    ),
    "memory.subject_facts": ("Facts about people and things", "Feiten over personen en dingen"),
    "memory.no_subject_facts": (
        "No people or things with facts here yet.",
        "Hier nog geen personen of dingen met feiten.",
    ),
    "memory.rules": ("Rules and preferences", "Regels en voorkeuren"),
    "memory.rules_intro": (
        "How you like things done, for example “Always pay the energy bill by direct debit”.",
        "Hoe je dingen graag gedaan wilt hebben, bijvoorbeeld “Betaal de energierekening altijd "
        "via automatische incasso”.",
    ),
    "memory.no_rules": ("No rules yet.", "Nog geen regels."),
    "memory.new_rule": ("New rule", "Nieuwe regel"),
    "memory.add_rule": ("Add rule", "Regel toevoegen"),
    "memory.suggested": ("Suggested changes", "Voorgestelde wijzigingen"),
    "memory.suggested_intro": (
        "The assistant suggests changes from what happened recently. Nothing changes until you "
        "accept.",
        "De assistent stelt wijzigingen voor op basis van wat er onlangs gebeurde. Er verandert "
        "niets tot je accepteert.",
    ),
    "memory.op_add_fact": ("Add fact", "Feit toevoegen"),
    "memory.op_change_fact": ("Change fact", "Feit wijzigen"),
    "memory.op_remove_fact": ("Remove fact", "Feit verwijderen"),
    "memory.op_add_rule": ("Add rule", "Regel toevoegen"),
    "memory.op_change_rule": ("Change rule", "Regel wijzigen"),
    "memory.op_remove_rule": ("Remove rule", "Regel verwijderen"),
    "memory.op_change_charter": ("Change charter", "Beschrijving wijzigen"),
    "memory.proposal_meta": ("in {scope}, {ratio} sure", "in {scope}, {ratio} zeker"),
    "memory.based_on": ("Based on:", "Gebaseerd op:"),
    "memory.changed_since": (
        "What it refers to has changed since.",
        "Waar het over gaat is sindsdien veranderd.",
    ),
    "memory.accept": ("Accept", "Accepteren"),
    "memory.none_pending": ("No suggestions are waiting.", "Er wachten geen voorstellen."),
    "memory.history": ("History", "Geschiedenis"),
    "memory.history_note": ("what the assistant learned from", "waar de assistent van leerde"),
    "memory.item": ("(item {id})", "(item {id})"),
    # ── scope.html ──
    "scope.title": ("{name}: settings", "{name}: instellingen"),
    "scope.breadcrumb": ("Breadcrumb", "Kruimelpad"),
    "scope.description": ("Description", "Beschrijving"),
    "scope.save_description": ("Save description", "Beschrijving opslaan"),
    "scope.help_write": ("Help me write it", "Help me hem te schrijven"),
    "scope.talk_it_through": ("Rather talk it through?", "Liever erover praten?"),
    "scope.set_up_in_chat": ("Set up in chat", "Instellen in de chat"),
    "scope.earlier_versions": ("Earlier versions", "Eerdere versies"),
    "scope.version": (
        "Version {version}, by {who}, {when}",
        "Versie {version}, door {who}, {when}",
    ),
    "scope.no_modules": (
        "No features are installed yet. They arrive with later updates, such as mail and todos.",
        "Er zijn nog geen functies geïnstalleerd. Ze komen met latere updates, zoals mail en taken.",
    ),
    "scope.switched_on": ("Switched on:", "Aan:"),
    "scope.set_here": ("set here", "hier ingesteld"),
    "scope.same_as_lower": ("same as {name}", "zoals {name}"),
    "scope.features": ("Features", "Functies"),
    "scope.inherit": ("Same as the area above", "Zoals het gebied erboven"),
    "scope.inherit_desc": (
        "Use whatever the area this one is in uses.",
        "Gebruik wat het gebied gebruikt waar dit gebied in zit.",
    ),
    "scope.own": ("Choose here", "Hier kiezen"),
    "scope.own_desc": ("Pick the features below.", "Kies hieronder de functies."),
    "scope.save_features": ("Save features", "Functies opslaan"),
    "scope.irreversible": (
        "Can't be undone, so it always asks first.",
        "Kan niet ongedaan worden, dus hij vraagt altijd eerst.",
    ),
    "scope.now": ("Now:", "Nu:"),
    "scope.the_default": ("The default", "De standaard"),
    "scope.changed_here_chip": ("Changed here", "Hier gewijzigd"),
    "scope.same_as": ("Same as {name}", "Zoals {name}"),
    "scope.use_default": ("Use the default again", "Weer de standaard gebruiken"),
    "scope.changed_here": ("{n} changed here", "{n} hier gewijzigd"),
    "scope.the_other": ("The other {n}", "De andere {n}"),
    "scope.advanced": ("Advanced", "Geavanceerd"),
    "scope.advanced_note": ("privacy filter, name and place", "privacyfilter, naam en plaats"),
    "scope.normally": ("Normally", "Normaal"),
    "scope.in_this_area": ("In this area", "In dit gebied"),
    "scope.same_as_task": ("Same as the AI task", "Zoals de AI-taak"),
    "scope.name_and_place": ("Name and place", "Naam en plaats"),
    "scope.rename": ("Rename", "Hernoemen"),
    "scope.remove_button": ("Remove this area", "Dit gebied verwijderen"),
    "scope.remove_title": ("Remove the area {name}?", "Het gebied {name} verwijderen?"),
    "scope.remove_body_form": (
        "Only an empty area can be removed: move or delete what is in it first.",
        "Alleen een leeg gebied kan weg: verplaats of verwijder eerst wat erin zit.",
    ),
    "scope.remove_ok": ("Remove area", "Gebied verwijderen"),
    "scope.remove_hint": (
        "Only an area without areas or items inside can be removed.",
        "Alleen een gebied zonder gebieden of items erin kan worden verwijderd.",
    ),
    # ── scope_pages.py ──
    "scope_pages.remove_title": ("Remove the area {name}?", "Het gebied {name} verwijderen?"),
    "scope_pages.remove_body": (
        "Only an empty area can be removed: move or delete what is in it first.",
        "Alleen een leeg gebied kan weg: verplaats of verwijder eerst wat erin zit.",
    ),
    "scope_pages.removed": ("The area was removed.", "Het gebied is verwijderd."),
    "scope_pages.draft_waiting": (
        "The draft is waiting: {reason}. Your answers are kept below.",
        "De opzet wacht: {reason}. Je antwoorden staan hieronder nog.",
    ),
    "scope_pages.draft_ready": (
        "Here is a draft description. Edit it, then save it to keep it.",
        "Hier is een opzet voor de beschrijving. Pas hem aan en sla hem op om hem te bewaren.",
    ),
    # ── workloads.html ──
    "workloads.title": ("Privacy and cost", "Privacy en kosten"),
    "workloads.intro": (
        "Where the AI may run, what is hidden before anything goes to cloud AI, and how much it "
        "may cost. These defaults hold for every AI task.",
        "Waar de AI mag draaien, wat verborgen wordt voordat er iets naar cloud-AI gaat, en "
        "hoeveel het mag kosten. Deze standaarden gelden voor elke AI-taak.",
    ),
    "workloads.see_sent": (
        "See what was sent to AI services",
        "Bekijk wat naar AI-diensten is verstuurd",
    ),
    "workloads.defaults": ("Defaults", "Standaarden"),
    "workloads.spent_month": ("Spent this month", "Deze maand uitgegeven"),
    "workloads.spent_of_budget": (
        "{spent} {currency} of {budget}, all tasks together",
        "{spent} {currency} van {budget}, alle taken samen",
    ),
    "workloads.spent_all": (
        "{spent} {currency}, all tasks together",
        "{spent} {currency}, alle taken samen",
    ),
    "workloads.budget_label": (
        "Monthly spending limit ({currency})",
        "Bestedingslimiet per maand ({currency})",
    ),
    "workloads.choose_for_me": ("Choose for me", "Kies voor mij"),
    "workloads.save_defaults": ("Save defaults", "Standaarden opslaan"),
    "workloads.currency": ("Currency", "Valuta"),
    "workloads.fine_tune": ("Fine-tune per AI task", "Per AI-taak bijstellen"),
    "workloads.fine_tune_text": (
        "Each job the assistant asks an AI to do is an AI task. A task can choose its own place to "
        "run; the rest follows the defaults.",
        "Elke klus die de assistent aan een AI vraagt, is een AI-taak. Een taak kan zelf kiezen "
        "waar hij draait; de rest volgt de standaarden.",
    ),
    "workloads.default_marker": ("· default", "· standaard"),
    "workloads.waited": ("Waited", "Gewacht"),
    "workloads.waited_times.one": (
        "{n} time in the last 7 days, last because {reason}",
        "{n} keer in de afgelopen 7 dagen, laatst omdat {reason}",
    ),
    "workloads.waited_times.other": (
        "{n} times in the last 7 days, last because {reason}",
        "{n} keer in de afgelopen 7 dagen, laatst omdat {reason}",
    ),
    "workloads.never_waited": ("never in the last 7 days", "nooit in de afgelopen 7 dagen"),
    "workloads.double_checks": ("Cloud double-checks", "Dubbelchecks in de cloud"),
    "workloads.always": ("always", "altijd"),
    "workloads.paused": (
        "paused: the local AI agreed with you {share} of the last {window} times",
        "gepauzeerd: de lokale AI was het de laatste {window} keer in {share} met je eens",
    ),
    "workloads.on": ("on", "aan"),
    "workloads.agrees": (
        "; the local AI agrees with you {share} of the time",
        "; de lokale AI is het in {share} van de gevallen met je eens",
    ),
    "workloads.pauses_at": (", pauses at {rate}", ", pauzeert bij {rate}"),
    "workloads.locked": (
        "This task always runs {mode}. That can't be changed.",
        "Deze taak draait altijd {mode}. Dat kun je niet wijzigen.",
    ),
    "workloads.use_defaults": ("Use defaults", "Standaarden gebruiken"),
    "workloads.pause_label": (
        "Pause cloud double-checks while the local AI agrees with me",
        "Dubbelchecks in de cloud pauzeren zolang de lokale AI het met me eens is",
    ),
    "workloads.window_label": ("Look at the last … answers", "Kijk naar de laatste … antwoorden"),
    "workloads.rate_label": ("Agreement needed (0 to 1)", "Nodige overeenstemming (0 tot 1)"),
    "workloads.tech_task": ("Task", "Taak"),
    "workloads.tech_mode": ("Mode", "Modus"),
    "workloads.tech_profile": ("Redaction profile", "Verbergprofiel"),
    "workloads.tech_context": ("Context size", "Contextgrootte"),
    "workloads.tech_tokens": ("{n} tokens", "{n} tokens"),
    "workloads.tech_quality": ("Minimum quality", "Minimale kwaliteit"),
    "workloads.tech_tools": ("Uses tools", "Gebruikt tools"),
    "workloads.yes": ("yes", "ja"),
    "workloads.no": ("no", "nee"),
    "workloads.tech_overrides": (
        "Areas that change the filter",
        "Gebieden die het filter wijzigen",
    ),
    "workloads.all_tasks": ("All AI tasks", "Alle AI-taken"),
    "workloads.all_tasks_note": (
        "{n} tasks, {own} with their own setting",
        "{n} taken, {own} met een eigen instelling",
    ),
    # ── llm_pages.py ──
    "llm_pages.err_threshold": (
        "Enter a number from 0 to 1, for example 0.8.",
        "Vul een getal van 0 tot 1 in, bijvoorbeeld 0,8.",
    ),
    "llm_pages.err_judge": (
        "Enter a number from 0 to 1, for example 0.05.",
        "Vul een getal van 0 tot 1 in, bijvoorbeeld 0,05.",
    ),
    "llm_pages.err_budget": (
        "Enter an amount of 0 or more, or leave it empty for no limit.",
        "Vul een bedrag van 0 of meer in, of laat het leeg voor geen limiet.",
    ),
    "llm_pages.err_cloud_start": (
        "Choose which cloud AI to start with.",
        "Kies met welke cloud-AI hij begint.",
    ),
    "llm_pages.err_profile": (
        "Choose whether names are hidden first.",
        "Kies of namen eerst verborgen worden.",
    ),
    "llm_pages.err_thinking": (
        "Choose whether the AI may think first.",
        "Kies of de AI eerst mag nadenken.",
    ),
    "llm_pages.err_without_redaction": (
        "Choose Wait or Send anyway.",
        "Kies Wachten of Toch versturen.",
    ),
    "llm_pages.err_mode": ("Choose where it may run.", "Kies waar hij mag draaien."),
    "llm_pages.err_base_url": (
        "Enter the service's address, for example https://llm.example.com/v1.",
        "Vul het adres van de dienst in, bijvoorbeeld https://llm.example.com/v1.",
    ),
    "llm_pages.added": (
        "Added {name}. Use Test to check that it answers.",
        "{name} toegevoegd. Gebruik Testen om te controleren of hij antwoordt.",
    ),
    "llm_pages.reachable": ("{name}: reachable.", "{name}: bereikbaar."),
    "llm_pages.not_reachable": ("{name}: not reachable.", "{name}: niet bereikbaar."),
    "llm_pages.not_usable": ("{name}: answer not usable.", "{name}: antwoord niet bruikbaar."),
    "llm_pages.switched_on": ("{name} is on.", "{name} staat aan."),
    "llm_pages.switched_off": (
        "{name} is off: the assistant won't use it until you switch it on.",
        "{name} staat uit: de assistent gebruikt hem pas weer als je hem aanzet.",
    ),
    "llm_pages.remove_title": ("Remove {name}?", "{name} verwijderen?"),
    "llm_pages.remove_body": (
        "AI tasks that use this model fall back to another one, or wait until you add one. Its "
        "usage history stays.",
        "AI-taken die dit model gebruiken, vallen terug op een ander model, of wachten tot je er "
        "een toevoegt. De gebruiksgeschiedenis blijft bewaard.",
    ),
    "llm_pages.remove_ok": ("Remove AI model", "AI-model verwijderen"),
    "llm_pages.removed": ("Removed {name}.", "{name} verwijderd."),
    "llm_pages.saved_currency": ("Saved the currency.", "Valuta opgeslagen."),
    "llm_pages.saved_defaults": ("Saved the defaults.", "Standaarden opgeslagen."),
    "llm_pages.saved_task": (
        "Saved where “{label}” may run.",
        "Opgeslagen waar “{label}” mag draaien.",
    ),
    "llm_pages.started_evals": ("Started the evals for {name}.", "Tests voor {name} gestart."),
    # ══ home, mail, todos, documents, ledger, VAT and net worth ─────────────────
    # ── home.html ──
    "home.title": ("Home", "Overzicht"),
    "home.hello": ("Hello, {name}", "Hallo, {name}"),
    "home.intro": (
        "Here is what happened and what needs you.",
        "Dit is er gebeurd en dit heeft jou nodig.",
    ),
    "home.last_visit": (" Your last visit: {when}.", " Je laatste bezoek: {when}."),
    "home.release_available": ("autodo {version} is available", "autodo {version} is beschikbaar"),
    "home.got_it": ("Got it", "Begrepen"),
    "home.see_changes": ("See what changed", "Bekijk wat er veranderd is"),
    "home.release_text": (
        "You have {version}. {link}, then upgrade on this computer with {command}.",
        "Je hebt {version}. {link} en werk daarna bij op deze computer met {command}.",
    ),
    "home.upgrade_command": ("autodo upgrade", "autodo upgrade"),
    "home.whats_new": ("What's new in autodo {version}", "Nieuw in autodo {version}"),
    "home.all_releases": ("All releases", "Alle versies"),
    "home.getting_started": ("Getting started", "Aan de slag"),
    "home.getting_started_intro": (
        "A few things to set up once. This list goes away when the first three are done.",
        "Een paar dingen om één keer in te stellen. Deze lijst verdwijnt als de eerste drie klaar zijn.",
    ),
    "home.step_done": ("Done", "Gedaan"),
    "home.step_todo": ("To do", "Te doen"),
    "home.set_up": ("Set it up", "Instellen"),
    "home.attention": ("Needs attention", "Aandacht nodig"),
    "home.health_failing": ("A system check is failing.", "Een systeemcontrole mislukt."),
    "home.see_status": ("See System status", "Naar Systeemstatus"),
    "home.same_reason": (
        "{jobs} failed for the same reason.",
        "{jobs} mislukte om dezelfde reden.",
    ),
    "home.nothing_waiting": ("Nothing is waiting for you", "Er wacht niets op jou"),
    "home.waiting": ("Waiting for you", "Wacht op jou"),
    "home.proposals.one": ("{scope}: {n} proposal", "{scope}: {n} voorstel"),
    "home.proposals.other": ("{scope}: {n} proposals", "{scope}: {n} voorstellen"),
    "home.all_waiting": ("All {n} in Waiting for you", "Alle {n} in Wacht op jou"),
    "home.review": ("Review", "Bekijken"),
    "home.answer_label": ("Answer", "Antwoord"),
    "home.answer_button": ("Answer", "Antwoorden"),
    "home.dismiss": ("Dismiss", "Negeren"),
    "home.new_subject": (
        "{link} ({kind}), new from the assistant",
        "{link} ({kind}), nieuw van de assistent",
    ),
    "home.possibly_same": (", possibly the same as {name}", ", misschien hetzelfde als {name}"),
    "home.upcoming": ("Upcoming deadlines", "Komende deadlines"),
    "home.overdue": ("Overdue", "Te laat"),
    "home.since": ("Since you were last here", "Sinds je laatste bezoek"),
    "home.others_done.one": ("{n} other thing done", "nog {n} ding gedaan"),
    "home.others_done.other": ("{n} other things done", "nog {n} dingen gedaan"),
    "home.others_in": ("{link} in {scope}.", "{link} in {scope}."),
    "home.autonomy_changes": (
        "Changes to what the assistant may do",
        "Wijzigingen in wat de assistent mag doen",
    ),
    "home.nothing_since": (
        "Nothing new since your last visit",
        "Niets nieuws sinds je laatste bezoek",
    ),
    "home.no_deadlines": ("No deadlines are coming up", "Er komen geen deadlines aan"),
    "home.nothing_behind": (
        "Everything is reachable and up to date",
        "Alles is bereikbaar en bijgewerkt",
    ),
    "home.behind": ("Behind or unreachable", "Achter of onbereikbaar"),
    "home.unreachable_model": (
        "The AI model {link} can't be reached.",
        "Het AI-model {link} is niet bereikbaar.",
    ),
    "home.unreachable_mailbox": (
        "The mailbox {link} can't be read: {state}.",
        "De mailbox {link} kan niet worden gelezen: {state}.",
    ),
    "home.waited.one": (
        "{n} request for “{workload}” waited in the last 7 days: {reason}.",
        "{n} verzoek voor “{workload}” moest de afgelopen 7 dagen wachten: {reason}.",
    ),
    "home.waited.other": (
        "{n} requests for “{workload}” waited in the last 7 days: {reason}.",
        "{n} verzoeken voor “{workload}” moesten de afgelopen 7 dagen wachten: {reason}.",
    ),
    "home.privacy_cost": ("Privacy and cost", "Privacy en kosten"),
    # ── exchange_rates.html ──
    "exchange_rates.title": ("Exchange rates", "Wisselkoersen"),
    "exchange_rates.intro": (
        "Euro reference rates from the European Central Bank, so Net worth can show one total in a currency you choose. Off until you switch it on. When on, autodo fetches every currency's rates once a day from {host} and sends nothing about you.",
        "Referentiekoersen van de euro van de Europese Centrale Bank, zodat Vermogen één totaal kan tonen in een valuta die jij kiest. Uit tot je het aanzet. Als het aan staat, haalt autodo één keer per dag de koersen van elke valuta op bij {host} en verstuurt niets over jou.",
    ),
    "exchange_rates.switch_off": ("Switch off", "Uitzetten"),
    "exchange_rates.switch_on": ("Switch on", "Aanzetten"),
    "exchange_rates.fetch_now": ("Fetch now", "Nu ophalen"),
    "exchange_rates.address": ("Address", "Adres"),
    "exchange_rates.credentials": ("Credentials", "Inloggegevens"),
    "exchange_rates.binding": ("Binding", "Koppeling"),
    "exchange_rates.reporting_currency": (
        "Show converted totals in",
        "Omgerekende totalen tonen in",
    ),
    "exchange_rates.latest": ("Latest rates", "Laatste koersen"),
    "exchange_rates.rate": ("1 EUR = {value} {currency}", "1 EUR = {value} {currency}"),
    "exchange_rates.rate_on": ("on {on}", "op {on}"),
    "exchange_rates.no_rates": ("No rates yet.", "Nog geen koersen."),
    "exchange_rates.next_fetch": (
        " They arrive with the next fetch.",
        " Ze komen bij de volgende keer ophalen.",
    ),
    "exchange_rates.fetches": ("Fetches", "Ophaalbeurten"),
    "exchange_rates.added.one": ("added {count} rate", "{count} koers toegevoegd"),
    "exchange_rates.added.other": ("added {count} rates", "{count} koersen toegevoegd"),
    "exchange_rates.from": (" from {on}", " van {on}"),
    "exchange_rates.to": (" to {on}", " tot {on}"),
    "exchange_rates.response": ("the answer as received", "het antwoord zoals ontvangen"),
    "exchange_rates.failed": ("failed: {reason}", "mislukt: {reason}"),
    "exchange_rates.fetched": ("Fetched", "Opgehaald"),
    "exchange_rates.fetch_failed": ("Failed", "Mislukt"),
    "exchange_rates.nothing_fetched": ("Nothing fetched yet.", "Nog niets opgehaald."),
    # ── net_worth.html ──
    "net_worth.title": ("Net worth", "Vermogen"),
    "net_worth.payout": ("{payout} a year from {on}", "{payout} per jaar vanaf {on}"),
    "net_worth.capital": (" · capital {capital}", " · kapitaal {capital}"),
    "net_worth.as_of": (" · as of {on}", " · per {on}"),
    "net_worth.no_value": ("no value", "geen waarde"),
    "net_worth.no_balance": ("no balance", "geen saldo"),
    "net_worth.value_on": ("{value} on {on}", "{value} op {on}"),
    "net_worth.stale": ("stale", "verouderd"),
    "net_worth.intro": (
        "What you own and what you owe, on a date: bank balances from the ledger, and the values you record for savings, investments, property, loans and pensions. Totals are per currency; with exchange rates switched on, a converted total follows. Pensions are shown apart and not counted.",
        "Wat je bezit en wat je schuldig bent, op een datum: banksaldi uit het grootboek, en de waarden die je vastlegt voor sparen, beleggingen, onroerend goed, leningen en pensioenen. Totalen zijn per valuta; met wisselkoersen aan volgt een omgerekend totaal. Pensioenen staan apart en tellen niet mee.",
    ),
    "net_worth.area": ("Area", "Gebied"),
    "net_worth.all_areas": ("All areas", "Alle gebieden"),
    "net_worth.on": ("On", "Op"),
    "net_worth.show": ("Show", "Tonen"),
    "net_worth.includes": ("Includes {areas}.", "Omvat {areas}."),
    "net_worth.on_day": ("Net worth on {on}", "Vermogen op {on}"),
    "net_worth.own_owe": ("own {own} · owe {owe}", "bezit {own} · schuld {owe}"),
    "net_worth.together_in": ("Together in {currency} {net}", "Samen in {currency} {net}"),
    "net_worth.rate": (
        "1 EUR = {value} {currency} on {on} ({source})",
        "1 EUR = {value} {currency} op {on} ({source})",
    ),
    "net_worth.converted_with": ("Converted with {rates}.", "Omgerekend met {rates}."),
    "net_worth.exchange_rates": ("Exchange rates", "Wisselkoersen"),
    "net_worth.no_conversion": (
        "No converted total: {reasons}.",
        "Geen omgerekend totaal: {reasons}.",
    ),
    "net_worth.nothing": (
        "Nothing to count yet. Import a bank statement in the ledger, or add what you own or owe below.",
        "Nog niets om te tellen. Importeer een bankafschrift in het grootboek, of voeg hieronder toe wat je bezit of schuldig bent.",
    ),
    "net_worth.accounts": ("Bank accounts", "Bankrekeningen"),
    "net_worth.no_accounts": (
        "No bank accounts here. Import a statement in the ledger.",
        "Geen bankrekeningen hier. Importeer een afschrift in het grootboek.",
    ),
    "net_worth.assets": ("What you own", "Wat je bezit"),
    "net_worth.liabilities": ("What you owe", "Wat je schuldig bent"),
    "net_worth.nothing_added": ("Nothing added yet.", "Nog niets toegevoegd."),
    "net_worth.pensions": ("Pensions", "Pensioenen"),
    "net_worth.pensions_hint": (
        "Not counted in the net worth above.",
        "Telt niet mee in het vermogen hierboven.",
    ),
    "net_worth.no_pensions": ("No pensions added yet.", "Nog geen pensioenen toegevoegd."),
    "net_worth.payout_total": ("Together {sum} a year", "Samen {sum} per jaar"),
    "net_worth.add_title": (
        "Add something you own or owe",
        "Iets toevoegen wat je bezit of schuldig bent",
    ),
    "net_worth.name": ("Name", "Naam"),
    "net_worth.name_placeholder": (
        "Savings account, house, mortgage, pension fund",
        "Spaarrekening, huis, hypotheek, pensioenfonds",
    ),
    "net_worth.kind": ("What is it?", "Wat is het?"),
    "net_worth.currency": ("Currency", "Valuta"),
    "net_worth.choose_area": ("Choose an area", "Kies een gebied"),
    # ── net_worth_holding.html ──
    "net_worth_holding.summary": (
        "{kind} in {currency} · added by {user}",
        "{kind} in {currency} · toegevoegd door {user}",
    ),
    "net_worth_holding.record_pension": ("Record the pension", "Pensioen vastleggen"),
    "net_worth_holding.record_value": ("Record a value", "Waarde vastleggen"),
    "net_worth_holding.yearly_payout": (
        "Yearly payout ({currency})",
        "Uitkering per jaar ({currency})",
    ),
    "net_worth_holding.payout_starts": ("Payout starts", "Uitkering begint"),
    "net_worth_holding.capital_so_far": (
        "Capital so far ({currency}, optional)",
        "Kapitaal tot nu toe ({currency}, optioneel)",
    ),
    "net_worth_holding.amount_owed": ("Amount owed ({currency})", "Schuld ({currency})"),
    "net_worth_holding.value": ("Value ({currency})", "Waarde ({currency})"),
    "net_worth_holding.note": ("Note", "Notitie"),
    "net_worth_holding.from_document": ("From document", "Uit document"),
    "net_worth_holding.no_document": ("None", "Geen"),
    "net_worth_holding.record": ("Record", "Vastleggen"),
    "net_worth_holding.hint": (
        "A value is never changed: to correct one, record a new value on the same date. To take one out, undo it in what was done.",
        "Een waarde wordt nooit gewijzigd: leg om te corrigeren een nieuwe waarde vast op dezelfde datum. Om er een weg te halen, maak je hem ongedaan in wat er gedaan is.",
    ),
    "net_worth_holding.values": ("Values", "Waarden"),
    "net_worth_holding.recorded": ("recorded by {user} on {at}", "vastgelegd door {user} op {at}"),
    "net_worth_holding.from_link": ("from {link}", "uit {link}"),
    "net_worth_holding.from_removed": ("from a removed document", "uit een verwijderd document"),
    "net_worth_holding.no_values": ("No values yet.", "Nog geen waarden."),
    # ── net_worth_pages.py ──
    "net_worth.kind.asset": ("Asset", "Bezit"),
    "net_worth.kind.liability": ("Liability (what you owe)", "Schuld (wat je schuldig bent)"),
    "net_worth.kind.pension": ("Pension", "Pensioen"),
    "net_worth.choose_area_message": ("Choose an area.", "Kies een gebied."),
    # ── vat (shared by vat_return.html and _vat_document.html) ──
    "vat.net": ("net {amount}", "netto {amount}"),
    "vat.vat": ("VAT {amount}", "btw {amount}"),
    # ── vat_return.html ──
    "vat_return.title": ("VAT return", "Btw-aangifte"),
    "vat_return.ledger": ("Ledger", "Grootboek"),
    "vat_return.intro": (
        "The VAT (BTW) return of an area, prepared from its invoices, receipts and bank transactions, with an explanation of every box. An area files returns when it enables the vat module on its own page; its sub-areas count along.",
        "De btw-aangifte van een gebied, voorbereid uit zijn facturen, bonnen en banktransacties, met uitleg bij elk vak. Een gebied doet aangifte als het de btw-module aanzet op zijn eigen pagina; de subgebieden tellen mee.",
    ),
    "vat_return.not_filed": (
        "autodo prepares this return; it does not file it. Check it, then enter the whole-euro figures in the return yourself or hand the CSV to your administrator.",
        "autodo bereidt deze aangifte voor, maar dient hem niet in. Controleer hem, vul daarna zelf de hele-eurobedragen in de aangifte in of geef de CSV aan je boekhouder.",
    ),
    "vat_return.no_filers": ("No area files VAT returns yet", "Nog geen gebied doet btw-aangifte"),
    "vat_return.no_filers_hint": (
        "Enable the vat module on an area's page to prepare its returns here.",
        "Zet de btw-module aan op de pagina van een gebied om hier de aangiftes voor te bereiden.",
    ),
    "vat_return.area": ("Area", "Gebied"),
    "vat_return.period": ("Period", "Periode"),
    "vat_return.show": ("Show", "Tonen"),
    "vat_return.incomplete": ("incomplete", "onvolledig"),
    "vat_return.complete": ("complete", "volledig"),
    "vat_return.csv": ("CSV", "CSV"),
    "vat_return.covers": (
        "Covers {areas}. Invoices and receipts count in the period of their date.",
        "Omvat {areas}. Facturen en bonnen tellen mee in de periode van hun datum.",
    ),
    "vat_return.why": ("Why", "Waarom"),
    "vat_return.box_covers": ("{code} covers {label}.", "{code} omvat {label}."),
    "vat_return.exact": ("Exact: {amounts}.", "Precies: {amounts}."),
    "vat_return.rounding": ("{line}, in your favour.", "{line}, in jouw voordeel."),
    "vat_return.sum_5a": (
        "The sum of the whole-euro VAT of 1a to 4b.",
        "De som van de btw in hele euro's van 1a tot en met 4b.",
    ),
    "vat_return.attention": ("Needs attention", "Aandacht nodig"),
    "vat_return.attention_hint": (
        "These invoices and receipts are not counted until they are fixed.",
        "Deze facturen en bonnen tellen niet mee tot ze zijn verbeterd.",
    ),
    "vat_return.unlinked": (
        "Payments without an invoice or receipt",
        "Betalingen zonder factuur of bon",
    ),
    "vat_return.match_it": ("match it", "koppel hem"),
    "vat_return.unlinked_hint": (
        "Bank transactions of the period that pay no invoice or receipt. Bank costs and private payments have no document; for the others, file the invoice or {link}.",
        "Banktransacties van de periode die geen factuur of bon betalen. Bankkosten en privébetalingen hebben geen document; archiveer voor de rest de factuur of {link}.",
    ),
    "vat_return.no_unlinked": (
        "Every bank transaction of the period pays an invoice or receipt.",
        "Elke banktransactie van de periode betaalt een factuur of bon.",
    ),
    "vat_return.entries": ("Entries for {period}", "Invoer voor {period}"),
    "vat_return.private_use": ("Private use (1d), net", "Privégebruik (1d), netto"),
    "vat_return.vat": ("VAT", "Btw"),
    "vat_return.kor": (
        "Small business scheme reduction (5d)",
        "Vermindering kleineondernemersregeling (5d)",
    ),
    "vat_return.kor_hint": (
        "autodo doesn't work out whether the small business scheme applies; a reduction is capped at 5c. The latest entry counts.",
        "autodo zoekt niet uit of de kleineondernemersregeling geldt; een vermindering is ten hoogste 5c. De laatste invoer telt.",
    ),
    "vat_return.files_per": ("{area} files per", "{area} doet aangifte per"),
    "vat_return.length.month": ("month", "maand"),
    "vat_return.length.quarter": ("quarter", "kwartaal"),
    "vat_return.length.year": ("year", "jaar"),
    # ── _vat_document.html ──
    "vat_document.title": ("VAT", "Btw"),
    "vat_document.counts_in": (
        "Counts in the return for {period}",
        "Telt mee in de aangifte over {period}",
    ),
    "vat_document.no_date": (
        "Give the document a date to count it in a return.",
        "Geef het document een datum om het in een aangifte mee te tellen.",
    ),
    "vat_document.needs_review": ("needs review", "nakijken"),
    "vat_document.a_sale": ("A sale", "Een verkoop"),
    "vat_document.a_purchase": ("A purchase", "Een inkoop"),
    "vat_document.no_lines": ("No VAT lines yet.", "Nog geen btw-regels."),
    "vat_document.direction": ("Sale or purchase", "Verkoop of inkoop"),
    "vat_document.sale": ("Sale", "Verkoop"),
    "vat_document.purchase": ("Purchase", "Inkoop"),
    "vat_document.rate": ("Rate", "Tarief"),
    "vat_document.kind": ("Kind", "Soort"),
    "vat_document.net": ("Net", "Netto"),
    "vat_document.vat": ("VAT", "Btw"),
    "vat_document.hint": (
        "One row per rate and kind; leave the net empty to skip a row. Reverse-charged, EU and outside-EU lines carry no VAT on the document.",
        "Eén regel per tarief en soort; laat netto leeg om een regel over te slaan. Verlegde, EU- en buiten-EU-regels hebben geen btw op het document.",
    ),
    "vat_document.save": ("Save VAT lines", "Btw-regels opslaan"),
    "vat_document.kind.domestic": ("domestic", "binnenland"),
    "vat_document.kind.reverse_charge": ("reverse charge", "verlegd"),
    "vat_document.kind.eu": ("EU", "EU"),
    "vat_document.kind.outside_eu": ("outside EU", "buiten de EU"),
    # ── ledger.html ──
    "ledger.title": ("Ledger", "Grootboek"),
    "ledger.add_files": ("Add files", "Bestanden toevoegen"),
    "ledger.intro": (
        "Bank accounts and their transactions, from the statement files your bank lets you download (CAMT.053 or MT940). Use one format per account: the same payment in both formats is imported twice. Statements attached to mail or added to the file inbox are imported too.",
        "Bankrekeningen en hun transacties, uit de afschriftbestanden die je bij je bank kunt downloaden (CAMT.053 of MT940). Gebruik één formaat per rekening: dezelfde betaling in beide formaten wordt twee keer geïmporteerd. Afschriften in de bijlage van mail of in de bestandeninbox worden ook geïmporteerd.",
    ),
    "ledger.import_title": ("Import a statement", "Afschrift importeren"),
    "ledger.statement_file": (
        "Statement file (CAMT.053 or MT940)",
        "Afschriftbestand (CAMT.053 of MT940)",
    ),
    "ledger.new_account_area": ("Area for a new account", "Gebied voor een nieuwe rekening"),
    "ledger.choose_area": ("Choose an area", "Kies een gebied"),
    "ledger.import": ("Import", "Importeren"),
    "ledger.review_matches": ("review matches", "koppelingen bekijken"),
    "ledger.vat_returns": ("VAT returns", "btw-aangiftes"),
    "ledger.import_hint": (
        "An account the ledger already knows keeps its area. Entries already imported are skipped. Imported transactions are matched to open invoices and receipts: {matches}. An area that enables the vat module gets its {returns} prepared here.",
        "Een rekening die het grootboek al kent, houdt zijn gebied. Al geïmporteerde boekingen worden overgeslagen. Geïmporteerde transacties worden gekoppeld aan open facturen en bonnen: {matches}. Een gebied dat de btw-module aanzet, krijgt hier zijn {returns} voorbereid.",
    ),
    "ledger.imported": (
        "{new} new, {known} already known · into {into}",
        "{new} nieuw, {known} al bekend · in {into}",
    ),
    "ledger.new_account": (" · new account", " · nieuwe rekening"),
    "ledger.balance_on": ("{balance} on {on}", "{balance} op {on}"),
    "ledger.no_balance": ("no balance yet", "nog geen saldo"),
    "ledger.transactions.one": ("{n} transaction", "{n} transactie"),
    "ledger.transactions.other": ("{n} transactions", "{n} transacties"),
    "ledger.nothing": (
        "No bank accounts yet. Import a statement file to start.",
        "Nog geen bankrekeningen. Importeer een afschriftbestand om te beginnen.",
    ),
    "ledger.confirm": ("Confirm", "Bevestigen"),
    "ledger.dismiss": ("Dismiss", "Negeren"),
    # ── ledger_pages.py ──
    "ledger.choose_area_message": (
        "Choose an area for the statement.",
        "Kies een gebied voor het afschrift.",
    ),
    "ledger.choose_document": ("Choose a document.", "Kies een document."),
    "ledger.linked": ("Linked.", "Gekoppeld."),
    "reconcile.none_found": ("No new matches found.", "Geen nieuwe koppelingen gevonden."),
    "reconcile.found.one": ("Found {n} new match.", "{n} nieuwe koppeling gevonden."),
    "reconcile.found.other": ("Found {n} new matches.", "{n} nieuwe koppelingen gevonden."),
    # ── ledger_account.html ──
    "ledger_account.balance": ("Balance {balance} on {on}", "Saldo {balance} op {on}"),
    "ledger_account.no_balance": ("No balance yet", "Nog geen saldo"),
    "ledger_account.from": ("From", "Van"),
    "ledger_account.to": ("To", "Tot"),
    "ledger_account.text": ("Text", "Tekst"),
    "ledger_account.show": ("Show", "Tonen"),
    "ledger_account.nothing": ("No transactions here.", "Geen transacties hier."),
    # ── ledger_transaction.html ──
    "ledger_transaction.account": ("Account", "Rekening"),
    "ledger_transaction.amount_on": ("{amount} on {on}", "{amount} op {on}"),
    "ledger_transaction.value_date": (" (value date {on})", " (valutadatum {on})"),
    "ledger_transaction.to": ("To {name}", "Aan {name}"),
    "ledger_transaction.from": ("From {name}", "Van {name}"),
    "ledger_transaction.pays": ("Pays", "Betaalt"),
    "ledger_transaction.matched_automatically": (
        " · matched automatically",
        " · automatisch gekoppeld",
    ),
    "ledger_transaction.linked_by": (" · linked by {user}", " · gekoppeld door {user}"),
    "ledger_transaction.not_linked": (
        "Not linked to an invoice or receipt.",
        "Niet gekoppeld aan een factuur of bon.",
    ),
    "ledger_transaction.proposed": ("Proposed matches", "Voorgestelde koppelingen"),
    "ledger_transaction.link_label": (
        "Link to an invoice or receipt",
        "Koppelen aan een factuur of bon",
    ),
    "ledger_transaction.choose_document": ("Choose a document", "Kies een document"),
    "ledger_transaction.link": ("Link", "Koppelen"),
    "ledger_transaction.source": ("Where it came from", "Waar het vandaan komt"),
    "ledger_transaction.file": ("File", "Bestand"),
    "ledger_transaction.statement": ("Statement", "Afschrift"),
    "ledger_transaction.entry": ("Entry", "Boeking"),
    "ledger_transaction.imported": ("Imported", "Geïmporteerd"),
    "ledger_transaction.by": ("By", "Door"),
    "ledger_transaction.read_by": ("Read by", "Gelezen door"),
    "ledger_transaction.from_mail": ("From mail", "Uit mail"),
    "ledger_transaction.from_inbox": ("From the file inbox", "Uit de bestandeninbox"),
    "ledger_transaction.no_subject": ("(no subject)", "(geen onderwerp)"),
    "ledger_transaction.removed": ("removed", "verwijderd"),
    "ledger_transaction.bank_reference": ("Bank reference", "Bankreferentie"),
    # ── reconcile.html ──
    "reconcile.title": ("Match payments", "Betalingen koppelen"),
    "reconcile.intro": (
        "Bank transactions matched to the invoices and receipts they pay, by exact amount. A match that is the only one on both sides, with the same name, is confirmed on its own; confirm or dismiss the others here. Dismissed matches are not proposed again.",
        "Banktransacties gekoppeld aan de facturen en bonnen die ze betalen, op exact bedrag. Een koppeling die aan beide kanten de enige is, met dezelfde naam, wordt vanzelf bevestigd; bevestig of negeer de andere hier. Genegeerde koppelingen worden niet opnieuw voorgesteld.",
    ),
    "reconcile.area": ("Area", "Gebied"),
    "reconcile.show": ("Show", "Tonen"),
    "reconcile.proposed_in": ("Proposed matches in {area}", "Voorgestelde koppelingen in {area}"),
    "reconcile.find": ("Find matches", "Koppelingen zoeken"),
    "reconcile.pays": ("{payer} pays {document}", "{payer} betaalt {document}"),
    "reconcile.amount_on": ("{amount} on {on}", "{amount} op {on}"),
    "reconcile.of": (" of {name}", " van {name}"),
    "reconcile.dated": (" dated {on}", " gedateerd {on}"),
    "reconcile.no_proposals": ("No proposed matches.", "Geen voorgestelde koppelingen."),
    "reconcile.unpaid": ("Open invoices and receipts", "Open facturen en bonnen"),
    "reconcile.all_paid": (
        "Every invoice and receipt with an amount is paid.",
        "Elke factuur en bon met een bedrag is betaald.",
    ),
    # ── documents.html ──
    "documents.title": ("Documents", "Documenten"),
    "documents.add_files": ("Add files", "Bestanden toevoegen"),
    "documents.intro": (
        "Invoices, contracts, letters and other documents the assistant filed from mail and the file inbox, in folders per area, with the fields it found.",
        "Facturen, contracten, brieven en andere documenten die de assistent uit mail en de bestandeninbox heeft gearchiveerd, in mappen per gebied, met de velden die hij vond.",
    ),
    "documents.area": ("Area", "Gebied"),
    "documents.all_areas": ("All areas", "Alle gebieden"),
    "documents.type": ("Type", "Soort"),
    "documents.all_types": ("All types", "Alle soorten"),
    "documents.finance_candidate": ("finance candidate", "financieel"),
    "documents.open_not_paid": ("open (not paid)", "open (niet betaald)"),
    "documents.superseded_label": ("Superseded", "Vervangen"),
    "documents.hide_superseded": ("Hide superseded", "Vervangen verbergen"),
    "documents.show_superseded": ("Show superseded", "Vervangen tonen"),
    "documents.show": ("Show", "Tonen"),
    "documents.folders_of": ("Folders of {area}", "Mappen van {area}"),
    "documents.unsorted": ("Unsorted", "Ongesorteerd"),
    "documents.folder_count.one": ("{count} document", "{count} document"),
    "documents.folder_count.other": ("{count} documents", "{count} documenten"),
    "documents.subject": ("subject", "onderwerp"),
    "documents.change": ("Change", "Wijzigen"),
    "documents.name": ("Name", "Naam"),
    "documents.rename": ("Rename", "Hernoemen"),
    "documents.inside": ("Inside", "Binnen"),
    "documents.top_level": ("(top level)", "(bovenste niveau)"),
    "documents.move": ("Move", "Verplaatsen"),
    "documents.new_folder": ("New folder", "Nieuwe map"),
    "documents.create": ("Create", "Maken"),
    "documents.kept_until": ("kept until {on}", "bewaard tot {on}"),
    "documents.superseded": ("superseded", "vervangen"),
    "documents.needs_review": ("needs review", "nakijken"),
    "documents.nothing": (
        "No documents here yet. Documents from mail are filed after the next mail check.",
        "Nog geen documenten hier. Documenten uit mail worden gearchiveerd na de volgende mailcontrole.",
    ),
    "documents.type.invoice": ("invoice", "factuur"),
    "documents.type.receipt": ("receipt", "bon"),
    "documents.type.contract": ("contract", "contract"),
    "documents.type.statement": ("statement", "afschrift"),
    "documents.type.policy": ("policy", "polis"),
    "documents.type.letter": ("letter", "brief"),
    "documents.type.other": ("other", "overig"),
    "documents.payment.open": ("open", "open"),
    "documents.payment.partly_paid": ("partly paid", "deels betaald"),
    "documents.payment.paid": ("paid", "betaald"),
    # ── document.html ──
    "document.fields_by": ("Fields found by {model}.", "Velden gevonden door {model}."),
    "document.with_ocr": ("With OCR text", "Met OCR-tekst"),
    "document.business_record": (
        "Business record, kept until {on}",
        "Zakelijk archiefstuk, bewaard tot {on}",
    ),
    "document.no_transaction": (
        ": no bank transaction is linked yet.",
        ": er is nog geen banktransactie gekoppeld.",
    ),
    "document.match_payments": ("Match payments", "Betalingen koppelen"),
    "document.paid_by": (
        "Paid by {payer}, {currency} {amount} on {on}",
        "Betaald door {payer}, {currency} {amount} op {on}",
    ),
    "document.superseded_by": ("Superseded by {link}", "Vervangen door {link}"),
    "document.supersedes_link": ("Supersedes {link}", "Vervangt {link}"),
    "document.title_label": ("Title", "Titel"),
    "document.date": ("Date", "Datum"),
    "document.from": ("From", "Van"),
    "document.amount": ("Amount", "Bedrag"),
    "document.currency": ("Currency", "Valuta"),
    "document.ends": ("Ends (contracts)", "Einde (contracten)"),
    "document.folder": ("Folder", "Map"),
    "document.supersedes": ("Supersedes", "Vervangt"),
    "document.nothing": ("(nothing)", "(niets)"),
    "document.records_stay": (
        "Business records stay until {on}.",
        "Zakelijke archiefstukken blijven tot {on}.",
    ),
    "document.undo_hint": (
        "You can undo this from the action log.",
        "Je kunt dit ongedaan maken vanuit het actielogboek.",
    ),
    "document.source": ("Where it came from", "Waar het vandaan komt"),
    "document.filed_from": ("Filed from", "Gearchiveerd uit"),
    "document.no_subject": ("(no subject)", "(geen onderwerp)"),
    "document.removed": ("removed", "verwijderd"),
    "document.from_inbox": ("(file inbox)", "(bestandeninbox)"),
    "document.filed": ("Filed", "Gearchiveerd"),
    "document.size": ("Size", "Grootte"),
    "document.bytes": ("{n} bytes", "{n} bytes"),
    # ── followup_pages.py ──
    "document.vat_saved": ("VAT lines saved.", "Btw-regels opgeslagen."),
    "document.moved": ("Moved.", "Verplaatst."),
    "todos.choose_area": ("Choose an area.", "Kies een gebied."),
    "todo.marked_done": ("Marked done.", "Gemarkeerd als gedaan."),
    "todo.reopened": ("Reopened.", "Heropend."),
    "todo.dismissed": ("Dismissed.", "Genegeerd."),
    # ── todos.html ──
    "todos.title": ("Todos", "Taken"),
    "todos.intro": (
        "What needs doing. The assistant adds todos from mail that asks for something; you can add your own.",
        "Wat er moet gebeuren. De assistent maakt taken van mail die ergens om vraagt; je kunt ook zelf taken toevoegen.",
    ),
    "todos.add_title": ("Add a todo", "Taak toevoegen"),
    "todos.title_label": ("Title", "Titel"),
    "todos.due_optional": ("Due (optional)", "Uiterlijk (optioneel)"),
    "todos.area": ("Area", "Gebied"),
    "todos.reminder_repeat": ("Reminder and repeat", "Herinnering en herhaling"),
    "todos.all_areas": ("All areas", "Alle gebieden"),
    "todos.show": ("Show", "Tonen"),
    "todos.deadlines": ("Deadlines", "Deadlines"),
    "todos.download_calendar": ("Download calendar", "Agenda downloaden"),
    "todos.due": ("due {on}", "uiterlijk {on}"),
    "todos.no_due": ("no due date", "geen datum"),
    "todos.repeats": ("repeats", "herhaalt"),
    "todos.overdue": ("Overdue", "Te laat"),
    "todos.from_source": ("from {source}", "van {source}"),
    "todos.done": ("Done", "Gedaan"),
    "todos.nothing": ("Nothing to do.", "Niets te doen."),
    "todos.closed": ("Done and dismissed ({n})", "Gedaan en genegeerd ({n})"),
    "todos.state.open": ("open", "open"),
    "todos.state.done": ("done", "gedaan"),
    "todos.state.dismissed": ("dismissed", "genegeerd"),
    # ── todo.html ──
    "todo.reminds.one": (
        "Reminds you {n} day ahead, on {on}.",
        "Herinnert je {n} dag van tevoren, op {on}.",
    ),
    "todo.reminds.other": (
        "Reminds you {n} days ahead, on {on}.",
        "Herinnert je {n} dagen van tevoren, op {on}.",
    ),
    "todo.notes": ("Notes", "Notities"),
    "todo.mark_done": ("Mark done", "Markeren als gedaan"),
    "todo.dismiss": ("Dismiss", "Negeren"),
    "todo.dismiss_why": ("Why (optional)", "Waarom (optioneel)"),
    "todo.dismiss_reason.none": ("No reason", "Geen reden"),
    "todo.dismiss_reason.not_wanted": ("Not something to do", "Niets om te doen"),
    "todo.dismiss_reason.handled": ("Already handled", "Al geregeld"),
    "todo.dismiss_reason.duplicate": ("Duplicate", "Dubbel"),
    "todo.dismiss_reason.wrong": ("Wrong details", "Verkeerde gegevens"),
    "todo.fewer_like_this": ("Make fewer todos like this", "Minder taken zoals deze maken"),
    "todo.reopen": ("Reopen", "Heropenen"),
    "todo.follows_up": ("Follows up", "Volgt op"),
    "todo.no_subject": ("(no subject)", "(geen onderwerp)"),
    # ── _todo_timing.html ──
    "todo_timing.remind": ("Remind me (days before)", "Herinner me (dagen vooraf)"),
    "todo_timing.repeat": ("Repeat", "Herhalen"),
    "todo_timing.no_repeat": ("Does not repeat", "Herhaalt niet"),
    "todo_timing.days": ("Every … days", "Elke … dagen"),
    "todo_timing.weeks": ("Every … weeks", "Elke … weken"),
    "todo_timing.months": ("Every … months", "Elke … maanden"),
    "todo_timing.years": ("Every … years", "Elke … jaar"),
    "todo_timing.every": ("Every", "Elke"),
    # ── deadlines.html ──
    "deadlines.title": ("Deadlines", "Deadlines"),
    "deadlines.intro": (
        "Dates the assistant keeps an eye on, such as when a contract ends or a document expires. When a date comes up, it gets a todo.",
        "Datums die de assistent in de gaten houdt, zoals wanneer een contract afloopt of een document verloopt. Als een datum dichtbij komt, krijgt hij een taak.",
    ),
    "deadlines.area": ("Area", "Gebied"),
    "deadlines.all_areas": ("All areas", "Alle gebieden"),
    "deadlines.descendants": ("With the areas inside it", "Met de gebieden erbinnen"),
    "deadlines.show": ("Show", "Tonen"),
    "deadlines.overdue": ("Overdue", "Te laat"),
    "deadlines.coming_up": ("Coming up", "Komt eraan"),
    "deadlines.later": ("later", "later"),
    "deadlines.nothing": (
        "No deadlines. Dates such as a contract's end date show up here.",
        "Geen deadlines. Datums zoals de einddatum van een contract verschijnen hier.",
    ),
    # ── mail.html ──
    "mail.title": ("Mail", "Mail"),
    "mail.no_mailbox": ("No mailbox is connected", "Er is geen mailbox gekoppeld"),
    "mail.no_mailbox_hint": (
        "Connect a mailbox and new mail shows up here, sorted into noise, FYI, action and documents. Nothing changes in your mailbox unless you turn tidying on.",
        "Koppel een mailbox en nieuwe mail verschijnt hier, gesorteerd in ruis, ter info, actie en documenten. Er verandert niets in je mailbox, tenzij je opruimen aanzet.",
    ),
    "mail.connect": ("Connect a mailbox", "Mailbox koppelen"),
    "mail.handling": ("How the assistant handles your mail", "Hoe de assistent met je mail omgaat"),
    "mail.in_area": ("In {area}", "In {area}"),
    "mail.may_do": ("What it may do with mail", "Wat hij met mail mag doen"),
    "mail.tidy_on": (
        "Tidying is on: it may mark, label and move mail in this mailbox.",
        "Opruimen staat aan: hij mag mail in deze mailbox markeren, labelen en verplaatsen.",
    ),
    "mail.tidy_off": (
        "Tidying is off for {name}: nothing changes in this mailbox.",
        "Opruimen staat uit voor {name}: er verandert niets in deze mailbox.",
    ),
    "mail.tidying": ("Tidying", "Opruimen"),
    "mail.filter": ("Filter", "Filter"),
    "mail.filter_on": ("on", "aan"),
    "mail.area": ("Area", "Gebied"),
    "mail.all_areas": ("All areas", "Alle gebieden"),
    "mail.mailbox": ("Mailbox", "Mailbox"),
    "mail.all_mailboxes": ("All mailboxes", "Alle mailboxen"),
    "mail.category": ("Category", "Categorie"),
    "mail.all_categories": ("All categories", "Alle categorieën"),
    "mail.needs_review": ("needs review", "nakijken"),
    "mail.show": ("Show", "Tonen"),
    "mail.check_title": (
        "Check every mailbox for new mail now",
        "Nu elke mailbox op nieuwe mail controleren",
    ),
    "mail.check": ("Check for new mail", "Nieuwe mail ophalen"),
    "mail.no_subject": ("(no subject)", "(geen onderwerp)"),
    "mail.removed": ("removed", "verwijderd"),
    "mail.backfill": ("backfill", "eerdere mail"),
    "mail.nothing": (
        "No mail here yet. New mail shows up after the next check.",
        "Nog geen mail hier. Nieuwe mail verschijnt na de volgende controle.",
    ),
    "mail.pages": ("Pages", "Pagina's"),
    "mail.newer": ("Newer", "Nieuwer"),
    "mail.older": ("Older", "Ouder"),
    "mail.page_of": (
        "Page {page} of {pages} · {total} mails",
        "Pagina {page} van {pages} · {total} mails",
    ),
    # ── mail_pages.py ──
    "mail.checking": (
        "Checking for new mail. Reload the page in a moment to see what arrived.",
        "Nieuwe mail wordt opgehaald. Laad de pagina zo opnieuw om te zien wat er binnenkwam.",
    ),
    "mail.category.noise": ("noise", "ruis"),
    "mail.category.fyi": ("fyi", "ter info"),
    "mail.category.action": ("action", "actie"),
    "mail.category.document": ("document", "document"),
    "mail_notice.hint.login": (
        "Check the user name and password. For Proton Bridge, use the password Bridge shows.",
        "Controleer de gebruikersnaam en het wachtwoord. Gebruik voor Proton Bridge het wachtwoord dat Bridge toont.",
    ),
    "mail_notice.hint.not_reachable": (
        "The mail server isn't answering. If it's a mail bridge on this computer, such as Proton Bridge, check that it is running and logged in.",
        "De mailserver antwoordt niet. Als het een mailbridge op deze computer is, zoals Proton Bridge, controleer dan of die draait en is ingelogd.",
    ),
    "mail_notice.hint.certificate": (
        "Compare the fingerprint with the one your server or bridge shows, then trust it.",
        "Vergelijk de vingerafdruk met die je server of bridge toont, en vertrouw hem daarna.",
    ),
    "mail_notice.added": (
        "Added {name}. Use Test to check that it answers. Only mail that arrives from now on is fetched, unless you import older mail.",
        "{name} toegevoegd. Gebruik Testen om te controleren of hij antwoordt. Alleen mail die vanaf nu binnenkomt wordt opgehaald, tenzij je oudere mail importeert.",
    ),
    "mail_notice.interval_set": (
        "Mail is checked every {n} minutes.",
        "Mail wordt elke {n} minuten gecontroleerd.",
    ),
    "mail_notice.tidy_on": ("Tidying is on for {name}.", "Opruimen staat aan voor {name}."),
    "mail_notice.tidy_off": ("Tidying is off for {name}.", "Opruimen staat uit voor {name}."),
    "mail_notice.trusted": (
        "{name} now trusts this certificate. Test it again.",
        "{name} vertrouwt dit certificaat nu. Test opnieuw.",
    ),
    "mail_notice.remove_title": ("Remove {name}?", "{name} verwijderen?"),
    "mail_notice.remove_body": (
        "New mail is no longer fetched from it. Mail imported so far stays.",
        "Er wordt geen nieuwe mail meer uit opgehaald. Mail die al is geïmporteerd blijft.",
    ),
    "mail_notice.remove_button": ("Remove mailbox", "Mailbox verwijderen"),
    "mail_notice.removed": (
        "Removed {name}. Its mail stays.",
        "{name} verwijderd. De mail blijft.",
    ),
    "mail_notice.messages.one": ("{n} message, {size}", "{n} bericht, {size}"),
    "mail_notice.messages.other": ("{n} messages, {size}", "{n} berichten, {size}"),
    "mail_notice.backfill": (
        "{name}: {what} from the last {n} days will be imported by the next mail check.",
        "{name}: {what} van de afgelopen {n} dagen wordt geïmporteerd bij de volgende mailcontrole.",
    ),
    "mail_notice.backfill_tidied": (
        "{name}: {what} from the last {n} days will be imported and tidied by the next mail check.",
        "{name}: {what} van de afgelopen {n} dagen wordt geïmporteerd en opgeruimd bij de volgende mailcontrole.",
    ),
    "mail_item.category_set": ("The category is now {category}.", "De categorie is nu {category}."),
    "mail_item.approved_all": ("Approved {n} proposals.", "{n} voorstellen goedgekeurd."),
    "mail_item.rejected_all": ("Rejected {n} proposals.", "{n} voorstellen afgewezen."),
    # ── mail_item.html ──
    "mail_item.from": ("From", "Van"),
    "mail_item.to": ("To", "Aan"),
    "mail_item.cc": ("Cc", "Cc"),
    "mail_item.date": ("Date", "Datum"),
    "mail_item.area": ("Area", "Gebied"),
    "mail_item.triage": ("Triage", "Sortering"),
    "mail_item.sorted_by": ("Sorted by {model}", "Gesorteerd door {model}"),
    "mail_item.confidence": (", confidence {value}", ", zekerheid {value}"),
    "mail_item.not_sorted": (
        "Not sorted yet. It will be sorted by the next mail check.",
        "Nog niet gesorteerd. Dat gebeurt bij de volgende mailcontrole.",
    ),
    "mail_item.no_todo": ("No todo: {reason}", "Geen taak: {reason}"),
    "mail_item.inbox_only": (
        "Only mail in the inbox is sorted.",
        "Alleen mail in de inbox wordt gesorteerd.",
    ),
    "mail_item.set_category": ("Set category", "Categorie instellen"),
    "mail_item.waiting": ("Waiting for your approval", "Wacht op jouw goedkeuring"),
    "mail_item.approve_all": ("Approve all", "Alles goedkeuren"),
    "mail_item.reject_all": ("Reject all", "Alles afwijzen"),
    "mail_item.in_mailbox": ("In your mailbox", "In je mailbox"),
    "mail_item.followups": ("Follow-ups", "Vervolgstappen"),
    "mail_item.filed_as": ("filed as {type}", "gearchiveerd als {type}"),
    "mail_item.attachments": ("Attachments", "Bijlagen"),
    "mail_item.source": ("Where it came from", "Waar het vandaan komt"),
    "mail_item.mailbox": ("Mailbox", "Mailbox"),
    "mail_item.removed": (" (removed)", " (verwijderd)"),
    "mail_item.location": ("Location", "Locatie"),
    "mail_item.batch": ("Import batch", "Importbatch"),
    "mail_item.adapter": ("Adapter", "Adapter"),
    "mail_item.message_id": ("Message-ID", "Message-ID"),
    "mail_item.stable_id": ("Stable id", "Vaste id"),
    "mail_item.size": ("Size", "Grootte"),
    "mail_item.imported_backfill": (", imported as backfill", ", geïmporteerd als eerdere mail"),
    "mail_item.location_value": (
        "{mailbox}, UIDVALIDITY {uidvalidity}, UID {uid}",
        "{mailbox}, UIDVALIDITY {uidvalidity}, UID {uid}",
    ),
    # ── inbox.html, inbox_pages.py (file inbox, merged from main) ──
    "inbox.title": ("File inbox", "Bestandeninbox"),
    "inbox.documents": ("Documents", "Documenten"),
    "inbox.intro": (
        "Letters, scans, contracts, receipts and bank statements that don't come by mail. Add them here or drop them in the inbox folder in your cloud storage. Statements go to the ledger; everything else is filed with your documents.",
        "Brieven, scans, contracten, bonnen en bankafschriften die niet per mail komen. Voeg ze hier toe of zet ze in de inboxmap in je cloudopslag. Afschriften gaan naar het grootboek; al het andere wordt bij je documenten gearchiveerd.",
    ),
    "inbox.add_files": ("Add files", "Bestanden toevoegen"),
    "inbox.files_label": ("Files (up to 50 MB each)", "Bestanden (tot 50 MB per stuk)"),
    "inbox.area": ("Area", "Gebied"),
    "inbox.detect": ("Detect automatically", "Automatisch bepalen"),
    "inbox.detect_hint": (
        "With {detect}, the assistant reads the start of each file and picks the area whose description fits best. When it is unsure, the file goes to the default area below and is marked for review.",
        "Met {detect} leest de assistent het begin van elk bestand en kiest het gebied waarvan de beschrijving het best past. Twijfelt hij, dan gaat het bestand naar het standaardgebied hieronder en wordt het gemarkeerd om na te kijken.",
    ),
    "inbox.folder": ("Inbox folder", "Inboxmap"),
    "inbox.ready": ("Ready", "Klaar"),
    "inbox.folder_ready": (
        "Put files in {folder}. autodo picks them up every 15 minutes and then moves each one to {archive}. Nothing there is ever deleted.",
        "Zet bestanden in {folder}. autodo haalt ze elke 15 minuten op en verplaatst ze daarna naar {archive}. Daar wordt nooit iets verwijderd.",
    ),
    "inbox.no_folder": ("No folder", "Geen map"),
    "inbox.use_form": (
        "Use the form above to add files.",
        "Gebruik het formulier hierboven om bestanden toe te voegen.",
    ),
    "inbox.default_area": ("Default area", "Standaardgebied"),
    "inbox.choose_area": ("Choose an area", "Kies een gebied"),
    "inbox.default_hint": (
        "Files from the folder start here, and so do uploads the assistant can't place.",
        "Bestanden uit de map komen hier eerst, net als uploads die de assistent niet kan plaatsen.",
    ),
    "inbox.not_read_yet": (
        "The folder is not read until you choose one.",
        "De map wordt pas gelezen als je er een kiest.",
    ),
    "inbox.came_in": ("What came in", "Wat er binnenkwam"),
    "inbox.uploaded_by": ("uploaded by {name}", "geüpload door {name}"),
    "inbox.from_folder": ("from the inbox folder ({path})", "uit de inboxmap ({path})"),
    "inbox.empty_title": ("Nothing in the inbox yet", "Nog niets in de inbox"),
    "inbox.empty_body": (
        "Add a file above, or drop one in the inbox folder.",
        "Voeg hierboven een bestand toe, of zet er een in de inboxmap.",
    ),
    "inbox.state.waiting": ("waiting", "wacht"),
    "inbox.state.filed": ("filed", "gearchiveerd"),
    "inbox.state.imported": ("imported", "geïmporteerd"),
    "inbox.state.needs_review": ("needs review", "nakijken"),
    "inbox.state.failed": ("failed", "mislukt"),
    "inbox.state.duplicate": ("duplicate", "dubbel"),
    "inbox.outcome.earlier": ("the earlier file", "het eerdere bestand"),
    "inbox.outcome.account": ("the account", "de rekening"),
    "inbox.choose_files": (
        "Choose one or more files to add.",
        "Kies een of meer bestanden om toe te voegen.",
    ),
    "inbox.choose_default": ("Choose a default area.", "Kies een standaardgebied."),
    "inbox.received.one": ("{n} file was received.", "{n} bestand is ontvangen."),
    "inbox.received.other": ("{n} files were received.", "{n} bestanden zijn ontvangen."),
    "inbox.not_added": ("{name} was not added: {why}.", "{name} is niet toegevoegd: {why}."),
    "welcome_updates.inbox_title": ("Cloud storage is connected", "Cloudopslag is gekoppeld"),
    "welcome_updates.inbox_body": (
        "Files you put in {folder} go to the file inbox: autodo files them with your documents, or imports them into the ledger when they are bank statements.",
        "Bestanden die je in {folder} zet, gaan naar de bestandeninbox: autodo archiveert ze bij je documenten, of importeert ze in het grootboek als het bankafschriften zijn.",
    ),
    # ── refusals: inbox.py ──
    "msg.tuning.not_tunable": ("{workload} can't be tuned", "{workload} kan niet worden afgesteld"),
    "msg.tuning.no_slider": ("{value} has no slider", "{value} heeft geen schuif"),
    "msg.tuning.no_stop": ("there is no stop {stop}", "er is geen stand {stop}"),
    "msg.tuning.no_example": ("there is no such example", "dat voorbeeld bestaat niet"),
    "msg.tuning.no_items": (
        "{workload} has no items to tune with",
        "{workload} heeft geen items om mee af te stellen",
    ),
    "msg.tuning.nothing_to_approve": (
        "this item has no value to approve",
        "dit item heeft geen waarde om goed te keuren",
    ),
    "msg.tuning.not_a_value": (
        "{value} is not a value of {workload}",
        "{value} is geen waarde van {workload}",
    ),
    "msg.tuning.no_setting": (
        "{workload} has no setting {key}",
        "{workload} heeft geen instelling {key}",
    ),
    "msg.tuning.no_option": ("{name} has no option {option}", "{name} heeft geen optie {option}"),
    "msg.tuning.not_a_choice": (
        "{value} is not a choice for {workload}",
        "{value} is geen keuze voor {workload}",
    ),
    "msg.todos.no_reason": ("there is no reason {reason}", "er is geen reden {reason}"),
    "msg.tuning.preview_size": (
        "a preview covers {sizes} items",
        "een voorbeeld beslaat {sizes} items",
    ),
    "msg.inbox.no_default": (
        "choose a default area on the File inbox page first",
        "kies eerst een standaardgebied op de pagina Bestandeninbox",
    ),
    "msg.inbox.no_folder": (
        "the connected cloud storage has no inbox folder",
        "de gekoppelde cloudopslag heeft geen inboxmap",
    ),
    "msg.inbox.no_folder_google": (
        "the connected cloud storage has no inbox folder: Google Drive shows autodo only the files it created, so add files with the upload form",
        "de gekoppelde cloudopslag heeft geen inboxmap: Google Drive laat autodo alleen de bestanden zien die het zelf maakte, dus voeg bestanden toe met het uploadformulier",
    ),
    "msg.inbox.not_connected": (
        "no cloud storage with an inbox folder is connected",
        "er is geen cloudopslag met een inboxmap gekoppeld",
    ),
    "msg.inbox.too_large": (
        "it is larger than the 50 MB limit",
        "het is groter dan de limiet van 50 MB",
    ),
    "msg.inbox.detect_needs_default": (
        "to detect its area, choose a default area on the File inbox page first",
        "om het gebied te bepalen, kies eerst een standaardgebied op de pagina Bestandeninbox",
    ),
    "msg.inbox.not_recorded": ("{name} could not be recorded", "{name} kon niet worden vastgelegd"),
    "msg.inbox.gone": (
        "{path} is no longer in the inbox folder",
        "{path} staat niet meer in de inboxmap",
    ),
    # ══ refusals from core (msg.*), shown in Dutch through i18n.message() ───────
    # ── refusals: assistant_pages.py ──
    "msg.assistant_pages.inputs_not_json": (
        "the inputs are not valid JSON",
        "de invoer is geen geldige JSON",
    ),
    "msg.assistant_pages.inputs_object": (
        "the inputs are a JSON object",
        "de invoer moet een JSON-object zijn",
    ),
    # ── refusals: archive.py ──
    "msg.archive.no_folder": ("there is no such folder", "deze map bestaat niet"),
    "msg.archive.subject_folder_name": (
        "a subject's folder shows the subject's name",
        "de map van een onderwerp toont de naam van het onderwerp",
    ),
    "msg.archive.no_item_to_file": (
        "there is no such item to file from",
        "dit item om uit te archiveren bestaat niet",
    ),
    "msg.archive.no_document": ("there is no such document", "dit document bestaat niet"),
    "msg.archive.business_record": (
        "“{title}” is a business record, kept until {until}",
        "“{title}” is een bedrijfsadministratiestuk en wordt bewaard tot {until}",
    ),
    "msg.archive.same_area": (
        "choose another document of the same area",
        "kies een ander document uit hetzelfde gebied",
    ),
    "msg.archive.no_ocr": (
        "this document has no OCRed copy",
        "dit document heeft geen kopie met herkende tekst (OCR)",
    ),
    "msg.archive.no_folder_in_area": (
        "there is no such folder in this area",
        "deze map bestaat niet in dit gebied",
    ),
    "msg.archive.needs_title": ("a document needs a title", "een document heeft een titel nodig"),
    # ── refusals: assistant.py ──
    "msg.assistant.no_tool": ("there is no tool {name}", "er is geen tool {name}"),
    "msg.assistant.no_action": ("there is no such action", "deze actie bestaat niet"),
    "msg.assistant.whole_number": (
        "{label}: a whole number, please",
        "{label}: graag een heel getal",
    ),
    "msg.assistant.between": (
        "{label}: between {low} and {high}",
        "{label}: tussen {low} en {high}",
    ),
    "msg.assistant.reads_no_level": (
        "{tool} only reads, so it has no level",
        "{tool} leest alleen, dus heeft geen niveau",
    ),
    "msg.assistant.no_level": ("there is no level {level}", "er is geen niveau {level}"),
    "msg.assistant.approval_each": (
        "this tool needs an approval for each action, so it stays at suggest or off",
        "deze tool heeft voor elke actie goedkeuring nodig, dus blijft op voorstellen of uit",
    ),
    "msg.assistant.acts_autonomy": (
        "{tool} acts, so it goes through autonomy",
        "{tool} voert acties uit, dus loopt via de autonomie-instellingen",
    ),
    "msg.assistant.reason_required": ("reason required", "een reden is verplicht"),
    "msg.assistant.irreversible_needs_proposal": (
        "{tool} cannot be undone, so it needs a proposal first",
        "{tool} kan niet ongedaan worden, dus is eerst een voorstel nodig",
    ),
    "msg.assistant.stale": ("this proposal is stale: {why}", "dit voorstel is verouderd: {why}"),
    "msg.assistant.already_applied": ("already applied", "al uitgevoerd"),
    "msg.assistant.cannot_undo": ("{tool} cannot be undone", "{tool} kan niet ongedaan worden"),
    "msg.assistant.no_trust": (
        "there is no setting {value}",
        "die instelling bestaat niet: {value}",
    ),
    "msg.assistant.no_kind": (
        "there is no kind of action {name}",
        "dit soort actie bestaat niet: {name}",
    ),
    "msg.assistant.locked": ("locked", "vergrendeld"),
    "msg.assistant.no_place": ("there is no place {place}", "die plek bestaat niet: {place}"),
    "msg.assistant.no_offer": ("there is no such offer", "dit aanbod bestaat niet"),
    "msg.assistant.gone": ("gone", "verdwenen"),
    "msg.assistant.open_to_approve": (
        "this action cannot be undone, so open it to approve it",
        "deze actie kan niet ongedaan worden, dus open hem om hem goed te keuren",
    ),
    # ── refusals: receipt.py ──
    "msg.receipt.no_line": ("there is no such line", "deze regel bestaat niet"),
    "msg.receipt.nothing_to_put_back": (
        "there is nothing to put back",
        "er is niets terug te zetten",
    ),
    "msg.receipt.not_put_back": ("this line is not put back", "deze regel is niet teruggezet"),
    # ── refusals: calendar_feed.py ──
    "msg.calendar.feed_off": (
        "turn the calendar feed on first",
        "zet eerst de agendafeed aan",
    ),
    # ── refusals: chat.py ──
    "msg.chat.no_conversation": ("there is no such conversation", "dit gesprek bestaat niet"),
    "msg.chat.needs_text": ("a message needs a text", "een bericht heeft tekst nodig"),
    "msg.chat.too_long": (
        "a message has at most {max} characters",
        "een bericht heeft hoogstens {max} tekens",
    ),
    "msg.chat.choose_scope": (
        "choose an area for the conversation",
        "kies een gebied voor het gesprek",
    ),
    "msg.chat.someone_else": (
        "this conversation belongs to someone else",
        "dit gesprek is van iemand anders",
    ),
    "msg.chat.nothing_to_resend": (
        "there is no message to send again",
        "er is geen bericht om opnieuw te versturen",
    ),
    "msg.chat.model_not_allowed": (
        "that model is not allowed for chat",
        "dat AI-model is niet toegestaan voor de chat",
    ),
    "msg.chat.no_open_question": (
        "there is no such open question",
        "deze open vraag bestaat niet",
    ),
    "msg.chat.vote": ("vote up or down", "stem omhoog of omlaag"),
    "msg.chat.no_reply": ("there is no such reply", "dit antwoord bestaat niet"),
    # ── refusals: cloud.py ──
    "msg.cloud.choose_driver": (
        "choose Proton Drive or Google Drive",
        "kies Proton Drive of Google Drive",
    ),
    "msg.cloud.already_connected": (
        "cloud storage is already connected; disconnect it first",
        "cloudopslag is al gekoppeld; ontkoppel die eerst",
    ),
    "msg.cloud.no_sign_in": (
        "no sign-in is in progress; start again",
        "er loopt geen aanmelding; begin opnieuw",
    ),
    "msg.cloud.not_usable": (
        "{service} could not be used: {error}",
        "{service} kon niet worden gebruikt: {error}",
    ),
    # ── refusals: core/assistant/keys.py ──
    "msg.keys.dotted_name": (
        "the key {name} needs a lowercase dotted name",
        "de sleutel {name} heeft een naam in kleine letters met punten nodig",
    ),
    "msg.keys.identifiers_sensitive": (
        "the key {name} holds identifiers, which are always sensitive",
        "de sleutel {name} bevat identificatienummers, en die zijn altijd gevoelig",
    ),
    "msg.keys.label_length": (
        "the key {name} needs a label of 1 to {max} characters",
        "de sleutel {name} heeft een label van 1 tot {max} tekens nodig",
    ),
    "msg.keys.deadline_not_date": (
        "the key {name} has a deadline rule but is not a date",
        "de sleutel {name} heeft een deadlineregel maar is geen datum",
    ),
    "msg.keys.registered_twice": (
        "the key {name} is registered twice",
        "de sleutel {name} is twee keer geregistreerd",
    ),
    "msg.keys.not_date": ("not a date", "geen datum"),
    "msg.keys.not_amount": (
        "not an amount: use a currency and minor units, as EUR 1250",
        "geen bedrag: gebruik een valuta en centen, zoals EUR 1250",
    ),
    "msg.keys.empty": ("an empty {type}", "een lege {type}"),
    # ── refusals: core/assistant/links.py ──
    "msg.links.no_type": ("there is no link type {name}", "er is geen koppelingssoort {name}"),
    "msg.links.two_items": (
        "a {name} link needs two different items",
        "een koppeling {name} heeft twee verschillende items nodig",
    ),
    "msg.links.bad_start": (
        "a {name} link cannot start at a {kind}",
        "een koppeling {name} kan niet beginnen bij een {kind}",
    ),
    "msg.links.bad_target": (
        "a {name} link cannot point to a {kind}",
        "een koppeling {name} kan niet wijzen naar een {kind}",
    ),
    # ── refusals: core/assistant/subjects.py ──
    "msg.subjects.name_length": (
        "a subject needs a name of 1 to {max} characters",
        "een onderwerp heeft een naam van 1 tot {max} tekens nodig",
    ),
    "msg.subjects.kind_name_length": (
        "a subject kind needs a name of 1 to {max} characters",
        "een soort onderwerp heeft een naam van 1 tot {max} tekens nodig",
    ),
    # ── refusals: core/assistant/tools.py ──
    "msg.tools.registered_twice": (
        "the tool {name} is registered twice",
        "de tool {name} is twee keer geregistreerd",
    ),
    # ── refusals: core/auth.py ──
    "msg.auth.invalid_user_name": (
        "invalid user name {name}: use 1-32 lowercase letters, digits or hyphens, "
        "starting with a letter or digit",
        "ongeldige gebruikersnaam {name}: gebruik 1-32 kleine letters, cijfers of "
        "koppeltekens, beginnend met een letter of cijfer",
    ),
    "msg.auth.passwords_differ": (
        "the two passwords do not match",
        "de twee wachtwoorden zijn niet gelijk",
    ),
    "msg.auth.password_short": (
        "the password must be at least {min} characters long",
        "het wachtwoord moet minstens {min} tekens lang zijn",
    ),
    "msg.auth.instance_name_empty": (
        "the instance name may not be empty",
        "de naam van de installatie mag niet leeg zijn",
    ),
    "msg.auth.instance_name_long": (
        "the instance name may be at most {max} characters",
        "de naam van de installatie mag hoogstens {max} tekens hebben",
    ),
    "msg.auth.instance_name_printable": (
        "the instance name may contain printable characters only",
        "de naam van de installatie mag alleen afdrukbare tekens bevatten",
    ),
    "msg.auth.bad_host": (
        "{value} is neither a valid DNS name nor an IP address",
        "{value} is geen geldige DNS-naam en ook geen IP-adres",
    ),
    # ── refusals: core/ledger ──
    "msg.ledger.statement_unbalanced": (
        "statement {statement} of {iban} does not add up: the closing balance differs by "
        "{difference} {currency} from the opening balance plus its entries",
        "afschrift {statement} van {iban} klopt niet: het eindsaldo wijkt {difference} "
        "{currency} af van het beginsaldo plus de boekingen",
    ),
    "msg.ledger.bad_currency": (
        "“{currency}” is not an ISO 4217 currency code",
        "“{currency}” is geen ISO 4217-valutacode",
    ),
    "msg.ledger.bad_amount": (
        "“{amount}” is not an amount like 123.45",
        "“{amount}” is geen bedrag zoals 123,45",
    ),
    "msg.ledger.too_many_decimals": (
        "{amount} has more decimals than {currency} allows",
        "{amount} heeft meer decimalen dan {currency} toestaat",
    ),
    # ── refusals: core/llm/connections.py ──
    "msg.llm.price": (
        "the {what} price must be a number of 0 or more",
        "de {what}prijs moet een getal van 0 of meer zijn",
    ),
    "msg.llm.name_length": (
        "the name must be 1 to {max} printable characters",
        "de naam moet 1 tot {max} afdrukbare tekens hebben",
    ),
    "msg.llm.choose_protocol": (
        "choose openai_compatible or anthropic",
        "kies openai_compatible of anthropic",
    ),
    "msg.llm.choose_class": (
        "choose local, cloud_small or cloud_large",
        "kies local, cloud_small of cloud_large",
    ),
    "msg.llm.model_required": ("the model id is required", "de model-ID is verplicht"),
    "msg.llm.cannot_embed": (
        "this kind of connection cannot be used for searching by meaning",
        "dit soort verbinding kan niet gebruikt worden om op betekenis te zoeken",
    ),
    "msg.llm.bad_url": ("the base URL is not a valid URL", "de basis-URL is geen geldige URL"),
    "msg.llm.url_shape": (
        "the base URL must be an http(s) URL with a host, without a login",
        "de basis-URL moet een http(s)-URL met een host zijn, zonder inloggegevens",
    ),
    "msg.llm.local_not_local": (
        "a local model must be on this machine or the LAN: {host} is neither a loopback or "
        "private IP address nor a host-gateway name",
        "een lokaal AI-model moet op deze computer of in het thuisnetwerk staan: {host} is "
        "geen loopback- of privé-IP-adres en ook geen host-gateway-naam",
    ),
    "msg.llm.cloud_https": (
        "a cloud model must use https",
        "een cloudmodel moet https gebruiken",
    ),
    "msg.llm.cloud_is_local": (
        "{host} is a local or LAN address; use the class local for it",
        "{host} is een lokaal adres of een adres in het thuisnetwerk; gebruik er de klasse local voor",
    ),
    # ── refusals: core/llm/redaction.py ──
    "msg.redaction.label_shape": (
        "known value label {label} must be up to 24 uppercase letters or digits, "
        "starting with a letter",
        "het label {label} van een bekende waarde moet hoogstens 24 hoofdletters of cijfers "
        "hebben, beginnend met een letter",
    ),
    "msg.redaction.no_text": (
        "a known value labelled {label} has no text",
        "de bekende waarde met label {label} heeft geen tekst",
    ),
    # ── refusals: core/llm/workloads.py ──
    "msg.workloads.ratio": (
        "{what} must be a number between 0 and 1",
        "{what} moet een getal tussen 0 en 1 zijn",
    ),
    "msg.workloads.policy_fixed": (
        "the policy of {name} is fixed",
        "het beleid van {name} ligt vast",
    ),
    "msg.workloads.choose_policy": (
        "choose local_only, local_first or cloud_only",
        "kies local_only, local_first of cloud_only",
    ),
    "msg.workloads.start_class": (
        "the cloud start class is cloud_small or cloud_large",
        "de startklasse in de cloud is cloud_small of cloud_large",
    ),
    "msg.workloads.without_redaction": (
        "without local redaction must be send or wait",
        "zonder lokaal verbergen moet versturen of wachten zijn",
    ),
    "msg.workloads.budget": (
        "the monthly budget must be a number of 0 or more",
        "het maandbudget moet een getal van 0 of meer zijn",
    ),
    "msg.workloads.hide_names": (
        "hide names first must be on or off",
        "eerst namen verbergen moet aan of uit zijn",
    ),
    "msg.workloads.thinking": ("thinking must be on or off", "nadenken moet aan of uit zijn"),
    # ── refusals: core/mail/rules.py ──
    "msg.mail.choose_labels": (
        "choose how labels are kept: keywords, label mailboxes or off",
        "kies hoe labels worden bijgehouden: trefwoorden, labelmailboxen of uit",
    ),
    "msg.mail.completed_folder": (
        "enter the completed folder, for example \\Archive or Archive",
        "vul de map voor afgehandelde mail in, bijvoorbeeld \\Archive of Archive",
    ),
    "msg.mail.noise_folder": (
        "enter a name for the noise folder, for example Noise",
        "vul een naam in voor de map met ruis, bijvoorbeeld Noise",
    ),
    "msg.mail.bad_mailbox_name": (
        "{value} can't be used as a mailbox name",
        "{value} kan niet als mailboxnaam worden gebruikt",
    ),
    "msg.mail.server_address": (
        "enter the mail server's address, for example 127.0.0.1 or imap.example.com",
        "vul het adres van de mailserver in, bijvoorbeeld 127.0.0.1 of imap.example.com",
    ),
    "msg.mail.server_only": (
        "enter only the server's name or address, without imaps:// or a path",
        "vul alleen de naam of het adres van de server in, zonder imaps:// of een pad",
    ),
    "msg.mail.bad_server": (
        "{host} is not a valid server name",
        "{host} is geen geldige servernaam",
    ),
    "msg.mail.port": (
        "enter a port number from 1 to 65535, for example 993",
        "vul een poortnummer van 1 tot 65535 in, bijvoorbeeld 993",
    ),
    "msg.mail.name_required": (
        "enter a name for this mailbox",
        "vul een naam in voor deze mailbox",
    ),
    "msg.mail.name_long": (
        "keep the name under 80 characters",
        "houd de naam korter dan 80 tekens",
    ),
    "msg.mail.choose_security": ("choose STARTTLS or TLS", "kies STARTTLS of TLS"),
    "msg.mail.user_name": (
        "enter the user name the server expects, often your mail address",
        "vul de gebruikersnaam in die de server verwacht, vaak je e-mailadres",
    ),
    "msg.mail.choose_scope": (
        "choose the area new mail goes to",
        "kies het gebied waar nieuwe mail naartoe gaat",
    ),
    "msg.mail.minutes": (
        "enter a number of minutes from {low} to {high}",
        "vul een aantal minuten van {low} tot {high} in",
    ),
    "msg.mail.days": (
        "enter a number of days from {low} to {high}",
        "vul een aantal dagen van {low} tot {high} in",
    ),
    # ── refusals: core/scopes/tree.py ──
    "msg.scopes.top_paper": (
        "only an area at the top has its own paper",
        "alleen een gebied bovenaan heeft een eigen papier",
    ),
    "msg.scopes.needs_name": ("an area needs a name", "een gebied heeft een naam nodig"),
    "msg.scopes.name_long": (
        "an area name has at most {max} characters",
        "de naam van een gebied heeft hoogstens {max} tekens",
    ),
    "msg.scopes.name_taken": (
        "an area named {name} already exists",
        "er bestaat al een gebied met de naam {name}",
    ),
    "msg.scopes.charter_long": (
        "a charter has at most {max} characters",
        "een beschrijving heeft hoogstens {max} tekens",
    ),
    "msg.scopes.no_parent": (
        "there is no such parent area",
        "dit bovenliggende gebied bestaat niet",
    ),
    "msg.scopes.move_under_self": (
        "an area cannot move under itself or one of the areas inside it",
        "een gebied kan niet onder zichzelf of een van zijn subgebieden worden geplaatst",
    ),
    # ── refusals: core/todos/rules.py ──
    "msg.todos.needs_title": ("a todo needs a title", "een taak heeft een titel nodig"),
    "msg.todos.title_long": (
        "a title has at most {max} characters",
        "een titel heeft hoogstens {max} tekens",
    ),
    "msg.todos.notes_long": (
        "notes have at most {max} characters",
        "notities hebben hoogstens {max} tekens",
    ),
    "msg.todos.bad_due": (
        "the due date is not a date (use YYYY-MM-DD)",
        "de deadline is geen datum (gebruik JJJJ-MM-DD)",
    ),
    "msg.todos.lead_not_whole": (
        "the lead time is not a whole number of days",
        "de voorbereidingstijd is geen heel aantal dagen",
    ),
    "msg.todos.lead_range": (
        "the lead time is 0 to {max} days",
        "de voorbereidingstijd is 0 tot {max} dagen",
    ),
    "msg.todos.lead_needs_due": (
        "a lead time needs a due date",
        "een voorbereidingstijd heeft een deadline nodig",
    ),
    "msg.todos.bad_repeat_unit": (
        "the repeat is not days, weeks, months or years",
        "de herhaling is niet in dagen, weken, maanden of jaren",
    ),
    "msg.todos.repeat_needs_due": (
        "a repeating todo needs a due date",
        "een herhalende taak heeft een deadline nodig",
    ),
    "msg.todos.repeat_not_whole": (
        "the repeat is not a whole number",
        "de herhaling is geen heel getal",
    ),
    "msg.todos.repeat_range": (
        "a todo repeats every 1 to {max} days, weeks, months or years",
        "een taak herhaalt elke 1 tot {max} dagen, weken, maanden of jaren",
    ),
    # ── refusals: fx_rates.py ──
    "msg.fx.no_rate": (
        "there is no exchange rate for {code} yet",
        "er is nog geen wisselkoers voor {code}",
    ),
    # ── refusals: instance.py ──
    "msg.instance.choose_theme": (
        "choose Light, Dark or Match my device",
        "kies Licht, Donker of Zoals mijn apparaat",
    ),
    "msg.instance.user_exists": ("user {name} already exists", "gebruiker {name} bestaat al"),
    "msg.instance.last_user": (
        "an instance needs at least one user, so the last one stays",
        "een installatie heeft minstens één gebruiker nodig, dus de laatste blijft",
    ),
    "msg.instance.no_user": ("there is no user {name}", "er is geen gebruiker {name}"),
    # ── refusals: llm.py ──
    "msg.llm.no_connection": ("there is no such connection", "deze verbinding bestaat niet"),
    "msg.llm.other_instance": (
        "{name} is tied to another instance and is not reachable here",
        "{name} hoort bij een andere installatie en is hier niet bereikbaar",
    ),
    "msg.llm.connection_taken": (
        "a connection named {name} already exists",
        "er bestaat al een verbinding met de naam {name}",
    ),
    "msg.llm.no_class_change": (
        "a connection cannot move between local and cloud; add a new one instead",
        "een verbinding kan niet wisselen tussen lokaal en cloud; voeg in plaats daarvan een nieuwe toe",
    ),
    "msg.llm.no_workload": ("there is no workload {name}", "er is geen AI-taak {name}"),
    "msg.llm.window_whole": (
        "the window is a whole number of outcomes",
        "het venster is een heel aantal uitkomsten",
    ),
    "msg.llm.window_range": (
        "the window is between 1 and 1000 outcomes",
        "het venster is tussen 1 en 1000 uitkomsten",
    ),
    "msg.llm.rate": (
        "the rate is a number between 0 and 1",
        "het percentage is een getal tussen 0 en 1",
    ),
    # ── refusals: mail.py ──
    "msg.mail.no_mailbox": ("there is no such mailbox", "deze mailbox bestaat niet"),
    "msg.mail.other_computer": (
        "{name} is tied to another computer and is not reachable here",
        "{name} hoort bij een andere computer en is hier niet bereikbaar",
    ),
    "msg.mail.mailbox_taken": (
        "a mailbox named {name} already exists",
        "er bestaat al een mailbox met de naam {name}",
    ),
    "msg.mail.password_required": (
        "enter the password for this mailbox",
        "vul het wachtwoord voor deze mailbox in",
    ),
    "msg.mail.certificate_changed": (
        "that certificate is no longer the one the server shows; test again",
        "dat certificaat is niet meer het certificaat dat de server toont; test opnieuw",
    ),
    "msg.mail.no_mail": ("there is no such mail", "deze mail bestaat niet"),
    "msg.mail.no_attachment": ("there is no such attachment", "deze bijlage bestaat niet"),
    "msg.mail.completed_folder_missing": (
        "the completed folder {folder} was not found on {mailbox}",
        "de map voor afgehandelde mail {folder} is niet gevonden op {mailbox}",
    ),
    "msg.mail.choose_triage": (
        "choose noise, fyi, action or document",
        "kies noise, fyi, action of document",
    ),
    "msg.mail.not_triaged": ("this mail is not triaged", "deze mail is niet gesorteerd"),
    # ── refusals: net_worth.py ──
    "msg.net_worth.name_length": (
        "a holding needs a name of 1 to {max} characters",
        "een bezit heeft een naam van 1 tot {max} tekens nodig",
    ),
    "msg.net_worth.bad_kind": (
        "“{kind}” is not a kind of holding: asset, liability or pension",
        "“{kind}” is geen soort bezit: bezitting, schuld of pensioen",
    ),
    "msg.net_worth.currency_mismatch": (
        "{name} is in {currency}, so its value can't be in {other}",
        "{name} is in {currency}, dus de waarde kan niet in {other} zijn",
    ),
    "msg.net_worth.pension_needs": (
        "a pension needs its expected yearly payout and the date the payout starts",
        "een pensioen heeft de verwachte jaarlijkse uitkering en de startdatum van de uitkering nodig",
    ),
    "msg.net_worth.value_needs_amount": (
        "a value needs an amount",
        "een waarde heeft een bedrag nodig",
    ),
    "msg.net_worth.payout_pension_only": (
        "only a pension has a yearly payout",
        "alleen een pensioen heeft een jaarlijkse uitkering",
    ),
    "msg.net_worth.no_holding": ("there is no such holding", "dit bezit bestaat niet"),
    # ── refusals: reconciliation.py ──
    "msg.reconciliation.no_proposed": (
        "there is no such proposed match",
        "deze voorgestelde koppeling bestaat niet",
    ),
    "msg.reconciliation.no_match": ("there is no such match", "deze koppeling bestaat niet"),
    "msg.reconciliation.dismiss_proposed": (
        "only a proposed match can be dismissed",
        "alleen een voorgestelde koppeling kan worden afgewezen",
    ),
    # ── refusals: release_check.py ──
    "msg.release.choose_channel": ("choose stable or next", "kies stable of next"),
    # ── refusals: scopes.py ──
    "msg.scopes.no_scope": ("there is no such area", "dit gebied bestaat niet"),
    "msg.scopes.no_module": ("there is no module {name}", "er is geen functie {name}"),
    "msg.scopes.no_profile": (
        "there is no redaction profile {name}",
        "er is geen verbergprofiel {name}",
    ),
    "msg.scopes.no_item": ("there is no such item", "dit item bestaat niet"),
    "msg.scopes.no_fact_or_rule": (
        "there is no such fact or rule",
        "dit feit of deze regel bestaat niet",
    ),
    "msg.scopes.only_facts_sensitive": (
        "only facts can be sensitive",
        "alleen feiten kunnen gevoelig zijn",
    ),
    "msg.scopes.identifier_sensitive": (
        "this fact holds an identifier, so it stays sensitive",
        "dit feit bevat een identificatienummer, dus het blijft gevoelig",
    ),
    "msg.scopes.no_pending": (
        "there is no such pending proposal",
        "dit openstaande voorstel bestaat niet",
    ),
    "msg.scopes.memory_change_off": (
        "memory.change is off in this area",
        "memory.change staat uit in dit gebied",
    ),
    # ── refusals: setup.py ──
    "msg.setup.own_volume": (
        "autodo always keeps its data in its own volume, at {folder}; no other storage folder "
        "can be chosen",
        "autodo bewaart zijn gegevens altijd in een eigen volume, op {folder}; je kunt geen "
        "andere opslagmap kiezen",
    ),
    "msg.setup.not_empty": (
        "{folder} is not empty; choose an empty or new folder",
        "{folder} is niet leeg; kies een lege of nieuwe map",
    ),
    "msg.setup.has_vault": ("{folder} already holds a vault", "{folder} bevat al een kluis"),
    # ── refusals: subjects.py ──
    "msg.subjects.no_key": ("there is no key {name}", "er is geen sleutel {name}"),
    "msg.subjects.no_subject": ("there is no such subject", "dit onderwerp bestaat niet"),
    "msg.subjects.fact_not_stored": ("the fact was not stored", "het feit is niet opgeslagen"),
    "msg.subjects.merge_self": (
        "a subject cannot be merged into itself",
        "een onderwerp kan niet met zichzelf worden samengevoegd",
    ),
    "msg.subjects.no_link": ("there is no such link", "deze koppeling bestaat niet"),
    "msg.subjects.sensitive_add": (
        "a sensitive fact can only be added on the memory page",
        "een gevoelig feit kun je alleen op de geheugenpagina toevoegen",
    ),
    "msg.subjects.key_needs_subject": (
        "a fact with a key belongs to a subject",
        "een feit met een sleutel hoort bij een onderwerp",
    ),
    "msg.subjects.no_fact": ("there is no such fact", "dit feit bestaat niet"),
    "msg.subjects.sensitive_remove": (
        "a sensitive fact can only be removed on the memory page",
        "een gevoelig feit kun je alleen op de geheugenpagina verwijderen",
    ),
    # ── refusals: todos.py ──
    "msg.todos.no_todo": ("there is no such todo", "deze taak bestaat niet"),
    "msg.todos.no_item_follow_up": (
        "there is no such item to follow up",
        "dit item om op te volgen bestaat niet",
    ),
    "msg.todos.not_open": ("the todo is not open", "de taak staat niet open"),
    # ── core texts: vat and net worth (#157) ──
    "vat.box.1a": ("Sales in the Netherlands at 21%", "Verkopen in Nederland tegen 21%"),
    "vat.box.1b": ("Sales in the Netherlands at 9%", "Verkopen in Nederland tegen 9%"),
    "vat.box.1c": (
        "Sales in the Netherlands at other rates, except 0%",
        "Verkopen in Nederland tegen andere tarieven, behalve 0%",
    ),
    "vat.box.1d": ("Private use", "Privégebruik"),
    "vat.box.1e": (
        "Sales at 0%, or with the VAT reverse-charged to the buyer",
        "Verkopen tegen 0%, of met de btw verlegd naar de koper",
    ),
    "vat.box.2a": (
        "Purchases in the Netherlands with the VAT reverse-charged to you",
        "Inkopen in Nederland met de btw naar jou verlegd",
    ),
    "vat.box.3a": (
        "Supplies of goods to countries outside the EU",
        "Leveringen van goederen naar landen buiten de EU",
    ),
    "vat.box.3b": (
        "Supplies of goods and services to countries inside the EU",
        "Leveringen van goederen en diensten naar landen binnen de EU",
    ),
    "vat.box.4a": (
        "Purchases of goods and services from countries outside the EU",
        "Inkopen van goederen en diensten uit landen buiten de EU",
    ),
    "vat.box.4b": (
        "Purchases of goods and services from countries inside the EU",
        "Inkopen van goederen en diensten uit landen binnen de EU",
    ),
    "vat.box.5a": (
        "VAT due: the VAT of 1a to 4b",
        "Verschuldigde btw: de btw van 1a tot en met 4b",
    ),
    "vat.box.5b": (
        "Input VAT: VAT you paid on purchases and may deduct",
        "Voorbelasting: btw die je op inkopen betaalde en mag aftrekken",
    ),
    "vat.box.5c": ("Subtotal: 5a minus 5b", "Subtotaal: 5a min 5b"),
    "vat.box.5d": (
        "Reduction under the small business scheme (KOR)",
        "Vermindering volgens de kleineondernemersregeling (KOR)",
    ),
    "vat.box.5g": (
        "Total: 5c minus 5d; positive to pay, negative to get back",
        "Totaal: 5c min 5d; positief om te betalen, negatief om terug te krijgen",
    ),
    "vat.period.quarter": ("Quarter {q} of {year}", "Kwartaal {q} van {year}"),
    "vat.entry.private_use": ("Private use", "Privégebruik"),
    "vat.entry.reduction": ("Reduction", "Vermindering"),
    "vat.no_currency": ("no currency", "geen valuta"),
    "mailboxes.messages.one": ("{n} message, {size}", "{n} bericht, {size}"),
    "mailboxes.messages.other": ("{n} messages, {size}", "{n} berichten, {size}"),
    "msg.vat.rounded_down": (
        "{amount} rounded down to {whole}",
        "{amount} naar beneden afgerond op {whole}",
    ),
    "msg.vat.rounded_up": (
        "{amount} rounded up to {whole}",
        "{amount} naar boven afgerond op {whole}",
    ),
    "msg.vat.entered": ("{what} entered by {by} on {at}", "{what} ingevoerd door {by} op {at}"),
    "msg.vat.self_assessed": ("self-assessed in {code}", "zelf aangegeven in {code}"),
    "msg.vat.capped": (
        "The entry of {amount} was capped at 5c ({cap})",
        "De invoer van {amount} is begrensd op 5c ({cap})",
    ),
    "msg.vat.wrong_currency": (
        "the document is in {currency}; only EUR is supported",
        "het document is in {currency}; alleen EUR wordt ondersteund",
    ),
    "msg.vat.no_amount": ("the document has no amount", "het document heeft geen bedrag"),
    "msg.vat.no_lines": ("there are no VAT lines", "er zijn geen btw-regels"),
    "msg.vat.rate_outside": (
        "line {n} has a rate outside 0% to 100%",
        "regel {n} heeft een tarief buiten 0% tot 100%",
    ),
    "msg.vat.line_mismatch": (
        "line {n}: VAT {vat} does not match {net} at the rate {rate} ({expected})",
        "regel {n}: btw {vat} past niet bij {net} tegen het tarief {rate} ({expected})",
    ),
    "msg.vat.line_no_vat": (
        "line {n}: a {kind} line carries no VAT on the document (the buyer or nobody pays it to the seller)",
        "regel {n}: een regel '{kind}' heeft geen btw op het document (de koper of niemand betaalt die aan de verkoper)",
    ),
    "msg.vat.lines_total": (
        "the lines add up to {total}, the document's amount is {amount}",
        "de regels tellen op tot {total}, het bedrag van het document is {amount}",
    ),
    "msg.vat.attention_currency": (
        "it is in {currency}; only {supported} is counted",
        "het is in {currency}; alleen {supported} telt mee",
    ),
    "msg.vat.attention_review": (
        "its VAT needs review: {review}",
        "de btw moet worden nagekeken: {review}",
    ),
    "msg.vat.attention_no_lines": ("it holds no VAT lines", "het heeft geen btw-regels"),
    "msg.vat.attention_no_fit": (
        "its VAT lines no longer fit: {reason}",
        "de btw-regels kloppen niet meer: {reason}",
    ),
    "msg.fx.no_rate_near": (
        "{currency} has no exchange rate within 7 days of {day}",
        "{currency} heeft geen wisselkoers van binnen 7 dagen vóór {day}",
    ),
    # ── refusals: vat.py ──
    "msg.vat.no_return": (
        "this area files no VAT return; enable the vat module on it",
        "dit gebied doet geen btw-aangifte; zet er de functie vat voor aan",
    ),
    "msg.vat.period": (
        "the period is a month, a quarter or a year",
        "de periode is een maand, een kwartaal of een jaar",
    ),
    "msg.vat.lines_belong": (
        "VAT lines belong to an invoice or a receipt",
        "Btw-regels horen bij een factuur of een bon",
    ),
    "msg.vat.document_no_return": (
        "the document's area files no VAT return",
        "het gebied van het document doet geen btw-aangifte",
    ),
    "msg.vat.sale_or_purchase": (
        "choose whether it is a sale or a purchase",
        "kies of het een verkoop of een inkoop is",
    ),
    "msg.vat.manual_boxes": (
        "only private use (1d) and the reduction (5d) are entered",
        "alleen privégebruik (1d) en de vermindering (5d) vul je zelf in",
    ),
    "msg.vat.bad_period": (
        "{key} is not a {length} period",
        "{key} past niet bij de aangifteperiode ({length})",
    ),
    # ── sharing: the write lease, forks, existing data (platform/shared-data) ──
    "lease.heading": ("Who can make changes", "Wie wijzigingen kan maken"),
    "lease.cloud_storage": ("Cloud storage", "Cloudopslag"),
    "lease.someone": ("Someone", "Iemand"),
    "lease.another_computer": ("another computer", "een andere computer"),
    "lease.state.held": ("Making changes", "Maakt wijzigingen"),
    "lease.state.claiming": ("Taking the lease", "Neemt het schrijfslot"),
    "lease.state.reading": ("Read-only", "Alleen lezen"),
    "lease.holder_text": (
        "This computer can make changes. Other computers that use this data see it read-only.",
        "Deze computer kan wijzigingen maken. Andere computers die deze gegevens gebruiken, zien ze alleen-lezen.",
    ),
    "lease.asks": (
        "{who} on {machine} asks to make changes.",
        "{who} op {machine} vraagt om wijzigingen te mogen maken.",
    ),
    "lease.hand_over": ("Hand over", "Overdragen"),
    "lease.release": ("Release the write lease", "Schrijfslot vrijgeven"),
    "lease.two_versions": ("Two versions", "Twee versies"),
    "lease.forked_text": (
        "Two computers changed the data separately, so there are two versions. Pick the one to keep. The other is kept as a copy until you delete it. Nothing is merged.",
        "Twee computers hebben de gegevens los van elkaar gewijzigd, dus er zijn twee versies. Kies welke je houdt. De andere blijft als kopie bewaard tot je die verwijdert. Er wordt niets samengevoegd.",
    ),
    "lease.lapsed": (
        "Your request was not answered within an hour, so it lapsed. You can ask again.",
        "Je verzoek is niet binnen een uur beantwoord en is verlopen. Je kunt het opnieuw vragen.",
    ),
    "lease.pending": (
        "You asked to make changes. Waiting for an answer.",
        "Je hebt gevraagd om wijzigingen te mogen maken. Wachten op antwoord.",
    ),
    "lease.withdraw": ("Withdraw the request", "Verzoek intrekken"),
    "lease.request": ("Request handover", "Overdracht vragen"),
    "lease.take_over": ("Take over", "Overnemen"),
    "lease.confirm_takeover": (
        "{machine} was last seen {at}. If it made changes since its last copy in cloud storage, they may end up in a separate version that someone then has to choose between. Take over anyway?",
        "{machine} is voor het laatst gezien op {at}. Als die sindsdien wijzigingen heeft gemaakt die niet in cloudopslag staan, kunnen die in een aparte versie terechtkomen waartussen iemand dan moet kiezen. Toch overnemen?",
    ),
    "lease.confirm_pick": (
        "Keep the version of {machine}? The other version is set aside as a copy.",
        "De versie van {machine} houden? De andere versie wordt als kopie apart gezet.",
    ),
    "lease.keep_version": ("Keep this version", "Deze versie houden"),
    "lease.set_aside": ("Versions set aside", "Apart gezette versies"),
    "lease.delete_for_good": ("Delete it for good", "Definitief verwijderen"),
    "lease.delete": ("Delete", "Verwijderen"),
    "lease.col.computer": ("Computer", "Computer"),
    "lease.col.user": ("Used by", "Gebruikt door"),
    "lease.col.state": ("State", "Toestand"),
    "lease.col.seen": ("Last seen", "Laatst gezien"),
    "lease.this_computer": ("(this computer)", "(deze computer)"),
    "lease.not_active": ("(not active)", "(niet actief)"),
    "lease.same_account": (
        "Computers share this data only when they sign in to the same cloud storage account.",
        "Computers delen deze gegevens alleen als ze inloggen op hetzelfde cloudopslagaccount.",
    ),
    "lease.replace_link": (
        "Replace this computer's data with a vault from cloud storage",
        "De gegevens van deze computer vervangen door een kluis uit cloudopslag",
    ),
    "lease.newest_old": (
        "The newest data from {machine} is more than 48 hours old: it was last published at {at}.",
        "De nieuwste gegevens van {machine} zijn meer dan 48 uur oud: ze zijn voor het laatst gepubliceerd op {at}.",
    ),
    "lease.notice.released": (
        "This computer released the write lease. It is read-only now.",
        "Deze computer heeft het schrijfslot vrijgegeven en is nu alleen-lezen.",
    ),
    "lease.notice.requested": (
        "Your request was sent. This page shows when the lease is yours.",
        "Je verzoek is verstuurd. Deze pagina laat zien wanneer het schrijfslot van jou is.",
    ),
    "lease.notice.withdrawn": ("Your request was withdrawn.", "Je verzoek is ingetrokken."),
    "lease.notice.handed_over": (
        "The write lease was handed over. This computer is read-only now.",
        "Het schrijfslot is overgedragen. Deze computer is nu alleen-lezen.",
    ),
    "lease.notice.taking_over": (
        "This computer is taking the write lease. This takes half a minute.",
        "Deze computer neemt het schrijfslot. Dat duurt een halve minuut.",
    ),
    "lease.notice.picked": (
        "The branch you picked is the data now. The other one was set aside.",
        "De gekozen versie is nu de gegevens. De andere is apart gezet.",
    ),
    "lease.notice.set_aside_deleted": (
        "The set-aside branch was deleted.",
        "De apart gezette versie is verwijderd.",
    ),
    "mail_notice.remove_tied": (
        "It is tied to {computer}, which reads it; that computer stops reading it too.",
        "Hij hoort bij {computer}, die hem leest; die computer stopt daar ook mee.",
    ),
    "read_only.title": ("Read-only", "Alleen lezen"),
    "read_only.body": (
        "Nothing was changed. Ask for the write lease on the Cloud storage page, or make the change on the computer that holds it.",
        "Er is niets gewijzigd. Vraag het schrijfslot aan op de pagina Cloudopslag, of maak de wijziging op de computer die het heeft.",
    ),
    "setup_machine.start_fresh": ("Start fresh", "Nieuw beginnen"),
    "setup_machine.use_existing": (
        "Use existing data from cloud storage",
        "Bestaande gegevens uit cloudopslag gebruiken",
    ),
    "setup_machine.existing_hint": (
        "Already use autodo on another computer, or lost one? Use the data in your cloud storage instead.",
        "Gebruik je autodo al op een andere computer, of ben je er een kwijt? Gebruik dan de gegevens in je cloudopslag.",
    ),
    "existing.title": ("Set up: existing data", "Instellen: bestaande gegevens"),
    "existing.cloud_heading": ("Your cloud storage", "Je cloudopslag"),
    "existing.cloud_intro": (
        "Sign in to the cloud storage that holds your autodo data. Computers share data only when they use the same account, so if each of you has your own, use the one that holds the data or one just for autodo.",
        "Log in bij de cloudopslag met je autodo-gegevens. Computers delen gegevens alleen als ze hetzelfde account gebruiken. Heeft ieder een eigen account, gebruik dan het account met de gegevens of een apart account alleen voor autodo.",
    ),
    "existing.sign_in_to": ("Sign in to {name}", "Inloggen bij {name}"),
    "existing.folder_heading": ("Your autodo data", "Je autodo-gegevens"),
    "existing.data_to_use": ("Data to use", "Te gebruiken gegevens"),
    "existing.vault": ("autodo data {id}", "autodo-gegevens {id}"),
    "existing.no_vault": (
        "This cloud storage account holds no autodo data.",
        "Dit cloudopslagaccount bevat geen autodo-gegevens.",
    ),
    "existing.keeps_sign_in": (
        "Starting fresh keeps this sign-in, so a copy of your new data is kept in this cloud storage.",
        "Nieuw beginnen houdt deze aanmelding aan, zodat er een kopie van je nieuwe gegevens in deze cloudopslag komt.",
    ),
    "existing.unlock_heading": ("Unlock your data", "Je gegevens ontgrendelen"),
    "existing.user_name": ("Your user name", "Je gebruikersnaam"),
    "existing.password": ("Your password", "Je wachtwoord"),
    "existing.forgot": ("Forgot it? Use the recovery key", "Vergeten? Gebruik de herstelsleutel"),
    "existing.recovery_key": (
        "Recovery key, from the recovery sheet",
        "Herstelsleutel, van het herstelblad",
    ),
    "existing.new_password": (
        "New password (at least 12 characters)",
        "Nieuw wachtwoord (minstens 12 tekens)",
    ),
    "existing.new_password_again": ("New password again", "Nieuw wachtwoord nogmaals"),
    "existing.takeover": (
        "Take over the write lease from the computer that used this data last. Do this only if that computer is lost or switched off.",
        "Het schrijfslot overnemen van de computer die deze gegevens het laatst gebruikte. Doe dit alleen als die computer kwijt is of uit staat.",
    ),
    "existing.checks_first": (
        "autodo downloads your data and checks it before it keeps anything.",
        "autodo downloadt je gegevens en controleert ze voordat het iets bewaart.",
    ),
    "existing.unlock_button": (
        "Unlock and use this data",
        "Ontgrendelen en deze gegevens gebruiken",
    ),
    "existing.choose_driver": (
        "Choose Proton Drive or Google Drive.",
        "Kies Proton Drive of Google Drive.",
    ),
    "existing.pick_data": (
        "Pick the autodo data to use.",
        "Kies de autodo-gegevens die je wilt gebruiken.",
    ),
    "replace.title": ("Replace this computer's data", "Gegevens van deze computer vervangen"),
    "replace.heading": (
        "Use other data from your cloud storage",
        "Andere gegevens uit je cloudopslag gebruiken",
    ),
    "replace.no_other": (
        "There is no other autodo data in this cloud storage account.",
        "Er staan geen andere autodo-gegevens in dit cloudopslagaccount.",
    ),
    "replace.intro": (
        "This computer then uses the data you pick, as if it had joined it. Its own data is removed from this computer. The copy of it in your cloud storage is left as it is.",
        "Deze computer gebruikt dan de gegevens die je kiest, alsof hij erbij is gekomen. Zijn eigen gegevens worden van deze computer verwijderd. De kopie daarvan in je cloudopslag blijft zoals hij is.",
    ),
    "replace.user_name": ("Your user name in that data", "Je gebruikersnaam in die gegevens"),
    "replace.password": ("Your password there", "Je wachtwoord daar"),
    "replace.use_recovery": (
        "Use the recovery key instead",
        "In plaats daarvan de herstelsleutel gebruiken",
    ),
    "replace.changes_label": ("Changes on this computer", "Wijzigingen op deze computer"),
    "replace.understood": (
        "I understand this computer's changes since {since} are lost",
        "Ik begrijp dat de wijzigingen op deze computer sinds {since} verloren gaan",
    ),
    "replace.tick_box": (
        "Tick the box to confirm that these changes are lost.",
        "Vink het vakje aan om te bevestigen dat deze wijzigingen verloren gaan.",
    ),
    "replace.back": ("Back to Cloud storage", "Terug naar Cloudopslag"),
    # ── core texts: link types and refusals (#157) ──
    "link_type.about": ("About", "Over"),
    "link_type.about.incoming": ("About this", "Gaat hierover"),
    "link_type.owns": ("Owns", "Bezit"),
    "link_type.owns.incoming": ("Owns this", "Bezit dit"),
    "link_type.lives_at": ("Lives at", "Woont op"),
    "link_type.lives_at.incoming": ("Lives at this", "Woont hier"),
    "link_type.leases": ("Leases", "Huurt"),
    "link_type.leases.incoming": ("Leases this", "Huurt dit"),
    "link_type.member_of": ("Member of", "Lid van"),
    "link_type.member_of.incoming": ("Member of this", "Lid hiervan"),
    "link_type.follows_up": ("Follows up", "Vervolg op"),
    "link_type.follows_up.incoming": ("Follows up this", "Vervolg hierop"),
    "link_type.pays": ("Pays", "Betaalt"),
    "link_type.pays.incoming": ("Pays this", "Betaalt dit"),
    "link_type.filed_from": ("Filed from", "Opgeborgen uit"),
    "link_type.filed_from.incoming": ("Filed from this", "Hieruit opgeborgen"),
    "link_type.supersedes": ("Supersedes", "Vervangt"),
    "link_type.supersedes.incoming": ("Supersedes this", "Vervangt dit"),
    "msg.archive.holds_document": (
        "the folder {path} holds 1 document",
        "de map {path} bevat nog 1 document",
    ),
    "msg.archive.holds_documents": (
        "the folder {path} holds {documents} documents",
        "de map {path} bevat nog {documents} documenten",
    ),
    "msg.archive.holds_folder": (
        "the folder {path} holds 1 folder",
        "de map {path} bevat nog 1 map",
    ),
    "msg.archive.holds_folders": (
        "the folder {path} holds {folders} folders",
        "de map {path} bevat nog {folders} mappen",
    ),
    "msg.archive.holds_document_folder": (
        "the folder {path} holds 1 document and 1 folder",
        "de map {path} bevat nog 1 document en 1 map",
    ),
    "msg.archive.holds_document_folders": (
        "the folder {path} holds 1 document and {folders} folders",
        "de map {path} bevat nog 1 document en {folders} mappen",
    ),
    "msg.archive.holds_documents_folder": (
        "the folder {path} holds {documents} documents and 1 folder",
        "de map {path} bevat nog {documents} documenten en 1 map",
    ),
    "msg.archive.holds_documents_folders": (
        "the folder {path} holds {documents} documents and {folders} folders",
        "de map {path} bevat nog {documents} documenten en {folders} mappen",
    ),
    "msg.scopes.not_empty_one_one": (
        "{name} has 1 area inside it and 1 item; move or remove them first",
        "{name} heeft 1 subgebied en 1 item; verplaats of verwijder die eerst",
    ),
    "msg.scopes.not_empty_one_other": (
        "{name} has 1 area inside it and {items} items; move or remove them first",
        "{name} heeft 1 subgebied en {items} items; verplaats of verwijder die eerst",
    ),
    "msg.scopes.not_empty_other_one": (
        "{name} has {children} areas inside it and 1 item; move or remove them first",
        "{name} heeft {children} subgebieden en 1 item; verplaats of verwijder die eerst",
    ),
    "msg.scopes.not_empty_other_other": (
        "{name} has {children} areas inside it and {items} items; move or remove them first",
        "{name} heeft {children} subgebieden en {items} items; verplaats of verwijder die eerst",
    ),
    "msg.assistant.action_proposed": ("this action is proposed", "deze actie is een voorstel"),
    "msg.assistant.action_approved": ("this action is approved", "deze actie is al goedgekeurd"),
    "msg.assistant.action_applied": ("this action is applied", "deze actie is al uitgevoerd"),
    "msg.assistant.action_failed": ("this action is failed", "deze actie is mislukt"),
    "msg.assistant.action_rejected": ("this action is rejected", "deze actie is afgewezen"),
    "msg.assistant.action_undone": (
        "this action is undone",
        "deze actie is al ongedaan gemaakt",
    ),
    "msg.assistant.action_stale": ("this action is stale", "deze actie is verouderd"),
    "msg.net_worth.bad_date": (
        "the date: a date like 2027-01-31, please",
        "de datum: graag een datum zoals 2027-01-31",
    ),
    "msg.net_worth.bad_payout_from": (
        "the payout's start date: a date like 2027-01-31, please",
        "de startdatum van de uitkering: graag een datum zoals 2027-01-31",
    ),
    "msg.net_worth.bad_value": ("the value: {problem}", "de waarde: {problem}"),
    "msg.net_worth.bad_payout": (
        "the yearly payout: {problem}",
        "de jaarlijkse uitkering: {problem}",
    ),
    "msg.net_worth.negative_value": (
        "the value: {amount} is negative; enter the amount without a sign",
        "de waarde: {amount} is negatief; vul het bedrag in zonder teken",
    ),
    "msg.net_worth.negative_payout": (
        "the yearly payout: {amount} is negative; enter the amount without a sign",
        "de jaarlijkse uitkering: {amount} is negatief; vul het bedrag in zonder teken",
    ),
    "msg.net_worth.valuation_left": (
        "{name} still has 1 valuation; undo the valuation first",
        "{name} heeft nog 1 waardering; maak die eerst ongedaan",
    ),
    "msg.net_worth.valuations_left": (
        "{name} still has {left} valuations; undo the valuations first",
        "{name} heeft nog {left} waarderingen; maak die eerst ongedaan",
    ),
    "msg.lease.holder": (
        "this instance holds the write lease",
        "deze instantie heeft het schrijfslot",
    ),
    "msg.lease.claiming": (
        "this instance is claiming the write lease; it is read-only until it holds it",
        "deze instantie neemt het schrijfslot; tot dan is ze alleen-lezen",
    ),
    "msg.lease.forked": (
        "two diverging branches were found; this instance is read-only until one is picked",
        "er zijn twee uiteenlopende versies gevonden; deze instantie is alleen-lezen tot er een is gekozen",
    ),
    "msg.lease.nobody": (
        "this instance is read-only; nobody holds the write lease",
        "deze instantie is alleen-lezen; niemand heeft het schrijfslot",
    ),
    "msg.lease.reader": (
        "this instance is read-only while {user} makes changes on {machine}, last heartbeat {at}",
        "deze instantie is alleen-lezen terwijl {user} wijzigingen maakt op {machine}, laatste teken van leven {at}",
    ),
    "msg.lease.banner_forked": (
        "Read-only: two diverging branches of the data were found. Pick one on the Cloud storage page.",
        "Alleen lezen: er zijn twee uiteenlopende versies van de gegevens gevonden. Kies er een op de pagina Cloudopslag.",
    ),
    "msg.lease.banner_claiming": (
        "Read-only: this computer is taking the write lease. This takes half a minute.",
        "Alleen lezen: deze computer neemt het schrijfslot. Dat duurt een halve minuut.",
    ),
    "msg.lease.banner_nobody": (
        "Read-only: nobody is making changes. Request the lease on the Cloud storage page.",
        "Alleen lezen: niemand maakt wijzigingen. Vraag het schrijfslot aan op de pagina Cloudopslag.",
    ),
    "msg.lease.banner_reader": (
        "Read-only: {user} is making changes on {machine} since {since}, last seen {seen}",
        "Alleen lezen: {user} maakt wijzigingen op {machine} sinds {since}, laatst gezien {seen}",
    ),
    "msg.lease.refused_forked": (
        "two diverging branches were found; pick one on the Cloud storage page first",
        "er zijn twee uiteenlopende versies gevonden; kies er eerst een op de pagina Cloudopslag",
    ),
    "msg.lease.refused_reader": (
        "this computer is read-only while {user} makes changes on {machine}; request the write lease on the Cloud storage page",
        "deze computer is alleen-lezen terwijl {user} wijzigingen maakt op {machine}; vraag het schrijfslot aan op de pagina Cloudopslag",
    ),
    "msg.lease.refused_claiming": (
        "this computer is read-only until it holds the write lease",
        "deze computer is alleen-lezen tot hij het schrijfslot heeft",
    ),
    "msg.lease.not_holder": (
        "this computer does not hold the write lease",
        "deze computer heeft het schrijfslot niet",
    ),
    "msg.lease.only_reader_asks": (
        "only a read-only computer can ask for the write lease",
        "alleen een alleen-lezen computer kan om het schrijfslot vragen",
    ),
    "msg.lease.nobody_asks": (
        "nobody is asking for the write lease",
        "niemand vraagt om het schrijfslot",
    ),
    "msg.lease.still_active": (
        "the write lease is held by a computer that is still active; ask for a handover instead",
        "het schrijfslot is van een computer die nog actief is; vraag in plaats daarvan om overdracht",
    ),
    "msg.lease.no_fork": (
        "there is no fork to resolve",
        "er zijn geen uiteenlopende versies om uit te kiezen",
    ),
    "msg.lease.not_a_branch": (
        "that branch is not one of the diverging branches",
        "die versie is niet een van de uiteenlopende versies",
    ),
    "msg.lease.set_aside_gone": (
        "that set-aside branch no longer exists",
        "die apart gezette versie bestaat niet meer",
    ),
    "msg.lease.kept_elsewhere": (
        "that branch is kept by {where}; delete it there",
        "die versie wordt bewaard door {where}; verwijder hem daar",
    ),
    "msg.restore.generic": (
        "That user name, password or recovery key is not right for this data.",
        "Die gebruikersnaam, dat wachtwoord of die herstelsleutel klopt niet voor deze gegevens.",
    ),
    "msg.restore.too_many": (
        "Too many wrong attempts. Sign in to cloud storage again.",
        "Te veel verkeerde pogingen. Log opnieuw in bij cloudopslag.",
    ),
    "msg.restore.not_in_account": (
        "that data is not in this cloud account",
        "die gegevens staan niet in dit cloudaccount",
    ),
    "msg.restore.no_data": (
        "that folder holds no autodo data",
        "die map bevat geen autodo-gegevens",
    ),
    "msg.restore.no_copy": (
        "that folder holds no complete copy of the data yet",
        "die map bevat nog geen volledige kopie van de gegevens",
    ),
    "msg.restore.holder_live": (
        "a new password can only be set while no other computer is making changes; {who} is making changes on {machine}",
        "een nieuw wachtwoord kan alleen worden ingesteld als geen andere computer wijzigingen maakt; {who} maakt wijzigingen op {machine}",
    ),
    "msg.restore.does_not_verify": (
        "the cloud copy does not verify: {problems}",
        "de kopie in de cloud klopt niet: {problems}",
    ),
    "msg.restore.unreadable": (
        "{label} could not be read: {error}",
        "{label} kon niet worden gelezen: {error}",
    ),
    "msg.restore.not_empty": ("{folder} is not empty", "{folder} is niet leeg"),
    "replace.connect_first": ("connect cloud storage first", "koppel eerst cloudopslag"),
    "replace.pick_other": (
        "pick one of the other autodo data folders in this account",
        "kies een van de andere autodo-gegevensmappen in dit account",
    ),
    "existing.take_over_box": (
        "{machine} made changes last; tick the box to take over the write lease from it",
        "{machine} heeft het laatst wijzigingen gemaakt; vink het vakje aan om het schrijfslot over te nemen",
    ),
    # ── core texts: lease, health, warnings, interview (#157) ───────────────
    "msg.lease.single": (
        "this instance holds the write lease (single instance)",
        "deze instantie heeft het schrijfslot (enige instantie)",
    ),
    "msg.warning.no_cloud": (
        "Your data exists only on this computer. Connect cloud storage so that losing this computer or its autodo volume doesn't lose it.",
        "Je gegevens staan alleen op deze computer. Koppel cloudopslag, zodat je ze niet kwijtraakt als deze computer of zijn autodo-volume verloren gaat.",
    ),
    "msg.warning.never_synced": (
        "Nothing has been synced to cloud storage yet.",
        "Er is nog niets naar cloudopslag gesynchroniseerd.",
    ),
    "msg.warning.sync_old": (
        "The last successful sync to cloud storage was at {at}, {hours} hours ago.",
        "De laatste geslaagde synchronisatie naar cloudopslag was op {at}, {hours} uur geleden.",
    ),
    "msg.warning.job_failed": (
        "Job {job} failed at {at}: {message}",
        "{job} is mislukt op {at}: {message}",
    ),
    "msg.health.no_cloud": (
        "no cloud storage is connected, so the data exists only on this computer",
        "er is geen cloudopslag gekoppeld, dus de gegevens staan alleen op deze computer",
    ),
    "msg.health.connect_cloud": (
        "connect it under Settings, Cloud storage (/settings/cloud)",
        "koppel het via Instellingen, Cloudopslag (/settings/cloud)",
    ),
    "msg.health.never_synced": (
        "nothing has been synced yet",
        "er is nog niets gesynchroniseerd",
    ),
    "msg.health.start_sync": (
        "start the sync on the Cloud storage page (/settings/cloud)",
        "start de synchronisatie op de pagina Cloudopslag (/settings/cloud)",
    ),
    "msg.health.sign_in_again_page": (
        "sign in again on the Cloud storage page (/settings/cloud)",
        "log opnieuw in op de pagina Cloudopslag (/settings/cloud)",
    ),
    "msg.health.see_sync": (
        "the latest sync failed, see Sync to cloud storage under Background jobs",
        "de laatste synchronisatie is mislukt, zie Synchroniseren met cloudopslag onder Achtergrondtaken",
    ),
    "msg.health.see_jobs": (
        "see Background jobs for what happened",
        "zie Achtergrondtaken voor wat er gebeurde",
    ),
    "msg.health.latest_failed": (
        "latest run failed: {jobs}",
        "laatste uitvoering mislukt: {jobs}",
    ),
    "msg.health.sync_old": (
        "the last successful sync was at {at}, {hours} hours ago",
        "de laatste geslaagde synchronisatie was op {at}, {hours} uur geleden",
    ),
    "msg.health.last_sync": ("last sync {at}", "laatste synchronisatie {at}"),
    "msg.health.no_job_failed": (
        "no job's latest run failed",
        "bij geen enkele taak is de laatste uitvoering mislukt",
    ),
    "msg.health.fix_jobs": (
        "fix the cause shown under Background jobs, then start the job again with Run now",
        "los de oorzaak op die onder Achtergrondtaken staat en start de taak daarna opnieuw met Nu uitvoeren",
    ),
    "msg.health.no_filesystem": (
        "no filesystem could be measured",
        "er kon geen bestandssysteem worden gemeten",
    ),
    "msg.health.free": ("{path}: {free} free ({percent}%)", "{path}: {free} vrij ({percent}%)"),
    "msg.health.free_space": (
        "free space on that filesystem",
        "maak ruimte vrij op dat bestandssysteem",
    ),
    "msg.health.runs_out": (
        "the database and sync fail when it runs out",
        "de database en de synchronisatie werken niet meer als de ruimte op is",
    ),
    "msg.health.where": ("stored in {location} ({driver})", "opgeslagen in {location} ({driver})"),
    "msg.health.mirrored": (
        "{location}, mirrored to {label} ({driver})",
        "{location}, gespiegeld naar {label} ({driver})",
    ),
    "msg.health.storage_problem": (
        "stored in {location} ({driver}): {problem}",
        "opgeslagen in {location} ({driver}): {problem}",
    ),
    "msg.health.read_back": (
        "an object read back differently than it was written",
        "een object werd anders teruggelezen dan het was geschreven",
    ),
    "msg.health.cannot_write": (
        "it cannot be written: {kind}: {error}",
        "er kan niet naar worden geschreven: {kind}: {error}",
    ),
    "msg.health.other_vault": (
        "its vault header belongs to another vault",
        "de kluiskop hoort bij een andere kluis",
    ),
    "msg.health.header_differs": (
        "the {header} in {label} differs from this vault's",
        "de {header} in {label} wijkt af van die van deze kluis",
    ),
    "msg.health.cannot_list": (
        "{label} can't be listed: {kind}: {error}",
        "de inhoud van {label} kan niet worden opgevraagd: {kind}: {error}",
    ),
    "msg.health.sign_in_again": ("sign in again", "log opnieuw in"),
    "msg.health.check_volume": (
        "check the volume, or the cloud storage connection",
        "controleer het volume of de koppeling met cloudopslag",
    ),
    "msg.health.crashed": (
        "the check itself failed: {error}",
        "de controle zelf is mislukt: {error}",
    ),
    "msg.health.report_bug": ("report this as a bug", "meld dit als fout"),
    "msg.interview.no_draft": (
        "I could not draft a charter yet: {reason}",
        "Ik kon nog geen beschrijving opstellen: {reason}",
    ),
}
