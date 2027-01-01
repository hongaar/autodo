import sys, re

src = open("gen.py").read()
HEAD = re.search(r"^HEAD='''(.*?)'''", src, re.S | re.M).group(1)
M = "font-family: 'DM Mono', monospace; font-size: 12px; letter-spacing: 0.08em; text-transform: uppercase"
out = sys.argv[1]
js = open("site.js").read()
PROPS = (
    '"nightShift":{"editor":"boolean","default":false},"stable":{"editor":"boolean","default":true}'
)


def page(title, body, w, h):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
{HEAD}
</helmet>
{body}
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{{PROPS},"$preview":{{"width":{w},"height":{h}}}}}'>
{js}</script>
</body>
</html>
"""


def nav(wide, here):
    links = (
        [
            ("The story", "#"),
            ("Connectors", "#"),
            ("Install", "#"),
            ("Commands", "#"),
            ("Changelog", "SiteChangelog.dc.html"),
            ("GitHub", "#"),
        ]
        if wide
        else [("Install", "#"), ("GitHub", "#")]
    )
    home = "SiteHome.dc.html" if wide else "SiteHomePhone.dc.html"
    items = "".join(
        f'<a href="{h}" style="text-decoration: {"underline" if t == here else "none"}; text-underline-offset: 5px; font-size: 17px">{t}</a>'
        for t, h in links
    )
    return f'''<div style="display: flex; justify-content: space-between; align-items: center; gap: 20px">
      <a href="{home}" style="text-decoration: none; font-weight: 700; font-size: {30 if wide else 26}px; letter-spacing: -0.02em">autodo</a>
      <div style="display: flex; gap: {28 if wide else 18}px; align-items: center">{items}</div>
    </div>'''


def installbox(wide):
    return f'''<div style="display: flex; flex-direction: column; gap: 10px">
      <div style="display: flex; gap: 6px; align-items: center">
        <sc-for list="{{{{oses}}}}" as="o" hint-placeholder-count="3">
          <button onClick="{{{{o.pick}}}}" aria-pressed="{{{{o.on}}}}" style="{M}; background: {{{{o.bg}}}}; color: {{{{o.fg}}}}; border: 2px solid {{{{ink}}}}; border-radius: 999px; padding: 6px 14px; min-height: 36px">{{{{o.label}}}}</button>
        </sc-for>
      </div>
      <sc-if value="{{{{hasCmd}}}}"><div style="display: flex; flex-direction: column; gap: 10px">
      <div style="display: flex; {"align-items: center" if wide else "flex-direction: column; align-items: stretch"}; gap: 12px; background: {{{{band}}}}; color: {{{{bandText}}}}; border-radius: 18px; padding: {"18px 20px" if wide else "16px 14px"}">
        <code title="One click selects the whole command" style="flex: 1; font-family: 'DM Mono', monospace; font-size: {16 if wide else 13}px; line-height: 1.5; overflow-wrap: anywhere; user-select: all; cursor: text">{{{{cmd}}}}</code>
      </div>
      <div style="font-size: 16px; line-height: 1.4">{{{{needs}}}} Click the command to select it. Already have Docker or Podman in WSL2 on Windows? This one works there too.</div>
      <a href="#" style="font-size: 16px">What happens next, step by step&nbsp;→</a>
      </div></sc-if>
      <sc-if value="{{{{isNas}}}}"><div style="display: flex; flex-direction: column; gap: 10px; font-size: 16px; line-height: 1.4">
        <span>Needs a Synology "+" model with Container Manager. No command this time: you paste one project file, and I move in. I'm always on there, and everyone at home can open me.</span>
        <a href="#">The whole move to a NAS, step by step&nbsp;→</a>
      </div></sc-if>
    </div>'''


def stampspan(rot="-3deg", color="{{stamp}}", size=13):
    return f"display: inline-block; rotate: {rot}; font-family: 'DM Mono', monospace; font-weight: 500; font-size: {size}px; letter-spacing: 0.08em; text-transform: uppercase; color: {color}; border: 2px solid {color}; border-radius: 6px; padding: 2px 8px"


def screen(wide, flip, inner, label, term=False):
    rot = "0deg" if not wide else ("-2deg" if flip else "2deg")
    shadow = "-10px 12px 0" if (wide and flip) else "10px 12px 0"
    bg = "{{band}}" if term else "{{paper}}"
    fg = "color: {{bandText}}; border-color: {{band}};" if term else ""
    return f'''<div aria-hidden="true" style="flex: {"0 0 400px" if wide else "none"}; rotate: {rot}; background: {bg}; border: 2px solid {{{{ink}}}}; {fg} border-radius: 32px; padding: 22px 20px 20px; display: flex; flex-direction: column; gap: 12px; box-shadow: {shadow} {{{{ink}}}}; font-size: 16px; line-height: 1.35">
        <span style="{M}">{label}</span>
        {inner}
      </div>'''


def chapter(wide, flip, kicker, anchor_title, paras, figure):
    P = f"font-size: {19 if wide else 17}px; line-height: 1.5; margin: 0"
    H2 = f"font-weight: 700; font-size: {44 if wide else 32}px; line-height: 1.05; letter-spacing: -0.02em; margin: 0 0 6px"
    tale = f'''<div style="flex: 1; min-width: 0; max-width: 600px; display: flex; flex-direction: column; gap: 16px">
        <span style="{M}">{kicker}</span>
        <h2 style="{H2}">{anchor_title}</h2>
        {"".join(f'<p style="{P}">{p}</p>' for p in paras)}
      </div>'''
    direction = ("row-reverse" if flip else "row") if wide else "column"
    return f'''<div style="display: flex; flex-direction: {direction}; align-items: {"center" if wide else "stretch"}; gap: {72 if wide else 36}px">
      {tale}
      {figure}
    </div>'''


def mini(edge, kind, title, why, btn, extra=""):
    return f'''<div style="background: {{{{sheet}}}}; border-left: 6px solid {edge}; border-radius: 18px; padding: 12px 14px; display: flex; flex-direction: column; gap: 5px">
          <span style="{M}; font-size: 11px">{kind}</span>
          <span style="font-weight: 600; font-size: 18px; line-height: 1.25">{title}</span>
          <span style="font-size: 15px; line-height: 1.35">{why}</span>{extra}
          <span style="align-self: flex-start; background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border-radius: 10px; padding: 6px 12px; font-weight: 600; font-size: 15px; margin-top: 4px">{btn}</span>
        </div>'''


def rows(items):
    body = "".join(
        f'''<div style="display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 10px 14px; {"border-top: 1px solid rgba(31,45,186,.25);" if i else ""} font-size: 15px"><span><b style="font-weight: 600; display: block">{a}</b>{b}</span><span style="{M}; font-size: 10px; white-space: nowrap">{c}</span></div>'''
        for i, (a, b, c) in enumerate(items)
    )
    return f'<div style="background: {{{{sheet}}}}; border-radius: 18px">{body}</div>'


def pill(t, on=False):
    style = "background: {{ink}}; color: {{paper}};" if on else ""
    return f'<span style="{M}; font-size: 11px; border: 2px solid {{{{ink}}}}; border-radius: 999px; padding: 4px 12px; {style}">{t}</span>'


def chip(t):
    return f'<span style="background: {{{{sheet}}}}; border-radius: 10px; padding: 4px 10px; font-size: 15px">{t}</span>'


def home(wide):
    pad = 64 if wide else 20
    sec = 120 if wide else 56
    H2 = f"font-weight: 700; font-size: {44 if wide else 32}px; line-height: 1.05; letter-spacing: -0.02em; margin: 0"
    P = f"font-size: {20 if wide else 17}px; line-height: 1.45; margin: 0"
    contents = [("Seven in the morning", "1"), ("The mail I read for you", "2"), ("The shoebox", "3"), ("Everything with a date", "4"), ("Where the money went", "5"), ("You can just ask", "6"), ("Four things I won't do", "×"), ("Who I talk to", "7"), ("Moving in", "8"), ("The small print", "A")]
    toc = "".join(
        f'<a href="#" style="display: flex; align-items: baseline; gap: 8px; text-decoration: none; font-size: 18px; padding: 3px 0"><span>{t}</span><span style="flex: 1; border-bottom: 2px dotted {{{{ink}}}}; opacity: .5"></span><span style="{M}; font-size: 14px">{n}</span></a>'
        for t, n in contents
    )
    today = screen(wide, False, f'''<span style="font-weight: 700; font-size: 38px; line-height: 1.02; letter-spacing: -0.02em">Mostly clear, Alex.</span>
        <span>Two things need you today. The rest is put away.</span>
        {mini("#2FC27D", "Bill · Household", "Tandartspraktijk Linde", "€ 86,40, due today.", "I paid it")}
        {mini("#4A9DFF", "Question · Business", "Studio Vos", "Can the hours for November be split over two projects?", "Answer")}
        <span style="font-size: 14px">Since yesterday I put away 23 mails and 4 papers, and matched 6 payments. <u>See what I did</u></span>''', "Today, Wed 9 Dec")
    steps = '<ol style="margin: 0; padding-left: 20px; font-size: 14px"><li>Open the parent portal.</li><li>Go to Contracts, then Renewal 2027.</li><li>Sign with the code they text you.</li></ol>'
    mail = screen(wide, True, rows([("De Kleine Beer", "Contract 2027", f'<span style="{stampspan(size=10)}">Todo</span>'), ("NS", "Travel summary November", "Filed"), ("Eneco", "Your bill for November", "Filed"), ("Webinar Weekly", "Last chance!!", "Put away")]) + mini("#2FC27D", "Todo · from a mail of 2 Dec", "Sign the daycare renewal", "Same days and hours, only the dates changed. Sign by 11 December.", "I've signed it", steps), "Mail")
    facts = "".join(f'<span style="{M}; font-size: 11px">{k}</span><span>{v}</span>' for k, v in [("From", "1 Jan 2027"), ("Price", "€ 9,12 per hour"), ("Notice", "1 month")])
    papers = screen(wide, False, f'''<div style="display: flex; flex-wrap: wrap; gap: 6px">{pill("Contracts", True)}{pill("Bills")}{pill("Tax")}{pill("School")}{pill("Receipts")}</div>
        <div style="background: {{{{sheet}}}}; border-radius: 18px; padding: 16px; display: flex; flex-direction: column; gap: 6px">
          <span style="{M}; font-size: 11px">De Kleine Beer · 2 Dec</span>
          <span style="font-weight: 600; font-size: 20px">Contract 2027</span>
          <span style="font-weight: 700; font-size: 32px; line-height: 1.05; letter-spacing: -0.02em">2 days a week</span>
          <div style="display: grid; grid-template-columns: auto 1fr; gap: 2px 16px; align-items: center; font-size: 15px; margin: 6px 0">{facts}</div>
          <span style="font-size: 14px">Filed in Household, Contracts, Daycare. It replaces the contract for 2026 once it's signed.</span>
        </div>''', "Papers · Household")
    money = screen(wide, False, f'''<span style="font-size: 22px; font-weight: 600; line-height: 1.2">€ 2.950 came in and € 1.360 went out. Groceries is at €&nbsp;312 of its €&nbsp;400. One payment needs you.</span>
        {rows([("Studio Vos", "Invoice 2026-029", "+ € 1.210,00"), ("Eneco", "Energy · comes back monthly", "− € 142,10"), ("Kantoorhal", "Receipt 48213", "− € 64,90")])}
        {mini("#4A9DFF", "Payment · 7 Dec", "€ 240 to Bakker Dakwerken", "A gutter repair. Home or business?", "Home")}''', "Money · December")
    week = rows([("Tue 8 · Tandartspraktijk Linde", "09:30, check-up", ""), ("Wed 9 · Parents' evening", "19:00, De Kleine Beer", f'<span style="{stampspan(size=10)}">Maybe</span>'), ("Fri 11 · Sign the daycare renewal", "Due today", f'<span style="{stampspan(size=10)}">Due</span>')])
    calendar = screen(wide, True, f'''{week}
        <div style="background: color-mix(in srgb, #4A9DFF 28%, {{{{sheet}}}}); border-left: 6px solid #4A9DFF; border-radius: 12px; padding: 8px 14px; display: flex; flex-direction: column; gap: 2px; font-size: 15px"><span style="{M}; font-size: 10px">Fri 11 to Sun 13</span><b style="font-weight: 600">Hotel De Duinroos, Terschelling</b><span style="font-size: 14px">Booking 4KX9TQ · 2 nights</span></div>
        <div style="background: {{{{sheet}}}}; border-left: 6px solid #4A9DFF; border-radius: 18px; padding: 12px 14px; display: flex; flex-direction: column; gap: 5px"><span style="{M}; font-size: 11px">Deadline · Household</span><span style="font-weight: 600; font-size: 18px">Noor's passport runs out</span><span style="font-size: 15px">On 2 April 2027. Book an appointment at the town hall in time.</span></div>
        <span style="font-size: 14px">Also in Proton Calendar and Google Calendar.</span>''', "Calendar · 7 to 13 Dec")
    ask = screen(wide, True, f'''<span style="align-self: flex-end; background: {{{{ink}}}}; color: {{{{paper}}}}; border-radius: 18px 18px 4px 18px; padding: 10px 14px; max-width: 85%">How much did I spend on energy this year?</span>
        <div style="{M}; font-size: 10px; display: flex; flex-direction: column; gap: 3px"><span>✓ Hid names before asking your AI</span><span>✓ Searched papers: 11 bills found</span><span>✓ Added up the 11 bills</span></div>
        <div style="background: {{{{sheet}}}}; border-radius: 18px; padding: 12px 14px"><b style="display: block; font-size: 30px; font-weight: 700; letter-spacing: -0.02em">€ 1.612,40</b>so far in 2026, over 11 Eneco bills. About € 9 a month more than last year.</div>
        <div style="display: flex; flex-wrap: wrap; gap: 6px">{pill("Papers · Eneco, November")}{pill("Money · Eneco, − € 142,10")}</div>''', "Find or ask")
    groups = [("Mail", ["Proton Bridge", "Gmail", "Any IMAP server"]), ("AI model", ["Ollama", "LM Studio", "OpenRouter", "Anthropic", "OpenAI"]), ("Cloud storage", ["Google Drive", "Proton Drive"]), ("Bank", ["Many banks, connected", "CAMT.053 files", "MT940 files"]), ("Calendar", ["Proton Calendar", "Google Calendar"]), ("This computer", ["Inbox folder", "Papers folder"])]
    conns = screen(wide, False, "".join(
        f'<div style="display: flex; flex-direction: column; gap: 6px; {"border-top: 2px solid {{ink}}; padding-top: 6px" if i else ""}"><span style="{M}; font-size: 11px">{g}</span><div style="display: flex; flex-wrap: wrap; gap: 6px">{"".join(chip(c) for c in cs)}</div></div>'
        for i, (g, cs) in enumerate(groups)
    ), "Connections")
    term = screen(wide, True, f'''<pre style="margin: 0; font-family: 'DM Mono', monospace; font-size: 13px; line-height: 1.7; white-space: pre-wrap; overflow-wrap: anywhere">$ {{{{termCmd}}}}
Installing autodo {{{{version}}}} with podman…
Signature verified.
autodo is running: https://localhost:8443/
(your one-time setup token)
Open the URL, enter the setup token,
and follow the wizard.</pre>''', "Terminal", term=True)
    S = lambda t: f"<b style=\"font-weight: 600\">{t}</b>"
    install_tale_extra = f'''<sc-if value="{{{{preview}}}}"><div style="border: 2px dashed {{{{ink}}}}; border-radius: 24px; padding: 18px 22px; display: flex; flex-direction: column; gap: 10px"><span style="{stampspan()}; align-self: flex-start">Preview</span><span style="font-size: 18px; line-height: 1.45">I have no stable release yet. The command below installs the preview, <b>{{{{version}}}}</b>. I'm good company already, but don't trust me with real data yet.</span></div></sc-if>
        {installbox(wide)}
        <div style="display: flex; flex-direction: column; gap: 10px; padding-top: 8px">
          <span style="font-size: 19px; line-height: 1.5">The newest me is <b>{{{{version}}}}</b>, from 2026-12-17<sc-if value="{{{{preview}}}}"> <span style="{stampspan()}">Preview</span></sc-if>. My favourite bit:</span>
          <span style="border-left: 6px solid {{{{hl}}}}; padding: 4px 0 4px 16px; font-size: 19px; font-style: italic">Connect your bank, and I fetch your payments every night. Many banks work already, and I can only look.</span>
          <a href="SiteChangelog.dc.html" style="font-size: 17px">Everything else that changed, in the changelog&nbsp;→</a>
        </div>'''
    install_ch = chapter(wide, True, "Chapter eight", "Moving in.", [
        "Moving in takes one command. I bring my own container and need very little furniture: Docker or Podman on Linux, or just WSL on Windows. A Synology NAS will do nicely too. No account, no administrator rights, no cloud service behind me.",
        "Then open me in your browser, and I'll walk you through the rest. Four questions, and the first morning report is on its way.",
    ], term).replace("</div>\n      \n", "</div>\n", 1)
    # put the install box and the newest release under the chapter's text
    install_ch = install_ch.replace("first morning report is on its way.</p>", "first morning report is on its way.</p>" + install_tale_extra, 1)
    cmds = [("autodo install", "Pulls me, checks my signature and starts me. Options: --channel stable|next, --port N, --lan, --papers DIR, --skip-signature-check."), ("autodo status", "Which version runs, on which channel, whether I'm healthy, and my address."), ("autodo open", "Opens me in your browser."), ("autodo token", "Prints the one-time setup token again."), ("autodo logs [-f]", "Shows my log; -f keeps following it."), ("autodo start · autodo stop", "Starts me, or lets me rest. Your data stays where it is."), ("autodo upgrade --check", "Says whether there's a newer me, and links to what changed."), ("autodo upgrade", "Copies your data first, then upgrades. If it fails, I roll back by myself."), ("autodo rollback", "Back to the version before the last upgrade, with the data from then."), ("autodo papers DIR|--none", "Keeps the readable copy of your papers in a folder, or stops."), ("autodo lan on|off", "Lets other devices at home reach me, or only this computer."), ("autodo uninstall [--purge]", "Removes me and keeps your data. --purge removes your data too."), ("autodo self-update", "Updates this autodo command itself."), ("autodo help", "All of the above, in the terminal.")]
    table = "".join(
        f'''<div style="display: flex; {"gap: 12px" if wide else "flex-direction: column; gap: 4px"}; padding: 10px 0; {"border-top: 1px solid rgba(31,45,186,.25);" if i else "border-top: 2px solid {{ink}};"} font-size: 16px; line-height: 1.4"><code style="font-family: 'DM Mono', monospace; font-size: 14px; {"flex: 0 0 240px" if wide else ""}">{c}</code><span>{d}</span></div>'''
        for i, (c, d) in enumerate(cmds)
    )
    code = lambda t: f"""<pre style="margin: 0; background: {{{{band}}}}; color: {{{{bandText}}}}; border-radius: 16px; padding: 16px 20px; font-family: 'DM Mono', monospace; font-size: {15 if wide else 12}px; line-height: 1.7; white-space: pre-wrap; overflow-wrap: anywhere">{t}</pre>"""
    planned = "".join(
        f'<div style="border: 2px dashed {{{{ink}}}}; border-radius: 18px; padding: 16px 18px 18px; display: flex; flex-direction: column; gap: 6px"><span style="font-weight: 600; font-size: 20px; line-height: 1.2">{{{{f.title}}}}</span><span style="font-size: 16px; line-height: 1.4">{{{{f.text}}}}</span></div>'
        for _ in [0]
    )
    grid3 = "display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px" if wide else "display: flex; flex-direction: column; gap: 10px"
    return f'''<div style="min-height: 100%; background: {{{{paper}}}}; color: {{{{ink}}}}; font-family: 'Fraunces', serif; font-variation-settings: 'SOFT' 100, 'WONK' 1; transition: background-color .4s, color .4s">
  <div style="max-width: 1152px; margin: 0 auto; padding: {28 if wide else 18}px {pad}px 0; display: flex; flex-direction: column; gap: {sec}px">
    <div style="display: flex; flex-direction: column; gap: {56 if wide else 32}px">
      {nav(wide, None)}
      <div style="display: flex; {"align-items: flex-start; gap: 64px" if wide else "flex-direction: column; gap: 36px"}">
        <div style="flex: 1; display: flex; flex-direction: column; gap: {24 if wide else 18}px; min-width: 0">
          <span style="{M}">A short story about admin</span>
          <h1 style="font-weight: 700; font-size: {84 if wide else 46}px; line-height: 0.98; letter-spacing: -0.03em; margin: 0">Once upon a pile of <span style="background: linear-gradient({{{{hl}}}}, {{{{hl}}}}) no-repeat 0 85% / 100% 62%; color: {{{{hlText}}}}; border-radius: 4px; padding: 0 10px; box-decoration-break: clone; -webkit-box-decoration-break: clone">envelopes.</span></h1>
          <p style="{P}; max-width: 560px">This is the story of a kitchen table, a stack of mail nobody wanted to open, and me. I'm autodo. I read the mail, file the papers, keep the dates and watch the money, so you get your evenings back.</p>
          <p style="{P}; max-width: 560px">I live on your own computer, and I speak English and Dutch. No account to make, no cloud of mine, nobody reading along.</p>
          <div style="display: flex; flex-wrap: wrap; gap: 14px 20px; align-items: center; font-size: 17px"><a href="#" style="background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border-radius: 12px; padding: 0 18px; min-height: 46px; display: inline-flex; align-items: center; font-weight: 600; text-decoration: none">Start reading</a><a href="#">Skip to the happy ending: install me&nbsp;→</a></div>
        </div>
        <div style="flex: {"0 0 380px" if wide else "none"}; rotate: {"1.5deg" if wide else "0deg"}; background: {{{{sheet}}}}; border: 2px solid {{{{ink}}}}; border-radius: 24px; padding: 26px; box-shadow: 10px 12px 0 {{{{ink}}}}; display: flex; flex-direction: column; gap: 4px">
          <span style="{M}; padding-bottom: 8px">Contents</span>
          {toc}
        </div>
      </div>
    </div>
    {chapter(wide, False, "Chapter one", "Seven in the morning.", ["Alex is making coffee. I've been up since six, reading. By the time the kettle clicks, I have one sentence ready: how things stand, and what needs Alex today.", "Not forty unread mails. <span style='background: linear-gradient({{hl}}, {{hl}}) no-repeat 0 85% / 100% 62%; color: {{hlText}}; border-radius: 4px; padding: 0 4px'>Two things.</span> A dentist's bill that's due, and a client with a question.", "The rest I've put away, and I say so: what I filed, what I matched, what I wasn't sure about. Everything I do goes on a receipt, and everything on it can be put back. Open any mail, paper or payment and its whole story is there: what happened, who did it, and why. I'm tidy, not bossy."], today)}
    {chapter(wide, True, "Chapter two", "The mail I read so you don't have to.", ["Most mail wants nothing from you. A newsletter, a parcel on its way, the fourth reminder about a webinar. I read it, file it in the right place and get out of the way.", "The mail that <span style='background: linear-gradient({{hl}}, {{hl}}) no-repeat 0 85% / 100% 62%; color: {{hlText}}; border-radius: 4px; padding: 0 4px'>does</span> want something becomes a card with one next step: pay this, sign that, answer them. I explain how, in plain steps taken from the mail itself.", "Then I wait for you. I never send a mail, and never delete one, on my own. And when <span style='background: linear-gradient({{hl}}, {{hl}}) no-repeat 0 85% / 100% 62%; color: {{hlText}}; border-radius: 4px; padding: 0 4px'>you</span> are the one waiting, for an answer to a mail you sent, I keep an eye out and nudge you after five days."], mail)}
    {chapter(wide, False, "Chapter three", "The shoebox.", ['Every home has one. The shoebox, the drawer, the folder called "Misc 2019". Somewhere in there is the one paper you need, and it knows you\'re looking.', "Drop letters, scans, contracts and receipts in, and I read them, give them a proper name and file them where you would look. When you need one again, ask, and I'll find it.", "Prefer ordinary files? I keep a readable copy in a folder or cloud storage of your choice. Move or rename something there and I follow along. The shoebox can retire."], papers)}
    {chapter(wide, True, "Chapter four", "Everything with a date.", ["A dentist on Tuesday. A hotel on the islands, Friday to Sunday. The daycare contract that must be signed by the eleventh. And Noor's passport, which quietly runs out in April.", "I find the dates in your mail and papers and put them in one calendar, a week at a time: appointments, bookings with their reference and seats, and everything that's due. When I'm not sure, I say <span style='background: linear-gradient({{hl}}, {{hl}}) no-repeat 0 85% / 100% 62%; color: {{hlText}}; border-radius: 4px; padding: 0 4px'>Maybe</span>, and you decide.", "Rather look in the calendar app you already use? Proton Calendar and Google Calendar can subscribe to mine, and it keeps itself up to date."], calendar)}
    {chapter(wide, False, "Chapter five", "Where the money went.", ["Connect your bank and I fetch your payments every night, or drop in the statement files you download. I tell you what came in and what went out, in a few sentences instead of a spreadsheet with forty columns.", "I match payments to bills and receipts, so a paid bill quietly leaves your list. I sort every payment into a category, show how each stands against the monthly limit you set, and notice what comes back: the gym, the energy contract, the phone plan that quietly went up.", "One thing I can't do with money is move it. Not even a little. I can only look."], money)}
    {chapter(wide, True, "Chapter six", "You can just ask.", ["It's eleven at night and Alex wonders: how much did we spend on energy this year? When does Noor's passport run out? Did that client ever pay?", "Ask me in plain words, as in a chat. You watch each step while I work it out, can stop me halfway, and ask on underneath. I say where I found it, so you never have to take my word for it.", "Before anything goes to an AI model, I hide names and account numbers. The model gets the question, not your life story."], ask)}
  </div>

  <div style="margin-top: {sec}px; background: {{{{band}}}}; color: {{{{bandText}}}}; transition: background-color .4s, color .4s">
    <div style="max-width: 1152px; margin: 0 auto; padding: {72 if wide else 44}px {pad}px; display: flex; flex-direction: column; gap: {32 if wide else 22}px">
      <span style="{M}">An interlude</span>
      <h2 style="{H2}">Four things I will never do.</h2>
      <div style="display: flex; flex-direction: column">
        <sc-for list="{{{{nevers}}}}" as="n" hint-placeholder-count="4">
          <div style="display: flex; align-items: baseline; gap: {20 if wide else 12}px; padding: {16 if wide else 12}px 0; border-top: 1px solid {{{{bandText}}}}">
            <span style="flex: 0 0 auto; {stampspan("-4deg", "{{bandStamp}}")}">Never</span>
            <span style="font-size: {24 if wide else 18}px; line-height: 1.3">I never {{{{n.text}}}}</span>
          </div>
        </sc-for>
      </div>
    </div>
  </div>

  <div style="max-width: 1152px; margin: 0 auto; padding: {sec}px {pad}px {40 if wide else 28}px; display: flex; flex-direction: column; gap: {sec}px">
    {chapter(wide, False, "Chapter seven", "Who I talk to.", ["I'm not much of a talker, but I do know a few people. You introduce us once, in the browser, and I take it from there.", f"Your {S('mailbox')}: Proton Mail through Proton Bridge, Gmail, or any other IMAP server.", f"An {S('AI model')} of your choice: Ollama or LM Studio on your own computer, or OpenRouter, Anthropic or OpenAI online. One model does all my thinking.", f"{S('Cloud storage')} for an encrypted copy of everything, every fifteen minutes: Google Drive or Proton Drive. Plus a printed recovery sheet, for the day a laptop falls in the bath.", f"Your {S('bank')}, only ever to look: many banks connect directly, and for any other bank there are the statement files (CAMT.053 or MT940) you download yourself. And a {S('folder')} on your computer for papers that don't come by mail.", f"Your {S('calendar app')}: Proton Calendar or Google Calendar, which reach my calendar through Tailscale, and only that."], conns)}
    {install_ch}
    <div style="display: flex; flex-direction: column; gap: 24px">
      <span style="{M}">To be continued</span>
      <h2 style="{H2}">The next chapters, still being written.</h2>
      <div style="{grid3}">
        <sc-for list="{{{{coming}}}}" as="f" hint-placeholder-count="4">{planned}</sc-for>
      </div>
    </div>
    <div style="display: flex; flex-direction: column; gap: 24px">
      <span style="{M}">Appendix</span>
      <h2 style="{H2}">The small print: every command.</h2>
      <p style="{P}; max-width: 560px">Once I've moved in, the <code style="font-family: 'DM Mono', monospace">autodo</code> command looks after me. Here is all of it, nothing hidden in a footnote.</p>
      <div style="background: {{{{sheet}}}}; border-radius: 24px; padding: {26 if wide else 20}px; display: flex; flex-direction: column; gap: 14px">
        <div>{table}</div>
        <span style="font-size: 16px">I never upgrade myself: you decide when. The launcher talks only to Docker or Podman and only touches what it made.</span>
      </div>
      <div style="background: {{{{sheet}}}}; border-radius: 24px; padding: {26 if wide else 20}px; display: flex; flex-direction: column; gap: 14px">
        <span style="font-weight: 600; font-size: 24px">Check the download</span>
        <span style="font-size: 18px">The install scripts and the autodo command are listed in SHA256SUMS:</span>
        {code("curl -fsSLO https://autodo.now/install.sh\ncurl -fsSL https://autodo.now/SHA256SUMS | sha256sum -c --ignore-missing")}
        <span style="font-size: 18px">Every image is signed in the open by the release workflow with cosign. With cosign installed, autodo install and autodo upgrade check it themselves.</span>
      </div>
    </div>
    <div style="display: flex; flex-direction: column; gap: 20px; {"align-items: center; text-align: center" if wide else ""}">
      <span style="{M}">The end (for now)</span>
      <h2 style="{H2}; font-size: {64 if wide else 38}px">Write the next chapter.</h2>
      <p style="{P}; max-width: 600px">I'm open source, built in the open, under the AGPL. Found a bug, a typo, or a better joke than mine? Pull up a chair.</p>
      <div style="display: flex; flex-wrap: wrap; gap: 14px 20px; align-items: center; font-size: 17px"><a href="#" style="background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border-radius: 12px; padding: 0 18px; min-height: 46px; display: inline-flex; align-items: center; font-weight: 600; text-decoration: none">autodo on GitHub</a><a href="#">How to contribute&nbsp;→</a></div>
    </div>
    <div style="display: flex; justify-content: space-between; gap: 16px; flex-wrap: wrap; border-top: 2px solid {{{{ink}}}}; padding-top: 18px; {M}">
      <span>autodo · open source · no cookies, no scripts, no counting</span>
      <span style="display: flex; gap: 20px"><a href="#">Install</a><a href="SiteChangelog.dc.html">Changelog</a><a href="#">GitHub</a></span>
    </div>
  </div>
</div>'''


def column(here, title, intro, side, sheets):
    """The Install layout: a short introduction on the left, one column of sheets on the right."""
    return f"""<div style="min-height: 100%; background: {{{{paper}}}}; color: {{{{ink}}}}; font-family: 'Fraunces', serif; font-variation-settings: 'SOFT' 100, 'WONK' 1; transition: background-color .4s, color .4s">
  <div style="max-width: 1152px; margin: 0 auto; padding: 28px 64px 40px; display: flex; flex-direction: column; gap: 48px">
    {nav(True, here)}
    <div style="display: flex; gap: 64px; align-items: flex-start">
      <div style="flex: 0 0 300px; display: flex; flex-direction: column; gap: 16px">
        <h1 style="font-weight: 700; font-size: 64px; line-height: 0.98; letter-spacing: -0.03em; margin: 0">{title}</h1>
        {intro}
        <div style="display: flex; flex-direction: column; gap: 6px; padding-top: 8px; {M}">{side}</div>
      </div>
      <div style="flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 16px">{sheets}</div>
    </div>
    <div style="display: flex; justify-content: space-between; gap: 16px; border-top: 2px solid {{{{ink}}}}; padding-top: 18px; {M}">
      <span>autodo · open source · no cookies, no scripts, no counting</span>
      <span style="display: flex; gap: 20px"><a href="SiteHome.dc.html">Home</a><a href="SiteHome.dc.html">Install</a><a href="SiteChangelog.dc.html">Changelog</a><a href="#">GitHub</a></span>
    </div>
  </div>
</div>"""


def changelog():
    H2 = "font-weight: 700; font-size: 32px; line-height: 1.1; letter-spacing: -0.02em; margin: 0"
    P = "font-size: 18px; line-height: 1.45; margin: 0"
    stampP = "rotate: -3deg; font-family: 'DM Mono', monospace; font-weight: 500; font-size: 13px; letter-spacing: 0.08em; text-transform: uppercase; color: {{stamp}}; border: 2px solid {{stamp}}; border-radius: 6px; padding: 2px 8px"

    def release(v, date, groups):
        body = "".join(
            f'''<div style="display: flex; flex-direction: column; gap: 8px"><span style="{M}">{g}</span><ul style="margin: 0; padding-left: 20px; display: flex; flex-direction: column; gap: 8px">{"".join(f'<li style="{P}">{i}</li>' for i in items)}</ul></div>'''
            for g, items in groups
        )
        return f'''<div style="background: {{{{sheet}}}}; border-radius: 24px; padding: 26px; display: flex; flex-direction: column; gap: 16px">
          <div style="display: flex; align-items: baseline; gap: 14px; flex-wrap: wrap"><h2 style="{H2}">{v}</h2><span style="{M}">{date}</span><span style="{stampP}">Preview</span></div>
          {body}
        </div>'''

    sheets = release(
        "1.0.0-rc.7",
        "10 Dec 2026",
        [
            (
                "Heads-up",
                [
                    "Areas are a simple list now. A new install starts with one area, Household, which you can rename.",
                    "I have a new look: Today, Mail, Papers, Money and Find or ask, with the Back office and Settings in your menu.",
                ],
            )
        ],
    ) + release(
        "1.0.0-rc.6",
        "9 Dec 2026",
        [
            (
                "New",
                [
                    "The <code style=\"font-family: 'DM Mono', monospace; font-size: 16px\">autodo token</code> command prints the setup token again."
                ],
            ),
            (
                "Fixed",
                [
                    "On Windows, the PowerShell window you install me from stays open when the installer finishes."
                ],
            ),
        ],
    )
    intro = f'<p style="{P}">What changed in each release, newest first. Previews are on the <code style="font-family: \'DM Mono\', monospace; font-size: 16px">next</code> channel and carry a stamp.</p>'
    side = '<a href="#">1.0.0-rc.7</a><a href="#">1.0.0-rc.6</a><a href="#">1.0.0-rc.5</a><a href="#">Older</a>'
    return column("Changelog", "What changed.", intro, side, sheets)


def notfound():
    P = "font-size: 18px; line-height: 1.45; margin: 0"
    sheet = f'''<div style="background: {{{{sheet}}}}; border-radius: 24px; padding: 26px; display: flex; flex-direction: column; gap: 14px">
      <span style="align-self: flex-start; rotate: -3deg; font-family: 'DM Mono', monospace; font-weight: 500; font-size: 13px; letter-spacing: 0.08em; text-transform: uppercase; color: {{{{stamp}}}}; border: 2px solid {{{{stamp}}}}; border-radius: 6px; padding: 2px 8px">Not found</span>
      <p style="{P}">There's no page at this address. It may have moved, or the link has a typo.</p>
      <div style="display: flex; flex-wrap: wrap; gap: 14px 20px; align-items: center; font-size: 17px">
        <a href="SiteHome.dc.html" style="background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border-radius: 12px; padding: 0 18px; min-height: 46px; display: inline-flex; align-items: center; font-weight: 600; text-decoration: none">Go to the home page</a>
        <a href="SiteHome.dc.html">Install me</a><a href="SiteChangelog.dc.html">Changelog</a>
      </div>
    </div>'''
    return column(
        None,
        "I can't find that.",
        f'<p style="{P}">I file things for a living, but this page isn\'t anywhere.</p>',
        "",
        sheet,
    )


open(out + "/SiteChangelog.dc.html", "w").write(
    page("autodo.now, changelog", changelog(), 1280, 742)
)
open(out + "/Site404.dc.html", "w").write(page("autodo.now, not found", notfound(), 1280, 455))
H = dict(
    SiteHome=int(sys.argv[2]) if len(sys.argv) > 2 else 7940,
    SiteHomePhone=int(sys.argv[3]) if len(sys.argv) > 3 else 12140,
)
open(out + "/SiteHome.dc.html", "w").write(
    page("autodo.now, home", home(True), 1280, H["SiteHome"])
)
open(out + "/SiteHomePhone.dc.html", "w").write(
    page("autodo.now, home on a phone", home(False), 390, H["SiteHomePhone"])
)
