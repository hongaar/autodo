"""Texts for the `messages` group while the translation is split across workers; merged into texts.py."""

TEXTS: dict[str, tuple[str, str]] = {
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
    "msg.archive.folder_holds": ("the folder {path} holds {held}", "de map {path} bevat {held}"),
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
    "msg.assistant.action_is": ("this action is {state}", "deze actie is {state}"),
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
        "choose a scope for the conversation",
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
        "“{amount}” is geen bedrag zoals 123.45",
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
        "choose the scope new mail goes to",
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
    "msg.scopes.needs_name": ("a scope needs a name", "een gebied heeft een naam nodig"),
    "msg.scopes.name_long": (
        "a scope name has at most {max} characters",
        "de naam van een gebied heeft hoogstens {max} tekens",
    ),
    "msg.scopes.name_taken": (
        "a scope named {name} already exists",
        "er bestaat al een gebied met de naam {name}",
    ),
    "msg.scopes.charter_long": (
        "a charter has at most {max} characters",
        "een beschrijving heeft hoogstens {max} tekens",
    ),
    "msg.scopes.no_parent": (
        "there is no such parent scope",
        "dit bovenliggende gebied bestaat niet",
    ),
    "msg.scopes.move_under_self": (
        "a scope cannot move under itself or one of its descendants",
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
    "msg.net_worth.bad_date": (
        "{what}: a date like 2027-01-31, please",
        "{what}: graag een datum zoals 2027-01-31",
    ),
    "msg.net_worth.negative": (
        "{what}: {amount} is negative; enter the amount without a sign",
        "{what}: {amount} is negatief; vul het bedrag in zonder teken",
    ),
    "msg.net_worth.name_length": (
        "a holding needs a name of 1 to {max} characters",
        "een bezit heeft een naam van 1 tot {max} tekens nodig",
    ),
    "msg.net_worth.bad_kind": (
        "“{kind}” is not a kind of holding: asset, liability or pension",
        "“{kind}” is geen soort bezit: bezitting, schuld of pensioen",
    ),
    # The same noun twice: a regex group name can occur only once, hence {noun} and {noun2}.
    # The Dutch leaves out the English nouns.
    "msg.net_worth.valuations_left": (
        "{name} still has {left} {noun}; undo the {noun2} first",
        "{name} heeft nog {left} waardering(en); maak die eerst ongedaan",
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
    "msg.scopes.no_scope": ("there is no such scope", "dit gebied bestaat niet"),
    # {s} and {s2} are the English plural endings; the Dutch leaves them out.
    "msg.scopes.not_empty": (
        "{name} has {children} child scope{s} and {items} item{s2}; move or remove them first",
        "{name} heeft {children} subgebied(en) en {items} item(s); verplaats of verwijder die "
        "eerst",
    ),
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
        "memory.change is off in this scope",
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
}
