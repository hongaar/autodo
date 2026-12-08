"""Texts for the `ui` group while the translation is split across workers; merged into texts.py."""

TEXTS: dict[str, tuple[str, str]] = {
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
        "archive invoices contracts letters receipts files",
        "archief facturen contracten brieven bonnen bestanden",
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
    "glossary.workload.redact.entities.desc": (
        "Finds names, addresses and amounts so they are hidden before anything goes to cloud AI.",
        "Vindt namen, adressen en bedragen, zodat ze verborgen zijn voordat er iets naar cloud-AI "
        "gaat.",
    ),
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
    # ── ui.html ──
    "ui.explain_more": ("Explain more", "Meer uitleg"),
    "ui.advanced": ("Advanced", "Geavanceerd"),
    "ui.changed": ("{n} changed", "{n} gewijzigd"),
    "ui.technical_details": ("Technical details", "Technische details"),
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
}
