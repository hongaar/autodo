import sys, re
src = open('gen.py').read()
HEAD = re.search(r"^HEAD='''(.*?)'''", src, re.S | re.M).group(1)
M = "font-family: 'DM Mono', monospace; font-size: 12px; letter-spacing: 0.08em; text-transform: uppercase"
out = sys.argv[1]
js = open('site.js').read()
PROPS = '"nightShift":{"editor":"boolean","default":false}'
def page(title, body, w, h):
    return f'''<!doctype html>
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
'''
def nav(wide, here):
    links = [("How it works","#"),("What I do","#"),("Install","SiteInstall.dc.html"),("Changelog","#"),("GitHub","#")] if wide else [("Install","#"),("GitHub","#")]
    home = "SiteHome.dc.html" if wide else "SiteHomePhone.dc.html"
    items = "".join(f'<a href="{h}" style="text-decoration: {"underline" if t==here else "none"}; text-underline-offset: 5px; font-size: 17px">{t}</a>' for t,h in links)
    return f'''<div style="display: flex; justify-content: space-between; align-items: center; gap: 20px">
      <a href="{home}" style="text-decoration: none; font-weight: 700; font-size: {30 if wide else 26}px; letter-spacing: -0.02em">autodo</a>
      <div style="display: flex; gap: {28 if wide else 18}px; align-items: center">{items}</div>
    </div>'''
def installbox(wide):
    return f'''<div style="display: flex; flex-direction: column; gap: 10px">
      <div style="display: flex; gap: 6px; align-items: center">
        <sc-for list="{{{{oses}}}}" as="o" hint-placeholder-count="2">
          <button onClick="{{{{o.pick}}}}" aria-pressed="{{{{o.on}}}}" style="{M}; background: {{{{o.bg}}}}; color: {{{{o.fg}}}}; border: 2px solid {{{{ink}}}}; border-radius: 999px; padding: 6px 14px; min-height: 36px">{{{{o.label}}}}</button>
        </sc-for>
      </div>
      <div style="display: flex; {'align-items: center' if wide else 'flex-direction: column; align-items: stretch'}; gap: 12px; background: {{{{band}}}}; color: {{{{bandText}}}}; border-radius: 18px; padding: {'10px 10px 10px 20px' if wide else '16px 14px 14px'}">
        <code style="flex: 1; font-family: 'DM Mono', monospace; font-size: {16 if wide else 13}px; line-height: 1.5; overflow-wrap: anywhere">{{{{cmd}}}}</code>
        <button onClick="{{{{copy}}}}" class="{{{{copyCls}}}}" style="background: #FFF04D; color: #1F2DBA; border: 0; border-radius: 12px; padding: 0 20px; min-height: 46px; font-weight: 600; font-size: 17px">{{{{copyLabel}}}}</button>
      </div>
      <div style="font-size: 16px; line-height: 1.4">{{{{needs}}}} <a href="{'SiteInstall.dc.html' if wide else '#'}">Other ways, upgrades and checking the download&nbsp;→</a></div>
    </div>'''
def report(wide):
    card = lambda edge, kind, title, why, btn: f'''<div style="background: {{{{sheet}}}}; border-left: 6px solid {edge}; border-radius: 18px; padding: 12px 14px; display: flex; flex-direction: column; gap: 5px">
          <span style="{M}; font-size: 11px">{kind}</span>
          <span style="font-weight: 600; font-size: 18px; line-height: 1.25">{title}</span>
          <span style="font-size: 15px; line-height: 1.35">{why}</span>
          <span style="align-self: flex-start; background: #FFF04D; color: #1F2DBA; border-radius: 10px; padding: 6px 12px; font-weight: 600; font-size: 15px; margin-top: 4px">{btn}</span>
        </div>'''
    return f'''<div aria-hidden="true" style="rotate: {'2deg' if wide else '0deg'}; background: {{{{paper}}}}; border: 2px solid {{{{ink}}}}; border-radius: 32px; padding: 24px 20px 20px; display: flex; flex-direction: column; gap: 12px; box-shadow: 10px 12px 0 {{{{ink}}}}; {'width: 360px; flex: 0 0 auto' if wide else ''}">
        <span style="{M}">Today, Wed 9 Dec</span>
        <span style="font-weight: 700; font-size: 38px; line-height: 1.02; letter-spacing: -0.02em">Mostly clear, Alex.</span>
        <span style="font-size: 17px; line-height: 1.35">Two things need you today. The rest is put away.</span>
        {card('#2FC27D','Bill · Household','Tandartspraktijk Linde','€ 86,40, due today.','I paid it')}
        {card('#4A9DFF','Question · Business','Studio Vos','Can the hours for November be split over two projects?','Answer')}
        <span style="font-size: 15px; line-height: 1.4; padding-top: 4px">Since yesterday I filed 23 mails and 4 papers, and matched 6 payments. <u>See what I did</u></span>
      </div>'''
def home(wide):
    pad = 64 if wide else 20
    h1 = 84 if wide else 46
    h2 = 44 if wide else 32
    sec = 96 if wide else 56
    grid3 = "display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px" if wide else "display: flex; flex-direction: column; gap: 10px"
    grid2 = "display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px" if wide else "display: flex; flex-direction: column; gap: 10px"
    H2 = f"font-weight: 700; font-size: {h2}px; line-height: 1.05; letter-spacing: -0.02em; margin: 0"
    P = f"font-size: {20 if wide else 17}px; line-height: 1.45; margin: 0"
    return f'''<div style="min-height: 100%; background: {{{{paper}}}}; color: {{{{ink}}}}; font-family: 'Fraunces', serif; font-variation-settings: 'SOFT' 100, 'WONK' 1; transition: background-color .4s, color .4s">
  <div style="max-width: 1152px; margin: 0 auto; padding: {28 if wide else 18}px {pad}px 0; display: flex; flex-direction: column; gap: {sec}px">
    <div style="display: flex; flex-direction: column; gap: {56 if wide else 32}px">
      {nav(wide, None)}
      <div style="display: flex; {'align-items: flex-start; gap: 64px' if wide else 'flex-direction: column; gap: 36px'}">
        <div style="flex: 1; display: flex; flex-direction: column; gap: {24 if wide else 18}px; min-width: 0">
          <span style="{M}">Your admin, on your own computer</span>
          <h1 style="font-weight: 700; font-size: {h1}px; line-height: 0.98; letter-spacing: -0.03em; margin: 0">Your admin, <span style="background: #FFF04D; color: #1F2DBA; border-radius: 10px; padding: 0 10px; box-decoration-break: clone; -webkit-box-decoration-break: clone">handled.</span></h1>
          <p style="{P}; max-width: 560px">I'm autodo. I read your mail, file your papers and keep an eye on your money. Every morning I tell you in one sentence how things stand, and what needs you.</p>
          <p style="{P}; max-width: 560px">I run on your own computer. Your data stays there unless you say otherwise.</p>
          <div style="padding-top: 8px; max-width: 600px">{installbox(wide)}</div>
        </div>
        {report(wide)}
      </div>
    </div>

    <div style="display: flex; {'gap: 64px; align-items: flex-start' if wide else 'flex-direction: column; gap: 20px'}">
      <div style="flex: 1; display: flex; flex-direction: column; gap: 16px">
        <span style="{M}">A report, not an inbox</span>
        <h2 style="{H2}">One sentence tells you how your admin stands.</h2>
        <p style="{P}">You don't open me to work through a list. You open me to hear the weather. On most days the answer is short, and you close me again.</p>
      </div>
      <div style="flex: 1; background: {{{{sheet}}}}; border-radius: 24px; padding: 6px 22px; display: flex; flex-direction: column">
        <sc-for list="{{{{words}}}}" as="x" hint-placeholder-count="5">
          <div style="border-top: {{{{x.line}}}}; padding: 14px 0; display: flex; {'align-items: baseline; gap: 18px' if wide else 'flex-direction: column; gap: 2px'}">
            <span style="flex: {'0 0 190px' if wide else 'none'}; font-weight: 700; font-size: 24px; letter-spacing: -0.01em">{{{{x.w}}}}.</span>
            <span style="font-size: 17px; line-height: 1.35">{{{{x.t}}}}</span>
          </div>
        </sc-for>
      </div>
    </div>

    <div style="display: flex; flex-direction: column; gap: 24px">
      <span style="{M}">How it works</span>
      <div style="{grid3}">
        <sc-for list="{{{{steps}}}}" as="st" hint-placeholder-count="3">
          <div style="background: {{{{sheet}}}}; border-radius: 24px; padding: 22px; display: flex; flex-direction: column; gap: 10px">
            <span style="font-weight: 700; font-size: 56px; line-height: 0.9; letter-spacing: -0.03em">{{{{st.n}}}}</span>
            <span style="font-weight: 600; font-size: 22px; line-height: 1.2">{{{{st.title}}}}</span>
            <span style="font-size: 17px; line-height: 1.4">{{{{st.text}}}}</span>
          </div>
        </sc-for>
      </div>
    </div>

    <div style="display: flex; flex-direction: column; gap: 24px">
      <div style="display: flex; flex-direction: column; gap: 12px">
        <span style="{M}">What I do today</span>
        <h2 style="{H2}">I do the filing. You get the two things that need you.</h2>
      </div>
      <div style="{grid3}">
        <sc-for list="{{{{does}}}}" as="f" hint-placeholder-count="6">
          <div style="background: {{{{sheet}}}}; border-left: 6px solid {{{{f.edge}}}}; border-radius: 18px; padding: 18px 18px 20px; display: flex; flex-direction: column; gap: 8px">
            <span style="font-weight: 600; font-size: 21px; line-height: 1.2">{{{{f.title}}}}</span>
            <span style="font-size: 16px; line-height: 1.4">{{{{f.text}}}}</span>
          </div>
        </sc-for>
      </div>
      <span style="{M}; padding-top: 16px">Coming next</span>
      <div style="{grid2}">
        <sc-for list="{{{{coming}}}}" as="f" hint-placeholder-count="4">
          <div style="border: 2px dashed {{{{ink}}}}; border-radius: 18px; padding: 16px 18px 18px; display: flex; flex-direction: column; gap: 6px">
            <span style="font-weight: 600; font-size: 20px; line-height: 1.2">{{{{f.title}}}}</span>
            <span style="font-size: 16px; line-height: 1.4">{{{{f.text}}}}</span>
          </div>
        </sc-for>
      </div>
    </div>
  </div>

  <div style="margin-top: {sec}px; background: {{{{band}}}}; color: {{{{bandText}}}}; transition: background-color .4s, color .4s">
    <div style="max-width: 1152px; margin: 0 auto; padding: {72 if wide else 44}px {pad}px; display: flex; flex-direction: column; gap: {32 if wide else 22}px">
      <h2 style="{H2}">What I will never do</h2>
      <div style="display: flex; flex-direction: column">
        <sc-for list="{{{{nevers}}}}" as="n" hint-placeholder-count="4">
          <div style="display: flex; align-items: baseline; gap: {20 if wide else 12}px; padding: {16 if wide else 12}px 0; border-top: 1px solid {{{{bandText}}}}">
            <span style="flex: 0 0 auto; rotate: -4deg; font-family: 'DM Mono', monospace; font-weight: 500; font-size: 13px; letter-spacing: 0.08em; text-transform: uppercase; color: {{{{bandStamp}}}}; border: 2px solid {{{{bandStamp}}}}; border-radius: 6px; padding: 2px 8px">Never</span>
            <span style="font-size: {24 if wide else 18}px; line-height: 1.3">I never {{{{n.text}}}}</span>
          </div>
        </sc-for>
      </div>
    </div>
  </div>

  <div style="max-width: 1152px; margin: 0 auto; padding: {72 if wide else 44}px {pad}px {40 if wide else 28}px; display: flex; flex-direction: column; gap: {48 if wide else 32}px">
    <div style="display: flex; flex-direction: column; gap: 20px; {'align-items: center; text-align: center' if wide else ''}">
      <h2 style="{H2}; font-size: {64 if wide else 38}px">All clear starts here.</h2>
      <div style="width: 100%; max-width: 640px; text-align: left">{installbox(wide)}</div>
    </div>
    <div style="display: flex; justify-content: space-between; gap: 16px; flex-wrap: wrap; border-top: 2px solid {{{{ink}}}}; padding-top: 18px; {M}">
      <span>autodo · open source</span>
      <span style="display: flex; gap: 20px"><a href="#">Install</a><a href="#">Changelog</a><a href="#">GitHub</a></span>
    </div>
  </div>
</div>'''
def install():
    H2 = "font-weight: 700; font-size: 32px; line-height: 1.1; letter-spacing: -0.02em; margin: 0"
    P = "font-size: 18px; line-height: 1.45; margin: 0"
    code = lambda t: f'''<pre style="margin: 0; background: {{{{band}}}}; color: {{{{bandText}}}}; border-radius: 16px; padding: 16px 20px; font-family: 'DM Mono', monospace; font-size: 15px; line-height: 1.7; white-space: pre-wrap; overflow-wrap: anywhere">{t}</pre>'''
    sheet = lambda inner: f'''<div style="background: {{{{sheet}}}}; border-radius: 24px; padding: 26px; display: flex; flex-direction: column; gap: 14px">{inner}</div>'''
    return f'''<div style="min-height: 100%; background: {{{{paper}}}}; color: {{{{ink}}}}; font-family: 'Fraunces', serif; font-variation-settings: 'SOFT' 100, 'WONK' 1; transition: background-color .4s, color .4s">
  <div style="max-width: 1152px; margin: 0 auto; padding: 28px 64px 40px; display: flex; flex-direction: column; gap: 48px">
    {nav(True, "Install")}
    <div style="display: flex; gap: 64px; align-items: flex-start">
      <div style="flex: 0 0 300px; display: flex; flex-direction: column; gap: 16px; position: sticky; top: 28px">
        <h1 style="font-weight: 700; font-size: 64px; line-height: 0.98; letter-spacing: -0.03em; margin: 0">Install me.</h1>
        <p style="{P}">I run in one container on your own computer. You need Docker or Podman, or on Windows just WSL.</p>
        <p style="{P}">Once I run, open me in your browser and I'll walk you through the rest.</p>
        <div style="display: flex; flex-direction: column; gap: 6px; padding-top: 8px; {M}">
          <a href="#">Linux</a><a href="#">Windows</a><a href="#">Upgrade, roll back, remove</a><a href="#">Check the download</a><a href="#">Without the installer</a>
        </div>
      </div>
      <div style="flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 16px">
        {sheet(f'<h2 style="{H2}">Linux</h2>' + code('curl -fsSL https://autodo.now/install.sh | sh') + f'<p style="{P}">This puts the <code style="font-family: \'DM Mono\', monospace; font-size: 16px">autodo</code> command in ~/.local/bin, starts me, and prints the address and a one-time setup token. <code style="font-family: \'DM Mono\', monospace; font-size: 16px">autodo token</code> prints the token again.</p>')}
        {sheet(f'<h2 style="{H2}">Windows</h2><p style="{P}">Needs WSL 3.0.5 or later, which runs containers itself: no Docker Desktop, no administrator rights. Update WSL with <code style="font-family: \'DM Mono\', monospace; font-size: 16px">wsl --update</code> if needed, then run this in PowerShell:</p>' + code('irm https://autodo.now/install.ps1 | iex') + f'<p style="{P}">Mail bridges and local AI on this computer, such as Proton Bridge or Ollama, are found without extra setup.</p><p style="{P}">Already have Docker or Podman in WSL2? Run the Linux command in your WSL2 terminal and open the printed address in your Windows browser.</p>')}
        {sheet(f'<h2 style="{H2}">Upgrade, roll back, remove</h2>' + code('autodo upgrade --check   # what would change\nautodo upgrade           # copies your data first, rolls back if it fails\nautodo rollback          # back to the version before the last upgrade\nautodo uninstall         # removes me, keeps your data\nautodo uninstall --purge # removes your data too') + f'<p style="{P}">Before an upgrade, <code style="font-family: \'DM Mono\', monospace; font-size: 16px">autodo upgrade --check</code> shows what changed between your version and the new one. I never upgrade myself and never check for updates on my own.</p>')}
        {sheet(f'<h2 style="{H2}">Check the download</h2><p style="{P}">The install script and the <code style="font-family: \'DM Mono\', monospace; font-size: 16px">autodo</code> command are listed in SHA256SUMS:</p>' + code('curl -fsSLO https://autodo.now/install.sh\ncurl -fsSL https://autodo.now/SHA256SUMS | sha256sum -c --ignore-missing') + f'<p style="{P}">Every image is signed in the open by the release workflow with cosign, and the installer pulls the exact digest listed in releases.json.</p><span style="align-self: flex-start; rotate: -3deg; font-family: \'DM Mono\', monospace; font-weight: 500; font-size: 13px; letter-spacing: 0.08em; text-transform: uppercase; color: {{{{stamp}}}}; border: 2px solid {{{{stamp}}}}; border-radius: 6px; padding: 2px 8px">Signed</span>')}
      </div>
    </div>
    <div style="display: flex; justify-content: space-between; gap: 16px; border-top: 2px solid {{{{ink}}}}; padding-top: 18px; {M}">
      <span>autodo · open source</span>
      <span style="display: flex; gap: 20px"><a href="SiteHome.dc.html">Home</a><a href="#">Changelog</a><a href="#">GitHub</a></span>
    </div>
  </div>
</div>'''
H = dict(SiteHome=int(sys.argv[2]) if len(sys.argv) > 2 else 3000, SiteHomePhone=int(sys.argv[3]) if len(sys.argv) > 3 else 4000, SiteInstall=int(sys.argv[4]) if len(sys.argv) > 4 else 1800)
open(out + "/SiteHome.dc.html", "w").write(page("autodo.now, home", home(True), 1280, H['SiteHome']))
open(out + "/SiteHomePhone.dc.html", "w").write(page("autodo.now, home on a phone", home(False), 390, H['SiteHomePhone']))
open(out + "/SiteInstall.dc.html", "w").write(page("autodo.now, install", install(), 1280, H['SiteInstall']))
