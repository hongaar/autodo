"""Texts for the `system` group while the translation is split across workers; merged into texts.py."""

TEXTS: dict[str, tuple[str, str]] = {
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
        "This instance has no users yet. Enter the setup token from the container log ({command}) and choose the first user's name and password.",
        "Deze instantie heeft nog geen gebruikers. Voer het setuptoken uit het containerlog in ({command}) en kies de naam en het wachtwoord van de eerste gebruiker.",
    ),
    "setup.create_user": ("Create user", "Gebruiker maken"),
    "setup.trust_link": ("Trust this instance", "Deze instantie vertrouwen"),
    "setup.certificate_warning": (
        "Your browser warns about the certificate until you trust this instance's certificate authority: see {link}.",
        "Je browser waarschuwt voor het certificaat tot je de certificaatautoriteit van deze instantie vertrouwt: zie {link}.",
    ),
    "setup_token.intro": (
        "Enter the setup token from the container log ({command}).",
        "Voer het setuptoken uit het containerlog in ({command}).",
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
        "You can change this later under Settings › Name and home network.",
        "Je kunt dit later wijzigen onder Instellingen › Naam en thuisnetwerk.",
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
}
