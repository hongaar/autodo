"""Texts for the `assistant` group while the translation is split across workers; merged into texts.py."""

TEXTS: dict[str, tuple[str, str]] = {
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
    "interview.purpose": ("What is this scope for?", "Waar is dit gebied voor?"),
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
        "Only an empty scope can be removed: move or delete what is in it first.",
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
}
