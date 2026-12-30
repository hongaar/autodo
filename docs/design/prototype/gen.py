import json
import sys
out=sys.argv[1]
logic=open("logic.js").read()
M="font-family: 'DM Mono', monospace; font-size: 12px; letter-spacing: 0.04em; text-transform: uppercase"
X='<svg aria-hidden="true" width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M4 4l10 10M14 4L4 14"/></svg>'
ARROW='<svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M3 8h10M9 4l4 4-4 4"/></svg>'
OUT='<svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 11l6-6M6 5h5v5"/></svg>'
OUTS=OUT.replace('width="16" height="16"','width="13" height="13"')

def ico(name, size=16):
    """An icon from Phosphor (MIT, icons/), duotone: its second layer is filled with the highlight yellow (#323)."""
    svg = open(f"icons/{name}.svg").read().strip()
    # Bright yellow on every surface: ink line on a solid yellow layer on a light surface, a yellow line with no
    # layer on a dark one (--il, --io: set per board and on solid buttons). Carets and arrows keep the words' colour.
    duotone = 'opacity="0.2"' in svg
    svg = svg.replace('opacity="0.2"', 'style="fill: var(--it, #FFF04D); opacity: var(--io, 1)"')
    line = "; fill: var(--il, currentColor)" if duotone else ""
    return svg.replace('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" fill="currentColor">', f'<svg aria-hidden="true" width="{size}" height="{size}" viewBox="0 0 256 256" fill="currentColor" style="flex: none{line}">', 1)
# One icon per kind of thing, the same in every side sheet (#323).
I_CHECK='check-circle'; I_CLOCK='alarm'; I_MAIL='envelope-simple'; I_PAPER='file-text'; I_SHORT='sparkle'
I_HOW='signpost'; I_WITH='paperclip'; I_READ='eye'; I_TODO='check-circle'; I_ASK='question'; I_FOLDER='folder-simple'
I_REPLY='arrow-bend-up-left'; I_NEXT='caret-right'; I_TEXT='article'; I_MONEY='coins'; I_GO='arrow-right'; I_LEARN='graduation-cap'
I_CAL='calendar-blank'; I_ABOUT='user'; I_DOWN='caret-down'; I_CLOSE='x'; I_CAT='tag'; I_FILTER='funnel-simple'; I_PLUS='plus'; I_TICKET='ticket'
def sec(icon, text):
    """A section's label: always above its box, an icon and the words, the same everywhere (#323)."""
    return f'<div style="{M}; display: flex; align-items: center; gap: 7px">{ico(icon, 15)}<span>{text}</span></div>'
INSHORT_BG = "#FFF7B0"
STAMP="rotate: -4deg; font-family: 'DM Mono', monospace; font-weight: 500; font-size: 11px; letter-spacing: 0.08em; text-transform: uppercase; color: {{stamp}}; border: 2px solid {{stamp}}; border-radius: 6px; padding: 2px 6px"
# A QR-like pattern for the "Add a phone" code: three finder squares and a fixed scatter of modules.
def QR(px):
    mods = "".join(f'<rect x="{x}" y="{y}" width="1" height="1"/>' for x, y in [(9,1),(11,2),(12,4),(10,5),(9,7),(13,8),(1,9),(3,10),(5,9),(8,9),(10,10),(12,11),(14,9),(16,10),(18,9),(20,11),(9,13),(11,14),(13,13),(15,15),(17,14),(19,16),(10,17),(12,18),(14,19),(16,18),(18,20),(20,18),(9,20),(11,19),(13,16),(19,12),(17,12),(15,11)])
    finder = lambda x, y: f'<rect x="{x}" y="{y}" width="7" height="7"/><rect x="{x+1}" y="{y+1}" width="5" height="5" fill="#fff"/><rect x="{x+2}" y="{y+2}" width="3" height="3"/>'
    return f'<svg role="img" aria-label="The code to scan" width="{px}" height="{px}" viewBox="-1 -1 23 23" style="background: #fff; border-radius: 6px"><g fill="#121750">{finder(0,0)}{finder(14,0)}{finder(0,14)}{mods}</g></svg>'
HISTJS = open("history.js").read()
ASKJS = open("ask.js").read()
TOPJS = open("top.js").read()
STEPJS = open("step.js").read()
I_HIST = 'clock-counter-clockwise'; I_WARN = 'warning'
def histrow(var):
    """One step of an item's history (#450): its day as a heading when it is the first of that day (#577), its time,
    who did what with Put it back after it, autodo's reason and a Learned mark."""
    link = "background: transparent; color: inherit; border: 0; padding: 8px 0; margin: -8px 0; font-family: inherit; font-size: 14px; text-decoration: underline; text-underline-offset: 3px; white-space: nowrap"
    rule = "margin-top: 4px; padding-top: 12px; border-top: 1px solid color-mix(in srgb, currentColor 15%, transparent)"
    day = lambda style: f'<div role="heading" aria-level="4" style="font-weight: 600; color: {{{{ink}}}}; {style}">{{{{{var}.dayName}}}}</div>'
    return f"""<div class="a-in" style="display: flex; flex-direction: column; gap: 8px; font-size: 14px; line-height: 1.42">
          <sc-if value="{{{{{var}.newDay}}}}" hint-placeholder-val="{{{{false}}}}"><sc-if value="{{{{{var}.nextDay}}}}" hint-placeholder-val="{{{{false}}}}"><div style="{rule}"></div></sc-if>{day("")}</sc-if>
          <div style="display: flex; gap: 12px; align-items: baseline">
          <span style="flex: 0 0 38px; white-space: nowrap; {M}; font-size: 12px; opacity: {{{{{var}.timeOp}}}}">{{{{{var}.time}}}}</span>
          <span style="flex-grow: 1; min-width: 0; display: flex; flex-direction: column; gap: 3px">
            <span><span style="text-decoration: {{{{{var}.deco}}}}"><b style="font-weight: 600">{{{{{var}.who}}}}</b> {{{{{var}.what}}}}</span>
              <sc-if value="{{{{{var}.canBack}}}}" hint-placeholder-val="{{{{false}}}}"><button onClick="{{{{{var}.putBack}}}}" style="{link}">Put it back</button></sc-if>
              <sc-if value="{{{{{var}.isBack}}}}" hint-placeholder-val="{{{{false}}}}"><span style="white-space: nowrap"><span class="a-thump" style="{STAMP}">Put back</span> <button onClick="{{{{{var}.undoBack}}}}" style="{link}">Undo</button></span></sc-if></span>
            <sc-if value="{{{{{var}.hasWhy}}}}" hint-placeholder-val="{{{{true}}}}"><span style="font-size: 13px">{{{{{var}.why}}}}</span></sc-if>
            <sc-if value="{{{{{var}.learned}}}}" hint-placeholder-val="{{{{false}}}}"><span style="align-self: flex-start; display: inline-flex; align-items: center; gap: 4px; {M}; font-size: 10px; background: {{{{hl}}}}; color: {{{{hlText}}}}; padding: 2px 6px; border-radius: 4px">{ico(I_LEARN, 12)}Learned from you</span></sc-if>
          </span>
          </div>
        </div>"""
FOOTROW = "width: 100%; box-sizing: border-box; background: transparent; color: {{ink}}; border: 0; padding: 0; min-height: 48px; font-family: inherit; font-size: 16px; text-align: left; display: flex; align-items: center; gap: 10px"
def footrow(icon, label, press, opened=""):
    """A row in a sheet's foot: its icon and words, and a caret when it opens in place (``opened`` is its state)."""
    caret = (f'<sc-if value="{{{{{opened}}}}}" hint-placeholder-val="{{{{false}}}}"><span style="display: flex; rotate: 180deg">{ico(I_DOWN)}</span></sc-if>'
             f'<sc-if value="{{{{{opened}Not}}}}" hint-placeholder-val="{{{{true}}}}"><span style="display: flex">{ico(I_DOWN)}</span></sc-if>') if opened else ""
    state = f'aria-expanded="{{{{{opened}}}}}" ' if opened else ""
    return f'<button {state}onClick="{{{{{press}}}}}" style="{FOOTROW}">{ico(icon, 18)}<span style="flex-grow: 1">{label}</span>{caret}</button>'
def foot(rows):
    """The end of a side sheet: one tinted block of rows, apart from the sections above it."""
    return f"""<div data-sheet-foot style="margin-top: 16px; padding: 0 14px; border-radius: 14px; background: color-mix(in srgb, {{{{ink}}}} 6%, transparent); display: flex; flex-direction: column">{rows}</div>"""
CHOICE="background: transparent; color: {{ink}}; border: 0; padding: 4px 0; min-height: 48px; font-family: inherit; font-size: 16px; text-align: left; display: flex; flex-direction: column; align-items: flex-start; justify-content: center; gap: 2px"
def correction(press, label, line):
    """One line in Improve this: what it does, and under it what comes of it or whom it is about."""
    return f'''<button onClick="{{{{{press}}}}}" style="{CHOICE}"><span style="text-decoration: underline; text-underline-offset: 3px">{label}</span><span style="font-size: 14px; line-height: 1.35; color: color-mix(in srgb, {{{{ink}}}} 80%, transparent)">{line}</span></button>'''
def improve(rows):
    """Improve this in the foot of a mail, a paper, a payment or a subscription: the ways to put right where autodo put it."""
    return f'''<div data-improve>{footrow(I_LEARN, "Improve this", "toggleFix", "fixOpen")}
        <sc-if value="{{{{fixOpen}}}}" hint-placeholder-val="{{{{false}}}}"><div class="a-in" style="padding: 0 0 14px 28px; display: flex; flex-direction: column; gap: 6px">{rows}</div></sc-if></div>'''
def asking(label, line, body, cancel):
    """A correction that was pressed: its words stay, what it asks comes under them, and Cancel at the end."""
    return f'''<div class="fold a-unfold"><div><div role="group" aria-label="{label}" style="padding: 4px 0; display: flex; flex-direction: column; gap: 12px">
              <div style="display: flex; flex-direction: column; gap: 2px"><span style="font-weight: 600">{label}</span><span style="font-size: 14px; line-height: 1.35; color: color-mix(in srgb, {{{{ink}}}} 80%, transparent)">{line}</span></div>
              <div style="display: flex; gap: 8px 14px; flex-wrap: wrap; align-items: center">{body}
                <button onClick="{{{{{cancel}}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 0; min-height: 44px; font-family: inherit; font-size: 16px; text-decoration: underline; text-underline-offset: 3px">Cancel</button>
              </div></div></div></div>'''
def goals(rows):
    """The places a thing can go to: one press moves it there."""
    return f'''<sc-for list="{{{{{rows}}}}}" as="a" hint-placeholder-count="1">
                  <button class="h-pill" onClick="{{{{a.pick}}}}" style="display: flex; align-items: center; gap: 8px; background: transparent; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 999px; padding: 0 16px; min-height: 44px; font-family: inherit; font-size: 16px"><span aria-hidden="true" style="width: 13px; height: 13px; border-radius: 4px; background: {{{{a.strong}}}}"></span>{{{{a.label}}}}</button>
                </sc-for>'''
def historypart(panel, where="", before=""):
    """The foot of a sheet: ``before``, its own rows, then what happened to it (#450, #461), closed until
    opened: fine print in softer ink (80%, 4.5:1 on every stock), every step, newest first, under its day. ``where`` is
    the place line on Money's sheets; a step's reason that the place line already gives is left out."""
    line = "border-top: 1px solid color-mix(in srgb, {{ink}} 15%, transparent)"
    history = f"""<div data-history style="{line if before else ''}">
        {footrow(I_HIST, "What happened", "toggleHist", "histOpen")}
        <sc-if value="{{{{histOpen}}}}" hint-placeholder-val="{{{{false}}}}">
        <div style="display: flex; flex-direction: column; gap: 10px; font-size: 14px; line-height: 1.42; color: color-mix(in srgb, {{{{ink}}}} 80%, transparent); padding: 2px 0 14px">
        {where}
        <div style="display: flex; flex-direction: column; gap: 8px; {'border-top: 1px solid color-mix(in srgb, currentColor 20%, transparent); padding-top: 10px' if where else ''}">
          <sc-for list="{{{{histRows}}}}" as="hr" hint-placeholder-count="0">{histrow("hr")}</sc-for>
        </div>
        </div>
        </sc-if>
      </div>"""
    shown = f"""<sc-if value="{{{{hasHistory}}}}" hint-placeholder-val="{{{{true}}}}">{history if before else foot(history)}</sc-if>"""
    return foot(before + shown) if before else shown
HEAD='''<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght,SOFT,WONK@9..144,400..700,100,1&family=DM+Mono:wght@400;500&display=swap">
<style>
body{margin:0}
a{color:inherit}a:hover{opacity:.8}
button{font:inherit;cursor:pointer;transition:transform .12s}button:active{transform:scale(.96)}
@media (hover:hover){
.h-ink:hover{opacity:.85}.h-ink:hover svg{transform:translateX(3px)}.h-ink svg{transition:transform .25s}
.h-hl:hover{opacity:.85}
.h-pill[aria-pressed="false"]:hover,.h-pill[aria-selected="false"]:hover{background:rgba(255,255,255,.55)!important}
.h-row:hover{outline-color:rgba(31,45,186,.35)!important}
.h-nav:not([aria-current]):hover{background:rgba(255,221,228,.16);opacity:1}
}
button:focus-visible,a:focus-visible,input:focus-visible{outline:3px solid #FFF04D;outline-offset:2px}
.scroll::-webkit-scrollbar{width:0}
@keyframes in{from{opacity:0;transform:translateY(-10px)}}
@keyframes in2{from{opacity:0;transform:translateY(-10px)}}
@keyframes up{from{transform:translateY(100%)}}
@keyframes down{to{transform:translateY(100%)}}
@keyframes slidein{from{transform:translateX(100%)}}
@keyframes slideout{to{transform:translateX(100%)}}
@keyframes fade{from{opacity:0}}
@keyframes out{to{opacity:0}}
@keyframes thump{0%{opacity:0;scale:2.2}60%{opacity:1;scale:.9}100%{opacity:1;scale:1}}
@keyframes fold{from{grid-template-rows:1fr;opacity:1}to{grid-template-rows:0fr;opacity:0}}
@keyframes unfold{from{grid-template-rows:0fr;opacity:0}to{grid-template-rows:1fr;opacity:1}}
@keyframes sweep{from{background-size:0 62%}}
@keyframes pop{50%{scale:1.1}}
@keyframes blink{50%{opacity:.35}}
@keyframes scrib{0%{stroke-dashoffset:1}55%,72%{stroke-dashoffset:0}100%{stroke-dashoffset:-1}}
.a-in{animation:in .4s ease-out both}.a-in2{animation:in2 .4s ease-out both}
.a-up{animation:up .34s cubic-bezier(.2,.8,.2,1) both}.a-down{animation:down .24s ease-in both}
.a-slidein{animation:slidein .34s cubic-bezier(.2,.8,.2,1) both}.a-slideout{animation:slideout .24s ease-in both}
.a-fade{animation:fade .3s both}.a-out{animation:out .24s both}
.fold{display:grid;grid-template-rows:1fr}.fold>div{min-height:0}.a-fold>div,.a-fold-now>div,.a-unfold>div,.a-unfold-late>div{overflow:hidden}
.fold:hover,.fold:focus-within{position:relative;z-index:6}
.a-fold{animation:fold .45s .5s cubic-bezier(.4,0,.2,1) both}.a-fold-now{animation:fold .4s cubic-bezier(.4,0,.2,1) both}
.a-unfold{animation:unfold .45s cubic-bezier(.4,0,.2,1) both}.a-unfold-late{animation:unfold .45s .5s cubic-bezier(.4,0,.2,1) both}
.a-thump{animation:thump .34s .05s cubic-bezier(.3,1.4,.5,1) both}.a-thump-late{animation:thump .34s .8s cubic-bezier(.3,1.4,.5,1) both}
.a-sweep{animation:sweep .6s ease-out both}
.a-pop{animation:pop .3s}
.a-blink{animation:blink 1s infinite}
.a-scrib path{stroke-dasharray:1;animation:scrib 2.2s cubic-bezier(.45,.05,.4,1) infinite}
.later .pop{visibility:hidden;opacity:0;transition:opacity .15s,visibility 0s .15s}.later:focus-within .pop{visibility:visible;opacity:1;transition:opacity .2s}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style>'''
SQ_ANS='<sc-if value="{{ans.isArea}}" hint-placeholder-val="{{false}}"><span aria-hidden="true" style="width: 13px; height: 13px; border-radius: 4px; background: {{ans.strong}}"></span></sc-if>'
def btn(kind, click, label, extra=""):
    st={"ink":"background: {{sheet}}; color: {{ink}}; border: 2px solid {{ink}}; padding: 10px 14px",
        "line":"background: transparent; color: {{ink}}; border: 2px solid {{ink}}; padding: 10px 14px",
        "hl":"background: {{act}}; color: {{actText}}; --il: {{solidLine}}; --io: {{solidOp}}; border: 0; padding: 12px 20px"}[kind]
    cls={"ink":"h-ink","line":"h-pill","hl":"h-hl"}[kind]
    return f'<button class="{cls}" onClick="{{{{{click}}}}}" style="{st}; border-radius: 12px; font-weight: 600; font-size: 15px; min-height: 44px; display: flex; align-items: center; gap: 8px; {extra}">{label}</button>'
def quiet(click,label,extra=""):
    return f'<button onClick="{{{{{click}}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 10px 2px; min-height: 44px; font-size: 15px; text-decoration: underline; {extra}">{label}</button>'
POP='<span style="display: flex; flex-direction: column; gap: 6px; align-items: stretch; background: {{sheet}}; padding: 6px; border-radius: 16px; box-shadow: 0 6px 18px rgba(0,0,0,.18)"><button tabindex="0" onClick="{{card.tomorrow}}" style="background: {{sheet}}; color: {{ink}}; border: 2px solid {{ink}}; border-radius: 12px; padding: 10px 14px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px; white-space: nowrap">Tomorrow</button><button tabindex="0" onClick="{{card.threeDays}}" style="background: {{sheet}}; color: {{ink}}; border: 2px solid {{ink}}; border-radius: 12px; padding: 10px 14px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px; white-space: nowrap">In three days</button><button tabindex="0" onClick="{{card.nextWeek}}" style="background: {{sheet}}; color: {{ink}}; border: 2px solid {{ink}}; border-radius: 12px; padding: 10px 14px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px; white-space: nowrap">Next week</button></span>'
# A todo card opens with a press anywhere on it (BRF-010): this lies over the card, its caret on the right; the done
# words and Later lie over this. `X.` is the card.
OPENS=f'<button aria-label="{{{{X.title}}}}" onClick="{{{{X.open}}}}" style="position: absolute; inset: 0; border: 0; border-radius: 18px; background: transparent; color: {{{{ink}}}}; padding: 0 18px 0 0; display: flex; align-items: center; justify-content: flex-end">{ico(I_NEXT, 16)}</button>'
def cards(title_px, why_px, hover=False):
    laterpop = f'<span class="pop" style="position: absolute; left: 0; top: 100%; padding-top: 4px; z-index: 5">{POP}</span>'
    return f'''<sc-for list="{{{{cards}}}}" as="card" hint-placeholder-count="2">
        <div class="fold {{{{card.cls}}}}"><div>
        <div style="position: relative; background: {{{{sheet}}}}; outline: 2px solid {{{{card.ring}}}}; outline-offset: -2px; border-radius: 18px; padding: 12px {{{{card.padRight}}}} 12px 14px; margin-bottom: 8px; display: flex; flex-direction: column; gap: 10px; transition: background-color .4s">
          <div style="display: flex; flex-direction: column; gap: 2px">
            <div style="font-weight: 600; font-size: {title_px}px; line-height: 1.25">{{{{card.title}}}}</div>
            <sc-if value="{{{{card.why}}}}" hint-placeholder-val="{{{{true}}}}">
              <div style="font-size: {why_px}px; line-height: 1.3; color: {{{{card.whyColor}}}}">{{{{card.why}}}}</div>
            </sc-if>
          </div>
          <div style="display: flex; gap: 8px; flex-wrap: wrap; align-items: center">
            <sc-if value="{{{{card.isTask}}}}" hint-placeholder-val="{{{{true}}}}">
              {OPENS.replace("X.", "card.")}
              <button class="h-pill" onClick="{{{{card.finish}}}}" style="position: relative; z-index: 1; margin-left: -6px; background: transparent; color: {{{{ink}}}}; border: 0; border-radius: 10px; padding: 8px 6px; min-height: 40px; font-family: inherit; font-weight: 600; font-size: 15px; display: flex; align-items: center; gap: 6px">{ico(I_CHECK, 17)}{{{{card.doneLabel}}}}</button>
              <sc-if value="{{{{card.canLater}}}}" hint-placeholder-val="{{{{true}}}}">
                <span class="later" style="position: relative; z-index: 1; display: flex">
                  <button tabindex="0" aria-haspopup="true" style="background: transparent; color: {{{{ink}}}}; border: 0; border-radius: 10px; padding: 8px 6px; min-height: 40px; font-family: inherit; font-weight: 600; font-size: 15px; display: flex; align-items: center; gap: 6px; touch-action: manipulation; user-select: none; -webkit-user-select: none; -webkit-touch-callout: none">{ico(I_CLOCK, 17)}Later</button>
                  {laterpop}
                </span>
              </sc-if>
            </sc-if>
            <sc-for list="{{{{card.answers}}}}" as="ans" hint-placeholder-count="0">
              <sc-if value="{{{{ans.main}}}}" hint-placeholder-val="{{{{true}}}}">{btn("hl","ans.pick",SQ_ANS+"{{ans.label}}")}</sc-if>
              <sc-if value="{{{{ans.quiet}}}}" hint-placeholder-val="{{{{false}}}}">{btn("ink","ans.pick","{{ans.label}}")}</sc-if>
            </sc-for>
            <sc-if value="{{{{card.look}}}}" hint-placeholder-val="{{{{false}}}}">{btn("ink","card.go","{{card.look}}"+ico(I_GO, 17))}</sc-if>
          </div>
          <sc-if value="{{{{card.leaving}}}}" hint-placeholder-val="{{{{false}}}}">
            <span class="a-thump" style="position: absolute; right: 14px; top: 12px; rotate: -8deg; background: {{{{sheet}}}}; font-family: 'DM Mono', monospace; font-weight: 500; font-size: 15px; letter-spacing: 0.08em; text-transform: uppercase; color: {{{{stamp}}}}; border: 2.5px solid {{{{stamp}}}}; border-radius: 8px; padding: 6px 12px">{{{{card.stampWord}}}}</span>
          </sc-if>
        </div>
        </div></div>
      </sc-for>
      <sc-if value="{{{{hasMore}}}}" hint-placeholder-val="{{{{false}}}}">
        <button onClick="{{{{showMore}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 10px 4px; min-height: 44px; text-align: left; font-size: 16px; text-decoration: underline">{{{{moreLabel}}}}</button>
      </sc-if>
      <sc-if value="{{{{isEmpty}}}}" hint-placeholder-val="{{{{false}}}}">
        <p class="a-in" style="margin: 0; padding: 4px; font-size: 17px; line-height: 1.42">That is everything. Go outside.</p>
      </sc-if>
      <sc-for list="{{{{notes}}}}" as="note" hint-placeholder-count="0">
        <div class="fold {{{{note.cls}}}}"><div>
        <div style="display: flex; align-items: center; gap: 10px; padding: 2px 4px; font-size: 15px; line-height: 1.35">
          <span class="{{{{note.stampCls}}}}" style="rotate: -5deg; font-family: 'DM Mono', monospace; font-weight: 500; font-size: 11px; letter-spacing: 0.08em; text-transform: uppercase; color: {{{{stamp}}}}; border: 2px solid {{{{stamp}}}}; border-radius: 6px; padding: 3px 6px; flex-shrink: 0">{{{{note.stamp}}}}</span>
          <span style="flex-grow: 1">{{{{note.text}}}}</span>
          {quiet("note.undo","Undo")}
        </div>
        </div></div>
      </sc-for>'''
def headline(px,pad):
    return f'<h1 style="margin: 0; font-weight: 600; font-size: {px}px; line-height: 1; letter-spacing: -0.02em"><span class="{{{{headCls}}}}" style="background: linear-gradient({{{{hl}}}}, {{{{hl}}}}) no-repeat 0 85% / 100% 62%; color: {{{{hlText}}}}; padding: 0 {pad}px; margin-left: -{pad}px; border-radius: 4px; box-decoration-break: clone; -webkit-box-decoration-break: clone">{{{{headline}}}}</span></h1>'
def todayevents(px, cal):
    """Today's events, in time order, a Maybe with Keep and Not right, and the way to the Calendar (EVT, #356)."""
    return f"""<sc-if value="{{{{hasTodayEvents}}}}" hint-placeholder-val="{{{{true}}}}">
    <div data-today-events style="display: flex; flex-direction: column; gap: 6px; padding: 0 4px">
      <div style="display: flex; justify-content: space-between; align-items: center; gap: 10px">
        <div style="{M}">Today</div>
        <a href="{cal}" style="font-size: 15px; padding: 6px 0; display: flex; align-items: center; gap: 6px">Calendar{ARROW}</a>
      </div>
      <sc-for list="{{{{todayEvents}}}}" as="te" hint-placeholder-count="2">
        <div class="a-in" style="display: flex; flex-direction: column; gap: 6px; border-left: 4px {{{{te.edge}}}} {{{{te.strip}}}}; padding: 2px 0 2px 10px">
          <a href="{cal}" style="display: flex; gap: 12px; align-items: baseline; text-decoration: none; font-size: {px}px; line-height: 1.35">
            <span style="flex: 0 0 auto; font-family: 'DM Mono', monospace; font-size: 13px">{{{{te.when}}}}</span>
            <span style="flex-grow: 1"><b style="font-weight: 600">{{{{te.title}}}}</b><span style="opacity: .8">, {{{{te.where}}}}</span></span>
          </a>
          <sc-if value="{{{{te.maybe}}}}" hint-placeholder-val="{{{{false}}}}">
            <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap"><span style="{M}; font-size: 10px; background: {{{{hl}}}}; color: {{{{hlText}}}}; padding: 1px 5px; border-radius: 4px">Maybe</span>{btn("hl","te.keep","Keep","padding: 6px 14px; min-height: 38px")}{btn("line","te.wrong","Not right","padding: 4px 12px; min-height: 38px")}</div>
          </sc-if>
        </div>
      </sc-for>
    </div>
    </sc-if>"""
def prose(px, receipt='#'):
    return f'''<div style="display: flex; flex-direction: column; gap: 4px; padding: 0 4px">
      <div style="{M}">The outlook</div>
      <p style="margin: 0; font-size: {px}px; line-height: 1.42">Noor's <a href="#">museum trip</a> is on Thursday 17 December. The <a href="#">VAT return</a> on 31 January is ready, with €1,284 set aside. The <a href="#">car inspection</a> is on 14 February, and <a href="#">Noor's passport</a> runs out in April.</p>
    </div>
    <div style="display: flex; flex-direction: column; gap: 4px; padding: 0 4px">
      <div style="{M}">Put away</div>
      <p style="margin: 0; font-size: {px}px; line-height: 1.42">Since yesterday I put away <a href="{receipt}">23 mails</a> and <a href="{receipt}">4 papers</a>, and matched <a href="{receipt}">6 payments</a>. Nothing looked odd.</p>
    </div>'''
GO=f'''<sc-if value="{{{{openGo}}}}" hint-placeholder-val="{{{{true}}}}">
            <a class="h-ink" href="#" style="align-self: flex-start; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; text-decoration: none; border-radius: 12px; padding: 12px 16px; font-weight: 600; font-size: 15px; display: flex; align-items: center; gap: 8px">{{{{openGo}}}}{OUT}</a>
          </sc-if>'''
STEPBTN="box-sizing: border-box; align-self: flex-start; max-width: 100%; background: {{sheet}}; color: {{ink}}; border: 2px solid {{ink}}; text-decoration: none; border-radius: 12px; padding: 8px 14px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px; line-height: 1.25; text-align: left; overflow-wrap: anywhere; display: flex; align-items: center; gap: 8px"
# What a step offers (step-actions): a site or a call leaves autodo, a paper opens inside it, a value is copied.
STEPACTS=f'''<sc-if value="{{{{step.has}}}}" hint-placeholder-val="{{{{true}}}}"><span data-step-actions style="display: flex; flex-wrap: wrap; gap: 8px">
                <sc-for list="{{{{step.acts}}}}" as="act" hint-placeholder-count="1">
                  <sc-if value="{{{{act.out}}}}" hint-placeholder-val="{{{{true}}}}"><a class="h-ink" href="#" title="{{{{act.title}}}}" style="{STEPBTN}">{{{{act.label}}}}{OUT.replace("<svg ", '<svg style="flex: none" ')}</a></sc-if>
                  <sc-if value="{{{{act.inside}}}}" hint-placeholder-val="{{{{false}}}}"><a class="h-ink" href="Papers.dc.html" style="{STEPBTN}">{{{{act.label}}}}{ico(I_GO, 17)}</a></sc-if>
                  <sc-if value="{{{{act.copies}}}}" hint-placeholder-val="{{{{false}}}}"><button class="{{{{act.cls}}}}" onClick="{{{{act.copy}}}}" style="{STEPBTN}">{{{{act.label}}}}</button></sc-if>
                </sc-for>
              </span></sc-if>
              <sc-if value="{{{{step.warn}}}}" hint-placeholder-val="{{{{false}}}}"><span data-step-warn style="display: flex; align-items: flex-start; gap: 6px; font-weight: 600; font-size: 14px; line-height: 1.4">{ico(I_WARN, 18)}<span>{{{{step.warn}}}}</span></span></sc-if>'''
CHANGE=f'''<sc-if value="{{{{changeOpen}}}}" hint-placeholder-val="{{{{false}}}}">
        <div class="a-in" data-change style="padding: 0 0 4px 28px; display: flex; flex-direction: column; gap: 6px">
          <sc-if value="{{{{dropIn}}}}" hint-placeholder-val="{{{{true}}}}">
          {correction("dropOpen", "Don't make todos like this", "This one goes away, and I learn from it.")}
          </sc-if>
          <sc-if value="{{{{canMute}}}}" hint-placeholder-val="{{{{true}}}}">
          {correction("muteSender", "No more todos from this sender", "{{openSender}}")}
          </sc-if>
          <sc-for list="{{{{changeLines}}}}" as="cl" hint-placeholder-count="0">
            <div class="a-in" style="display: flex; align-items: center; gap: 10px; font-size: 15px; line-height: 1.35">
              <span style="rotate: -5deg; font-family: 'DM Mono', monospace; font-weight: 500; font-size: 11px; letter-spacing: 0.08em; text-transform: uppercase; color: {{{{stamp}}}}; border: 2px solid {{{{stamp}}}}; border-radius: 6px; padding: 3px 6px; flex-shrink: 0">Noted</span>
              <span style="flex-grow: 1">{{{{cl.text}}}}</span>
              {quiet("cl.undo","Undo")}
            </div>
          </sc-for>
        </div>
      </sc-if>'''
def mailtext(lst, head=False):
    """A mail for reading, its blocks from `lst` (MTR-027); `head`: its sender, date and subject on top."""
    top = f"""<div style="display: flex; flex-direction: column; gap: 2px; padding-bottom: 10px; border-bottom: 1px solid rgba(31, 45, 186, .18)"><span style="font-size: 13px; opacity: .8">{{{{mailFrom}}}} · {{{{mailDate}}}}</span><span style="font-weight: 600; font-size: 17px; line-height: 1.3">{{{{mailSubject}}}}</span></div>""" if head else ""
    return f"""        <div data-mail-frame style="display: flex; flex-direction: column; gap: 10px; overflow-wrap: anywhere; font-family: system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif; font-variation-settings: normal; border: 1.5px solid rgba(31, 45, 186, .28); border-radius: 14px; padding: 16px 18px">
        {top}
        <sc-for list="{{{{{lst}}}}}" as="b" hint-placeholder-count="3">
          <sc-if value="{{{{b.isH}}}}" hint-placeholder-val="{{{{false}}}}"><h3 style="margin: 4px 0 0; font-weight: 600; font-size: 17px; line-height: 1.3">{{{{b.head}}}}</h3></sc-if>
          <sc-if value="{{{{b.isP}}}}" hint-placeholder-val="{{{{true}}}}"><p style="margin: 0; font-size: 16px; line-height: 1.5"><sc-for list="{{{{b.segs}}}}" as="g" hint-placeholder-count="1"><sc-if value="{{{{g.isText}}}}" hint-placeholder-val="{{{{true}}}}">{{{{g.text}}}}</sc-if><sc-if value="{{{{g.isLink}}}}" hint-placeholder-val="{{{{false}}}}"><a href="#" title="{{{{g.title}}}}" style="color: inherit; text-decoration: underline; text-underline-offset: 3px; white-space: nowrap">{{{{g.text}}}}<span aria-hidden="true" style="display: inline-flex; vertical-align: -2px; margin-left: 2px">{OUTS}</span></a></sc-if></sc-for></p></sc-if>
          <sc-if value="{{{{b.isLi}}}}" hint-placeholder-val="{{{{false}}}}"><div style="display: flex; gap: 10px; font-size: 15px; line-height: 1.5; margin-top: -4px"><span aria-hidden="true">•</span><span><sc-for list="{{{{b.segs}}}}" as="g" hint-placeholder-count="1"><sc-if value="{{{{g.isText}}}}" hint-placeholder-val="{{{{true}}}}">{{{{g.text}}}}</sc-if><sc-if value="{{{{g.isLink}}}}" hint-placeholder-val="{{{{false}}}}"><a href="#" title="{{{{g.title}}}}" style="color: inherit; text-decoration: underline; text-underline-offset: 3px; white-space: nowrap">{{{{g.text}}}}<span aria-hidden="true" style="display: inline-flex; vertical-align: -2px; margin-left: 2px">{OUTS}</span></a></sc-if></sc-for></span></div></sc-if>
          <sc-if value="{{{{b.isKv}}}}" hint-placeholder-val="{{{{false}}}}"><div style="display: flex; flex-wrap: wrap; column-gap: 14px; font-size: 15px; line-height: 1.45; margin-top: -4px"><span style="font-size: 13px; opacity: .75; flex: 0 0 120px; padding-top: 1px">{{{{b.key}}}}</span><span style="flex: 1 1 160px">{{{{b.value}}}}</span></div></sc-if>
        </sc-for>
        </div>"""
def withrows():
    """What goes with an item: papers, its mail, its web mail, answering. One row each, with its icon (#323)."""
    return f"""<div style="display: flex; flex-direction: column">
            <sc-for list="{{{{withRows}}}}" as="w" hint-placeholder-count="3">
              <a href="#" style="display: flex; align-items: center; gap: 10px; padding: 11px 2px; min-height: 22px; border-top: 1px solid {{{{line}}}}; color: {{{{ink}}}}; text-decoration: none; font-size: 16px; line-height: 1.3">
                <sc-if value="{{{{w.paper}}}}" hint-placeholder-val="{{{{true}}}}">{ico(I_PAPER, 18)}</sc-if>
                <sc-if value="{{{{w.mail}}}}" hint-placeholder-val="{{{{false}}}}">{ico(I_MAIL, 18)}</sc-if>
                <sc-if value="{{{{w.reply}}}}" hint-placeholder-val="{{{{false}}}}">{ico(I_REPLY, 18)}</sc-if>
                <sc-if value="{{{{w.money}}}}" hint-placeholder-val="{{{{false}}}}">{ico(I_MONEY, 18)}</sc-if>
                <sc-if value="{{{{w.plain}}}}" hint-placeholder-val="{{{{false}}}}">{ico(I_WITH, 18)}</sc-if>
                <span style="flex-grow: 1; min-width: 0; text-decoration: underline; text-underline-offset: 3px">{{{{w.label}}}}</span>
                <span style="{M}; font-size: 11px; opacity: .8">{{{{w.where}}}}</span>
                <sc-if value="{{{{w.out}}}}" hint-placeholder-val="{{{{false}}}}">{OUT}</sc-if>
                <sc-if value="{{{{w.inside}}}}" hint-placeholder-val="{{{{true}}}}">{ico(I_NEXT)}</sc-if>
              </a>
            </sc-for>
          </div>"""
def inshort(value):
    return f"""<div style="display: flex; flex-direction: column; gap: 8px">
          {sec(I_SHORT, "In short")}
          <div style="background: {INSHORT_BG}; color: {{{{hlText}}}}; border-radius: 14px; padding: 12px 14px; font-size: 17px; line-height: 1.4; font-weight: 500">{{{{{value}}}}}</div>
        </div>"""

# The header of a side sheet: in the wide sheet it sits at the top, next to the close button (#323).
H_TODO = f'''<h2 style="margin: 0; font-weight: 600; font-size: 28px; line-height: 1.08; letter-spacing: -0.02em">{{{{openTitle}}}}</h2>'''
H_MAIL = f'''<div style="{M}">{{{{openFrom}}}} · {{{{openDate}}}} · {{{{openArea}}}}</div>
        <h2 style="margin: 0; font-weight: 600; font-size: 28px; line-height: 1.08; letter-spacing: -0.015em">{{{{openSubject}}}}</h2>'''
H_PAPER = f'''<div style="{M}">{{{{openMeta}}}}</div>
        <h2 style="margin: 0; font-weight: 600; font-size: 28px; line-height: 1.08; letter-spacing: -0.015em">{{{{openTitle}}}}</h2>'''
H_MOVE = f'''<div style="{M}">{{{{openMeta}}}}</div>
        <h2 style="margin: 0; font-weight: 600; font-size: 28px; line-height: 1.08; letter-spacing: -0.015em">{{{{openWho}}}}</h2>
        <div style="font-weight: 600; font-size: 40px; line-height: 1.05; letter-spacing: -0.02em">{{{{openAmt}}}}</div>'''
def headrow(head, close):
    return f'''<div style="padding: 12px 10px 0 22px; display: flex; align-items: flex-start; gap: 8px">
        <div style="flex-grow: 1; min-width: 0; padding-top: 10px; display: flex; flex-direction: column; gap: 6px">{head}</div>
        <button onClick="{{{{{close}}}}}" aria-label="Close" style="flex: none; background: transparent; color: {{{{ink}}}}; border: 0; width: 44px; height: 44px; display: flex; align-items: center; justify-content: center">{X}</button>
      </div>'''
def views(a, ha, b, hb):
    return f'<sc-if value="{{{{{a}}}}}" hint-placeholder-val="{{{{true}}}}">{ha}</sc-if><sc-if value="{{{{{b}}}}}" hint-placeholder-val="{{{{false}}}}">{hb}</sc-if>'
def detail(panel_bg, drop=True, head=True):
    """An opened todo (BRF-012): what to do, then the mail it came from, what goes with it, what I read (#323)."""
    line = "border-top: 1px solid color-mix(in srgb, {{ink}} 15%, transparent)"
    tail = (f'<sc-if value="{{{{changeMore}}}}" hint-placeholder-val="{{{{true}}}}"><div>{footrow(I_LEARN, "Improve this", "toggleChange", "changeOpen")}<div style="padding-bottom: {{{{changePad}}}}">{CHANGE}</div></div></sc-if>')
    top = H_TODO if head else ""
    return f'''{top}
        {inshort("openWhy")}
        <div style="display: flex; flex-direction: column; gap: 8px">
          {sec(I_HOW, "How to do it")}
          <div data-how style="border: 2px solid {{{{ink}}}}; border-radius: 18px; padding: 14px 16px; display: flex; flex-direction: column; gap: 10px">
            <sc-for list="{{{{openSteps}}}}" as="step" hint-placeholder-count="3">
              <div style="display: flex; gap: 10px; font-size: 16px; line-height: 1.4"><span style="font-family: 'DM Mono', monospace; font-size: 14px; padding-top: 2px">{{{{step.n}}}}</span><span style="display: flex; flex-direction: column; gap: 8px; flex-grow: 1; min-width: 0"><span>{{{{step.text}}}}</span>{STEPACTS}</span></div>
            </sc-for>
            <sc-for list="{{{{openCopy}}}}" as="row" hint-placeholder-count="0">
              <div style="display: flex; align-items: center; gap: 10px; border-top: 1px solid {{{{line}}}}; padding-top: 8px">
                <div style="display: flex; flex-direction: column; gap: 2px; flex-grow: 1; min-width: 0"><span style="{M}">{{{{row.k}}}}</span><span style="font-family: 'DM Mono', monospace; font-size: 14px; line-height: 1.45; overflow-wrap: anywhere">{{{{row.v}}}}</span></div>
                <button class="{{{{row.cls}}}}" onClick="{{{{row.copy}}}}" style="background: transparent; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 6px 12px; min-height: 40px; font-weight: 600; font-size: 14px; flex-shrink: 0">{{{{row.label}}}}</button>
              </div>
            </sc-for>
            {GO}
          </div>
        </div>
        <sc-if value="{{{{openHasMail}}}}" hint-placeholder-val="{{{{true}}}}">
        <div data-mail-part style="display: flex; flex-direction: column; gap: 8px">
          {sec(I_MAIL, "The mail it came from")}
          {mailtext("mailBody", True)}
          <button aria-expanded="{{{{mailWhole}}}}" onClick="{{{{toggleMail}}}}" style="align-self: flex-start; background: transparent; color: {{{{ink}}}}; border: 0; padding: 4px 0; min-height: 40px; font-family: inherit; font-size: 15px; text-decoration: underline">{{{{mailToggle}}}}</button>
        </div>
        </sc-if>
        <sc-if value="{{{{hasWith}}}}" hint-placeholder-val="{{{{true}}}}">
        <div style="display: flex; flex-direction: column; gap: 4px">
          {sec(I_WITH, "Related")}
          {withrows()}
        </div>
        </sc-if>
      {historypart(panel_bg, before=tail)}'''
def donebar(text_on):
    return f'''<button onClick="{{{{finishOpen}}}}" style="flex: 1 0 100%; justify-content: center; background: {{{{barText}}}}; color: {{{{bar}}}}; --il: {{{{iconLine}}}}; --io: {{{{iconOp}}}}; border: 0; border-radius: 12px; padding: 12px 16px; min-height: 46px; font-family: inherit; font-weight: 600; font-size: 15px; display: flex; align-items: center; gap: 8px">{ico(I_CHECK, 18)}{{{{openDone}}}}</button>
        <sc-if value="{{{{openCanSkip}}}}" hint-placeholder-val="{{{{true}}}}"><button onClick="{{{{skipOpen}}}}" style="flex-grow: 1; justify-content: center; background: {{{{barText}}}}; color: {{{{bar}}}}; --il: {{{{iconLine}}}}; --io: {{{{iconOp}}}}; border: 0; border-radius: 12px; padding: 12px 16px; min-height: 46px; font-family: inherit; font-weight: 600; font-size: 15px; display: flex; align-items: center; gap: 8px">{ico(I_CLOSE, 18)}Not needed</button></sc-if>
        <sc-if value="{{{{openCanLater}}}}" hint-placeholder-val="{{{{true}}}}">
          <span class="later" style="position: relative; display: flex; flex-grow: 1"><button tabindex="0" aria-haspopup="true" style="flex-grow: 1; justify-content: center; background: {{{{barText}}}}; color: {{{{bar}}}}; --il: {{{{iconLine}}}}; --io: {{{{iconOp}}}}; border: 0; border-radius: 12px; padding: 12px 16px; min-height: 46px; font-family: inherit; font-weight: 600; font-size: 15px; display: flex; align-items: center; gap: 8px; touch-action: manipulation; user-select: none; -webkit-user-select: none">{ico(I_CLOCK, 17)}Later</button><span class="pop" style="position: absolute; left: 0; bottom: 100%; padding-bottom: 6px; z-index: 6"><span style="display: flex; flex-direction: column; gap: 6px; align-items: stretch; background: {{{{sheet}}}}; padding: 6px; border-radius: 16px; box-shadow: 0 6px 18px rgba(0,0,0,.18)"><button tabindex="0" onClick="{{{{openTomorrow}}}}" style="background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 10px 14px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px; white-space: nowrap">Tomorrow</button><button tabindex="0" onClick="{{{{openThreeDays}}}}" style="background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 10px 14px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px; white-space: nowrap">In three days</button><button tabindex="0" onClick="{{{{openNextWeek}}}}" style="background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 10px 14px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px; white-space: nowrap">Next week</button></span></span></span>
        </sc-if>'''
import re
FIELD=re.compile(r'<label style="([^"]*)">\s*(<svg.*?</svg>)\s*<span[^>]*>[^<]*</span>\s*<input type="text" placeholder="([^"]*)"[^>]*>\s*</label>', re.S)
def page(title, body, w, h, js=None, props=None, views=None):
    """`views`: the board's states, (label, start state) pairs, picked with its "view" switch; the first is the default."""
    views = views or []
    start = "{}" if not views else f"({json.dumps(dict(views), ensure_ascii=False)}[this.props.view ?? {json.dumps(views[0][0])}] || {{}})"
    js = (js or logic).replace("__STATE__", start)
    if "histVals" in js:
        js = js.replace("class Component extends DCLogic {", "class Component extends DCLogic {\n" + HISTJS, 1)
    if "this.topScroll(" in js:
        js = js.replace("class Component extends DCLogic {", "class Component extends DCLogic {\n" + TOPJS, 1)
    if "this.step(" in js:
        js = js.replace("class Component extends DCLogic {", "class Component extends DCLogic {\n" + STEPJS, 1)
    if js and "this.askVals(" in js:
        js = js.replace("class Component extends DCLogic {", "class Component extends DCLogic {\n" + ASKJS, 1)
    find = "FindWide.dc.html" if w > 600 else "Find.dc.html"
    body, nfields = FIELD.subn(lambda m: f'<a href="{find}" style="text-decoration: none; {m.group(1)}">{m.group(2)}<span style="font-size: 16px; opacity: .6">{m.group(3)}</span></a>', body)
    js = (js or logic).replace('__COMP__', 'BackOffice.dc.html' if w < 600 else 'BackOfficeCompWide.dc.html').replace('__MONEY__', 'Money.dc.html' if w < 600 else 'MoneyWide.dc.html')
    props = props or '"situation":{"editor":"enum","options":["All clear","Mostly clear","Clouding over","Rain today","Foggy"],"default":"Mostly clear"},"nightShift":{"editor":"boolean","default":false}'
    if views:
        props += ',"view":{"editor":"enum","options":%s,"default":%s}' % (json.dumps([v[0] for v in views]), json.dumps(views[0][0]))
    props = props.replace("'", "&#39;")  # the attribute itself is single-quoted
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
<div style="display: contents; --il: {{{{iconLine}}}}; --io: {{{{iconOp}}}}">{body}</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{{props},"$preview":{{"width":{w},"height":{h}}}}}'>
{js}</script>
</body>
</html>
'''
# Every board, in the order and group the canvas shows them (one row per group, phone boards first).
BOARDS = []
def board(name, title, group, body, w, h, js=None, props=None, views=None):
    """Write one board, with its states (merged over its logic's defaults) behind its "view" switch, and list it."""
    open(f"{out}/{name}.dc.html", "w").write(page(title, body, w, h, js, props, views))
    BOARDS.append({"file": f"{name}.dc.html", "title": title, "group": group, "w": w, "h": h})
SEARCH='<svg aria-hidden="true" width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><circle cx="9" cy="9" r="5.5"/><path d="M13.5 13.5L17 17"/></svg>'
def bottombar(cur=None):
    on = 'background: {{barText}}; color: {{bar}}; border-radius: 10px; font-weight: 500'
    def it(label, href, icon=None):
        """A place: a word, or its icon, which takes the words' colour and shows its light layer when current."""
        st = on if cur == label else ''
        ac = 'aria-current="page" ' if cur == label else ''
        if icon:
            look = f'--il: currentColor; --io: {1 if cur == label else 0}'
            return f'<a href="{href}" aria-label="{label}" {ac}style="flex: 0 0 48px; display: flex; align-items: center; justify-content: center; text-decoration: none; {look}; {st}">{ico(icon, 24)}</a>'
        return f'<a href="{href}" {ac}style="flex: 1 1 0; text-decoration: none; text-align: center; padding: 13px 0; {st}">{label}</a>'
    return f"""<div style="padding: 12px 20px 14px; background: {{{{bar}}}}; display: flex; flex-direction: column; gap: 10px; border-radius: 26px 26px 0 0; transition: background-color .4s">
    <nav aria-label="Main" style="display: flex; gap: 6px; align-items: stretch; font-family: 'DM Mono', monospace; font-size: 13px; letter-spacing: 0.04em; text-transform: uppercase; color: {{{{barText}}}}">
      {it("Today","Today.dc.html")}
      {it("Calendar","Calendar.dc.html")}
      {it("Mail","Mail.dc.html",I_MAIL)}
      {it("Papers","Papers.dc.html",I_PAPER)}
      {it("Money","Money.dc.html",I_MONEY)}
    </nav>
  </div>"""
# Your picture (the drawn stand-in, as in Your profile): the rail foot and the phone's menu button (UIX-027).
FACE='<svg aria-hidden="true" viewBox="0 0 64 64" width="100%" height="100%"><rect width="64" height="64" fill="#F4B183"/><circle cx="32" cy="25" r="12" fill="#7A3E1D"/><path d="M10 64c2-14 11-21 22-21s20 7 22 21z" fill="#2E6F6A"/></svg>'
CHEV='<svg aria-hidden="true" width="12" height="12" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M2.5 4.5L6 8l3.5-3.5"/></svg>'
def areaitems(fg):
    return f"""<sc-for list="{{{{areas}}}}" as="area" hint-placeholder-count="3">
          <button onClick="{{{{area.pick}}}}" aria-pressed="{{{{area.on}}}}" style="background: transparent; color: {fg}; border: 0; padding: 10px 12px; min-height: 44px; display: flex; align-items: center; gap: 10px; font-size: 16px; text-align: left"><span aria-hidden="true" style="width: 14px; height: 14px; border-radius: 4px; background: {{{{area.strong}}}}"></span><span style="font-weight: {{{{area.weight}}}}">{{{{area.longLabel}}}}</span></button>
        </sc-for>"""
def phonemenu():
    """Your menu on a phone: your picture, top right, the same on every place (UIX-027)."""
    return f"""<details style="position: relative">
      <summary aria-label="Your menu" style="list-style: none; cursor: pointer; width: 48px; height: 48px; border-radius: 999px; overflow: hidden; display: flex">{FACE}</summary>
      <div class="a-in" style="position: absolute; right: 0; top: 100%; margin-top: 6px; z-index: 7; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 18px; padding: 8px; display: flex; flex-direction: column; min-width: 190px">
        <a href="Profile.dc.html" style="padding: 12px; text-decoration: none; font-size: 16px">Your profile</a>
        <a href="BackOffice.dc.html" style="padding: 12px; text-decoration: none; font-size: 16px">Back office</a>
        <a href="#" style="padding: 12px; text-decoration: none; font-size: 16px">Log out</a>
      </div>
    </details>"""
def searchtop(hint=None, field=None):
    """The top row of a phone screen (UIX-025, UIX-026): the find field with the area switch at its start, then your menu.
    `hint` names the place; without one the field names the area in view. `field` is Find's own, live field.
    The row scrolls away with the page and comes back on scrolling up (top.js)."""
    look = "flex: 1 1 0; min-width: 0; min-height: 48px; box-sizing: border-box; display: flex; align-items: center; font-size: 16px"
    words = hint or '<sc-for list="{{areas}}" as="area" hint-placeholder-count="1"><sc-if value="{{area.on}}" hint-placeholder-val="{{true}}">{{area.find}}</sc-if></sc-for>'
    inside = field or f'<a href="Find.dc.html" style="{look}; text-decoration: none; padding-left: 12px; white-space: nowrap; overflow: hidden"><span style="opacity: .8">{words}</span></a>'
    return f"""<div data-top style="position: sticky; top: 0; z-index: 7; padding: 12px 20px 10px; display: flex; align-items: center; gap: 12px; background: {{{{paper}}}}; transition: transform .25s cubic-bezier(.2,.7,.2,1), background-color .4s">
      <div style="flex: 1 1 0; min-width: 0; display: flex; align-items: center; background: {{{{sheet}}}}; border-radius: 14px; padding-right: 8px; transition: background-color .4s">
        <details style="position: relative; flex: none">
          <summary aria-label="Which area" style="list-style: none; cursor: pointer; padding: 0 10px 0 14px; min-height: 48px; box-sizing: border-box; display: flex; align-items: center; gap: 7px">
            <sc-for list="{{{{areas}}}}" as="area" hint-placeholder-count="1"><sc-if value="{{{{area.on}}}}" hint-placeholder-val="{{{{true}}}}"><span aria-hidden="true" style="width: 14px; height: 14px; border-radius: 4px; background: {{{{area.strong}}}}"></span></sc-if></sc-for>{CHEV}
          </summary>
          <div class="a-in" onClick="{{{{shutMenu}}}}" style="position: absolute; left: 0; top: 100%; margin-top: 6px; z-index: 6; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 18px; padding: 6px; display: flex; flex-direction: column; min-width: 190px">
            {areaitems("{{ink}}")}
          </div>
        </details>
        <span aria-hidden="true" style="flex: none; width: 1.5px; height: 24px; background: currentColor; opacity: .25"></span>
        {inside}
      </div>
      {phonemenu()}
    </div>"""
PAGE='<div class="scroll" onScroll="{{topScroll}}" style="flex: 1 1 0; min-height: 0; overflow-y: auto; position: relative">'  # the whole page scrolls, its top row with it
FONT="font-family: Fraunces, Georgia, serif; font-variation-settings: 'SOFT' 100, 'WONK' 1"
phone=f'''<div style="width: 390px; height: 844px; box-sizing: border-box; background: {{{{paper}}}}; color: {{{{ink}}}}; {FONT}; display: flex; flex-direction: column; position: relative; overflow: hidden; transition: background-color .4s, color .4s">
  {PAGE}
    {searchtop()}
  <div style="padding: 14px 24px 0; display: flex; flex-direction: column; gap: 8px">
    <div style="{M}">Wed 9 Dec · today's report</div>
    {headline(44,6)}
    <p class="{{{{subCls}}}}" style="margin: 0; font-size: 17px; line-height: 1.4; font-weight: 500">{{{{sub}}}}</p>
  </div>
  <div style="padding: 16px 20px 20px; display: flex; flex-direction: column; gap: 14px">
    <div style="display: flex; flex-direction: column">
      {cards(18,15)}
    </div>
    {todayevents(16,'Calendar.dc.html')}
    {prose(16,'Receipt.dc.html')}
  </div>
  </div>
  {bottombar("Today")}
  <sc-if value="{{{{sheetOpen}}}}" hint-placeholder-val="{{{{false}}}}">
    <div role="dialog" aria-label="{{{{openTitle}}}}" class="{{{{fullCls}}}}" style="position: absolute; inset: 0; z-index: 10; background: {{{{paper}}}}; color: {{{{ink}}}}; display: flex; flex-direction: column">
      <div style="padding: 14px 20px 0; display: flex; justify-content: space-between; align-items: center">
        <button onClick="{{{{closeSheet}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 10px 0; min-height: 44px; font-size: 16px; display: flex; align-items: center; gap: 6px"><svg aria-hidden="true" width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M11 3L5 9l6 6"/></svg>Today</button>
        <div style="{M}">{{{{openMeta}}}}</div>
      </div>
      <div class="scroll" style="flex: 1 1 0; min-height: 0; overflow-y: auto; padding: 10px 24px 20px; display: flex; flex-direction: column; gap: 18px">
        {detail("{{sheet}}")}
      </div>
      <div style="padding: 12px 20px 22px; background: {{{{bar}}}}; border-radius: 26px 26px 0 0; display: flex; gap: 8px; flex-wrap: wrap">
        {donebar("{{barText}}")}
      </div>
    </div>
  </sc-if>
</div>'''
def nav(label,cur):
    extra='aria-current="page" ' if cur else ''
    st="font-weight: 600; background: {{barText}}; color: {{bar}}" if cur else "font-weight: 500"
    href = {"Calendar": "CalendarWide.dc.html", "Mail": "MailWide.dc.html", "Papers": "PapersWide.dc.html", "Money": "MoneyWide.dc.html"}.get(label, "#")
    return f'<a class="h-nav" href="{href}" {extra}style="text-decoration: none; padding: 11px 10px; border-radius: 12px; font-size: 19px; {st}">{label}</a>'
wide=f'''<div style="min-height: 100vh; box-sizing: border-box; background: {{{{paper}}}}; color: {{{{ink}}}}; {FONT}; display: flex; flex-wrap: wrap; transition: background-color .4s, color .4s">
  <nav aria-label="Main" style="flex: 1 1 220px; box-sizing: border-box; background: {{{{bar}}}}; color: {{{{barText}}}}; padding: 28px 18px 22px; display: flex; flex-direction: column; gap: 26px; transition: color .4s">
    <div style="font-weight: 600; font-size: 28px; letter-spacing: -0.02em; padding: 0 10px">autodo</div>
    <div style="display: flex; flex-direction: column; gap: 2px">
      {nav("Today",True)}{nav("Calendar",False)}{nav("Mail",False)}{nav("Papers",False)}{nav("Money",False)}
    </div>
    <div style="display: flex; flex-direction: column; gap: 4px">
      <div style="{M}; padding: 0 10px 4px">Areas</div>
      <sc-for list="{{{{areas}}}}" as="area" hint-placeholder-count="3">
        <button onClick="{{{{area.pick}}}}" aria-pressed="{{{{area.on}}}}" style="background: transparent; color: inherit; border: 0; padding: 9px 10px; min-height: 40px; display: flex; align-items: center; gap: 10px; font-size: 16px; text-align: left"><span aria-hidden="true" style="width: 16px; height: 16px; border-radius: 5px; background: {{{{area.dot}}}}; border: 2px solid {{{{area.ring}}}}; box-sizing: border-box; transition: border-color .3s"></span><span style="font-weight: {{{{area.weight}}}}">{{{{area.longLabel}}}}</span></button>
      </sc-for>
    </div>
    <div style="margin-top: auto; display: flex; flex-direction: column; gap: 2px">
      <details style="position: relative">
        <summary aria-label="Your menu" style="list-style: none; cursor: pointer; padding: 10px; border-radius: 12px; font-size: 16px; display: flex; align-items: center; gap: 10px"><span aria-hidden="true" style="width: 32px; height: 32px; border-radius: 999px; overflow: hidden; flex: 0 0 auto; display: flex">{FACE}</span>Alex</summary>
        <div class="a-in" style="position: absolute; left: 0; bottom: 100%; margin-bottom: 6px; z-index: 6; min-width: 190px; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 18px; padding: 8px; display: flex; flex-direction: column">
          <a href="ProfileWide.dc.html" style="padding: 12px; text-decoration: none; font-size: 16px">Your profile</a>
          <a href="BackOfficeWide.dc.html" style="padding: 12px; text-decoration: none; font-size: 16px">Back office</a>
          <a href="#" style="padding: 12px; text-decoration: none; font-size: 16px">Log out</a>
        </div>
      </details>
    </div>
  </nav>
  <main style="flex: 999 1 560px; min-width: 0; box-sizing: border-box; padding: 24px 40px 48px; display: flex; flex-direction: column; gap: 28px">
    <div style="display: flex; align-items: center; justify-content: space-between; gap: 20px; flex-wrap: wrap">
      <label style="flex: 1 1 320px; max-width: 520px; box-sizing: border-box; display: flex; align-items: center; gap: 10px; background: {{{{sheet}}}}; border-radius: 14px; padding: 0 14px; min-height: 48px; transition: background-color .4s">
        <svg aria-hidden="true" width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><circle cx="9" cy="9" r="5.5"/><path d="M13.5 13.5L17 17"/></svg>
        <span style="position: absolute; width: 1px; height: 1px; overflow: hidden">Find or ask</span>
        <input type="text" placeholder="Find anything, or ask" style="border: 0; background: transparent; font-family: Fraunces, Georgia, serif; font-size: 16px; color: inherit; flex-grow: 1; min-width: 0">
      </label>
      <div style="{M}">Wed 9 Dec · today's report</div>
    </div>
    <div style="display: flex; gap: 48px; flex-wrap: wrap; align-items: flex-start">
      <div style="flex: 1 1 380px; min-width: 0; max-width: 560px; display: flex; flex-direction: column; gap: 20px">
        <div style="display: flex; flex-direction: column; gap: 10px">
          {headline(64,8)}
          <p class="{{{{subCls}}}}" style="margin: 0; font-size: 19px; line-height: 1.4; font-weight: 500">{{{{sub}}}}</p>
        </div>
        <div style="display: flex; flex-direction: column">
          {cards(19,16,True)}
        </div>
      </div>
      <div style="flex: 1 1 320px; min-width: 0; max-width: 440px; display: flex; flex-direction: column; gap: 24px; padding-top: 14px">
        {todayevents(17,'CalendarWide.dc.html')}
        {prose(18,'ReceiptWide.dc.html')}
      </div>
    </div>
  </main>
  <sc-if value="{{{{sideOpen}}}}" hint-placeholder-val="{{{{false}}}}">
    <aside aria-label="{{{{openTitle}}}}" class="{{{{fullCls}}}}" style="position: fixed; top: 12px; right: 12px; bottom: 12px; z-index: 10; width: 456px; max-width: calc(100% - 24px); box-sizing: border-box; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 26px; overflow: hidden; display: flex; flex-direction: column">
      {headrow(f'<div style="{M}">{{{{openMeta}}}}</div>' + H_TODO, "closeSheet")}
      <div class="scroll" style="flex: 1 1 0; min-height: 0; overflow-y: auto; padding: 16px 22px 22px; display: flex; flex-direction: column; gap: 18px">
        {detail("{{paper}}", False, False)}
      </div>
      <div style="margin: 0 10px 10px; padding: 10px; background: {{{{paper}}}}; border-radius: 18px; display: flex; gap: 8px; align-items: center; flex-wrap: wrap; transition: background-color .4s">
        <button onClick="{{{{finishOpen}}}}" style="background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 12px; padding: 12px 16px; min-height: 46px; font-family: inherit; font-weight: 600; font-size: 15px; display: flex; align-items: center; gap: 8px">{ico(I_CHECK, 18)}{{{{openDone}}}}</button>
        <sc-if value="{{{{openCanSkip}}}}" hint-placeholder-val="{{{{true}}}}"><button onClick="{{{{skipOpen}}}}" style="background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 12px; padding: 12px 16px; min-height: 46px; font-family: inherit; font-weight: 600; font-size: 15px; display: flex; align-items: center; gap: 8px">{ico(I_CLOSE, 18)}Not needed</button></sc-if>
        <sc-if value="{{{{openCanLater}}}}" hint-placeholder-val="{{{{true}}}}">
          <span class="later" style="position: relative; display: flex"><button tabindex="0" aria-haspopup="true" style="background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 12px; padding: 12px 16px; min-height: 46px; font-family: inherit; font-weight: 600; font-size: 15px; display: flex; align-items: center; gap: 8px; touch-action: manipulation; user-select: none; -webkit-user-select: none">{ico(I_CLOCK, 17)}Later</button><span class="pop" style="position: absolute; left: 0; bottom: 100%; padding-bottom: 6px; z-index: 6"><span style="display: flex; flex-direction: column; gap: 6px; align-items: stretch; background: {{{{sheet}}}}; padding: 6px; border-radius: 16px; box-shadow: 0 6px 18px rgba(0,0,0,.18)"><button tabindex="0" onClick="{{{{openTomorrow}}}}" style="background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 10px 14px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px; white-space: nowrap">Tomorrow</button><button tabindex="0" onClick="{{{{openThreeDays}}}}" style="background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 10px 14px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px; white-space: nowrap">In three days</button><button tabindex="0" onClick="{{{{openNextWeek}}}}" style="background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 10px 14px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px; white-space: nowrap">Next week</button></span></span></span>
        </sc-if>

      </div>
    </aside>
  </sc-if>
</div>'''

# ---------------------------------------------------------------- areas: a small switch, and a coloured edge on each card in All
def areaswitch(fg):
    return f"""<button onClick="{{{{toggleAreas}}}}" aria-haspopup="true" aria-expanded="{{{{areaOpen}}}}" style="background: transparent; color: {fg}; border: 0; padding: 8px 4px; min-height: 40px; display: flex; align-items: center; gap: 7px; {M}"><span aria-hidden="true" style="width: 13px; height: 13px; border-radius: 4px; background: {{{{areaDot}}}}"></span>{{{{areaLabel}}}}{CHEV}</button>"""
qphone=phone
card='<div style="position: relative; background: {{sheet}}; outline: 2px solid {{card.ring}};'
assert card in qphone and card in wide
strip='<div style="position: relative; background: {{sheet}}; border-left: 6px solid {{card.strip}}; outline: 2px solid {{card.ring}};'
qphone=qphone.replace(card,strip)
i=wide.index('    <div style="display: flex; flex-direction: column; gap: 4px">\n      <div style="'+M+'; padding: 0 10px 4px">Areas</div>'); j=wide.index("    </div>\n",i)+len("    </div>\n")
qwide=wide[:i]+wide[j:]
k=qwide.index('      <details style="position: relative">\n        <summary aria-label="Your menu"')
qwide=qwide[:k]+f"""      <div style="position: relative; padding: 0 6px 6px">
        {areaswitch("inherit")}
        <sc-if value="{{{{areaOpen}}}}" hint-placeholder-val="{{{{false}}}}">
          <div class="a-in" style="position: absolute; left: 4px; bottom: 100%; z-index: 6; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 18px; padding: 6px; display: flex; flex-direction: column; min-width: 180px">
          {areaitems("{{ink}}")}
          </div>
        </sc-if>
      </div>
"""+qwide[k:]
qwide=qwide.replace(card,strip)
TODAY = [("The report", {}), ("A card opened", {"open": "daycare"}), ("What happened to a todo", {"open": "daycare", "histOpen": {"todo:daycare": True}}), ("Improve this", {"open": "daycare", "change": True}), ("Steps with buttons", {"sit": "Rain today", "open": "vote"}),
         ("A card done, with Undo", {"gone": {"bakker": True}, "notes": [{"id": "bakker", "stamp": "Paid", "text": "Bakker Dakwerken paid."}]}),
         ("Subscription cards", {"sit": "Clouding over", "more": True}), ("A subscription to cancel, opened", {"sit": "Clouding over", "more": True, "turned": {"spotify": True}, "open": "spotify"}),
         ("Interest to confirm, once", {"asks": ["interest"]}),
         ("A follow-up on mail you sent", {"sit": "Rain today", "open": "followup"}),
         ("A new version", {"news": "launcher"}), ("A new version, waiting for the window", {"news": "launcher", "upd": True}),
         ("A new version on a NAS", {"news": "nas"}), ("A new version, from another device", {"news": "steps"})]
board("Today", "Today", "Today", qphone, 390, 844, views=TODAY)
board("TodayWide", "Today, wide", "Today", qwide, 1280, 860, views=TODAY)

# ---------------------------------------------------------------- Put away
receipt=open("receipt.js").read()
BACK='<svg aria-hidden="true" width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M11 3L5 9l6 6"/></svg>'
def wayback(style):
    """Back to the mail or the paper a todo was opened from: in place of the meta line, or of Back on a phone."""
    return f'''<button onClick="{{{{backToMail}}}}" style="align-self: flex-start; display: flex; align-items: center; gap: 4px; background: transparent; color: {{{{ink}}}}; border: 0; font-family: inherit; {style}">{BACK}<span style="text-decoration: underline; text-underline-offset: 3px">{{{{todoBack}}}}</span></button>'''
H_BACK = wayback("margin: -6px 0; padding: 6px 0; font-size: 15px")
def areapick(fg, pos):
    return f"""<details style="position: relative">
      <summary aria-label="Which area" style="list-style: none; cursor: pointer; color: {fg}; padding: 8px 4px; min-height: 40px; box-sizing: border-box; display: flex; align-items: center; gap: 7px; {M}">
        <sc-for list="{{{{areas}}}}" as="area" hint-placeholder-count="1"><sc-if value="{{{{area.on}}}}" hint-placeholder-val="{{{{true}}}}"><span style="display: flex; align-items: center; gap: 7px"><span aria-hidden="true" style="width: 13px; height: 13px; border-radius: 4px; background: {{{{area.strong}}}}"></span>{{{{area.longLabel}}}}</span></sc-if></sc-for>{CHEV}
      </summary>
      <div class="a-in" style="position: absolute; {pos}; z-index: 6; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 18px; padding: 6px; display: flex; flex-direction: column; min-width: 190px">
        {areaitems("{{ink}}")}
      </div>
    </details>"""
def rail(today_href, cur='Today'):
    def item(label, href, cur):
        extra='aria-current="page" ' if cur else ''
        st="font-weight: 600; background: {{barText}}; color: {{bar}}" if cur else "font-weight: 500"
        return f'<a href="{href}" {extra}style="text-decoration: none; padding: 11px 10px; border-radius: 12px; font-size: 19px; {st}">{label}</a>'
    return f"""<nav aria-label="Main" style="flex: 1 1 220px; box-sizing: border-box; background: {{{{bar}}}}; color: {{{{barText}}}}; padding: 28px 18px 22px; display: flex; flex-direction: column; gap: 26px; transition: color .4s">
    <div style="font-weight: 600; font-size: 28px; letter-spacing: -0.02em; padding: 0 10px">autodo</div>
    <div style="display: flex; flex-direction: column; gap: 2px">
      {item("Today",today_href,cur=="Today")}{item("Calendar","CalendarWide.dc.html",cur=="Calendar")}{item("Mail","MailWide.dc.html",cur=="Mail")}{item("Papers","PapersWide.dc.html",cur=="Papers")}{item("Money","MoneyWide.dc.html",cur=="Money")}
    </div>
    <div style="margin-top: auto; display: flex; flex-direction: column; gap: 2px">
      <div style="padding: 0 6px 6px">{areapick("inherit", "left: 4px; bottom: 100%")}</div>
      <details style="position: relative">
        <summary aria-label="Your menu" style="list-style: none; cursor: pointer; padding: 10px; border-radius: 12px; font-size: 16px; display: flex; align-items: center; gap: 10px"><span aria-hidden="true" style="width: 32px; height: 32px; border-radius: 999px; overflow: hidden; flex: 0 0 auto; display: flex">{FACE}</span>Alex</summary>
        <div class="a-in" style="position: absolute; left: 0; bottom: 100%; margin-bottom: 6px; z-index: 6; min-width: 190px; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 18px; padding: 8px; display: flex; flex-direction: column">
          <a href="ProfileWide.dc.html" style="padding: 12px; text-decoration: none; font-size: 16px">Your profile</a>
          <a href="BackOfficeWide.dc.html" style="padding: 12px; text-decoration: none; font-size: 16px">Back office</a>
          <a href="#" style="padding: 12px; text-decoration: none; font-size: 16px">Log out</a>
        </div>
      </details>
    </div>
  </nav>"""
def tabs():
    return f"""<div role="tablist" aria-label="Kind" style="display: flex; gap: 4px; border-bottom: 2px solid {{{{ink}}}}">
      <sc-for list="{{{{tabs}}}}" as="tab" hint-placeholder-count="4">
        <button class="h-pill" role="tab" aria-selected="{{{{tab.on}}}}" onClick="{{{{tab.pick}}}}" style="background: {{{{tab.bg}}}}; color: {{{{tab.fg}}}}; border: 0; border-radius: 12px 12px 0 0; padding: 10px 14px; min-height: 44px; {M}; font-size: 13px; display: flex; gap: 8px; align-items: center; transition: background-color .25s, color .25s">{{{{tab.label}}}}<span style="opacity: .75">{{{{tab.count}}}}</span></button>
      </sc-for>
    </div>"""
def hows():
    return f"""<div role="group" aria-label="How" style="display: flex; gap: 6px; flex-wrap: wrap">
      <sc-for list="{{{{hows}}}}" as="h" hint-placeholder-count="3">
        <button class="h-pill" onClick="{{{{h.pick}}}}" aria-pressed="{{{{h.on}}}}" style="background: {{{{h.bg}}}}; color: {{{{h.fg}}}}; border: 2px solid {{{{ink}}}}; border-radius: 999px; padding: 4px 12px; min-height: 36px; font-size: 14px; font-weight: 500; white-space: nowrap; transition: background-color .2s, color .2s">{{{{h.label}}}}</button>
      </sc-for>
    </div>"""
def daylist(px):
    return f"""<div class="{{{{listCls}}}}" style="display: flex; flex-direction: column; gap: 18px">
      <sc-for list="{{{{days}}}}" as="day" hint-placeholder-count="2">
        <div style="display: flex; flex-direction: column; gap: 8px">
          <div style="{M}; padding: 0 4px">{{{{day.label}}}}</div>
          <div style="display: flex; flex-direction: column; gap: 8px">
            <sc-for list="{{{{day.rows}}}}" as="row" hint-placeholder-count="4">
              <div style="background: {{{{sheet}}}}; border-left: 6px solid {{{{row.strip}}}}; border-radius: 18px; padding: 10px 14px 4px; display: flex; flex-direction: column; gap: 4px; transition: background-color .4s">
                <div style="display: flex; justify-content: space-between; align-items: center; gap: 10px; min-height: 22px">
                  <span style="{M}">{{{{row.meta}}}}</span>
                  <sc-if value="{{{{row.isBack}}}}" hint-placeholder-val="{{{{false}}}}">
                    <span class="{{{{row.stampCls}}}}" style="rotate: -4deg; font-family: 'DM Mono', monospace; font-weight: 500; font-size: 11px; letter-spacing: 0.08em; text-transform: uppercase; color: {{{{stamp}}}}; border: 2px solid {{{{stamp}}}}; border-radius: 6px; padding: 2px 6px">Put back</span>
                  </sc-if>
                </div>
                <div style="font-size: {px}px; line-height: 1.4; text-decoration: {{{{row.deco}}}}; opacity: {{{{row.fade}}}}; transition: opacity .3s">{{{{row.text}}}}</div>
                <sc-if value="{{{{row.subsOpen}}}}" hint-placeholder-val="{{{{false}}}}">
                  <div class="fold a-unfold"><div>
                    <div style="display: flex; flex-direction: column; gap: 4px; padding: 6px 0 2px 14px; border-left: 2px solid {{{{ink}}}}; margin-top: 4px">
                      <sc-for list="{{{{row.subs}}}}" as="sub" hint-placeholder-count="3">
                        <div style="font-size: 15px; line-height: 1.35">{{{{sub.text}}}}</div>
                      </sc-for>
                    </div>
                  </div></div>
                </sc-if>
                <div style="display: flex; gap: 18px; align-items: center; flex-wrap: wrap">
                    <button onClick="{{{{row.toggle}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; min-height: 40px; font-size: 15px; text-decoration: underline">{{{{row.btn}}}}</button>
                  <sc-if value="{{{{row.hasSubs}}}}" hint-placeholder-val="{{{{false}}}}">
                    <button onClick="{{{{row.toggleSubs}}}}" aria-expanded="{{{{row.subsOpen}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; min-height: 40px; font-size: 15px; text-decoration: underline">{{{{row.subsLabel}}}}</button>
                  </sc-if>
                </div>
              </div>
            </sc-for>
          </div>
        </div>
      </sc-for>
      <sc-if value="{{{{isEmpty}}}}" hint-placeholder-val="{{{{false}}}}">
        <p style="margin: 0; padding: 4px; font-size: 17px; line-height: 1.42">Nothing here since yesterday. I had a quiet day too.</p>
      </sc-if>
      <a href="#" style="font-size: 16px; padding: 10px 4px">Earlier days</a>
    </div>"""
rphone=f"""<div style="width: 390px; height: 844px; box-sizing: border-box; background: {{{{paper}}}}; color: {{{{ink}}}}; {FONT}; display: flex; flex-direction: column; position: relative; overflow: hidden; transition: background-color .4s, color .4s">
  {PAGE}
    {searchtop()}
  <div style="padding: 6px 24px 0; display: flex; flex-direction: column; gap: 6px">
    <a href="Today.dc.html" style="align-self: flex-start; text-decoration: none; padding: 10px 0; font-size: 16px; display: flex; align-items: center; gap: 6px">{BACK}Today</a>
    <h1 style="margin: 0; font-weight: 600; font-size: 38px; line-height: 1; letter-spacing: -0.02em">Put away</h1>
    <p style="margin: 0; font-size: 16px; line-height: 1.4; font-weight: 500">{{{{summary}}}}</p>
  </div>
  <div style="padding: 14px 20px 0; display: flex; flex-direction: column; gap: 10px">{tabs()}{hows()}</div>
  <div style="padding: 16px 20px 20px">
    {daylist(16)}
  </div>
  </div>
  {bottombar()}
</div>"""
rwide=f"""<div style="min-height: 100vh; box-sizing: border-box; background: {{{{paper}}}}; color: {{{{ink}}}}; {FONT}; display: flex; flex-wrap: wrap; transition: background-color .4s, color .4s">
  {rail("TodayWide.dc.html")}
  <main style="flex: 999 1 560px; min-width: 0; box-sizing: border-box; padding: 24px 40px 48px; display: flex; flex-direction: column; gap: 24px">
    <label style="max-width: 520px; box-sizing: border-box; display: flex; align-items: center; gap: 10px; background: {{{{sheet}}}}; border-radius: 14px; padding: 0 14px; min-height: 48px; transition: background-color .4s">
      {SEARCH}
      <span style="position: absolute; width: 1px; height: 1px; overflow: hidden">Find or ask</span>
      <input type="text" placeholder="Find anything, or ask" style="border: 0; background: transparent; font-family: Fraunces, Georgia, serif; font-size: 16px; color: inherit; flex-grow: 1; min-width: 0">
    </label>
    <div style="display: flex; gap: 48px; flex-wrap: wrap; align-items: flex-start">
      <div style="flex: 1 1 420px; min-width: 0; max-width: 640px; display: flex; flex-direction: column; gap: 18px">
        <div style="display: flex; flex-direction: column; gap: 6px">
          <a href="TodayWide.dc.html" style="align-self: flex-start; text-decoration: none; padding: 8px 0; font-size: 16px; display: flex; align-items: center; gap: 6px">{BACK}Today</a>
          <h1 style="margin: 0; font-weight: 600; font-size: 56px; line-height: 1; letter-spacing: -0.02em">Put away</h1>
          <p style="margin: 0; font-size: 18px; line-height: 1.4; font-weight: 500">{{{{summary}}}}</p>
        </div>
        {tabs()}
        {hows()}
        {daylist(17)}
      </div>
      <div style="flex: 0 1 240px; display: flex; flex-direction: column; gap: 18px; padding-top: 52px">
        <div style="{M}">Since yesterday</div>
        <div style="display: flex; flex-direction: column; gap: 10px">
          <div style="display: flex; align-items: baseline; gap: 10px"><span style="font-weight: 600; font-size: 56px; line-height: 1; letter-spacing: -0.02em">{{{{mails}}}}</span><span style="font-size: 18px">mails</span></div>
          <div style="display: flex; align-items: baseline; gap: 10px"><span style="font-weight: 600; font-size: 56px; line-height: 1; letter-spacing: -0.02em">{{{{papers}}}}</span><span style="font-size: 18px">papers</span></div>
          <div style="display: flex; align-items: baseline; gap: 10px"><span style="font-weight: 600; font-size: 56px; line-height: 1; letter-spacing: -0.02em">{{{{pays}}}}</span><span style="font-size: 18px">payments</span></div>
        </div>
        <p style="margin: 0; font-size: 16px; line-height: 1.42">Nothing looked odd. Anything I got wrong, put it back and I'll do it differently next time.</p>
      </div>
    </div>
  </main>
</div>"""
RPROPS='"nightShift":{"editor":"boolean","default":false}'
RECEIPT = [("What I put away", {}), ("After asking", {"how": "After asking"}), ("A line put back", {"back": {"news": True}})]
board("Receipt", "Put away", "Receipt", rphone, 390, 844, receipt, RPROPS, RECEIPT)
board("ReceiptWide", "Put away, wide", "Receipt", rwide, 1280, 860, receipt, RPROPS, RECEIPT)

# ---------------------------------------------------------------- mail
mailjs=open("mail.js").read()
def mailtabs():
    return tabs().replace('aria-label="Kind"','aria-label="Folder"').replace('padding: 10px 14px; min-height: 44px;','padding: 10px 11px; min-height: 44px; white-space: nowrap;').replace('font-size: 13px; display: flex; gap: 8px','font-size: 12px; display: flex; gap: 6px')
def notes():
    return f"""<sc-for list="{{{{notes}}}}" as="note" hint-placeholder-count="0">
        <div class="{{{{note.cls}}}}"><div>
          <div style="display: flex; align-items: center; gap: 10px; padding: 0 4px 12px">
            <span class="{{{{note.stampCls}}}}" style="flex: none; rotate: -4deg; font-family: 'DM Mono', monospace; font-weight: 500; font-size: 11px; letter-spacing: 0.08em; text-transform: uppercase; color: {{{{stamp}}}}; border: 2px solid {{{{stamp}}}}; border-radius: 6px; padding: 2px 6px">Put away</span>
            <span style="font-size: 15px; line-height: 1.35; flex-grow: 1; min-width: 0">{{{{note.text}}}}</span>
            <button onClick="{{{{note.undo}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; min-height: 40px; font-size: 15px; text-decoration: underline">Undo</button>
          </div>
        </div></div>
      </sc-for>"""
def maillist(px, receipt):
    return f"""<div style="display: flex; flex-direction: column">
      {notes()}
      <sc-if value="{{{{canPutAll}}}}" hint-placeholder-val="{{{{false}}}}">
        <div data-put-all style="display: flex; justify-content: flex-end; padding: 0 0 8px">
          <button class="h-pill" onClick="{{{{putAll}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; border-radius: 10px; padding: 8px 6px; min-height: 40px; font-family: inherit; font-weight: 600; font-size: 15px; display: flex; align-items: center; gap: 6px">{ico(I_CHECK, 17)}{{{{putAllLabel}}}}</button>
        </div>
      </sc-if>
      <div class="{{{{listCls}}}}" style="display: flex; flex-direction: column">
        <sc-for list="{{{{rows}}}}" as="row" hint-placeholder-count="3">
          <div class="{{{{row.cls}}}}"><div style="position: relative">
            <button class="h-row" onClick="{{{{row.open}}}}" style="display: flex; align-items: center; gap: 10px; width: 100%; box-sizing: border-box; text-align: left; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 0; border-left: 6px solid {{{{row.strip}}}}; outline: 2px solid {{{{row.ring}}}}; outline-offset: -2px; border-radius: 18px; padding: 12px 14px; margin-bottom: 8px; transition: background-color .4s, outline-color .2s">
            <span style="display: flex; flex-direction: column; gap: 4px; flex-grow: 1; min-width: 0">
              <span style="display: flex; justify-content: space-between; align-items: baseline; gap: 10px">
                <span style="font-weight: 600; font-size: {px+1}px; line-height: 1.25">{{{{row.from}}}}</span>
                <span style="{M}; flex: none">{{{{row.date}}}}</span>
              </span>
              <span style="font-size: {px-1}px; line-height: 1.38">{{{{row.short}}}}</span>
              <span style="display: flex; gap: 8px; align-items: center; padding-top: 2px; min-height: {{{{row.metaHeight}}}}">
                <sc-if value="{{{{row.hasCard}}}}" hint-placeholder-val="{{{{false}}}}">
                  <span style="{M}; font-size: 11px; background: {{{{hl}}}}; color: {{{{hlText}}}}; padding: 2px 6px; border-radius: 4px">{{{{row.todayTag}}}}</span>
                </sc-if>
                <span style="{M}; font-size: 11px">{{{{row.meta}}}}</span>
              </span>
            </span>{ico(I_NEXT, 20)}
          </button>
          <sc-if value="{{{{row.canAway}}}}" hint-placeholder-val="{{{{false}}}}">
            <button class="h-pill" data-row-away onClick="{{{{row.putAway}}}}" style="position: absolute; right: 38px; bottom: 17px; background: transparent; color: {{{{ink}}}}; border: 0; border-radius: 10px; padding: 0 6px; min-height: 40px; font-family: inherit; font-weight: 600; font-size: 15px; display: flex; align-items: center; gap: 6px">{ico(I_CHECK, 17)}Put it away</button>
          </sc-if>
          </div></div>
        </sc-for>
        <sc-if value="{{{{isEmpty}}}}" hint-placeholder-val="{{{{false}}}}">
          <p style="margin: 0; padding: 4px; font-size: 17px; line-height: 1.42">{{{{emptyText}}}}</p>
        </sc-if>
        <sc-if value="{{{{showNoise}}}}" hint-placeholder-val="{{{{false}}}}">
          <p style="margin: 0; padding: 8px 4px; font-size: 16px; line-height: 1.42">And 14 newsletters and notifications I did not show you. <a href="{receipt}">Show them</a>.</p>
        </sc-if>
      </div>
    </div>"""
def areaswitch(lst, label):
    """The areas as radio chips: where a paper or a mail goes (#322)."""
    return f"""<div role="radiogroup" aria-label="{label}" style="display: flex; gap: 8px; flex-wrap: wrap">
                  <sc-for list="{{{{{lst}}}}}" as="a" hint-placeholder-count="2">
                    <button role="radio" aria-checked="{{{{a.on}}}}" onClick="{{{{a.pick}}}}" style="display: flex; align-items: center; gap: 8px; background: {{{{a.bg}}}}; color: {{{{a.fg}}}}; border: 2px solid {{{{ink}}}}; border-radius: 999px; padding: 8px 14px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px"><span aria-hidden="true" style="width: 13px; height: 13px; border-radius: 4px; background: {{{{a.strong}}}}"></span>{{{{a.label}}}}</button>
                  </sc-for>
                </div>"""
def doneline(word, text, undo):
    return f"""<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; padding: 4px 0">
            <span class="a-thump" style="flex: none; {STAMP}">{word}</span>
            <span style="font-size: 15px; line-height: 1.35; flex: 1 1 200px; min-width: 0">{{{{{text}}}}}</span>
            <button onClick="{{{{{undo}}}}}" style="margin-left: auto; background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; min-height: 40px; font-family: inherit; font-size: 15px; text-decoration: underline">Undo</button>
          </div>"""
TODOBTNS='<div style="display: flex; gap: 8px; flex-wrap: wrap; align-items: center">' \
    + OPENS.replace("X.", "td.") + \
    f'<button class="h-pill" onClick="{{{{td.finish}}}}" style="position: relative; z-index: 1; margin-left: -6px; background: transparent; color: {{{{ink}}}}; border: 0; border-radius: 10px; padding: 8px 6px; min-height: 40px; font-family: inherit; font-weight: 600; font-size: 15px; display: flex; align-items: center; gap: 6px">{ico(I_CHECK, 17)}{{{{td.done}}}}</button>' \
    f'<sc-if value="{{{{td.canLater}}}}" hint-placeholder-val="{{{{true}}}}"><span class="later" style="position: relative; z-index: 1; display: flex"><button tabindex="0" aria-haspopup="true" style="background: transparent; color: {{{{ink}}}}; border: 0; border-radius: 10px; padding: 8px 6px; min-height: 40px; font-family: inherit; font-weight: 600; font-size: 15px; display: flex; align-items: center; gap: 6px">{ico(I_CLOCK, 18)}Later</button><span class="pop" style="position: absolute; left: 0; top: 100%; padding-top: 4px; z-index: 5"><span style="display: flex; flex-direction: column; gap: 6px; align-items: stretch; background: {{{{sheet}}}}; padding: 6px; border-radius: 16px; box-shadow: 0 6px 18px rgba(0,0,0,.18)"><button tabindex="0" onClick="{{{{td.tomorrow}}}}" style="background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 10px 14px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px; white-space: nowrap">Tomorrow</button><button tabindex="0" onClick="{{{{td.threeDays}}}}" style="background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 10px 14px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px; white-space: nowrap">In three days</button><button tabindex="0" onClick="{{{{td.nextWeek}}}}" style="background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 10px 14px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px; white-space: nowrap">Next week</button></span></span></span></sc-if></div>'
def todopart(panel):
    """The todos of an opened mail: each one a card that opens it, with its own Done and Later (#323)."""
    return f"""<div data-todo-part style="display: flex; flex-direction: column; gap: 8px">
        {sec(I_TODO, "{{todoHead}}")}
        <sc-for list="{{{{openTodos}}}}" as="td" hint-placeholder-count="1">
          <div style="position: relative; background: {panel}; border-radius: 18px; padding: 12px 44px 12px 14px; display: flex; flex-direction: column; gap: 10px; transition: background-color .4s">
            <sc-if value="{{{{td.live}}}}" hint-placeholder-val="{{{{true}}}}">
              <div style="display: flex; flex-direction: column; gap: 2px"><span style="font-weight: 600; font-size: 18px; line-height: 1.25">{{{{td.title}}}}</span><span style="font-size: 15px; line-height: 1.3">{{{{td.why}}}}</span><sc-if value="{{{{td.laterTag}}}}" hint-placeholder-val="{{{{false}}}}"><span style="align-self: flex-start; margin-top: 4px; {M}; font-size: 11px; background: {{{{hl}}}}; color: {{{{hlText}}}}; padding: 2px 6px; border-radius: 4px">{{{{td.laterTag}}}}</span></sc-if></div>
              {TODOBTNS}
            </sc-if>
            <sc-if value="{{{{td.gone}}}}" hint-placeholder-val="{{{{false}}}}">
              <div class="a-in" style="display: flex; align-items: center; gap: 10px">
                <span class="a-thump" style="flex: none; {STAMP}">{{{{td.stamp}}}}</span>
                <span style="font-size: 15px; line-height: 1.35; flex-grow: 1; min-width: 0">{{{{td.said}}}}</span>
                <button onClick="{{{{td.undo}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; min-height: 40px; font-family: inherit; font-size: 15px; text-decoration: underline">Undo</button>
              </div>
            </sc-if>
          </div>
        </sc-for>
      </div>"""
def eventpart(panel, cal):
    """The events that follow a mail or paper up, as Calendar shows them (#440): when, title, place; a Maybe with
    Keep and Not right; a past one dimmed, a cancelled one struck through. Pressing one opens it in Calendar."""
    return f"""<sc-if value="{{{{openHasEvents}}}}" hint-placeholder-val="{{{{false}}}}">
      <div data-sheet-events style="display: flex; flex-direction: column; gap: 8px">
        {sec(I_CAL, "In Calendar")}
        <div style="background: {panel}; border-radius: 18px; padding: 10px 14px; display: flex; flex-direction: column; gap: 10px; transition: background-color .4s">
        <sc-for list="{{{{openEvents}}}}" as="oe" hint-placeholder-count="2">
          <sc-if value="{{{{oe.live}}}}" hint-placeholder-val="{{{{true}}}}">
          <div class="a-in" style="display: flex; flex-direction: column; gap: 6px; border-left: 4px {{{{oe.edge}}}} {{{{ink}}}}; padding: 2px 0 2px 10px; opacity: {{{{oe.op}}}}">
            <a href="{cal}" style="display: flex; gap: 12px; align-items: baseline; text-decoration: none; font-size: 16px; line-height: 1.35">
              <span style="flex: 0 0 92px; display: flex; flex-direction: column; font-family: 'DM Mono', monospace; font-size: 13px; line-height: 1.4"><span>{{{{oe.day}}}}</span><span>{{{{oe.time}}}}</span></span>
              <span style="flex-grow: 1; min-width: 0; text-decoration: {{{{oe.deco}}}}"><b style="font-weight: 600">{{{{oe.title}}}}</b><span style="opacity: .8">, {{{{oe.where}}}}</span></span>
              <span style="flex: none; align-self: center">{ico(I_NEXT, 18)}</span>
            </a>
            <sc-if value="{{{{oe.maybe}}}}" hint-placeholder-val="{{{{false}}}}">
              <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap"><span style="{M}; font-size: 10px; background: {{{{hl}}}}; color: {{{{hlText}}}}; padding: 1px 5px; border-radius: 4px">Maybe</span>{btn("hl","oe.keep","Keep","padding: 6px 14px; min-height: 38px")}{btn("line","oe.wrong","Not right","padding: 4px 12px; min-height: 38px")}</div>
            </sc-if>
          </div>
          </sc-if>
          <sc-if value="{{{{oe.gone}}}}" hint-placeholder-val="{{{{false}}}}">
            <div class="a-in" style="display: flex; align-items: center; gap: 10px">
              <span class="a-thump" style="flex: none; {STAMP}">Noted</span>
              <span style="font-size: 15px; line-height: 1.35; flex-grow: 1; min-width: 0">{{{{oe.said}}}}</span>
              <button onClick="{{{{oe.undo}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; min-height: 40px; font-family: inherit; font-size: 15px; text-decoration: underline">Undo</button>
            </div>
          </sc-if>
        </sc-for>
        </div>
      </div>
      </sc-if>"""
def makepart(panel):
    """A mail without a todo: one quiet line to make one from it, so autodo learns mail like it gets one (#376)."""
    return f"""<div data-make-todo style="display: flex; flex-direction: column; gap: 4px">
        {sec(I_TODO, "To do")}
        <sc-if value="{{{{makeIdle}}}}" hint-placeholder-val="{{{{true}}}}">
          <div style="display: flex; align-items: baseline; gap: 4px 12px; flex-wrap: wrap; font-size: 15px; line-height: 1.35">
            <span>{{{{makeWhy}}}}</span>
            <button onClick="{{{{makeTodo}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; min-height: 40px; font-family: inherit; font-size: 15px; text-decoration: underline">Make a todo from this</button>
          </div>
        </sc-if>
        <sc-if value="{{{{makeBusy}}}}" hint-placeholder-val="{{{{false}}}}">
          <span class="a-in" style="font-size: 15px; line-height: 1.35; padding: 8px 0">Writing the todo from this mail…</span>
        </sc-if>
      </div>"""
def reviewpart(panel):
    """The question of a mail autodo isn't sure of, answered on the mail itself (#309)."""
    return f"""<div data-review style="display: flex; flex-direction: column; gap: 8px">
        {sec(I_ASK, "A question for you")}
        <div style="background: {panel}; border-radius: 18px; padding: 14px 16px; display: flex; flex-direction: column; gap: 10px; transition: background-color .4s">
        <sc-if value="{{{{reviewOpen}}}}" hint-placeholder-val="{{{{true}}}}">
          <div style="font-weight: 600; font-size: 18px; line-height: 1.25">{{{{reviewQ}}}}</div>
          <p style="margin: 0; font-size: 15px; line-height: 1.4">{{{{reviewWhy}}}}</p>
          <div style="display: flex; gap: 8px; flex-wrap: wrap">
            <sc-for list="{{{{reviewAnswers}}}}" as="ra" hint-placeholder-count="3">
              <button onClick="{{{{ra.pick}}}}" style="display: flex; align-items: center; gap: 8px; background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 12px; padding: 10px 14px; font-weight: 600; font-size: 15px; min-height: 44px"><sc-if value="{{{{ra.isArea}}}}" hint-placeholder-val="{{{{false}}}}"><span aria-hidden="true" style="width: 13px; height: 13px; border-radius: 4px; background: {{{{ra.strong}}}}"></span></sc-if>{{{{ra.label}}}}</button>
            </sc-for>
          </div>
        </sc-if>
        <sc-if value="{{{{reviewDone}}}}" hint-placeholder-val="{{{{false}}}}">
          {doneline("Noted", "reviewSaid", "undoReview")}
        </sc-if>
        </div>
      </div>"""
WHERE='<div data-where style="font-size: 14px; line-height: 1.42">{{openFiled}}</div>'
RENAME=('<sc-if value="{{notNaming}}" hint-placeholder-val="{{true}}">'+correction("startName", "Give it another name", "Its payments in In and out get that name too.")+'</sc-if>'
  '<sc-if value="{{naming}}" hint-placeholder-val="{{false}}"><div data-sub-name>'+asking("Give it another name", "Leave it empty to call it {{subBank}} again.",
  '<input type="text" aria-label="What do you call it?" value="{{newName}}" onInput="{{setName}}" style="flex: 1 1 0; min-width: 0; font-family: Fraunces, Georgia, serif; font-size: 16px; border: 2px solid {{ink}}; border-radius: 12px; padding: 8px 12px; min-height: 44px; box-sizing: border-box; background: transparent; color: inherit">'
  '<button onClick="{{saveName}}" style="background: {{act}}; color: {{actText}}; border: 0; border-radius: 12px; padding: 10px 14px; font-weight: 600; font-size: 15px; min-height: 44px">Save</button>', "stopName")+'</div></sc-if>')
SUBFIX='<sc-if value="{{subOpen}}" hint-placeholder-val="{{true}}">'+improve(RENAME+correction("notSub", "Not a subscription", "I leave it out of what comes back.")+correction("stopSub", "It has stopped", "I can't cancel anything for you. Cancel it with them; I'll see when the payments stop."))+'</sc-if>'
def mailfix():
    """Move to another area (#322), in a mail's Improve this."""
    return improve(f"""<sc-if value="{{{{hasMailMoved}}}}" hint-placeholder-val="{{{{false}}}}">
          {doneline("Moved", "mailMovedNote", "undoMailMove")}
        </sc-if>
        <sc-if value="{{{{mailNotMoving}}}}" hint-placeholder-val="{{{{true}}}}">
          {correction("startMailMove", "Move to another area", "I learn from it: mail like this goes there next time.")}
        </sc-if>
        <sc-if value="{{{{mailMoving}}}}" hint-placeholder-val="{{{{false}}}}">
          {asking("Move to another area", "{{mailCarry}}", goals("mailAreas"), "cancelMailMove")}
        </sc-if>""")
def paperfix():
    """Move to another folder (#248), to another area (#322), Remove, and how long it is kept, in a paper's Improve this."""
    folders = f"""<div style="width: 100%; display: flex; flex-direction: column; gap: 10px">
              <sc-if value="{{{{atTop}}}}" hint-placeholder-val="{{{{true}}}}">
                <div style="display: flex; flex-direction: column">
                  <sc-for list="{{{{moveTops}}}}" as="f" hint-placeholder-count="5">
                    <button class="h-row" onClick="{{{{f.open}}}}" style="display: flex; align-items: center; gap: 10px; width: 100%; box-sizing: border-box; text-align: left; background: transparent; color: {{{{ink}}}}; border: 0; border-top: 1px solid color-mix(in srgb, currentColor 20%, transparent); padding: 10px 0; min-height: 52px; font-family: inherit">
                      <span style="display: flex; flex-direction: column; gap: 2px; flex-grow: 1; min-width: 0">
                        <span style="display: flex; gap: 8px; align-items: baseline"><span style="font-weight: 600; font-size: 16px">{{{{f.name}}}}</span><span style="{M}; font-size: 11px">{{{{f.here}}}}</span></span>
                        <span style="font-size: 14px; line-height: 1.3; opacity: .8; white-space: nowrap; overflow: hidden; text-overflow: ellipsis">{{{{f.inside}}}}</span>
                      </span>
                      <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m9 6 6 6-6 6"/></svg>
                    </button>
                  </sc-for>
                </div>
              </sc-if>
              <sc-if value="{{{{inTop}}}}" hint-placeholder-val="{{{{false}}}}">
                <button onClick="{{{{backToAll}}}}" style="align-self: flex-start; background: transparent; color: {{{{ink}}}}; border: 0; padding: 6px 0; min-height: 40px; font-family: inherit; font-size: 15px; display: flex; align-items: center; gap: 4px"><svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m15 6-6 6 6 6"/></svg>All folders</button>
                <div style="font-weight: 600; font-size: 20px; line-height: 1.2">{{{{moveFolder}}}}</div>
                <div role="radiogroup" aria-label="{{{{moveFolder}}}}" style="display: flex; flex-direction: column">
                  <sc-for list="{{{{moveSubs}}}}" as="r" hint-placeholder-count="4">
                    <button role="radio" aria-checked="{{{{r.on}}}}" onClick="{{{{r.pick}}}}" style="display: flex; align-items: center; gap: 10px; width: 100%; box-sizing: border-box; text-align: left; background: transparent; color: {{{{ink}}}}; border: 0; border-top: 1px solid color-mix(in srgb, currentColor 20%, transparent); padding: 10px 0; min-height: 52px; font-family: inherit">
                      <span aria-hidden="true" style="flex: none; width: 18px; height: 18px; border-radius: 999px; border: 2px solid {{{{ink}}}}; box-sizing: border-box; display: flex; align-items: center; justify-content: center"><span style="width: 8px; height: 8px; border-radius: 999px; background: {{{{r.mark}}}}"></span></span>
                      <span style="font-size: 16px; flex-grow: 1">{{{{r.label}}}}</span>
                      <span style="{M}; font-size: 11px">{{{{r.here}}}}</span>
                    </button>
                  </sc-for>
                  <sc-if value="{{{{newClosed}}}}" hint-placeholder-val="{{{{true}}}}">
                    <button onClick="{{{{openNew}}}}" style="display: flex; align-items: center; gap: 10px; width: 100%; box-sizing: border-box; text-align: left; background: transparent; color: {{{{ink}}}}; border: 0; border-top: 1px solid color-mix(in srgb, currentColor 20%, transparent); padding: 10px 0; min-height: 52px; font-family: inherit">{PLUS}<span style="font-size: 16px">{{{{newLabel}}}}</span></button>
                  </sc-if>
                  <sc-if value="{{{{newIsOpen}}}}" hint-placeholder-val="{{{{false}}}}">
                    <label style="display: flex; flex-direction: column; gap: 6px; border-top: 1px solid color-mix(in srgb, currentColor 20%, transparent); padding: 10px 0 4px; font-size: 15px">
                      <span>{{{{newLabel}}}}</span>
                      <input type="text" value="{{{{newName}}}}" onInput="{{{{typeNew}}}}" placeholder="A name" style="border: 2px solid {{{{ink}}}}; border-radius: 12px; background: transparent; color: inherit; font-family: inherit; font-size: 16px; padding: 10px 12px; min-height: 44px; box-sizing: border-box">
                    </label>
                  </sc-if>
                </div>
              </sc-if>
              </div>
              <sc-if value="{{{{canMove}}}}" hint-placeholder-val="{{{{false}}}}">
                <button class="h-ink" onClick="{{{{doMove}}}}" style="background: {{{{ink}}}}; color: {{{{paper}}}}; border: 0; border-radius: 12px; padding: 11px 16px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px">{{{{moveLabel}}}}</button>
              </sc-if>"""
    return improve(f"""<sc-if value="{{{{hasMoved}}}}" hint-placeholder-val="{{{{false}}}}">
          {doneline("Put away", "movedNote", "undoMove")}
        </sc-if>
        <sc-if value="{{{{notMoving}}}}" hint-placeholder-val="{{{{true}}}}">
          <div style="display: flex; flex-direction: column; gap: 6px">
            {correction("startMove", "Move to another folder", "Now in {{movePlace}}.")}
            {correction("startMoveArea", "Move to another area", "It goes to the same folder there.")}
            <sc-if value="{{{{canRemove}}}}" hint-placeholder-val="{{{{false}}}}">
              {correction("removePaper", "Remove", "It leaves Papers. You can undo it.")}
            </sc-if>
          </div>
          <sc-if value="{{{{hasKeep}}}}" hint-placeholder-val="{{{{true}}}}">
            <p style="margin: 0; font-size: 13px; line-height: 1.42">{{{{keepLine}}}}</p>
          </sc-if>
        </sc-if>
        <sc-if value="{{{{isMoving}}}}" hint-placeholder-val="{{{{false}}}}">
          {asking("Move to another folder", "Now in {{movePlace}}.", folders, "cancelMove")}
        </sc-if>
        <sc-if value="{{{{isMovingArea}}}}" hint-placeholder-val="{{{{false}}}}">
          {asking("Move to another area", "It goes to the same folder there.", goals("moveAreas"), "cancelMove")}
        </sc-if>""")
def mailbody(panel, today, head=True):
    """An opened mail (MTR-024, MTR-027): In short, its question, its todos, the mail, what goes with it,
    where it is (#323). Every section has its label above it, with the same icon as elsewhere."""
    top = f'<div style="display: flex; flex-direction: column; gap: 6px">{H_MAIL}</div>' if head else ""
    return f"""{top}
      <sc-if value="{{{{openHasShort}}}}" hint-placeholder-val="{{{{true}}}}">
      {inshort("openShort")}
      </sc-if>
      <sc-if value="{{{{openReview}}}}" hint-placeholder-val="{{{{false}}}}">
      {reviewpart(panel)}
      </sc-if>
      <sc-if value="{{{{openHasTodos}}}}" hint-placeholder-val="{{{{true}}}}">
      {todopart(panel)}
      </sc-if>
      <sc-if value="{{{{hasMadeNote}}}}" hint-placeholder-val="{{{{false}}}}">
      {doneline("Noted", "madeNote", "undoMake")}
      </sc-if>
      <sc-if value="{{{{openCanMake}}}}" hint-placeholder-val="{{{{false}}}}">
      {makepart(panel)}
      </sc-if>
      {eventpart(panel, today.replace("Today", "Calendar"))}
      <div style="display: flex; flex-direction: column; gap: 8px">
        {sec(I_TEXT, "The mail")}
        {mailtext("openBody")}
      </div>
      <div style="display: flex; flex-direction: column; gap: 4px">
        {sec(I_WITH, "Related")}
        {withrows()}
      </div>
      {historypart(panel, before=mailfix())}"""
def todosheet(panel, buttons=False, head=True):
    """A todo opened from where it came from: the same as on Today; H_BACK above its title is the way back (#323)."""
    bar = f"""<div style="display: flex; gap: 8px; flex-wrap: wrap; padding-top: 4px">
          <button onClick="{{{{finishOpen}}}}" style="background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 12px; padding: 12px 16px; min-height: 46px; font-family: inherit; font-weight: 600; font-size: 15px; display: flex; align-items: center; gap: 8px">{ico(I_CHECK, 18)}{{{{openDone}}}}</button>
          <sc-if value="{{{{openCanSkip}}}}" hint-placeholder-val="{{{{true}}}}"><button onClick="{{{{skipOpen}}}}" style="background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 12px; padding: 12px 16px; min-height: 46px; font-family: inherit; font-weight: 600; font-size: 15px; display: flex; align-items: center; gap: 8px">{ico(I_CLOSE, 18)}Not needed</button></sc-if>
          <span class="later" style="position: relative; display: flex"><button tabindex="0" aria-haspopup="true" style="background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 12px; padding: 12px 16px; min-height: 46px; font-family: inherit; font-weight: 600; font-size: 15px; display: flex; align-items: center; gap: 8px">{ico(I_CLOCK, 18)}Later</button><span class="pop" style="position: absolute; left: 0; bottom: 100%; padding-bottom: 6px; z-index: 6"><span style="display: flex; flex-direction: column; gap: 6px; align-items: stretch; background: {{{{sheet}}}}; padding: 6px; border-radius: 16px; box-shadow: 0 6px 18px rgba(0,0,0,.18)"><button tabindex="0" onClick="{{{{openTomorrow}}}}" style="background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 10px 14px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px; white-space: nowrap">Tomorrow</button><button tabindex="0" onClick="{{{{openThreeDays}}}}" style="background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 10px 14px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px; white-space: nowrap">In three days</button><button tabindex="0" onClick="{{{{openNextWeek}}}}" style="background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 10px 14px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px; white-space: nowrap">Next week</button></span></span></span>
        </div>""" if buttons else ""
    return f"""{detail(panel, False, head)}
        {bar}"""
def mailbar(phone=False):
    solid, solidText, il, io = ('{{barText}}', '{{bar}}', '{{iconLine}}', '{{iconOp}}') if phone else ('{{act}}', '{{actText}}', '{{solidLine}}', '{{solidOp}}')
    # On a phone the done button has a line of its own, with Not needed and Later under it (BRF-030).
    first, rest, wrap = ('flex: 1 0 100%; justify-content: center; ', 'flex-grow: 1; justify-content: center; ', '; flex-grow: 1') if phone else ('', '', '')
    return f"""<sc-if value="{{{{todoView}}}}" hint-placeholder-val="{{{{false}}}}">
        <button onClick="{{{{finishOpen}}}}" style="{first}background: {solid}; color: {solidText}; --il: {il}; --io: {io}; border: 0; border-radius: 12px; padding: 12px 16px; min-height: 46px; font-family: inherit; font-weight: 600; font-size: 15px; display: flex; align-items: center; gap: 8px">{ico(I_CHECK, 18)}{{{{openDone}}}}</button>
        <sc-if value="{{{{openCanSkip}}}}" hint-placeholder-val="{{{{true}}}}"><button onClick="{{{{skipOpen}}}}" style="{rest}background: {solid}; color: {solidText}; --il: {il}; --io: {io}; border: 0; border-radius: 12px; padding: 12px 16px; min-height: 46px; font-family: inherit; font-weight: 600; font-size: 15px; display: flex; align-items: center; gap: 8px">{ico(I_CLOSE, 18)}Not needed</button></sc-if>
        <span class="later" style="position: relative; display: flex{wrap}"><button tabindex="0" aria-haspopup="true" style="{rest}background: {solid}; color: {solidText}; --il: {il}; --io: {io}; border: 0; border-radius: 12px; padding: 12px 16px; min-height: 46px; font-family: inherit; font-weight: 600; font-size: 15px; display: flex; align-items: center; gap: 8px">{ico(I_CLOCK, 17)}Later</button><span class="pop" style="position: absolute; left: 0; bottom: 100%; padding-bottom: 6px; z-index: 6"><span style="display: flex; flex-direction: column; gap: 6px; align-items: stretch; background: {{{{sheet}}}}; padding: 6px; border-radius: 16px; box-shadow: 0 6px 18px rgba(0,0,0,.18)"><button tabindex="0" onClick="{{{{openTomorrow}}}}" style="background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 10px 14px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px; white-space: nowrap">Tomorrow</button><button tabindex="0" onClick="{{{{openThreeDays}}}}" style="background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 10px 14px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px; white-space: nowrap">In three days</button><button tabindex="0" onClick="{{{{openNextWeek}}}}" style="background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 10px 14px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px; white-space: nowrap">Next week</button></span></span></span>
      </sc-if>
      <sc-if value="{{{{mailView}}}}" hint-placeholder-val="{{{{true}}}}">
      <sc-if value="{{{{openCanAway}}}}" hint-placeholder-val="{{{{false}}}}">
        <div style="display: flex; gap: 6px; align-items: center; flex-wrap: nowrap; width: 100%">
        <button onClick="{{{{openPutAway}}}}" style="background: {solid}; color: {solidText}; --il: {il}; --io: {io}; border: 0; border-radius: 12px; padding: 12px 16px; font-family: inherit; font-weight: 600; font-size: 15px; min-height: 44px; white-space: nowrap">Put it away</button>
        <button onClick="{{{{openAlwaysAway}}}}" style="background: transparent; color: inherit; border: 0; padding: 8px 4px; min-height: 44px; font-family: inherit; font-size: 15px; text-decoration: underline; white-space: nowrap">Always put mail like this away</button>
        </div>
      </sc-if>
      <sc-if value="{{{{openIsAway}}}}" hint-placeholder-val="{{{{false}}}}">
        <span style="font-size: 15px; padding: 10px 6px">Put away. Nothing to do.</span>
      </sc-if>
      <sc-if value="{{{{openHasCard}}}}" hint-placeholder-val="{{{{false}}}}">
        <span style="font-size: 15px; padding: 10px 6px">I put it away when its todos are done.</span>
      </sc-if>
      <sc-if value="{{{{reviewStays}}}}" hint-placeholder-val="{{{{false}}}}">
        <span style="font-size: 15px; padding: 10px 6px">It stays here until you answer.</span>
      </sc-if>
      </sc-if>"""
mphone=f"""<div style="width: 390px; height: 844px; box-sizing: border-box; background: {{{{paper}}}}; color: {{{{ink}}}}; {FONT}; display: flex; flex-direction: column; position: relative; overflow: hidden; transition: background-color .4s, color .4s">
  {PAGE}
    {searchtop("Find in mail, or ask")}
  <div style="padding: 18px 24px 0; display: flex; flex-direction: column; gap: 6px">
    <h1 style="margin: 0; font-weight: 600; font-size: 38px; line-height: 1; letter-spacing: -0.02em">Mail</h1>
    <p style="margin: 0; font-size: 16px; line-height: 1.4; font-weight: 500">{{{{summary}}}}</p>
  </div>
  <div style="padding: 14px 20px 0">{mailtabs()}</div>
  <div style="padding: 16px 20px 20px">
    {maillist(16,"Receipt.dc.html")}
  </div>
  </div>
  {bottombar("Mail")}
  <sc-if value="{{{{isOpen}}}}" hint-placeholder-val="{{{{false}}}}">
    <div role="dialog" aria-label="{{{{openSubject}}}}" class="{{{{openCls}}}}" style="position: absolute; inset: 0; z-index: 10; background: {{{{paper}}}}; color: {{{{ink}}}}; display: flex; flex-direction: column">
      <div style="padding: 14px 20px 0">
        <sc-if value="{{{{mailView}}}}" hint-placeholder-val="{{{{true}}}}"><button onClick="{{{{closeMail}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 10px 0; min-height: 44px; font-size: 16px; display: flex; align-items: center; gap: 6px">{BACK}Mail</button></sc-if>
        <sc-if value="{{{{todoView}}}}" hint-placeholder-val="{{{{false}}}}">{wayback("padding: 10px 0; min-height: 44px; font-size: 16px")}</sc-if>
      </div>
      <div class="scroll" style="flex: 1 1 0; min-height: 0; overflow-y: auto; padding: 6px 24px 24px; display: flex; flex-direction: column; gap: 20px">
        <sc-if value="{{{{mailView}}}}" hint-placeholder-val="{{{{true}}}}">
        {mailbody("{{sheet}}","Today.dc.html")}
        </sc-if>
        <sc-if value="{{{{todoView}}}}" hint-placeholder-val="{{{{false}}}}">
        {todosheet("{{sheet}}")}
        </sc-if>
      </div>
      <div style="padding: 14px 20px 24px; background: {{{{bar}}}}; color: {{{{barText}}}}; border-radius: 26px 26px 0 0; display: flex; gap: 10px; align-items: center; flex-wrap: wrap">
        {mailbar(True)}
      </div>
    </div>
  </sc-if>
</div>"""
mwide=f"""<div style="min-height: 100vh; box-sizing: border-box; background: {{{{paper}}}}; color: {{{{ink}}}}; {FONT}; display: flex; flex-wrap: wrap; transition: background-color .4s, color .4s">
  {rail("TodayWide.dc.html","Mail")}
  <main style="flex: 999 1 560px; min-width: 0; box-sizing: border-box; padding: 24px 40px 48px; display: flex; flex-direction: column; gap: 24px">
    <label style="max-width: 520px; box-sizing: border-box; display: flex; align-items: center; gap: 10px; background: {{{{sheet}}}}; border-radius: 14px; padding: 0 14px; min-height: 48px; transition: background-color .4s">
      {SEARCH}
      <span style="position: absolute; width: 1px; height: 1px; overflow: hidden">Find in mail, or ask</span>
      <input type="text" placeholder="Find in mail, or ask" style="border: 0; background: transparent; font-family: Fraunces, Georgia, serif; font-size: 16px; color: inherit; flex-grow: 1; min-width: 0">
    </label>
    <div style="max-width: 520px; display: flex; flex-direction: column; gap: 18px">
      <div style="display: flex; flex-direction: column; gap: 8px">
        <h1 style="margin: 0; font-weight: 600; font-size: 56px; line-height: 1; letter-spacing: -0.02em">Mail</h1>
        <p style="margin: 0; font-size: 18px; line-height: 1.4; font-weight: 500">{{{{summary}}}}</p>
      </div>
      {mailtabs()}
      {maillist(17,"ReceiptWide.dc.html")}
    </div>
  </main>
  <sc-if value="{{{{isOpen}}}}" hint-placeholder-val="{{{{false}}}}">
    <aside aria-label="{{{{openSubject}}}}" class="{{{{openCls}}}}" style="position: fixed; top: 12px; right: 12px; bottom: 12px; z-index: 10; width: clamp(456px, 40vw, 720px); max-width: calc(100% - 24px); box-sizing: border-box; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 26px; overflow: hidden; display: flex; flex-direction: column">
      {headrow(views("mailView", H_MAIL, "todoView", H_BACK + H_TODO), "closeMail")}
      <div class="scroll" style="flex: 1 1 0; min-height: 0; overflow-y: auto; padding: 16px 22px 22px; display: flex; flex-direction: column; gap: 20px">
        <sc-if value="{{{{mailView}}}}" hint-placeholder-val="{{{{true}}}}">
        {mailbody("{{paper}}","TodayWide.dc.html", False)}
        </sc-if>
        <sc-if value="{{{{todoView}}}}" hint-placeholder-val="{{{{false}}}}">
        {todosheet("{{paper}}", head=False)}
        </sc-if>
      </div>
      <div style="margin: 0 10px 10px; padding: 10px; background: {{{{paper}}}}; border-radius: 18px; display: flex; gap: 10px; align-items: center; flex-wrap: wrap; transition: background-color .4s">
        {mailbar()}
      </div>
    </aside>
  </sc-if>
</div>"""
MPROPS=RPROPS+',"webmail":{"editor":"enum","options":["Proton Mail","Gmail","None"],"default":"Proton Mail"}'
MAIL = [("Needs you", {}), ("For reading", {"tab": "For reading"}), ("For reading, all put away", {"tab": "For reading", "away": {"parcel": True, "regenboog": True, "news": True, "ns": True, "gemeente": True, "plein": True}, "notes": [{"id": "all:parcel,regenboog,news,ns,gemeente,plein", "ids": ["parcel", "regenboog", "news", "ns", "gemeente", "plein"], "text": "6 mails for reading put away."}], "fresh": "all:parcel,regenboog,news,ns,gemeente,plein"}), ("Put away", {"tab": "Put away"}),
        ("Waiting", {"tab": "Waiting"}), ("A mail you sent, waiting", {"open": "gem", "tab": "Waiting"}),
        ("A follow-up on mail you sent", {"open": "claim"}),
        ("A mail opened", {"open": "regenboog", "tab": "For reading"}), ("Always put mail like this away, with Undo", {"tab": "For reading", "away": {"regenboog": True}, "taught": {"regenboog": True}, "notes": [{"id": "regenboog", "text": "Put away. I'll put mail like it away too."}], "fresh": "regenboog"}), ("A mail with its todos", {"open": "vos"}),
        ("A mail with its events", {"open": "news", "tab": "For reading"}),
        ("What happened to a mail", {"open": "gemeente", "tab": "For reading", "histOpen": {"mail:gemeente": True}}),
        ("A mail I ask about", {"open": "smit", "tab": "Put away"}), ("A mail with a question", {"open": "fiets"}),
        ("Which area is this mail for", {"open": "werf"}),
        ("Make a todo from a mail", {"open": "gemeente", "tab": "For reading"}),
        ("Don't make todos like this", {"open": "vos", "td": 0, "change": True}),
        ("Moving a mail to another area", {"open": "ns", "tab": "For reading", "mailMoving": True})]
board("Mail", "Mail", "Mail", mphone, 390, 844, mailjs, MPROPS, MAIL)
board("MailWide", "Mail, wide", "Mail", mwide, 1280, 860, mailjs, MPROPS, MAIL)

# ---------------------------------------------------------------- papers
papersjs=open("papers.js").read()
PLUS='<svg aria-hidden="true" width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M9 3v12M3 9h12"/></svg>'
def paperrows(lst, px):
    return f"""<sc-for list="{{{{{lst}}}}}" as="row" hint-placeholder-count="3">
          <button class="h-row" onClick="{{{{row.open}}}}" style="display: flex; align-items: center; gap: 10px; width: 100%; box-sizing: border-box; text-align: left; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 0; border-left: 6px solid {{{{row.strip}}}}; outline: 2px solid {{{{row.ring}}}}; outline-offset: -2px; border-radius: 18px; padding: 12px 14px; transition: background-color .4s, outline-color .2s">
            <span style="display: flex; flex-direction: column; gap: 3px; flex-grow: 1; min-width: 0">
            <span style="display: flex; justify-content: space-between; align-items: baseline; gap: 10px">
              <span style="font-weight: 600; font-size: {px+1}px; line-height: 1.25">{{{{row.title}}}}</span>
              <span style="{M}; flex: none">{{{{row.date}}}}</span>
            </span>
            <span style="font-size: {px-1}px; line-height: 1.38">{{{{row.fact}}}}</span>
            <span style="{M}; font-size: 11px; padding-top: 2px">{{{{row.meta}}}}</span>
          </span>{ico(I_NEXT, 20)}
          </button>
        </sc-for>"""
def yearswitch():
    return f"""<div role="group" aria-label="Year" style="display: flex; gap: 4px">
              <sc-for list="{{{{years}}}}" as="year" hint-placeholder-count="3">
                <button class="h-pill" onClick="{{{{year.pick}}}}" aria-pressed="{{{{year.on}}}}" style="background: {{{{year.bg}}}}; color: {{{{year.fg}}}}; border: 2px solid {{{{ink}}}}; border-radius: 999px; padding: 4px 10px; min-height: 32px; {M}; transition: background-color .25s, color .25s">{{{{year.label}}}}</button>
              </sc-for>
            </div>"""
def papershome(px, cols):
    return f"""<sc-if value="{{{{isHome}}}}" hint-placeholder-val="{{{{true}}}}">
      <div class="{{{{viewCls}}}}" style="display: flex; flex-direction: column; gap: 22px">
        <button onClick="{{{{add}}}}" style="display: flex; align-items: center; justify-content: center; flex-wrap: wrap; gap: 2px 10px; width: 100%; box-sizing: border-box; background: transparent; color: {{{{ink}}}}; border: 2px dashed {{{{ink}}}}; border-radius: 18px; padding: 16px; min-height: 60px; font-weight: 600; font-size: 16px"><span style="display: inline-flex; align-items: center; gap: 10px; white-space: nowrap">{PLUS}{{{{addLabel}}}}</span><span style="font-weight: 400">a photo, a scan or a PDF</span></button>
        <sc-if value="{{{{hasRemoved}}}}" hint-placeholder-val="{{{{false}}}}">
          {doneline("Removed", "removedNote", "undoRemove")}
        </sc-if>
        <div style="display: flex; flex-direction: column; gap: 8px; margin-top: -14px">
            <sc-if value="{{{{addedReading}}}}" hint-placeholder-val="{{{{false}}}}">
              <div class="fold a-unfold"><div>
                <div style="background: {{{{sheet}}}}; border-radius: 18px; padding: 12px 14px; display: flex; flex-direction: column; gap: 3px">
                  <span style="font-weight: 600; font-size: {px+1}px; line-height: 1.25">Photo-2026-12-09.jpg</span>
                  <span class="a-blink" style="font-size: {px-1}px; line-height: 1.38">Reading it…</span>
                </div>
              </div></div>
            </sc-if>
            <sc-if value="{{{{addedDone}}}}" hint-placeholder-val="{{{{false}}}}">
              <div style="background: {{{{sheet}}}}; border-radius: 18px; padding: 12px 14px; display: flex; flex-direction: column; gap: 3px">
                <span style="display: flex; justify-content: space-between; align-items: center; gap: 10px">
                  <span style="font-weight: 600; font-size: {px+1}px; line-height: 1.25">Bouwmarkt Plank, receipt</span>
                  <span class="a-thump" style="flex: none; {STAMP}">Put away</span>
                </span>
                <span style="font-size: {px-1}px; line-height: 1.38">€ 23,95 · 9 Dec. I put it under Receipts, Household.</span>
                <span style="{M}; font-size: 11px; padding-top: 2px">Receipts · Household</span>
              </div>
            </sc-if>
        </div>
        <sc-if value="{{{{hasInbox}}}}" hint-placeholder-val="{{{{false}}}}">
          <div style="display: flex; flex-direction: column; gap: 8px">
            <div style="{M}; padding: 0 4px">From your Inbox folder</div>
            <sc-if value="{{{{hasInboxNote}}}}" hint-placeholder-val="{{{{false}}}}">
              {doneline("Done", "inboxNote", "undoInbox")}
            </sc-if>
            <sc-for list="{{{{inboxRows}}}}" as="row" hint-placeholder-count="3">
              <div style="background: {{{{sheet}}}}; border-radius: 18px; padding: 12px 14px; display: flex; flex-direction: column; gap: 3px">
                <span style="display: flex; justify-content: space-between; align-items: center; gap: 10px">
                  <span style="font-weight: 600; font-size: {px+1}px; line-height: 1.25; min-width: 0; overflow-wrap: anywhere">{{{{row.name}}}}</span>
                  <span style="flex: none; {STAMP}">{{{{row.stamp}}}}</span>
                </span>
                <span style="font-size: {px-1}px; line-height: 1.38">{{{{row.text}}}}</span>
                <sc-if value="{{{{row.notAsking}}}}" hint-placeholder-val="{{{{false}}}}">
                  <span style="display: flex; flex-wrap: wrap; gap: 8px; padding-top: 6px">
                    <button onClick="{{{{row.yes}}}}" style="background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 12px; padding: 10px 16px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px">{{{{row.yesLabel}}}}</button>
                    <button class="h-ink" onClick="{{{{row.startAsk}}}}" style="background: transparent; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 8px 14px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px">Move to another area</button>
                  </span>
                </sc-if>
                <sc-if value="{{{{row.isAsking}}}}" hint-placeholder-val="{{{{false}}}}">
                  <div class="fold a-unfold"><div>
                    <div role="group" aria-label="Move it to" style="border: 2px solid {{{{ink}}}}; border-radius: 14px; padding: 12px; margin-top: 6px; display: flex; flex-direction: column; gap: 8px">
                      <div style="{M}">Move it to</div>
                      <div style="display: flex; gap: 8px; flex-wrap: wrap; align-items: center">
                        <sc-for list="{{{{row.areas}}}}" as="a" hint-placeholder-count="1">
                          <button class="h-ink" onClick="{{{{a.pick}}}}" style="display: flex; align-items: center; gap: 8px; background: {{{{ink}}}}; color: {{{{paper}}}}; border: 0; border-radius: 12px; padding: 11px 16px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px"><span aria-hidden="true" style="width: 13px; height: 13px; border-radius: 4px; background: {{{{a.strong}}}}"></span>{{{{a.label}}}}</button>
                        </sc-for>
                        <button onClick="{{{{row.cancelAsk}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 10px 8px; min-height: 44px; font-family: inherit; font-size: 15px; text-decoration: underline">Cancel</button>
                      </div>
                    </div>
                  </div></div>
                </sc-if>
                <span style="display: flex; justify-content: space-between; align-items: center; gap: 10px">
                  <span style="{M}; font-size: 11px; padding-top: 2px">{{{{row.meta}}}}</span>
                  <sc-if value="{{{{row.hasOpen}}}}" hint-placeholder-val="{{{{false}}}}">
                    <button onClick="{{{{row.open}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; min-height: 40px; font-family: inherit; font-size: 15px; text-decoration: underline">Open it</button>
                  </sc-if>
                </span>
              </div>
            </sc-for>
          </div>
        </sc-if>
        <sc-if value="{{{{isEmpty}}}}" hint-placeholder-val="{{{{false}}}}">
          <div style="background: {{{{sheet}}}}; border-radius: 18px; padding: 18px; display: flex; flex-direction: column; gap: 8px">
            <p style="margin: 0; font-size: {px+2}px; line-height: 1.35; font-weight: 500">Nothing is filed yet.</p>
            <p style="margin: 0; font-size: {px}px; line-height: 1.42">Add a paper above, or wait: papers that come with your mail land here by themselves. I make the folders as the papers come, so you never set them up.</p>
          </div>
        </sc-if>
        <sc-if value="{{{{hasPapers}}}}" hint-placeholder-val="{{{{true}}}}">
        <div style="display: flex; flex-direction: column; gap: 10px">
          <div style="display: flex; justify-content: space-between; align-items: center; gap: 10px; padding: 0 4px">
            <div style="{M}">Folders</div>
            {yearswitch()}
          </div>
          <div style="display: grid; grid-template-columns: repeat({cols}, minmax(0, 1fr)); gap: 14px 10px">
            <sc-for list="{{{{folders}}}}" as="f" hint-placeholder-count="8">
              <button onClick="{{{{f.open}}}}" style="position: relative; margin-top: 8px; display: flex; flex-direction: column; gap: 2px; text-align: left; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 0; border-radius: 0 14px 14px 14px; padding: 12px 14px; min-height: 64px; opacity: {{{{f.fade}}}}; transition: background-color .4s, transform .12s">
                <span aria-hidden="true" style="position: absolute; left: 0; top: -8px; width: 46px; height: 9px; background: {{{{sheet}}}}; border-radius: 7px 7px 0 0; transition: background-color .4s"></span>
                <span style="font-weight: 600; font-size: {px+1}px">{{{{f.name}}}}</span>
                <span style="{M}">{{{{f.count}}}}</span>
              </button>
            </sc-for>
          </div>
        </div>
        </sc-if>
        <sc-if value="{{{{hasFresh}}}}" hint-placeholder-val="{{{{true}}}}">
          <div style="display: flex; flex-direction: column; gap: 8px">
            <div style="{M}; padding: 0 4px">Just in</div>
            {paperrows("fresh", px)}
          </div>
        </sc-if>
      </div>
    </sc-if>
    <sc-if value="{{{{isFolder}}}}" hint-placeholder-val="{{{{false}}}}">
      <div class="{{{{viewCls}}}}" style="display: flex; flex-direction: column; gap: 12px">
        <div style="display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap">
          <button onClick="{{{{back}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; min-height: 40px; font-size: 16px; display: flex; align-items: center; gap: 6px">{BACK}<span>{{{{backLabel}}}}</span></button>
          {yearswitch()}
        </div>
        <div style="display: flex; justify-content: space-between; align-items: baseline; gap: 10px; padding: 0 4px; flex-wrap: wrap">
          <h2 style="margin: 0; font-weight: 600; font-size: 26px; letter-spacing: -0.015em">{{{{folderName}}}}</h2>
          <span style="font-size: 15px">{{{{folderLine}}}}</span>
        </div>
        <sc-if value="{{{{hasSubs}}}}" hint-placeholder-val="{{{{true}}}}">
          <div style="display: grid; grid-template-columns: repeat({cols}, minmax(0, 1fr)); gap: 12px 10px; padding-bottom: 6px">
            <sc-for list="{{{{subs}}}}" as="f" hint-placeholder-count="4">
              <button onClick="{{{{f.open}}}}" style="position: relative; margin-top: 7px; display: flex; flex-direction: column; gap: 1px; text-align: left; background: transparent; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 0 12px 12px 12px; padding: 9px 12px; min-height: 54px">
                <span aria-hidden="true" style="position: absolute; left: -2px; top: -9px; width: 38px; height: 7px; box-sizing: content-box; border: 2px solid {{{{ink}}}}; border-bottom: 0; border-radius: 7px 7px 0 0"></span>
                <span style="font-weight: 600; font-size: {px}px">{{{{f.name}}}}</span>
                <span style="{M}">{{{{f.count}}}}</span>
              </button>
            </sc-for>
          </div>
        </sc-if>
        <div style="display: flex; flex-direction: column; gap: 8px">
          {paperrows("inFolder", px)}
        </div>
        <sc-if value="{{{{hasMore}}}}" hint-placeholder-val="{{{{true}}}}">
          <a href="#" style="font-size: 16px; padding: 8px 4px">{{{{moreLabel}}}}</a>
        </sc-if>
        <sc-if value="{{{{folderEmpty}}}}" hint-placeholder-val="{{{{false}}}}">
          <p style="margin: 0; padding: 4px; font-size: 17px; line-height: 1.42">Nothing in this folder here. Try another year or area.</p>
        </sc-if>
      </div>
    </sc-if>"""
def paperbody(panel, today, head=True):
    mail=today.replace("Today","Mail")
    top = f'<div style="display: flex; flex-direction: column; gap: 6px">{H_PAPER}</div>' if head else ""
    return f"""{top}
      <div style="display: flex; flex-direction: column; gap: 8px">
        {sec(I_SHORT, "In short")}
        <div style="background: {panel}; border-radius: 18px; padding: 20px 16px 12px; display: flex; flex-direction: column; align-items: center; gap: 6px; transition: background-color .4s">
          <div aria-label="The paper, in short" style="rotate: -1deg; width: 100%; max-width: 330px; box-sizing: border-box; background: {{{{page}}}}; color: {{{{pageInk}}}}; border: 2px solid {{{{pageInk}}}}; border-radius: 6px; padding: 14px 16px 16px; display: flex; flex-direction: column; gap: 8px">
            <span style="display: flex; justify-content: space-between; gap: 10px; align-items: baseline"><span style="font-weight: 600; font-size: 14px; line-height: 1.2">{{{{openFrom}}}}</span><span style="{M}; font-size: 10px">{{{{openHead}}}}</span></span>
            <span style="height: 4px; width: 38%; background: currentColor; opacity: .16; border-radius: 3px"></span>
            <span style="font-size: 16px; line-height: 1.42; font-weight: 500">{{{{openShort}}}}</span>
            <span style="align-self: flex-end; font-weight: 600; font-size: 15px; background: {{{{hl}}}}; color: {{{{hlText}}}}; padding: 0 4px">{{{{openBig}}}}</span>
          </div>
          <div style="display: flex; gap: 18px; flex-wrap: wrap; justify-content: center; font-size: 15px">
            <a href="#" style="padding: 8px 0; display: flex; gap: 6px; align-items: center">Open the original{OUT}</a>
          </div>
        </div>
      </div>
      <sc-if value="{{{{openReview}}}}" hint-placeholder-val="{{{{false}}}}">
      {reviewpart(panel)}
      </sc-if>
      <sc-if value="{{{{openHasTodos}}}}" hint-placeholder-val="{{{{false}}}}">
      {todopart(panel)}
      </sc-if>
      {eventpart(panel, today.replace("Today", "Calendar"))}

      <div style="display: flex; flex-direction: column; gap: 4px">
        {sec(I_WITH, "Related")}
        {withrows()}
      </div>
      {historypart(panel, before=paperfix())}"""
pphone=f"""<div style="width: 390px; height: 844px; box-sizing: border-box; background: {{{{paper}}}}; color: {{{{ink}}}}; {FONT}; display: flex; flex-direction: column; position: relative; overflow: hidden; transition: background-color .4s, color .4s">
  {PAGE}
    {searchtop("Find in papers, or ask")}
  <div style="padding: 18px 24px 0; display: flex; flex-direction: column; gap: 6px">
    <h1 style="margin: 0; font-weight: 600; font-size: 38px; line-height: 1; letter-spacing: -0.02em">Papers</h1>
    <p style="margin: 0; font-size: 16px; line-height: 1.4; font-weight: 500">{{{{summary}}}}</p>
  </div>
  <div style="padding: 16px 20px 20px">
    {papershome(16, 2)}
  </div>
  </div>
  {bottombar("Papers")}
  <sc-if value="{{{{isOpen}}}}" hint-placeholder-val="{{{{false}}}}">
    <div role="dialog" aria-label="{{{{openTitle}}}}" class="{{{{openCls}}}}" style="position: absolute; inset: 0; z-index: 10; background: {{{{paper}}}}; color: {{{{ink}}}}; display: flex; flex-direction: column">
      <div style="padding: 14px 20px 0">
        <sc-if value="{{{{paperView}}}}" hint-placeholder-val="{{{{true}}}}"><button onClick="{{{{closePaper}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 10px 0; min-height: 44px; font-size: 16px; display: flex; align-items: center; gap: 6px">{BACK}Papers</button></sc-if>
        <sc-if value="{{{{todoView}}}}" hint-placeholder-val="{{{{false}}}}">{wayback("padding: 10px 0; min-height: 44px; font-size: 16px")}</sc-if>
      </div>
      <div class="scroll" style="flex: 1 1 0; min-height: 0; overflow-y: auto; padding: 6px 24px 32px; display: flex; flex-direction: column; gap: 20px">
        <sc-if value="{{{{paperView}}}}" hint-placeholder-val="{{{{true}}}}">
        {paperbody("{{sheet}}","Today.dc.html")}
        </sc-if>
        <sc-if value="{{{{todoView}}}}" hint-placeholder-val="{{{{false}}}}">
        {todosheet("{{sheet}}", True)}
        </sc-if>
      </div>
    </div>
  </sc-if>
</div>"""
pwide=f"""<div style="min-height: 100vh; box-sizing: border-box; background: {{{{paper}}}}; color: {{{{ink}}}}; {FONT}; display: flex; flex-wrap: wrap; transition: background-color .4s, color .4s">
  {rail("TodayWide.dc.html","Papers")}
  <main style="flex: 999 1 560px; min-width: 0; box-sizing: border-box; padding: 24px 40px 48px; display: flex; flex-direction: column; gap: 24px">
    <label style="max-width: 520px; box-sizing: border-box; display: flex; align-items: center; gap: 10px; background: {{{{sheet}}}}; border-radius: 14px; padding: 0 14px; min-height: 48px; transition: background-color .4s">
      {SEARCH}
      <span style="position: absolute; width: 1px; height: 1px; overflow: hidden">Find in papers, or ask</span>
      <input type="text" placeholder="Find in papers, or ask" style="border: 0; background: transparent; font-family: Fraunces, Georgia, serif; font-size: 16px; color: inherit; flex-grow: 1; min-width: 0">
    </label>
    <div style="max-width: 520px; display: flex; flex-direction: column; gap: 20px">
      <div style="display: flex; flex-direction: column; gap: 8px">
        <h1 style="margin: 0; font-weight: 600; font-size: 56px; line-height: 1; letter-spacing: -0.02em">Papers</h1>
        <p style="margin: 0; font-size: 18px; line-height: 1.4; font-weight: 500">{{{{summary}}}}</p>
      </div>
      {papershome(17, 4)}
    </div>
  </main>
  <sc-if value="{{{{isOpen}}}}" hint-placeholder-val="{{{{false}}}}">
    <aside aria-label="{{{{openTitle}}}}" class="{{{{openCls}}}}" style="position: fixed; top: 12px; right: 12px; bottom: 12px; z-index: 10; width: 456px; max-width: calc(100% - 24px); box-sizing: border-box; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 26px; overflow: hidden; display: flex; flex-direction: column">
      {headrow(views("paperView", H_PAPER, "todoView", H_BACK + H_TODO), "closePaper")}
      <div class="scroll" style="flex: 1 1 0; min-height: 0; overflow-y: auto; padding: 16px 22px 26px; display: flex; flex-direction: column; gap: 20px">
        <sc-if value="{{{{paperView}}}}" hint-placeholder-val="{{{{true}}}}">
        {paperbody("{{paper}}","TodayWide.dc.html", False)}
        </sc-if>
        <sc-if value="{{{{todoView}}}}" hint-placeholder-val="{{{{false}}}}">
        {todosheet("{{paper}}", True, False)}
        </sc-if>
      </div>
    </aside>
  </sc-if>
</div>
"""
PAPERS = [("The folders", {}), ("A folder opened", {"folder": "Bills"}), ("A paper opened", {"open": "eneco"}), ("What happened to a paper", {"open": "eneco", "folder": "Bills", "histOpen": {"paper:eneco": True}}), ("Moving a paper", {"open": "eneco", "fixOpen": {"paper:eneco": True}, "moving": "folder", "moveTo": "Bills", "moveSub": "Telecom"}),
          ("Moving a paper to another area", {"open": "linde", "fixOpen": {"paper:linde": True}, "moving": "area"}),
          ("A paper you can remove, with its event", {"open": "trip"}), ("A paper with a question and a todo", {"open": "beer"}), ("A receipt for something that lasts", {"open": "coolblue"}), ("A manual", {"open": "manual"}), ("A paper added", {"added": 2}),
          ("Inbox folder files that need a look", {"problems": True}),
          ("Nothing filed yet", {"empty": True})]
board("Papers", "Papers", "Papers", pphone, 390, 844, papersjs, RPROPS, PAPERS)
board("PapersWide", "Papers, wide", "Papers", pwide, 1280, 860, papersjs, RPROPS, PAPERS)

# ---------------------------------------------------------------- money
moneyjs=open("money.js").read()
def sentences(px):
    return f"""<div style="background: {{{{sheet}}}}; border-radius: 18px; padding: 2px 16px; display: flex; flex-direction: column; transition: background-color .4s">
      <sc-for list="{{{{lines}}}}" as="l" hint-placeholder-count="4">
        <div style="border-top: {{{{l.line}}}}; padding: 13px 0 6px; display: flex; flex-direction: column">
          <p style="margin: 0; font-size: {px}px; line-height: 1.4"><span style="font-weight: 600; font-size: {px+6}px; letter-spacing: -0.01em; background: {{{{hl}}}}; color: {{{{hlText}}}}; padding: 0 5px; border-radius: 4px">{{{{l.figure}}}}</span> {{{{l.text}}}}</p>
          <sc-if value="{{{{l.isOpen}}}}" hint-placeholder-val="{{{{false}}}}">
            <div class="fold a-unfold"><div>
              <div style="display: flex; flex-direction: column; gap: 6px; padding: 10px 0 2px 14px; margin-top: 8px; border-left: 2px solid {{{{ink}}}}">
                <sc-for list="{{{{l.rows}}}}" as="r" hint-placeholder-count="2">
                  <div style="display: flex; justify-content: space-between; align-items: baseline; gap: 14px; font-size: 15px; line-height: 1.35"><span>{{{{r.k}}}}</span><span style="flex: none; font-family: 'DM Mono', monospace; font-size: 13px">{{{{r.v}}}}</span></div>
                </sc-for>
                <sc-if value="{{{{l.isSpent}}}}" hint-placeholder-val="{{{{false}}}}">
                  <div data-categories style="display: flex; flex-direction: column; gap: 2px; margin-left: -8px">
                    <sc-for list="{{{{l.catRows}}}}" as="c" hint-placeholder-count="6">
                      <button class="h-row" onClick="{{{{c.pick}}}}" aria-pressed="{{{{c.on}}}}" style="display: flex; justify-content: space-between; align-items: center; gap: 12px; width: 100%; box-sizing: border-box; text-align: left; background: transparent; color: {{{{ink}}}}; border: 0; border-radius: 10px; padding: 6px 8px; min-height: 44px; font-family: inherit">
                        <span style="display: flex; flex-direction: column; gap: 1px; min-width: 0">
                          <span style="display: flex; gap: 8px; align-items: center; font-size: 15px; line-height: 1.3; font-weight: 600">{{{{c.name}}}}<sc-if value="{{{{c.isNew}}}}" hint-placeholder-val="{{{{false}}}}"><span style="{M}; font-size: 10px; font-weight: 400; border: 1px solid {{{{ink}}}}; padding: 1px 5px; border-radius: 4px">New</span></sc-if></span>
                          <span style="{M}; font-size: 11px">{{{{c.meta}}}}</span>
                        </span>
                        <span style="flex: none; display: flex; align-items: center; gap: 4px; font-family: 'DM Mono', monospace; font-size: 13px">{{{{c.amt}}}}{ico(I_NEXT, 16)}</span>
                      </button>
                    </sc-for>
                  </div>
                </sc-if>
              </div>
            </div></div>
          </sc-if>
          <button onClick="{{{{l.toggle}}}}" aria-expanded="{{{{l.isOpen}}}}" style="align-self: flex-start; background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; min-height: 40px; font-size: 15px; text-decoration: underline">{{{{l.label}}}}</button>
        </div>
      </sc-for>
    </div>"""
def accpicker(px):
    """Which account's payments In and out shows: a pill control on the In and out line, not a card; its list
    shows every account with its balance (#14)."""
    return f"""<div data-account-picker style="position: relative; margin-left: auto">
      <button onClick="{{{{toggleAccs}}}}" aria-haspopup="listbox" aria-expanded="{{{{accOpen}}}}" style="display: inline-flex; align-items: center; gap: 8px; background: transparent; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 999px; padding: 6px 12px 6px 14px; min-height: 44px; box-sizing: border-box; font-family: inherit; font-weight: 600; font-size: 15px; white-space: nowrap">
        <span aria-hidden="true" style="width: 11px; height: 11px; border-radius: 3px; background: {{{{accDot}}}}"></span>{{{{accName}}}}<span style="font-family: 'DM Mono', monospace; font-weight: 400; font-size: 13px">{{{{accBal}}}}</span>{ico(I_DOWN, 16)}
      </button>
      <sc-if value="{{{{accOpen}}}}" hint-placeholder-val="{{{{false}}}}">
        <div role="listbox" aria-label="Accounts" class="a-in" style="position: absolute; right: 0; top: 52px; z-index: 6; width: 340px; max-width: calc(100vw - 40px); box-sizing: border-box; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 18px; padding: 6px; max-height: 460px; overflow-y: auto; display: flex; flex-direction: column; gap: 2px; box-shadow: 0 8px 24px rgba(0,0,0,.2)">
          <sc-for list="{{{{accGroups}}}}" as="g" hint-placeholder-count="4">
          <div role="group" aria-label="{{{{g.title}}}}" style="display: flex; flex-direction: column; gap: 2px">
          <sc-if value="{{{{g.titled}}}}" hint-placeholder-val="{{{{true}}}}"><div style="{M}; font-size: 11px; display: flex; justify-content: space-between; padding: 10px 10px 2px"><span>{{{{g.title}}}}</span><span>{{{{g.total}}}}</span></div></sc-if>
          <sc-for list="{{{{g.rows}}}}" as="a" hint-placeholder-count="2">
            <button role="option" aria-selected="{{{{a.on}}}}" onClick="{{{{a.pick}}}}" style="display: flex; align-items: center; gap: 10px; width: 100%; box-sizing: border-box; text-align: left; background: {{{{a.bg}}}}; color: {{{{ink}}}}; border: 0; border-radius: 12px; padding: 9px 10px; min-height: 48px; font-family: inherit">
              <span aria-hidden="true" style="flex: none; width: 11px; height: 11px; border-radius: 3px; background: {{{{a.dot}}}}"></span>
              <span style="display: flex; flex-direction: column; gap: 1px; min-width: 0; flex-grow: 1">
                <span style="font-weight: {{{{a.weight}}}}; font-size: 15px">{{{{a.name}}}}</span>
                <span style="{M}; font-size: 10px">{{{{a.sub}}}}</span>
              </span>
              <span style="flex: none; font-family: 'DM Mono', monospace; font-size: 13px">{{{{a.bal}}}}</span>
            </button>
          </sc-for>
          </div>
          </sc-for>
          <button class="h-row" onClick="{{{{addAcc}}}}" style="display: flex; align-items: center; gap: 10px; margin-top: 4px; width: 100%; box-sizing: border-box; text-align: left; background: transparent; color: {{{{ink}}}}; border: 0; border-radius: 12px; padding: 9px 10px; min-height: 44px; font-family: inherit; font-weight: 600; font-size: 15px"><span aria-hidden="true" style="width: 11px; text-align: center">+</span>Add an account</button>
        </div>
      </sc-if>
    </div>"""
def catfilter():
    """The filter button beside In and out: its list holds this month's categories, as the Where it went rows do."""
    return f"""<div data-category-filter>
            <button class="h-pill" onClick="{{{{toggleCatList}}}}" aria-haspopup="listbox" aria-expanded="{{{{catListOpen}}}}" aria-label="Show one category" title="Show one category" style="display: inline-flex; align-items: center; justify-content: center; background: {{{{catFilterBg}}}}; color: {{{{catFilterInk}}}}; border: 0; border-radius: 999px; width: 40px; height: 40px; padding: 0">{ico(I_FILTER, 20)}</button>
            <sc-if value="{{{{catListOpen}}}}" hint-placeholder-val="{{{{false}}}}">
              <div role="listbox" aria-label="Categories" class="a-in" style="position: absolute; left: 0; top: 46px; z-index: 6; width: 300px; max-width: calc(100vw - 40px); max-height: 380px; overflow-y: auto; box-sizing: border-box; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 18px; padding: 6px; display: flex; flex-direction: column; gap: 2px; box-shadow: 0 8px 24px rgba(0,0,0,.2)">
                <sc-for list="{{{{catList}}}}" as="c" hint-placeholder-count="6">
                  <button role="option" aria-selected="{{{{c.on}}}}" onClick="{{{{c.pick}}}}" style="display: flex; align-items: center; justify-content: space-between; gap: 10px; width: 100%; box-sizing: border-box; text-align: left; background: {{{{c.bg}}}}; color: {{{{ink}}}}; border: 0; border-radius: 12px; padding: 9px 10px; min-height: 44px; font-family: inherit">
                    <span style="font-weight: {{{{c.weight}}}}; font-size: 15px">{{{{c.name}}}}</span>
                    <span style="flex: none; font-family: 'DM Mono', monospace; font-size: 13px">{{{{c.amt}}}}</span>
                  </button>
                </sc-for>
              </div>
            </sc-if>
          </div>"""
def accsum(px):
    """The account in view: a savings account's interest, an investment account's gain, and changing it (#601)."""
    link = "align-self: flex-start; background: transparent; color: {{ink}}; border: 0; padding: 8px 0; min-height: 40px; font-family: inherit; font-size: 15px; text-decoration: underline"
    return f"""<sc-if value="{{{{accSum}}}}" hint-placeholder-val="{{{{false}}}}">
        <div data-account-sum class="a-in" style="padding: 2px 4px 6px; display: flex; flex-direction: column; gap: 6px">
          <sc-if value="{{{{hasFigure}}}}" hint-placeholder-val="{{{{false}}}}">
          <p style="margin: 0; font-size: {px}px; line-height: 1.45"><span style="font-weight: 600; font-size: {px+4}px; background: {{{{hl}}}}; color: {{{{hlText}}}}; padding: 0 5px; border-radius: 4px">{{{{accFigure}}}}</span> {{{{accText}}}}</p>
          </sc-if>
          <sc-if value="{{{{offAsks}}}}" hint-placeholder-val="{{{{false}}}}">
          <div data-account-off style="background: {{{{sheet}}}}; border-radius: 18px; padding: 14px 16px; display: flex; flex-direction: column; gap: 10px">
            <p style="margin: 0; font-size: {px}px; line-height: 1.45"><span style="font-weight: 600; background: {{{{hl}}}}; color: {{{{hlText}}}}; padding: 0 5px; border-radius: 4px">{{{{offFigure}}}}</span> {{{{offText}}}} What is it?</p>
            <div style="display: flex; gap: 10px; flex-wrap: wrap">
              <button onClick="{{{{offIsInterest}}}}" style="background: {{{{act}}}}; color: {{{{actText}}}}; border: 0; border-radius: 12px; padding: 8px 14px; font-family: inherit; font-weight: 600; font-size: 15px; min-height: 44px">It’s interest</button>
              <button onClick="{{{{offSettle}}}}" style="background: transparent; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 8px 14px; font-family: inherit; font-weight: 600; font-size: 15px; min-height: 44px">Use the bank’s balance</button>
            </div>
            <p style="margin: 0; font-size: 14px; line-height: 1.4">Missing a payment? Give me a bank statement, and I add what isn’t there yet.</p>
          </div>
          </sc-if>
          <sc-if value="{{{{offQuiet}}}}" hint-placeholder-val="{{{{false}}}}">
          <p data-account-off style="margin: 0; font-size: {px}px; line-height: 1.45">{{{{offFigure}}}} {{{{offText}}}} This often settles by itself.</p>
          </sc-if>
          <sc-if value="{{{{accPicked}}}}" hint-placeholder-val="{{{{true}}}}"><div style="display: flex; gap: 16px; align-items: center; flex-wrap: wrap">
            <sc-if value="{{{{accHand}}}}" hint-placeholder-val="{{{{false}}}}">
              <button onClick="{{{{updateAcc}}}}" style="background: transparent; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 8px 14px; font-family: inherit; font-weight: 600; font-size: 15px; min-height: 44px">Update the value</button>
            </sc-if>
            <button onClick="{{{{changeAcc}}}}" style="{link}">Change this account</button>
          </div></sc-if>
          <sc-if value="{{{{accSaidOn}}}}" hint-placeholder-val="{{{{false}}}}">{doneline("Saved", "accSaidText", "undoAcc")}</sc-if>
        </div>
      </sc-if>"""
def accbody(panel, head=True):
    """Adding an account by hand, updating its value, or changing an account's name and kind (#601)."""
    box = "font-family: 'DM Mono', monospace; font-size: 16px; border: 2px solid {{ink}}; border-radius: 12px; padding: 0 12px; min-height: 46px; box-sizing: border-box; background: transparent; color: inherit; width: 100%"
    def field(label, val, on, mode="text"):
        return f'''<label style="display: flex; flex-direction: column; gap: 6px; font-weight: 600; font-size: 15px">{label}<input type="text" inputmode="{mode}" value="{{{{{val}}}}}" onInput="{{{{{on}}}}}" style="{box}"></label>'''
    def picks(label, lst, note="", mark=""):
        return f'''<div role="group" aria-label="{label}" style="display: flex; flex-direction: column; gap: 6px"><span style="font-weight: 600; font-size: 15px">{label}</span>{note}
          <div style="display: flex; flex-wrap: wrap; gap: 8px"><sc-for list="{{{{{lst}}}}}" as="k" hint-placeholder-count="2"><button aria-pressed="{{{{k.on}}}}" onClick="{{{{k.pick}}}}" style="background: {{{{k.bg}}}}; color: {{{{k.fg}}}}; border: 1.5px solid {{{{k.edge}}}}; border-radius: 999px; padding: 6px 14px; min-height: 40px; font-family: inherit; font-size: 15px; font-weight: {{{{k.weight}}}}; display: inline-flex; align-items: center; gap: 8px">{mark}{{{{k.name}}}}</button></sc-for></div></div>'''
    area = '<span aria-hidden="true" style="width: 13px; height: 13px; border-radius: 4px; background: {{k.strong}}"></span>'
    def when(v, body):
        return f'''<sc-if value="{{{{{v}}}}}" hint-placeholder-val="{{{{false}}}}">{body}</sc-if>'''
    note = '<span style="font-size: 14px; line-height: 1.4">Those payments then count as moves between your own accounts, not as spending.</span>'
    top = H_ACC if head else ""
    return f"""{top}
      <p style="margin: 0; font-size: 16px; line-height: 1.42">{{{{accIntro}}}}</p>
      {when("showNames", field("Name", "fName", "setName2"))}
      {when("showNames", picks("Kind", "kindPicks"))}
      {when("showInterest", picks("How interest comes in", "interestPicks", '<span style="font-size: 14px; line-height: 1.4">Some banks add interest to the balance without a payment. Then I work it out from the balance.</span>'))}
      {when("showArea", picks("Area", "areaPicks", mark=area))}
      {when("showValue", field("Worth, in €", "fValue", "setValue", "decimal"))}
      {when("showValue", field("On", "fOn", "setOn"))}
      {when("showPut", field("What you put in so far, in €", "fPut", "setPut", "decimal"))}
      {when("showEarlier", field("Put in before the first payment I can see, in €", "fEarlier", "setEarlier", "decimal"))}
      {when("showFrom", picks("Which payments go there?", "fromPicks", note) + f'''<input type="text" aria-label="Find another name" placeholder="Find another name" value="{{{{fFind}}}}" onInput="{{{{setFind}}}}" style="{box}">''')}
      <div style="display: flex; gap: 12px; align-items: center">
        <button onClick="{{{{saveAcc}}}}" style="background: {{{{act}}}}; color: {{{{actText}}}}; border: 0; border-radius: 12px; padding: 10px 18px; font-family: inherit; font-weight: 600; font-size: 16px; min-height: 46px">{{{{saveLabel}}}}</button>
        <button onClick="{{{{closeMove}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 4px; min-height: 40px; font-family: inherit; font-size: 15px; text-decoration: underline">Cancel</button>
      </div>
      {when("showRemove", '<button onClick="{{removeAcc}}" style="align-self: flex-start; background: transparent; color: {{ink}}; border: 0; padding: 8px 0; min-height: 40px; font-family: inherit; font-size: 15px; text-decoration: underline">Remove this account</button>')}"""
H_ACC = '<h2 style="margin: 0; font-weight: 600; font-size: 28px; line-height: 1.08; letter-spacing: -0.015em">{{accTitle}}</h2>'
def moves(px):
    return f"""<div data-moves style="display: flex; flex-direction: column; gap: 8px; scroll-margin-top: 12px">
      <div style="display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px 10px; padding-left: 4px">
        <div style="position: relative; display: flex; align-items: center; gap: 6px; min-width: 0">
          <div style="{M}; white-space: nowrap">In and out</div>
          {catfilter()}
        </div>
        {accpicker(px)}
      </div>
      {accsum(px)}
      <sc-if value="{{{{catOn}}}}" hint-placeholder-val="{{{{false}}}}">
        <button data-category-chip onClick="{{{{clearCat}}}}" aria-label="Show every category" style="align-self: flex-start; display: inline-flex; align-items: center; gap: 6px; background: {{{{hl}}}}; color: {{{{hlText}}}}; border: 0; border-radius: 999px; padding: 4px 8px 4px 12px; min-height: 36px; font-family: inherit; font-weight: 600; font-size: 14px">{{{{catChip}}}}{ico(I_CLOSE, 14)}</button>
      </sc-if>
      <sc-if value="{{{{catOn}}}}" hint-placeholder-val="{{{{false}}}}">
        <div data-category-sum class="a-in" style="padding: 2px 4px 6px; display: flex; flex-direction: column; gap: 4px">
          <p style="margin: 0; font-size: {px}px; line-height: 1.4">{{{{catSum}}}}</p>
          <sc-if value="{{{{hasLimit}}}}" hint-placeholder-val="{{{{false}}}}">
            <p style="margin: 0; font-size: {px}px; line-height: 1.4"><span style="background: {{{{hl}}}}; color: {{{{hlText}}}}; padding: 0 4px; border-radius: 4px; font-weight: 600">{{{{catLimit}}}}</span></p>
          </sc-if>
          <sc-if value="{{{{canLimit}}}}" hint-placeholder-val="{{{{true}}}}">
            <button onClick="{{{{startLimit}}}}" style="align-self: flex-start; background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; min-height: 40px; font-family: inherit; font-size: 15px; text-decoration: underline">{{{{limitLabel}}}}</button>
          </sc-if>
          <sc-if value="{{{{noLimitArea}}}}" hint-placeholder-val="{{{{false}}}}">
            <p style="margin: 0; font-size: 14px; line-height: 1.4; opacity: .85">{{{{limitAreaNote}}}}</p>
          </sc-if>
          <sc-if value="{{{{limiting}}}}" hint-placeholder-val="{{{{false}}}}">
            <div data-limit class="a-in" style="background: {{{{sheet}}}}; border-radius: 16px; padding: 12px 14px; display: flex; flex-direction: column; gap: 10px; margin-top: 4px">
              <label style="display: flex; flex-direction: column; gap: 6px">
                <span style="{M}; font-size: 11px">{{{{limitFor}}}}</span>
                <span style="display: flex; align-items: center; gap: 8px; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 0 12px; min-height: 46px; max-width: 220px; box-sizing: border-box"><span style="font-family: 'DM Mono', monospace">€</span><input type="text" inputmode="decimal" value="{{{{limitValue}}}}" style="border: 0; background: transparent; font-family: 'DM Mono', monospace; font-size: 16px; color: inherit; flex-grow: 1; min-width: 0"></span>
              </label>
              <p style="margin: 0; font-size: 14px; line-height: 1.4">Each calendar month. I only show it here on Money.</p>
              <div style="display: flex; gap: 8px; align-items: center; flex-wrap: wrap">
                <button onClick="{{{{saveLimit}}}}" style="background: {{{{act}}}}; color: {{{{actText}}}}; border: 0; border-radius: 12px; padding: 10px 16px; font-family: inherit; font-weight: 600; font-size: 15px; min-height: 44px">Save</button>
                <sc-if value="{{{{canDrop}}}}" hint-placeholder-val="{{{{false}}}}">
                  <button class="h-pill" onClick="{{{{dropLimit}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; border-radius: 10px; padding: 8px; font-family: inherit; font-weight: 600; font-size: 15px; min-height: 44px">No limit</button>
                </sc-if>
                <button onClick="{{{{stopLimit}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 4px; min-height: 40px; font-family: inherit; font-size: 15px; text-decoration: underline">Cancel</button>
              </div>
            </div>
          </sc-if>
        </div>
      </sc-if>
      <div class="{{{{listCls}}}}" style="display: flex; flex-direction: column; gap: 8px">
        <sc-for list="{{{{moves}}}}" as="m" hint-placeholder-count="5">
          <div style="background: {{{{sheet}}}}; color: {{{{ink}}}}; border-left: 6px solid {{{{m.strip}}}}; outline: 2px solid {{{{m.ring}}}}; outline-offset: -2px; border-radius: 18px; transition: background-color .4s, outline-color .2s; display: flex; flex-direction: column">
          <button class="h-row" onClick="{{{{m.open}}}}" style="display: flex; align-items: center; gap: 10px; width: 100%; box-sizing: border-box; text-align: left; background: transparent; color: {{{{ink}}}}; border: 0; border-radius: 18px; padding: 12px 14px">
            <span style="display: flex; flex-direction: column; gap: 3px; flex-grow: 1; min-width: 0">
            <span style="display: flex; justify-content: space-between; align-items: baseline; gap: 10px">
              <span style="font-weight: 600; font-size: {px+1}px; line-height: 1.25">{{{{m.who}}}}</span>
              <span style="flex: none; font-family: 'DM Mono', monospace; font-size: 14px; font-weight: {{{{m.weight}}}}">{{{{m.amt}}}}</span>
            </span>
            <span style="display: flex; gap: 8px; align-items: center; flex-wrap: wrap">
              <span style="{M}; font-size: 11px">{{{{m.date}}}} · {{{{m.cat}}}}</span>
              <sc-if value="{{{{m.needs}}}}" hint-placeholder-val="{{{{false}}}}">
                <span style="{M}; font-size: 11px; background: {{{{hl}}}}; color: {{{{hlText}}}}; padding: 2px 6px; border-radius: 4px">On Today</span>
              </sc-if>
              <sc-if value="{{{{m.hasWhat}}}}" hint-placeholder-val="{{{{true}}}}"><span style="font-size: {px-1}px; line-height: 1.3">{{{{m.what}}}}</span></sc-if>
            </span>
          </span>{ico(I_NEXT, 20)}
          </button>
          <sc-if value="{{{{m.hasOne}}}}" hint-placeholder-val="{{{{false}}}}">
            <div data-match-row style="display: flex; gap: 8px; align-items: center; padding: 0 14px 12px">
              <button onClick="{{{{m.confirmOne}}}}" style="background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 12px; padding: 8px 14px; font-family: inherit; font-weight: 600; font-size: 15px; min-height: 40px">Confirm</button>
              <button class="h-pill" onClick="{{{{m.notOne}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; border-radius: 10px; padding: 8px 8px; font-family: inherit; font-weight: 600; font-size: 15px; min-height: 40px">Not this</button>
            </div>
          </sc-if>
          <sc-if value="{{{{m.hasDone}}}}" hint-placeholder-val="{{{{false}}}}">
            <div style="padding: 0 14px 6px">{doneline("{{m.doneWord}}", "m.doneSaid", "m.undoRow")}</div>
          </sc-if>
          </div>
        </sc-for>
        <sc-if value="{{{{movesEmpty}}}}" hint-placeholder-val="{{{{false}}}}">
          <p style="margin: 0; padding: 4px; font-size: 17px; line-height: 1.42">Nothing in or out here lately.</p>
        </sc-if>
        <a href="#" style="font-size: 16px; padding: 8px 4px">Earlier</a>
      </div>
    </div>"""
def maybepart(panel):
    """The papers a payment could be, each with Confirm and Not this (#246, REC-003, REC-009)."""
    return f"""<sc-if value="{{{{hasMaybe}}}}" hint-placeholder-val="{{{{false}}}}">
      <div data-maybe style="display: flex; flex-direction: column; gap: 8px">
        {sec(I_PAPER, "Could it be?")}
        <sc-for list="{{{{maybeRows}}}}" as="mr" hint-placeholder-count="1">
          <div style="background: {panel}; border-radius: 18px; padding: 14px 16px; display: flex; flex-direction: column; gap: 8px; transition: background-color .4s">
            <div style="font-weight: 600; font-size: 17px; line-height: 1.25">{{{{mr.title}}}}</div>
            <div style="{M}; font-size: 11px">{{{{mr.meta}}}}</div>
            <div style="display: flex; gap: 8px; align-items: center">
              <button onClick="{{{{mr.confirm}}}}" style="background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 12px; padding: 10px 14px; font-family: inherit; font-weight: 600; font-size: 15px; min-height: 44px">Confirm</button>
              <button class="h-pill" onClick="{{{{mr.not}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; border-radius: 10px; padding: 8px; font-family: inherit; font-weight: 600; font-size: 15px; min-height: 44px">Not this</button>
            </div>
          </div>
        </sc-for>
      </div>
    </sc-if>
    <sc-if value="{{{{sheetDone}}}}" hint-placeholder-val="{{{{false}}}}">
      {doneline("{{sheetWord}}", "sheetSaid", "undoSheet")}
    </sc-if>"""
def linkpart(panel):
    """Match a paper by hand: likely papers first (same amount, then the closest date), a field to narrow,
    any area (#246, REC-009)."""
    return f"""<sc-if value="{{{{canLink}}}}" hint-placeholder-val="{{{{false}}}}">
      <button onClick="{{{{startLink}}}}" style="align-self: flex-start; display: flex; align-items: center; gap: 8px; background: transparent; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 10px 14px; font-family: inherit; font-weight: 600; font-size: 15px; min-height: 44px">{ico(I_WITH, 17)}Match a paper</button>
    </sc-if>
    <sc-if value="{{{{linking}}}}" hint-placeholder-val="{{{{false}}}}">
      <div data-link-paper style="display: flex; flex-direction: column; gap: 8px">
        {sec(I_WITH, "Match a paper")}
        <label style="display: flex; align-items: center; gap: 10px; background: {panel}; border-radius: 14px; padding: 0 14px; min-height: 46px">
          {SEARCH}
          <span style="position: absolute; width: 1px; height: 1px; overflow: hidden">Narrow by name</span>
          <input type="text" value="{{{{filter}}}}" onInput="{{{{setFilter}}}}" placeholder="Narrow by name" style="border: 0; background: transparent; font-family: Fraunces, Georgia, serif; font-size: 16px; color: inherit; flex-grow: 1; min-width: 0">
        </label>
        <div style="display: flex; flex-direction: column; gap: 6px">
          <sc-for list="{{{{pickRows}}}}" as="pk" hint-placeholder-count="3">
            <button class="h-row" onClick="{{{{pk.pick}}}}" style="display: flex; flex-direction: column; gap: 3px; text-align: left; background: {panel}; color: {{{{ink}}}}; border: 0; border-radius: 14px; padding: 10px 14px; min-height: 48px">
              <span style="font-weight: 600; font-size: 16px; line-height: 1.25">{{{{pk.title}}}}</span>
              <span style="display: flex; gap: 8px; align-items: center"><span style="{M}; font-size: 11px">{{{{pk.meta}}}}</span>
              <sc-if value="{{{{pk.same}}}}" hint-placeholder-val="{{{{false}}}}"><span style="{M}; font-size: 11px; background: {{{{hl}}}}; color: {{{{hlText}}}}; padding: 2px 6px; border-radius: 4px">Same amount</span></sc-if></span>
            </button>
          </sc-for>
          <sc-if value="{{{{pickEmpty}}}}" hint-placeholder-val="{{{{false}}}}">
            <p style="margin: 0; font-size: 15px; line-height: 1.4">No open bill or receipt has that name.</p>
          </sc-if>
        </div>
        <button onClick="{{{{stopLink}}}}" style="align-self: flex-start; background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; min-height: 40px; font-family: inherit; font-size: 15px; text-decoration: underline">Cancel</button>
      </div>
    </sc-if>"""
def catpart():
    """A payment's category (#22) and why it is there."""
    return f"""<div data-category style="display: flex; flex-direction: column; gap: 8px">
      {sec(I_CAT, "Category")}
      <sc-if value="{{{{hasCat}}}}" hint-placeholder-val="{{{{true}}}}">
        <span style="{M}; align-self: flex-start; border: 1.5px solid {{{{ink}}}}; border-radius: 6px; padding: 3px 8px">{{{{catName}}}}</span>
      </sc-if>
      <div style="font-size: 15px; line-height: 1.4">{{{{catWhy}}}}</div>
    </div>"""
def catfix():
    """Changing a payment's category (#22), in its Improve this: every category as small pills. A pick goes for every
    payment to that name."""
    pill = "min-height: 40px; box-sizing: border-box; border-radius: 999px; font-family: inherit; font-size: 15px; display: inline-flex; align-items: center; gap: 6px"
    new = f'<sc-if value="{{{{cp.isNew}}}}" hint-placeholder-val="{{{{false}}}}"><span style="{M}; font-size: 10px; font-weight: 400">New</span></sc-if>'
    picks = lambda rows: f"""<div style="display: flex; flex-wrap: wrap; gap: 8px">
            <sc-for list="{{{{{rows}}}}}" as="cp" hint-placeholder-count="8">
              <button role="option" aria-selected="{{{{cp.on}}}}" onClick="{{{{cp.pick}}}}" style="{pill}; background: {{{{cp.bg}}}}; color: {{{{cp.fg}}}}; border: 2px solid {{{{cp.edge}}}}; padding: 6px 13px; font-weight: {{{{cp.weight}}}}">{{{{cp.name}}}}{new}</button>
            </sc-for>"""
    body = f"""<div data-category-picker role="listbox" aria-label="Categories" style="width: 100%; display: flex; flex-direction: column; gap: 14px">
          {picks("catPicks")}
            <sc-if value="{{{{notAdding}}}}" hint-placeholder-val="{{{{true}}}}">
              <button onClick="{{{{startNewCat}}}}" style="{pill}; background: transparent; color: {{{{ink}}}}; border: 2px dashed {{{{ink}}}}; padding: 6px 13px; font-weight: 500">{ico(I_PLUS, 14)}New category</button>
            </sc-if>
          </div>
          <sc-if value="{{{{addingCat}}}}" hint-placeholder-val="{{{{false}}}}">
          <div style="display: flex; gap: 8px; align-items: center">
            <label style="flex-grow: 1; min-width: 0; display: flex; align-items: center; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 0 12px; min-height: 44px; box-sizing: border-box">
              <span style="position: absolute; width: 1px; height: 1px; overflow: hidden">New category</span>
              <input type="text" value="{{{{newCat}}}}" onInput="{{{{setNewCat}}}}" placeholder="New category" style="border: 0; background: transparent; font-family: Fraunces, Georgia, serif; font-size: 15px; color: inherit; flex-grow: 1; min-width: 0">
            </label>
            <button onClick="{{{{addCat}}}}" style="flex: none; background: {{{{act}}}}; color: {{{{actText}}}}; border: 0; border-radius: 12px; padding: 10px 14px; font-family: inherit; font-weight: 600; font-size: 15px; min-height: 44px">Add</button>
          </div>
          </sc-if>
          <div style="display: flex; flex-direction: column; gap: 8px; border-top: 1px solid color-mix(in srgb, {{{{ink}}}} 20%, transparent); padding-top: 12px">
            <div style="font-size: 14px">Not spending</div>
            {picks("catApart")}</div>
          </div>
        </div>"""
    return '<sc-if value="{{moveOpen}}" hint-placeholder-val="{{true}}">' + improve(f"""<sc-if value="{{{{catDone}}}}" hint-placeholder-val="{{{{false}}}}">
          {doneline("Moved", "catDoneSaid", "undoCat")}
        </sc-if>
        <sc-if value="{{{{catIdle}}}}" hint-placeholder-val="{{{{true}}}}">
          {correction("toggleCat", "{{catAsk}}", "{{catGoes}}")}
        </sc-if>
        <sc-if value="{{{{catPicking}}}}" hint-placeholder-val="{{{{false}}}}">
          {asking("{{catAsk}}", "{{catGoes}}", body, "toggleCat")}
        </sc-if>""") + '</sc-if>'
def movebody(panel, today, head=True):
    papers=today.replace("Today","Papers")
    top = f'<div style="display: flex; flex-direction: column; gap: 6px">{H_MOVE}</div>' if head else ""
    return f"""{top}
      <sc-if value="{{{{hasWhy}}}}" hint-placeholder-val="{{{{true}}}}">
      {inshort("openWhy")}
      </sc-if>
      <sc-if value="{{{{openReview}}}}" hint-placeholder-val="{{{{false}}}}">
      {reviewpart(panel)}
      </sc-if>
      {maybepart(panel)}
      <div style="display: flex; flex-direction: column; gap: 8px">
        {sec(I_READ, "{{factsHead}}")}
        <div style="display: flex; flex-direction: column; gap: 5px">
          <sc-for list="{{{{openFacts}}}}" as="fact" hint-placeholder-count="4">
            <div style="display: flex; gap: 12px; font-family: 'DM Mono', monospace; font-size: 13px; line-height: 1.5"><span style="flex: 0 0 112px; opacity: .75">{{{{fact.k}}}}</span><span>{{{{fact.v}}}}</span></div>
          </sc-for>
        </div>
      </div>
      <sc-if value="{{{{hasWith}}}}" hint-placeholder-val="{{{{true}}}}">
      <div style="display: flex; flex-direction: column; gap: 4px">
        {sec(I_WITH, "Related")}
        {withrows()}
      </div>
      </sc-if>
      {linkpart(panel)}
      {catpart()}
      {historypart(panel, WHERE, catfix())}"""
def subslist(px, fold=False):
    """What comes back (#14): one row per subscription, with how often, the next date and one tag. On a phone
    (``fold``) the rows stay folded behind one button, so the page stays short."""
    toggle = f"""<sc-if value="{{{{hasSubs}}}}" hint-placeholder-val="{{{{true}}}}">
        <button data-comes-back-toggle onClick="{{{{toggleSubs}}}}" aria-expanded="{{{{subsShown}}}}" style="display: flex; align-items: center; justify-content: space-between; gap: 10px; width: 100%; box-sizing: border-box; text-align: left; background: transparent; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 16px; padding: 10px 14px; min-height: 52px; font-family: inherit">
          <span style="display: flex; flex-direction: column; gap: 2px; min-width: 0">
            <span style="font-weight: 600; font-size: 15px">{{{{subsToggle}}}}</span>
            <span style="{M}; font-size: 11px">{{{{subsCount}}}}</span>
          </span><span aria-hidden="true" style="display: inline-flex; transition: transform .2s; transform: {{{{subsTurn}}}}">{ico(I_DOWN, 18)}</span>
        </button>
      </sc-if>""" if fold else ""
    rows_open = '<sc-if value="{{subsShown}}" hint-placeholder-val="{{false}}"><div class="a-in" style="display: flex; flex-direction: column; gap: 8px">' if fold else ""
    rows_close = "</div></sc-if>" if fold else ""
    return f"""<div data-comes-back style="display: flex; flex-direction: column; gap: 8px">
      <div style="{M}; padding: 0 4px">Comes back</div>
      {toggle}
      {rows_open}
      <sc-for list="{{{{subRows}}}}" as="r" hint-placeholder-count="5">
        <button class="h-row" onClick="{{{{r.open}}}}" style="display: flex; align-items: center; gap: 10px; width: 100%; box-sizing: border-box; text-align: left; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 0; border-left: 6px solid {{{{r.strip}}}}; outline: 2px solid {{{{r.ring}}}}; outline-offset: -2px; border-radius: 16px; padding: 10px 14px; min-height: 56px; transition: background-color .4s, outline-color .2s">
          <span style="display: flex; flex-direction: column; gap: 3px; flex-grow: 1; min-width: 0">
            <span style="display: flex; justify-content: space-between; align-items: baseline; gap: 10px">
              <span style="font-weight: 600; font-size: {px}px; line-height: 1.25">{{{{r.who}}}} <span style="font-weight: 400">{{{{r.what}}}}</span></span>
              <span style="flex: none; font-family: 'DM Mono', monospace; font-size: 14px">{{{{r.amt}}}}</span>
            </span>
            <span style="display: flex; gap: 8px; align-items: center; flex-wrap: wrap">
              <span style="{M}; font-size: 11px">{{{{r.when}}}}</span>
              <sc-if value="{{{{r.hasTag}}}}" hint-placeholder-val="{{{{false}}}}">
                <span style="{M}; font-size: 11px; background: {{{{hl}}}}; color: {{{{hlText}}}}; padding: 2px 6px; border-radius: 4px">{{{{r.tag}}}}</span>
              </sc-if>
            </span>
          </span>{ico(I_NEXT, 20)}
        </button>
      </sc-for>
      {rows_close}
      <sc-if value="{{{{subsEmpty}}}}" hint-placeholder-val="{{{{false}}}}">
        <p style="margin: 0; padding: 4px; font-size: 15px; line-height: 1.4">Nothing comes back here yet. I look for it in every new bank statement.</p>
      </sc-if>
    </div>"""
H_SUB = f'''<div style="{M}">{{{{subMeta}}}}</div>
        <h2 style="margin: 0; font-weight: 600; font-size: 28px; line-height: 1.08; letter-spacing: -0.015em">{{{{subWho}}}}</h2>
        <div style="display: flex; align-items: baseline; gap: 8px"><span style="font-weight: 600; font-size: 40px; line-height: 1.05; letter-spacing: -0.02em">{{{{subAmt}}}}</span><span style="font-size: 17px">{{{{subPer}}}}</span></div>
        <sc-if value="{{{{subRenamed}}}}" hint-placeholder-val="{{{{false}}}}"><div data-bank-name style="font-size: 15px; line-height: 1.4">Paid to {{{{subBank}}}}.</div></sc-if>'''
def subbody(panel, head=True):
    """A subscription opened (#14): In short, its card or todo, Dates, For, Payments, Related, what you can say."""
    top = f'<div style="display: flex; flex-direction: column; gap: 6px">{H_SUB}</div>' if head else ""
    return f"""{top}
      {inshort("subWhy")}
      <sc-if value="{{{{subAsk}}}}" hint-placeholder-val="{{{{false}}}}">
      <div data-sub-ask style="display: flex; flex-direction: column; gap: 8px">
        {sec(I_TODO, "{{subAskHead}}")}
        <div style="background: {panel}; border-radius: 18px; padding: 14px 16px; display: flex; flex-direction: column; gap: 10px; transition: background-color .4s">
          <div style="font-weight: 600; font-size: 18px; line-height: 1.25">{{{{subQ}}}}</div>
          <p style="margin: 0; font-size: 15px; line-height: 1.4">{{{{subQWhy}}}}</p>
          <div style="display: flex; gap: 8px; flex-wrap: wrap">
            <sc-for list="{{{{subAnswers}}}}" as="sa" hint-placeholder-count="2">
              <button onClick="{{{{sa.pick}}}}" style="background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 12px; padding: 10px 14px; font-weight: 600; font-size: 15px; min-height: 44px">{{{{sa.label}}}}</button>
            </sc-for>
          </div>
        </div>
      </div>
      </sc-if>
      <sc-if value="{{{{subAskDone}}}}" hint-placeholder-val="{{{{false}}}}">
        {doneline("Noted", "subAskSaid", "undoSubAsk")}
      </sc-if>
      <sc-if value="{{{{hasContract}}}}" hint-placeholder-val="{{{{false}}}}">
      <div data-sub-contract style="display: flex; flex-direction: column; gap: 8px">
        {sec(I_PAPER, "Contract")}
        <sc-if value="{{{{termsOpen}}}}" hint-placeholder-val="{{{{false}}}}">
          <div style="background: {panel}; border-radius: 18px; padding: 14px 16px; display: flex; flex-direction: column; gap: 10px">
            <label style="display: flex; flex-direction: column; gap: 4px; font-size: 15px">Fixed until<input type="text" value="{{{{termFixed}}}}" style="font-family: 'DM Mono', monospace; font-size: 14px; border: 2px solid {{{{ink}}}}; border-radius: 10px; padding: 8px 10px; background: transparent; color: inherit"></label>
            <label style="display: flex; flex-direction: column; gap: 4px; font-size: 15px">Notice<input type="text" value="{{{{termNotice}}}}" style="font-family: 'DM Mono', monospace; font-size: 14px; border: 2px solid {{{{ink}}}}; border-radius: 10px; padding: 8px 10px; background: transparent; color: inherit"></label>
            <sc-if value="{{{{isPhone}}}}" hint-placeholder-val="{{{{false}}}}"><label style="display: flex; flex-direction: column; gap: 4px; font-size: 15px">Phone paid off<input type="text" value="{{{{termDevice}}}}" style="font-family: 'DM Mono', monospace; font-size: 14px; border: 2px solid {{{{ink}}}}; border-radius: 10px; padding: 8px 10px; background: transparent; color: inherit"></label></sc-if>
            <div style="display: flex; gap: 8px; align-items: center">
              <button onClick="{{{{saveTerms}}}}" style="background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 12px; padding: 10px 14px; font-weight: 600; font-size: 15px; min-height: 44px">Save</button>
              <button onClick="{{{{stopTerms}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; min-height: 40px; font-family: inherit; font-size: 15px; text-decoration: underline">Cancel</button>
            </div>
          </div>
        </sc-if>
        <sc-if value="{{{{termsShut}}}}" hint-placeholder-val="{{{{true}}}}">
        <div style="display: flex; flex-direction: column; gap: 5px">
          <sc-for list="{{{{contractRows}}}}" as="cr" hint-placeholder-count="4">
            <div style="display: flex; gap: 12px; font-family: 'DM Mono', monospace; font-size: 13px; line-height: 1.5"><span style="flex: 0 0 112px; opacity: .75">{{{{cr.k}}}}</span><span>{{{{cr.v}}}}</span></div>
          </sc-for>
        </div>
        <p style="margin: 0; font-size: 15px; line-height: 1.4">{{{{contractFrom}}}} {{{{contractNote}}}}</p>
        <button onClick="{{{{startTerms}}}}" style="align-self: flex-start; background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; min-height: 40px; font-family: inherit; font-size: 15px; text-decoration: underline">Change the contract</button>
        </sc-if>
      </div>
      </sc-if>
      <sc-if value="{{{{noContract}}}}" hint-placeholder-val="{{{{true}}}}">
      <div data-sub-dates style="display: flex; flex-direction: column; gap: 8px">
        {sec(I_CAL, "Dates")}
        <sc-if value="{{{{dating}}}}" hint-placeholder-val="{{{{false}}}}">
          <div style="background: {panel}; border-radius: 18px; padding: 14px 16px; display: flex; flex-direction: column; gap: 10px">
            <label style="display: flex; flex-direction: column; gap: 4px; font-size: 15px">Renews on<input type="text" value="22 Apr 2027" style="font-family: 'DM Mono', monospace; font-size: 14px; border: 2px solid {{{{ink}}}}; border-radius: 10px; padding: 8px 10px; background: transparent; color: inherit"></label>
            <label style="display: flex; flex-direction: column; gap: 4px; font-size: 15px">Cancel by<input type="text" value="22 Mar 2027" style="font-family: 'DM Mono', monospace; font-size: 14px; border: 2px solid {{{{ink}}}}; border-radius: 10px; padding: 8px 10px; background: transparent; color: inherit"></label>
            <div style="display: flex; gap: 8px; align-items: center">
              <button onClick="{{{{saveDates}}}}" style="background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 12px; padding: 10px 14px; font-weight: 600; font-size: 15px; min-height: 44px">Save</button>
              <button onClick="{{{{stopDates}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; min-height: 40px; font-family: inherit; font-size: 15px; text-decoration: underline">Cancel</button>
            </div>
          </div>
        </sc-if>
        <sc-if value="{{{{notDating}}}}" hint-placeholder-val="{{{{true}}}}">
        <div style="display: flex; flex-direction: column; gap: 5px">
          <sc-for list="{{{{dateRows}}}}" as="dr" hint-placeholder-count="2">
            <div style="display: flex; gap: 12px; font-family: 'DM Mono', monospace; font-size: 13px; line-height: 1.5"><span style="flex: 0 0 112px; opacity: .75">{{{{dr.k}}}}</span><span>{{{{dr.v}}}}</span></div>
          </sc-for>
        </div>
        <p style="margin: 0; font-size: 15px; line-height: 1.4">{{{{datesFrom}}}} {{{{datesNote}}}}</p>
        <button onClick="{{{{startDates}}}}" style="align-self: flex-start; background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; min-height: 40px; font-family: inherit; font-size: 15px; text-decoration: underline">Set the dates</button>
        </sc-if>
      </div>
      </sc-if>
      <sc-if value="{{{{hasAbout}}}}" hint-placeholder-val="{{{{false}}}}">
      <div style="display: flex; flex-direction: column; gap: 8px">
        {sec(I_ABOUT, "For")}
        <a href="#" style="align-self: flex-start; display: flex; align-items: center; gap: 8px; background: {panel}; color: {{{{ink}}}}; text-decoration: none; border-radius: 999px; padding: 8px 14px; min-height: 40px; box-sizing: border-box; font-weight: 600; font-size: 15px">{{{{about}}}}<span style="{M}; font-size: 11px">{{{{aboutKind}}}}</span></a>
      </div>
      </sc-if>
      <div style="display: flex; flex-direction: column; gap: 8px">
        {sec(I_MONEY, "Payments")}
        <div style="display: flex; flex-direction: column; gap: 5px">
          <sc-for list="{{{{payRows}}}}" as="pr" hint-placeholder-count="4">
            <div style="display: flex; gap: 12px; align-items: center; font-family: 'DM Mono', monospace; font-size: 13px; line-height: 1.5"><span style="flex: 0 0 112px; opacity: .75">{{{{pr.date}}}}</span><span>{{{{pr.amt}}}}</span>
            <sc-if value="{{{{pr.up}}}}" hint-placeholder-val="{{{{false}}}}"><span style="font-size: 11px; background: {{{{hl}}}}; color: {{{{hlText}}}}; padding: 1px 6px; border-radius: 4px">Up</span></sc-if></div>
          </sc-for>
        </div>
      </div>
      <sc-if value="{{{{hasSubPaper}}}}" hint-placeholder-val="{{{{false}}}}">
      <div style="display: flex; flex-direction: column; gap: 4px">
        {sec(I_WITH, "Related")}
        {withrows().replace("withRows", "subPaper")}
      </div>
      </sc-if>
      <sc-if value="{{{{nameDone}}}}" hint-placeholder-val="{{{{false}}}}">
        {doneline("Saved", "nameSaid", "undoName")}
      </sc-if>
      <sc-if value="{{{{subDone}}}}" hint-placeholder-val="{{{{false}}}}">
        {doneline("{{subWord}}", "subSaid", "undoSub")}
      </sc-if>
      {historypart(panel, '<div data-where style="font-size: 14px; line-height: 1.42">{{subFiled}}</div>', SUBFIX)}"""
def nostatement(px):
    """Money before any bank statement: one sentence and the way to give me one."""
    return f"""<sc-if value="{{{{isEmpty}}}}" hint-placeholder-val="{{{{false}}}}">
      <div style="background: {{{{sheet}}}}; border-radius: 18px; padding: 18px 18px 20px; display: flex; flex-direction: column; gap: 12px; max-width: 520px">
        <p style="margin: 0; font-size: {px+3}px; line-height: 1.35; font-weight: 500">I haven't read a bank statement yet, so I can't tell you about your money.</p>
        <p style="margin: 0; font-size: {px}px; line-height: 1.42">Download a statement file from your bank (MT940 or CAMT.053) and put it in Papers. I read it, match payments to your bills, and keep an eye on what's due. I can only look: I can never pay or move money.</p>
        <a class="h-ink" href="__PAPERS__" style="align-self: flex-start; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; text-decoration: none; border-radius: 12px; padding: 12px 18px; min-height: 48px; box-sizing: border-box; font-weight: 600; font-size: 16px; display: flex; align-items: center; gap: 8px">Add a statement in Papers{ARROW}</a>
      </div>
    </sc-if>"""
yphone=f"""<div style="width: 390px; height: 844px; box-sizing: border-box; background: {{{{paper}}}}; color: {{{{ink}}}}; {FONT}; display: flex; flex-direction: column; position: relative; overflow: hidden; transition: background-color .4s, color .4s">
  {PAGE}
    {searchtop("Find in money, or ask")}
  <div style="padding: 18px 24px 0">
    <div style="display: flex; flex-direction: column; gap: 8px"><h1 style="margin: 0; font-weight: 600; font-size: 38px; line-height: 1; letter-spacing: -0.02em">Money</h1><p style="margin: 0; font-size: 15px; line-height: 1.4">I can only look. I can't pay or move money.</p></div>
  </div>
  <div style="padding: 14px 20px 20px; display: flex; flex-direction: column; gap: 22px">
    {nostatement(16).replace("__PAPERS__", "Papers.dc.html")}
    <sc-if value="{{{{hasMoney}}}}" hint-placeholder-val="{{{{true}}}}">
    {sentences(16)}
    {subslist(16, fold=True)}
    {moves(16)}
    </sc-if>
  </div>
  </div>
  {bottombar("Money")}
  <sc-if value="{{{{isOpen}}}}" hint-placeholder-val="{{{{false}}}}">
    <div role="dialog" aria-label="{{{{openWho}}}}" class="{{{{openCls}}}}" style="position: absolute; inset: 0; z-index: 10; background: {{{{paper}}}}; color: {{{{ink}}}}; display: flex; flex-direction: column">
      <div style="padding: 14px 20px 0">
        <button onClick="{{{{closeMove}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 10px 4px; min-height: 44px; font-size: 16px; display: flex; align-items: center; gap: 6px">{BACK}Money</button>
      </div>
      <div class="scroll" style="flex: 1 1 0; min-height: 0; overflow-y: auto; padding: 6px 24px 32px; display: flex; flex-direction: column; gap: 20px">
        {movebody("{{sheet}}","Today.dc.html")}
      </div>
    </div>
  </sc-if>
  <sc-if value="{{{{isSub}}}}" hint-placeholder-val="{{{{false}}}}">
    <div role="dialog" aria-label="{{{{subWho}}}}" class="{{{{openCls}}}}" style="position: absolute; inset: 0; z-index: 10; background: {{{{paper}}}}; color: {{{{ink}}}}; display: flex; flex-direction: column">
      <div style="padding: 14px 20px 0">
        <button onClick="{{{{closeMove}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 10px 4px; min-height: 44px; font-size: 16px; display: flex; align-items: center; gap: 6px">{BACK}Money</button>
      </div>
      <div class="scroll" style="flex: 1 1 0; min-height: 0; overflow-y: auto; padding: 6px 24px 32px; display: flex; flex-direction: column; gap: 20px">
        {subbody("{{sheet}}")}
      </div>
    </div>
  </sc-if>
  <sc-if value="{{{{isAcc}}}}" hint-placeholder-val="{{{{false}}}}">
    <div role="dialog" aria-label="{{{{accTitle}}}}" class="{{{{openCls}}}}" style="position: absolute; inset: 0; z-index: 10; background: {{{{paper}}}}; color: {{{{ink}}}}; display: flex; flex-direction: column">
      <div style="padding: 14px 20px 0">
        <button onClick="{{{{closeMove}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 10px 4px; min-height: 44px; font-size: 16px; display: flex; align-items: center; gap: 6px">{BACK}Money</button>
      </div>
      <div class="scroll" style="flex: 1 1 0; min-height: 0; overflow-y: auto; padding: 6px 24px 32px; display: flex; flex-direction: column; gap: 20px">
        {accbody("{{sheet}}")}
      </div>
    </div>
  </sc-if>
</div>"""
ywide=f"""<div style="min-height: 100vh; box-sizing: border-box; background: {{{{paper}}}}; color: {{{{ink}}}}; {FONT}; display: flex; flex-wrap: wrap; transition: background-color .4s, color .4s">
  {rail("TodayWide.dc.html","Money")}
  <main style="flex: 999 1 560px; min-width: 0; box-sizing: border-box; padding: 24px 40px 48px; display: flex; flex-direction: column; gap: 24px">
    <label style="max-width: 520px; box-sizing: border-box; display: flex; align-items: center; gap: 10px; background: {{{{sheet}}}}; border-radius: 14px; padding: 0 14px; min-height: 48px; transition: background-color .4s">
      {SEARCH}
      <span style="position: absolute; width: 1px; height: 1px; overflow: hidden">Find in money, or ask</span>
      <input type="text" placeholder="Find in money, or ask" style="border: 0; background: transparent; font-family: Fraunces, Georgia, serif; font-size: 16px; color: inherit; flex-grow: 1; min-width: 0">
    </label>
    <div style="display: flex; flex-direction: column; gap: 8px"><h1 style="margin: 0; font-weight: 600; font-size: 56px; line-height: 1; letter-spacing: -0.02em">Money</h1><p style="margin: 0; font-size: 15px; line-height: 1.4">I can only look. I can't pay or move money.</p></div>
    {nostatement(17).replace("__PAPERS__", "PapersWide.dc.html")}
    <sc-if value="{{{{hasMoney}}}}" hint-placeholder-val="{{{{true}}}}">
    <div style="display: flex; gap: 40px; flex-wrap: wrap; align-items: flex-start">
      <div style="flex: 1 1 420px; min-width: 0; max-width: 520px; display: flex; flex-direction: column; gap: 24px">
        {sentences(17)}
        {moves(17)}
      </div>
      <div style="flex: 1 1 260px; max-width: 340px; display: flex; flex-direction: column; gap: 24px">
        {subslist(16)}
      </div>
    </div>
    </sc-if>
  </main>
  <sc-if value="{{{{isOpen}}}}" hint-placeholder-val="{{{{false}}}}">
    <aside aria-label="{{{{openWho}}}}" class="{{{{openCls}}}}" style="position: fixed; top: 12px; right: 12px; bottom: 12px; z-index: 10; width: 456px; max-width: calc(100% - 24px); box-sizing: border-box; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 26px; overflow: hidden; display: flex; flex-direction: column">
      {headrow(H_MOVE, "closeMove")}
      <div class="scroll" style="flex: 1 1 0; min-height: 0; overflow-y: auto; padding: 16px 22px 26px; display: flex; flex-direction: column; gap: 20px">
        {movebody("{{paper}}","TodayWide.dc.html", False)}
      </div>
    </aside>
  </sc-if>
  <sc-if value="{{{{isSub}}}}" hint-placeholder-val="{{{{false}}}}">
    <aside aria-label="{{{{subWho}}}}" class="{{{{openCls}}}}" style="position: fixed; top: 12px; right: 12px; bottom: 12px; z-index: 10; width: 456px; max-width: calc(100% - 24px); box-sizing: border-box; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 26px; overflow: hidden; display: flex; flex-direction: column">
      {headrow(H_SUB, "closeMove")}
      <div class="scroll" style="flex: 1 1 0; min-height: 0; overflow-y: auto; padding: 16px 22px 26px; display: flex; flex-direction: column; gap: 20px">
        {subbody("{{paper}}", False)}
      </div>
    </aside>
  </sc-if>
  <sc-if value="{{{{isAcc}}}}" hint-placeholder-val="{{{{false}}}}">
    <aside aria-label="{{{{accTitle}}}}" class="{{{{openCls}}}}" style="position: fixed; top: 12px; right: 12px; bottom: 12px; z-index: 10; width: 456px; max-width: calc(100% - 24px); box-sizing: border-box; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 26px; overflow: hidden; display: flex; flex-direction: column">
      {headrow(H_ACC, "closeMove")}
      <div class="scroll" style="flex: 1 1 0; min-height: 0; overflow-y: auto; padding: 16px 22px 26px; display: flex; flex-direction: column; gap: 20px">
        {accbody("{{paper}}", False)}
      </div>
    </aside>
  </sc-if>
</div>"""
MONEY = [("Money", {}), ("One account", {"acc": "biz"}), ("Picking an account", {"accOpen": True}), ("A savings account", {"acc": "sav"}), ("An investment account by hand", {"acc": "inv"}), ("An investment account fetched for you", {"acc": "stk"}), ("Updating its value", {"acc": "inv", "accSheet": "value", "form": {"value": "14.650,00", "on": "9 Dec 2026"}}), ("Adding an account", {"accSheet": "add", "form": {"name": "Holiday savings", "kind": "savings", "area": "Household", "value": "2.500,00", "on": "9 Dec 2026", "from": "Spaarbank Zuid"}}), ("Changing an account", {"acc": "tax", "accSheet": "change", "form": {"name": "Tax savings", "kind": "savings", "area": "Business"}}), ("A difference, just seen", {"acc": "eur", "accEdits": {"eur": {"inBalance": False, "name": "Second account", "sub": "Fakebank · ends in 3390 · fetched today 03:10", "off": {"amt": 0.35, "since": "yesterday"}}}}), ("A difference that stays", {"acc": "eur", "accEdits": {"eur": {"inBalance": False, "name": "Second account", "sub": "Fakebank · ends in 3390 · fetched today 03:10"}}}), ("Interest only in the balance", {"acc": "eur"}), ("That interest opened", {"acc": "eur", "open": "rente-eur"}), ("How interest comes in", {"acc": "eur", "accSheet": "change", "form": {"name": "Euro balance", "kind": "everyday", "area": "Household", "interest": "balance"}}), ("A payment opened", {"open": "eneco"}), ("What happened to a payment", {"open": "groen", "histOpen": {"move:groen": True}}), ("A payment with a question", {"open": "bakker"}), ("A payment that could be a bill", {"open": "linde"}), ("Two papers could fit", {"open": "parkeren"}), ("Match a paper", {"open": "coolblue", "linking": True}), ("Where it went", {"line": "spent"}), ("One category, with its limit", {"cat": "groceries"}), ("Over a limit", {"cat": "eatout"}), ("Picking a category to show", {"catListOpen": True}), ("Setting a limit", {"area": "Household", "cat": "transport", "limiting": True}), ("A payment's category", {"open": "groen"}), ("Changing a category", {"open": "groen", "catPicking": True, "fixOpen": {"move:groen": True}}), ("A new category", {"open": "dier"}), ("A payment not sorted yet", {"open": "unsorted"}), ("What comes back", {"line": "subs", "subsOpen": True}), ("A subscription that went up", {"sub": "netflix"}), ("A new subscription", {"sub": "spotify"}), ("Giving it another name", {"sub": "hub", "naming": True, "newName": "Room Register", "fixOpen": {"sub:hub": True}}), ("A renamed subscription", {"sub": "hub", "names": {"hub": "Room Register"}}), ("A payment of a renamed one", {"open": "spotify", "names": {"spotify": "Music for the family"}}), ("A yearly one with its dates", {"sub": "allianz"}), ("Setting the dates", {"sub": "transip", "dating": True}), ("An energy contract", {"sub": "eneco"}), ("A phone contract", {"sub": "vodafone"}), ("Changing the contract", {"sub": "vodafone", "terming": True}), ("No bank statement yet", {"empty": True})]
board("Money", "Money", "Money", yphone, 390, 844, moneyjs, RPROPS, MONEY)
board("MoneyWide", "Money, wide", "Money", ywide, 1280, 860, moneyjs, RPROPS, MONEY)

# ---------------------------------------------------------------- calendar: the week, events and what is due (EVT, #356)
caljs=open("calendar.js").read()
I_FEED='rss'
LEFT='<svg aria-hidden="true" width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M11 3L5 9l6 6"/></svg>'
RIGHT='<svg aria-hidden="true" width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M7 3l6 6-6 6"/></svg>'
def calmarks(x):
    """The small mark for where an event came from: mail or a paper."""
    return f'<sc-if value="{{{{{x}.fromMail}}}}" hint-placeholder-val="{{{{true}}}}">{ico(I_MAIL, 13)}</sc-if><sc-if value="{{{{{x}.fromPaper}}}}" hint-placeholder-val="{{{{false}}}}">{ico(I_PAPER, 13)}</sc-if>'
MAYBE = f'<span style="{M}; font-size: 10px; background: {{{{hl}}}}; color: {{{{hlText}}}}; padding: 1px 5px; border-radius: 4px">Maybe</span>'
THIS_PILL = '''      <sc-if value="{{notThisWeek}}" hint-placeholder-val="{{false}}">
        <button class="h-pill" onClick="{{thisWeek}}" aria-pressed="false" style="background: transparent; color: {{ink}}; border: 2px solid {{ink}}; border-radius: 999px; padding: 6px 14px; min-height: 38px; font-weight: 600; font-size: 14px; margin-left: 6px">This week</button>
      </sc-if>'''
THIS_LINK = '''<sc-if value="{{notThisWeek}}" hint-placeholder-val="{{false}}"><div style="display: flex; justify-content: center"><button onClick="{{thisWeek}}" style="background: transparent; color: {{ink}}; border: 0; padding: 4px 8px; min-height: 36px; font-size: 15px; text-decoration: underline; text-underline-offset: 3px">Back to this week</button></div></sc-if>'''
def weekhead(wide):
    """Previous week, the week as a picker (a small month calendar), next week, and This week."""
    big = 22 if wide else 18
    row = "gap: 4px; flex-wrap: wrap" if wide else "justify-content: space-between; gap: 2px"
    # On a phone This week is a quiet link under the row, so the row stays calm.
    this_pill = THIS_PILL if wide else ""
    return f"""<div style="display: flex; align-items: center; {row}; position: relative">
      <button onClick="{{{{prevWeek}}}}" aria-label="Previous week" style="background: transparent; color: {{{{ink}}}}; border: 0; width: 44px; height: 44px; display: flex; align-items: center; justify-content: center">{LEFT}</button>
      <button onClick="{{{{togglePicker}}}}" aria-haspopup="dialog" aria-expanded="{{{{pickerOpen}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 6px 6px; min-height: 44px; display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap">
        <span style="font-weight: 600; font-size: {big}px; letter-spacing: -0.01em">{{{{weekTitle}}}}</span><span style="font-size: {big-5}px">{{{{weekRange}}}}</span><span style="align-self: center; display: flex">{CHEV}</span>
      </button>
      <button onClick="{{{{nextWeek}}}}" aria-label="Next week" style="background: transparent; color: {{{{ink}}}}; border: 0; width: 44px; height: 44px; display: flex; align-items: center; justify-content: center">{RIGHT}</button>
{this_pill}
      <sc-if value="{{{{pickerOpen}}}}" hint-placeholder-val="{{{{false}}}}">
        <div role="dialog" aria-label="Pick a week" class="a-in" style="position: absolute; left: {'44px' if wide else '0'}; top: 100%; z-index: 8; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 18px; padding: 10px 12px 12px; display: flex; flex-direction: column; gap: 4px; width: 300px; box-shadow: 0 6px 18px rgba(0,0,0,.14)">
          <div style="display: flex; align-items: center; justify-content: space-between">
            <button onClick="{{{{prevMonth}}}}" aria-label="Previous month" style="background: transparent; color: {{{{ink}}}}; border: 0; width: 40px; height: 40px; display: flex; align-items: center; justify-content: center">{LEFT}</button>
            <span style="font-weight: 600; font-size: 16px">{{{{pickerMonth}}}}</span>
            <button onClick="{{{{nextMonth}}}}" aria-label="Next month" style="background: transparent; color: {{{{ink}}}}; border: 0; width: 40px; height: 40px; display: flex; align-items: center; justify-content: center">{RIGHT}</button>
          </div>
          <div style="display: grid; grid-template-columns: 34px repeat(7, 1fr); {M}; font-size: 10px; text-align: center; padding: 0 4px"><span>Wk</span><sc-for list="{{{{wd}}}}" as="w" hint-placeholder-count="7"><span>{{{{w.n}}}}</span></sc-for></div>
          <sc-for list="{{{{pickRows}}}}" as="r" hint-placeholder-count="5">
            <button onClick="{{{{r.pick}}}}" aria-pressed="{{{{r.on}}}}" class="h-pill" style="display: grid; grid-template-columns: 34px repeat(7, 1fr); align-items: center; text-align: center; background: {{{{r.bg}}}}; color: {{{{r.fg}}}}; border: 0; border-radius: 10px; padding: 0 4px; min-height: 36px; font-size: 14px">
              <span style="font-family: 'DM Mono', monospace; font-size: 11px; opacity: .8">{{{{r.no}}}}</span>
              <sc-for list="{{{{r.days}}}}" as="d" hint-placeholder-count="7"><span style="opacity: {{{{d.op}}}}; text-decoration: {{{{d.mark}}}}; text-underline-offset: 3px; text-decoration-thickness: 2px">{{{{d.n}}}}</span></sc-for>
            </button>
          </sc-for>
        </div>
      </sc-if>
    </div>"""
def calnotes():
    return f"""<sc-for list="{{{{notes}}}}" as="note" hint-placeholder-count="0">
        <div class="a-in" style="display: flex; align-items: center; gap: 10px; padding: 2px 4px; font-size: 15px; line-height: 1.35">
          <span style="rotate: -5deg; font-family: 'DM Mono', monospace; font-weight: 500; font-size: 11px; letter-spacing: 0.08em; text-transform: uppercase; color: {{{{stamp}}}}; border: 2px solid {{{{stamp}}}}; border-radius: 6px; padding: 3px 6px; flex-shrink: 0">{{{{note.word}}}}</span>
          <span style="flex-grow: 1">{{{{note.text}}}}</span>
          {quiet("note.undo","Undo")}
        </div>
      </sc-for>"""
def duechip(x, px=13):
    """Something due: a todo, a deadline or a VAT period end. No tick box; it opens in the side sheet."""
    return f"""<button class="h-row" onClick="{{{{{x}.open}}}}" style="display: flex; align-items: center; gap: 6px; text-align: left; background: {{{{hl}}}}; color: {{{{hlText}}}}; border: 0; border-left: 4px solid {{{{{x}.strip}}}}; outline: 2px solid {{{{{x}.ring}}}}; outline-offset: -2px; border-radius: 8px; padding: 4px 7px; min-height: 28px; font-size: {px}px; line-height: 1.25">{ico(I_CLOCK, 13)}<span style="flex-grow: 1; min-width: 0">{{{{{x}.title}}}}</span></button>"""
def weekgrid():
    """Wide: seven day columns; what is due and all-day events in a band on top, then the hours."""
    return f"""<div class="{{{{weekCls}}}}" style="flex: 1 1 0; min-height: 0; background: {{{{sheet}}}}; border-radius: 18px; padding: 8px 12px 14px; display: flex; flex-direction: column; transition: background-color .4s">
      <div style="display: grid; grid-template-columns: 52px repeat(7, minmax(0, 1fr)); gap: 0 6px">
        <span></span>
        <sc-for list="{{{{days}}}}" as="d" hint-placeholder-count="7">
          <div style="display: flex; align-items: baseline; gap: 6px; padding: 4px 6px 8px"><span style="{M}; font-size: 11px">{{{{d.name}}}}</span><span style="background: {{{{d.headBg}}}}; color: {{{{d.headFg}}}}; border-radius: 999px; min-width: 28px; padding: 2px 4px; box-sizing: border-box; text-align: center; font-weight: 600; font-size: 17px">{{{{d.num}}}}</span></div>
        </sc-for>
        <span style="{M}; font-size: 10px; line-height: 1.35; padding-top: 6px">Due<br>all day</span>
        <sc-for list="{{{{days}}}}" as="d" hint-placeholder-count="7">
          <div style="display: flex; flex-direction: column; gap: 4px; padding: 4px 0 8px; min-height: 30px; border-top: 1px solid {{{{line}}}}">
            <sc-for list="{{{{d.allDay}}}}" as="e" hint-placeholder-count="0">
              <button class="h-row" onClick="{{{{e.open}}}}" aria-label="{{{{e.title}}}}" style="display: flex; align-items: center; gap: 5px; min-height: 24px; margin-right: {{{{e.joinRight}}}}; text-align: left; background: {{{{paper}}}}; color: {{{{ink}}}}; border: 0; border-left: {{{{e.stripW}}}} solid {{{{e.strip}}}}; outline: 2px solid {{{{e.ring}}}}; outline-offset: -2px; border-radius: {{{{e.radius}}}}; padding: 4px 7px; font-size: 12px; line-height: 1.25; white-space: {{{{e.wrap}}}}; overflow: visible; position: relative; z-index: {{{{e.zi}}}}"><span style="flex-grow: 1; min-width: 0; text-decoration: {{{{e.deco}}}}">{{{{e.label}}}}</span>{calmarks("e")}</button>
            </sc-for>
            <sc-for list="{{{{d.dues}}}}" as="x" hint-placeholder-count="0">{duechip("x", 12)}</sc-for>
          </div>
        </sc-for>
      </div>
      <div style="flex: 1 1 0; min-height: 0; display: grid; grid-template-columns: 52px repeat(7, minmax(0, 1fr)); gap: 0 6px; border-top: 1px solid {{{{line}}}}; padding-top: 8px">
        <div style="position: relative; height: 100%">
          <sc-for list="{{{{hours}}}}" as="h" hint-placeholder-count="12"><span style="position: absolute; top: {{{{h.top}}}}; left: 0; transform: translateY(-50%); font-family: 'DM Mono', monospace; font-size: 11px; opacity: .7">{{{{h.label}}}}</span></sc-for>
        </div>
        <sc-for list="{{{{days}}}}" as="d" hint-placeholder-count="7">
          <div style="position: relative; height: 100%; background: {{{{d.colBg}}}}; background-image: repeating-linear-gradient(to bottom, {{{{line}}}} 0 1px, transparent 1px {{{{hourStep}}}}); border-radius: 6px">
            <sc-for list="{{{{d.blocks}}}}" as="e" hint-placeholder-count="1">
              <button class="h-row" onClick="{{{{e.open}}}}" aria-label="{{{{e.title}}}}, {{{{e.when}}}}" style="position: absolute; z-index: {{{{e.z}}}}; top: {{{{e.top}}}}; left: {{{{e.left}}}}; width: {{{{e.width}}}}; height: {{{{e.height}}}}; box-sizing: border-box; overflow: hidden; text-align: left; background: {{{{paper}}}}; color: {{{{ink}}}}; border: 2px {{{{e.edge}}}} {{{{ink}}}}; border-left: 5px solid {{{{e.strip}}}}; outline: 2px solid {{{{e.ring}}}}; outline-offset: 1px; border-radius: 8px; padding: 3px 6px; display: flex; flex-direction: column; gap: 1px; font-size: 12px; line-height: 1.25">
                <sc-if value="{{{{e.short}}}}" hint-placeholder-val="{{{{false}}}}"><span style="display: flex; align-items: baseline; gap: 5px; white-space: nowrap"><span style="font-family: 'DM Mono', monospace; font-size: 10px">{{{{e.start}}}}</span><span style="font-weight: 600; overflow: hidden; text-overflow: ellipsis; text-decoration: {{{{e.deco}}}}">{{{{e.title}}}}</span></span></sc-if>
                <sc-if value="{{{{e.long}}}}" hint-placeholder-val="{{{{true}}}}">
                <span style="display: flex; align-items: center; gap: 5px; font-family: 'DM Mono', monospace; font-size: 10px">{{{{e.start}}}}<sc-if value="{{{{e.maybe}}}}" hint-placeholder-val="{{{{false}}}}">{MAYBE}</sc-if></span>
                <span style="font-weight: 600; text-decoration: {{{{e.deco}}}}; display: flex; gap: 4px; align-items: flex-start"><span style="flex-grow: 1; min-width: 0">{{{{e.title}}}}</span>{calmarks("e")}</span>
                </sc-if>
              </button>
            </sc-for>
          </div>
        </sc-for>
      </div>
    </div>"""
def weeklist(px):
    """Phone: the seven days stacked as a list."""
    return f"""<div class="{{{{weekCls}}}}" style="display: flex; flex-direction: column; gap: 14px">
      <sc-for list="{{{{phoneDays}}}}" as="d" hint-placeholder-count="7">
        <div style="display: flex; flex-direction: column; gap: 6px">
          <div style="display: flex; align-items: center; gap: 8px; padding: 0 4px"><span style="{M}; background: {{{{d.headBg}}}}; color: {{{{d.headFg}}}}; padding: 2px 6px; border-radius: 6px">{{{{d.label}}}}</span>
            <sc-if value="{{{{d.empty}}}}" hint-placeholder-val="{{{{false}}}}"><span style="font-size: 14px; opacity: .6">Nothing planned</span></sc-if></div>
          <sc-for list="{{{{d.dueList}}}}" as="x" hint-placeholder-count="0">{duechip("x", 15)}</sc-for>
          <sc-for list="{{{{d.list}}}}" as="e" hint-placeholder-count="1">
            <div style="background: {{{{sheet}}}}; border: 2px {{{{e.edge}}}} {{{{ink}}}}; border-left: 6px solid {{{{e.strip}}}}; outline: 2px solid {{{{e.ring}}}}; outline-offset: 1px; border-radius: 16px; display: flex; flex-direction: column; transition: background-color .4s">
              <button class="h-row" onClick="{{{{e.open}}}}" style="display: flex; align-items: center; gap: 12px; text-align: left; background: transparent; color: {{{{ink}}}}; border: 0; padding: 10px 12px; min-height: 52px">
                <span style="flex: 0 0 46px; font-family: 'DM Mono', monospace; font-size: 13px">{{{{e.start}}}}</span>
                <span style="flex-grow: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px">
                  <span style="font-weight: 600; font-size: {px}px; line-height: 1.25; text-decoration: {{{{e.deco}}}}">{{{{e.title}}}}</span>
                  <span style="font-size: 13px; opacity: .8; display: flex; gap: 6px; align-items: center"><sc-if value="{{{{e.maybe}}}}" hint-placeholder-val="{{{{false}}}}">{MAYBE}</sc-if>{{{{e.where}}}}</span>
                </span>{calmarks("e")}{ico(I_NEXT, 18)}
              </button>
              <sc-if value="{{{{e.maybe}}}}" hint-placeholder-val="{{{{false}}}}">
                <div style="display: flex; gap: 8px; padding: 0 12px 10px 70px">{btn("hl","e.keep","Keep","padding: 8px 14px; min-height: 40px")}{btn("line","e.wrong","Not right","padding: 6px 12px; min-height: 40px")}</div>
              </sc-if>
            </div>
          </sc-for>
        </div>
      </sc-for>
    </div>"""
def toggle(on, click, bg, knob, knobbg, label):
    return f"""<button role="switch" aria-checked="{{{{{on}}}}}" onClick="{{{{{click}}}}}" style="display: flex; align-items: center; gap: 12px; background: transparent; color: {{{{ink}}}}; border: 0; padding: 6px 0; min-height: 44px; text-align: left; font-size: 16px; line-height: 1.35">
          <span aria-hidden="true" style="flex: none; position: relative; width: 46px; height: 26px; border-radius: 999px; border: 2px solid {{{{ink}}}}; box-sizing: border-box; background: {{{{{bg}}}}}; transition: background-color .2s"><span style="position: absolute; top: 2px; left: {{{{{knob}}}}}; width: 18px; height: 18px; border-radius: 999px; background: {{{{{knobbg}}}}}; transition: left .2s"></span></span>
          <span>{label}</span>
        </button>"""
def urlrow(url, click, label):
    return f"""<div style="display: flex; align-items: center; gap: 8px; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 4px 4px 4px 12px; min-height: 48px; box-sizing: border-box">
          <span style="flex-grow: 1; min-width: 0; font-family: 'DM Mono', monospace; font-size: 12px; overflow-wrap: anywhere">{{{{{url}}}}}</span>
          <button onClick="{{{{{click}}}}}" style="flex: none; background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 9px; padding: 8px 14px; min-height: 38px; font-weight: 600; font-size: 15px">{{{{{label}}}}}</button>
        </div>"""
PLUS='<svg aria-hidden="true" width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M10 4v12M4 10h12"/></svg>'
def feedlink(px=16, icon=False):
    """The way to the feed, at the top of the Calendar: a plain link (an icon on a phone) that opens it in the side sheet (CAL-001)."""
    if icon:
        return f"""<button onClick="{{{{openFeed}}}}" aria-label="Calendar app link" title="Calendar app link" style="background: transparent; color: {{{{ink}}}}; border: 0; width: 44px; height: 44px; display: flex; align-items: center; justify-content: center">{ico(I_FEED, 22)}</button>"""
    return f"""<button onClick="{{{{openFeed}}}}" style="display: flex; align-items: center; gap: 6px; background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 2px; min-height: 44px; font-size: {px}px; text-decoration: underline; text-underline-offset: 3px; white-space: nowrap">{ico(I_FEED, 16)}Calendar app link</button>"""
def feedblock(px):
    """In your own calendar app: the feed at home, and the public feed for Proton and Google Calendar (CAL)."""
    return f"""<section aria-label="In your own calendar app" style="display: flex; flex-direction: column; gap: 10px">
      <div style="display: flex; flex-direction: column; gap: 12px">
        <p style="margin: 0; font-size: {px}px; line-height: 1.42">Subscribe to this link in your calendar app and these events and deadlines show up there too. It stays up to date by itself.</p>
        {urlrow("homeUrl", "copyHome", "homeCopy")}
        <p style="margin: 0; font-size: 14px; line-height: 1.4; opacity: .85">This link works at home and over your private network.</p>
        <div style="border-top: 1px solid {{{{line}}}}; padding-top: 8px; display: flex; flex-direction: column; gap: 8px">
          {toggle("feedOn", "toggleFeed", "feedSwitchBg", "feedKnob", "feedKnobBg", "Also for Proton or Google Calendar")}
          <sc-if value="{{{{feedOff}}}}" hint-placeholder-val="{{{{true}}}}">
            <p style="margin: 0; font-size: 14px; line-height: 1.4">Proton and Google fetch a calendar from their own servers, not from your phone. This puts one read-only link on the internet for them. Their servers then hold the titles, times and areas of these events. Nothing else of autodo can be reached.</p>
          </sc-if>
          <sc-if value="{{{{askKey}}}}" hint-placeholder-val="{{{{false}}}}">
            <div class="a-in" style="display: flex; flex-direction: column; gap: 10px">
              <p style="margin: 0; font-size: 14px; line-height: 1.4">Their servers can't reach your home, so I put the link on the internet with Tailscale. Paste a Tailscale auth key once: make a reusable key with the tag tag:autodo in the Tailscale admin console, and allow Funnel for that tag. <a href="https://autodo.now/docs/calendar-feed#tailscale-key" style="color: {{{{ink}}}}; text-decoration: underline; text-underline-offset: 3px">How to make the key</a></p>
              <label style="display: flex; flex-direction: column; gap: 4px; font-size: 15px">Tailscale auth key
                <input type="password" value="{{{{keyValue}}}}" onInput="{{{{typeKey}}}}" placeholder="tskey-auth-…" style="font: inherit; font-family: 'DM Mono', monospace; font-size: 14px; padding: 10px 12px; min-height: 46px; border: 2px solid {{{{ink}}}}; border-radius: 12px; background: transparent; color: {{{{ink}}}}; box-sizing: border-box"/>
              </label>
              <p style="margin: 0; font-size: 14px; line-height: 1.4; opacity: .85">I keep it locked in the vault and never show it again. Change or remove it in Connections.</p>
              <div style="display: flex; gap: 8px">
                <button onClick="{{{{saveKey}}}}" disabled="{{{{keyDisabled}}}}" style="background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 12px; padding: 12px 16px; min-height: 46px; font-weight: 600; font-size: 15px">Turn it on</button>
                <button onClick="{{{{cancelKey}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 12px 8px; min-height: 46px; font-size: 15px; text-decoration: underline">Cancel</button>
              </div>
            </div>
          </sc-if>
          <sc-if value="{{{{feedOn}}}}" hint-placeholder-val="{{{{false}}}}">
            <div class="a-in" style="display: flex; flex-direction: column; gap: 10px">
              {urlrow("publicUrl", "copyPublic", "publicCopy")}
              <p style="margin: 0; font-size: 14px; line-height: 1.4">In Proton Calendar: Add calendar, From URL. In Google Calendar: Other calendars, From URL. They check it every few hours.</p>
              {toggle("plainTitles", "togglePlain", "plainSwitchBg", "plainKnob", "plainKnobBg", "Show only \"autodo\" as the title")}
              <sc-if value="{{{{isNewUrl}}}}" hint-placeholder-val="{{{{false}}}}"><p class="a-in" style="margin: 0; font-size: 14px">New link made. The old one stopped working.</p></sc-if>
              <button onClick="{{{{newUrl}}}}" style="align-self: flex-start; background: transparent; color: {{{{ink}}}}; border: 0; padding: 6px 0; min-height: 40px; font-size: 15px; text-decoration: underline">Make a new link</button>
            </div>
          </sc-if>
        </div>
      </div>
    </section>"""
def duebody(head=True):
    """What is due, opened in the side sheet: its todo (steps and Done), a deadline, or the VAT return."""
    top = f'<div style="display: flex; flex-direction: column; gap: 6px"><div style="{M}">{{{{openMeta}}}}</div><h2 style="margin: 0; font-weight: 600; font-size: 28px; line-height: 1.08; letter-spacing: -0.015em">{{{{openTitle}}}}</h2></div>' if head else ""
    return f"""{top}
      {inshort("openWhy")}
      <sc-if value="{{{{dueIsTodo}}}}" hint-placeholder-val="{{{{true}}}}">
        <div style="display: flex; flex-direction: column; gap: 8px">
          {sec(I_HOW, "How to do it")}
          <div style="border: 2px solid {{{{ink}}}}; border-radius: 18px; padding: 14px 16px; display: flex; flex-direction: column; gap: 10px">
            <sc-for list="{{{{dueSteps}}}}" as="step" hint-placeholder-count="3"><div style="display: flex; gap: 10px; font-size: 16px; line-height: 1.4"><span style="font-family: 'DM Mono', monospace; font-size: 14px; padding-top: 2px">{{{{step.n}}}}</span><span>{{{{step.text}}}}</span></div></sc-for>
          </div>
        </div>
        <button onClick="{{{{finishDue}}}}" style="align-self: flex-start; background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 12px; padding: 12px 16px; min-height: 46px; font-weight: 600; font-size: 15px; display: flex; align-items: center; gap: 8px">{ico(I_CHECK, 18)}{{{{dueDone}}}}</button>
      </sc-if>
      <div style="display: flex; flex-direction: column; gap: 4px">
        {sec(I_WITH, "Related")}
        {withrows()}
      </div>"""
def eventbody(head=True):
    """An opened event (#323 side sheet): in short, a Maybe's question, when and where, where it came from, its subjects."""
    panel = "{{sheet}}" if head else "{{paper}}"
    top = f'<div style="display: flex; flex-direction: column; gap: 6px"><div style="{M}">{{{{openMeta}}}}</div><h2 style="margin: 0; font-weight: 600; font-size: 28px; line-height: 1.08; letter-spacing: -0.015em">{{{{openTitle}}}}</h2></div>' if head else ""
    return f"""{top}
      <sc-if value="{{{{hasWhy}}}}" hint-placeholder-val="{{{{true}}}}">
      {inshort("openWhy")}
      </sc-if>
      <sc-if value="{{{{openReview}}}}" hint-placeholder-val="{{{{false}}}}">
      {reviewpart(panel)}
      </sc-if>
      <sc-if value="{{{{openMaybe}}}}" hint-placeholder-val="{{{{false}}}}">
        <div style="display: flex; flex-direction: column; gap: 8px">
          {sec(I_ASK, "Is this right?")}
          <div style="display: flex; gap: 8px; flex-wrap: wrap">{btn("hl","keepOpen","Keep")}{btn("line","wrongOpen","Not right")}</div>
        </div>
      </sc-if>
      <sc-if value="{{{{openHasTodos}}}}" hint-placeholder-val="{{{{false}}}}">
      {todopart(panel)}
      </sc-if>
      <div style="display: flex; flex-direction: column; gap: 8px">
        {sec(I_CAL, "When and where")}
        <div style="display: flex; flex-direction: column; gap: 5px">
          <sc-for list="{{{{openFacts}}}}" as="fact" hint-placeholder-count="3">
            <div style="display: flex; gap: 12px; font-size: 16px; line-height: 1.45"><span style="flex: 0 0 64px; {M}; font-size: 11px; padding-top: 4px">{{{{fact.k}}}}</span><span>{{{{fact.v}}}}</span></div>
          </sc-for>
        </div>
      </div>
      <sc-if value="{{{{hasDetails}}}}" hint-placeholder-val="{{{{false}}}}">
        <div data-event-details style="display: flex; flex-direction: column; gap: 8px">
          {sec(I_TICKET, "To have at hand")}
          <div style="border: 2px solid {{{{ink}}}}; border-radius: 18px; padding: 6px 16px 14px; display: flex; flex-direction: column; gap: 8px">
            <sc-for list="{{{{openDetails}}}}" as="row" hint-placeholder-count="2">
              <div style="display: flex; align-items: center; gap: 10px; border-bottom: 1px solid {{{{line}}}}; padding: 6px 0 8px">
                <div style="display: flex; flex-direction: column; gap: 2px; flex-grow: 1; min-width: 0"><span style="{M}">{{{{row.k}}}}</span><span style="font-family: 'DM Mono', monospace; font-size: 14px; line-height: 1.45; overflow-wrap: anywhere">{{{{row.v}}}}</span></div>
                <button class="{{{{row.cls}}}}" onClick="{{{{row.copy}}}}" style="background: transparent; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 6px 12px; min-height: 40px; font-weight: 600; font-size: 14px; flex-shrink: 0">{{{{row.label}}}}</button>
              </div>
            </sc-for>
            <sc-if value="{{{{openLink}}}}" hint-placeholder-val="{{{{true}}}}">
              <a class="h-ink" href="{{{{openHref}}}}" target="_blank" rel="noopener" style="align-self: flex-start; margin-top: 4px; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; text-decoration: none; border-radius: 12px; padding: 12px 16px; font-weight: 600; font-size: 15px; display: flex; align-items: center; gap: 8px">{{{{openLink}}}}{OUT}</a>
            </sc-if>
          </div>
        </div>
      </sc-if>
      <div style="display: flex; flex-direction: column; gap: 4px">
        {sec(I_WITH, "Where it came from")}
        {withrows()}
      </div>
      <div style="display: flex; flex-direction: column; gap: 8px">
        {sec(I_FOLDER, "About")}
        <div style="display: flex; gap: 6px; flex-wrap: wrap"><sc-for list="{{{{subjects}}}}" as="sj" hint-placeholder-count="2"><a href="#" style="border: 2px solid {{{{ink}}}}; border-radius: 999px; padding: 4px 12px; font-size: 14px; text-decoration: none">{{{{sj.n}}}}</a></sc-for></div>
      </div>
      <sc-if value="{{{{openCancelled}}}}" hint-placeholder-val="{{{{false}}}}">
        <div class="a-in" style="display: flex; align-items: center; gap: 10px; font-size: 15px"><span style="rotate: -5deg; {M}; font-size: 11px; color: {{{{stamp}}}}; border: 2px solid {{{{stamp}}}}; border-radius: 6px; padding: 3px 6px">Cancelled</span><span style="flex-grow: 1">It stays in the calendar, struck through.</span>{quiet("undoOpen","Undo")}</div>
      </sc-if>
      {historypart("{{paper}}")}
      <div style="display: flex; gap: 6px 18px; flex-wrap: wrap; border-top: 1px solid {{{{line}}}}; padding-top: 6px">
        {quiet("closeEvent","Change")}{quiet("cancelOpen","Cancel it")}{quiet("removeOpen","Remove")}
      </div>"""
cphone=f"""<div style="width: 390px; height: 844px; box-sizing: border-box; background: {{{{paper}}}}; color: {{{{ink}}}}; {FONT}; display: flex; flex-direction: column; position: relative; overflow: hidden; transition: background-color .4s, color .4s">
  {PAGE}
    {searchtop()}
  <div style="padding: 8px 20px 0 24px; display: flex; align-items: center; justify-content: space-between; gap: 8px">
    <h1 style="margin: 0; font-weight: 600; font-size: 34px; line-height: 1; letter-spacing: -0.02em">Calendar</h1>
    <div style="display: flex; gap: 2px; align-items: center">{feedlink(icon=True)}<button aria-label="New event" title="New event" style="background: transparent; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; width: 44px; height: 44px; display: flex; align-items: center; justify-content: center">{PLUS}</button></div>
  </div>
  <div style="padding: 10px 12px 0">{weekhead(False)}{THIS_LINK}</div>
  <div style="padding: 8px 20px 20px; display: flex; flex-direction: column; gap: 18px">
    {calnotes()}
    {weeklist(16)}
  </div>
  </div>
  {bottombar("Calendar")}
  <sc-if value="{{{{isOpen}}}}" hint-placeholder-val="{{{{false}}}}">
    <div role="dialog" aria-label="{{{{openTitle}}}}" class="{{{{openCls}}}}" style="position: absolute; inset: 0; z-index: 10; background: {{{{paper}}}}; color: {{{{ink}}}}; display: flex; flex-direction: column">
      <div style="padding: 14px 20px 0">
        <button onClick="{{{{closeEvent}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 10px 4px; min-height: 44px; font-size: 16px; display: flex; align-items: center; gap: 6px">{BACK}Calendar</button>
      </div>
      <div class="scroll" style="flex: 1 1 0; min-height: 0; overflow-y: auto; padding: 6px 24px 32px; display: flex; flex-direction: column; gap: 20px">
        <sc-if value="{{{{isEvent}}}}" hint-placeholder-val="{{{{true}}}}">{eventbody()}</sc-if>
        <sc-if value="{{{{isDue}}}}" hint-placeholder-val="{{{{false}}}}">{duebody()}</sc-if>
        <sc-if value="{{{{isFeed}}}}" hint-placeholder-val="{{{{false}}}}"><h2 style="margin: 0 0 14px; font-weight: 600; font-size: 28px; line-height: 1.08">In your own calendar app</h2>{feedblock(16)}</sc-if>
      </div>
    </div>
  </sc-if>
</div>"""
cwide=f"""<div style="height: 100vh; min-height: 640px; overflow: hidden; box-sizing: border-box; background: {{{{paper}}}}; color: {{{{ink}}}}; {FONT}; display: flex; flex-wrap: wrap; transition: background-color .4s, color .4s">
  {rail("TodayWide.dc.html","Calendar")}
  <main style="flex: 999 1 560px; min-width: 0; height: 100%; box-sizing: border-box; padding: 20px 28px 20px; display: flex; flex-direction: column; gap: 12px">
    <label style="max-width: 520px; box-sizing: border-box; display: flex; align-items: center; gap: 10px; background: {{{{sheet}}}}; border-radius: 14px; padding: 0 14px; min-height: 48px; transition: background-color .4s">
      {SEARCH}
      <span style="position: absolute; width: 1px; height: 1px; overflow: hidden">Find or ask</span>
      <input type="text" placeholder="Find anything, or ask" style="border: 0; background: transparent; font-family: Fraunces, Georgia, serif; font-size: 16px; color: inherit; flex-grow: 1; min-width: 0">
    </label>
    <div style="display: grid; grid-template: 'title actions' 'week week' / 1fr auto; align-items: center; gap: 8px 20px">
      <h1 style="margin: 0; font-weight: 600; font-size: 48px; line-height: 1; letter-spacing: -0.02em">Calendar</h1>
      <div style="grid-area: week; margin-left: -13px">{weekhead(True)}</div>
      <div style="grid-area: actions; display: flex; gap: 16px; align-items: center">
        {feedlink()}
        <button class="h-ink" style="background: {{{{ink}}}}; color: {{{{sheet}}}}; border: 0; border-radius: 12px; padding: 12px 16px; min-height: 44px; font-weight: 600; font-size: 15px">New event</button>
      </div>
    </div>
    {calnotes()}
    {weekgrid()}
  </main>
  <sc-if value="{{{{isOpen}}}}" hint-placeholder-val="{{{{false}}}}">
    <aside aria-label="{{{{openTitle}}}}" class="{{{{openCls}}}}" style="position: fixed; top: 12px; right: 12px; bottom: 12px; z-index: 10; width: 456px; max-width: calc(100% - 24px); box-sizing: border-box; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 26px; overflow: hidden; display: flex; flex-direction: column">
      {headrow(f'<div style="{M}">{{{{openMeta}}}}</div><h2 style="margin: 0; font-weight: 600; font-size: 28px; line-height: 1.08; letter-spacing: -0.015em">{{{{openTitle}}}}</h2>', "closeEvent")}
      <div class="scroll" style="flex: 1 1 0; min-height: 0; overflow-y: auto; padding: 16px 22px 26px; display: flex; flex-direction: column; gap: 20px">
        <sc-if value="{{{{isEvent}}}}" hint-placeholder-val="{{{{true}}}}">{eventbody(False)}</sc-if>
        <sc-if value="{{{{isDue}}}}" hint-placeholder-val="{{{{false}}}}">{duebody(False)}</sc-if>
        <sc-if value="{{{{isFeed}}}}" hint-placeholder-val="{{{{false}}}}">{feedblock(16)}</sc-if>
      </div>
    </aside>
  </sc-if>
</div>
"""
CAL = [("This week", {}), ("Next week", {"week": 1}), ("Picking a week", {"picker": True}), ("An event opened", {"open": "vos"}), ("An event with a question", {"open": "evening"}), ("An event with a todo", {"week": 1, "open": "accountant"}), ("What happened to an event", {"open": "evening", "histOpen": {"event:evening": True}}),
       ("A stay opened", {"open": "fair"}), ("A flight opened", {"week": 1, "open": "flight"}), ("A Maybe opened", {"open": "delivery"}), ("A todo opened", {"open": "due:daycare"}), ("Calendar app link", {"feed": True}), ("Asks for the Tailscale key", {"feed": True, "askKey": True}), ("In Proton or Google Calendar", {"feed": True, "feedOn": True, "hasKey": True})]
board("Calendar", "Calendar", "Calendar", cphone, 390, 844, caljs, RPROPS, CAL)
board("CalendarWide", "Calendar, wide", "Calendar", cwide, 1280, 860, caljs, RPROPS, CAL)

# ---------------------------------------------------------------- find or ask
findjs=open("find.js").read()
def livefield():
    """Find's own field, inside the phone's top row."""
    return f"""<input type="text" aria-label="Find or ask" autoFocus="{{{{true}}}}" value="{{{{q}}}}" onChange="{{{{type}}}}" onKeyDown="{{{{key}}}}" placeholder="{{{{hint}}}}" style="border: 0; outline: 0; background: transparent; font-family: Fraunces, Georgia, serif; font-size: 16px; color: inherit; flex: 1 1 0; min-width: 0; min-height: 48px; padding: 0 0 0 12px">
      <sc-if value="{{{{hasQ}}}}" hint-placeholder-val="{{{{false}}}}">
        <button onClick="{{{{clear}}}}" aria-label="Clear" style="flex: none; background: transparent; color: {{{{ink}}}}; border: 0; width: 40px; height: 44px; display: flex; align-items: center; justify-content: center">{X}</button>
      </sc-if>"""
def findfield():
    return f"""<div style="display: flex; align-items: center; gap: 10px; background: {{{{sheet}}}}; border: 2px solid {{{{ink}}}}; border-radius: 16px; padding: 0 8px 0 14px; min-height: 54px; box-sizing: border-box; transition: background-color .4s">
      {SEARCH}
      <input type="text" aria-label="Find or ask" autoFocus="{{{{true}}}}" value="{{{{q}}}}" onChange="{{{{type}}}}" onKeyDown="{{{{key}}}}" placeholder="Find anything, or ask" style="border: 0; outline: 0; background: transparent; font-family: Fraunces, Georgia, serif; font-size: 18px; color: inherit; flex-grow: 1; min-width: 0">
      <sc-if value="{{{{hasQ}}}}" hint-placeholder-val="{{{{false}}}}">
        <button onClick="{{{{clear}}}}" aria-label="Clear" style="background: transparent; color: {{{{ink}}}}; border: 0; width: 40px; height: 40px; display: flex; align-items: center; justify-content: center">{X}</button>
      </sc-if>
    </div>"""
def findbody(px):
    return f"""<sc-if value="{{{{isEmpty}}}}" hint-placeholder-val="{{{{true}}}}">
      <div class="a-in" style="display: flex; flex-direction: column; gap: 22px">
        <div data-recent-chats style="display: flex; flex-direction: column; gap: 8px">
          <div style="{M}; padding: 0 4px">Recent chats</div>
          <sc-for list="{{{{before}}}}" as="b" hint-placeholder-count="5">
            <button onClick="{{{{b.ask}}}}" style="width: 100%; box-sizing: border-box; text-align: left; display: flex; flex-direction: column; gap: 3px; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 0; border-radius: 18px; padding: 12px 14px; min-height: 48px; transition: background-color .4s">
              <span style="font-size: {px+1}px; line-height: 1.3">{{{{b.q}}}}</span>
              <span style="{M}; font-size: 11px">{{{{b.when}}}}</span>
            </button>
          </sc-for>
          <sc-if value="{{{{hasAll}}}}" hint-placeholder-val="{{{{true}}}}">
            <button onClick="{{{{showAll}}}}" aria-expanded="false" style="align-self: flex-start; background: transparent; color: {{{{ink}}}}; border: 0; padding: 6px 4px; min-height: 40px; font-size: 15px; text-decoration: underline">{{{{allLabel}}}}</button>
          </sc-if>
        </div>
        <div style="display: flex; flex-direction: column; gap: 8px">
          <div style="{M}; padding: 0 4px">Find something</div>
          <div style="display: flex; gap: 8px; flex-wrap: wrap">
            <sc-for list="{{{{tries}}}}" as="t" hint-placeholder-count="3">
              <button onClick="{{{{t.go}}}}" style="background: transparent; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 999px; padding: 6px 14px; min-height: 40px; font-size: 16px">{{{{t.q}}}}</button>
            </sc-for>
          </div>
        </div>
        <p style="margin: 0; padding: 0 4px; font-size: 15px; line-height: 1.42">A word or a name finds things. A whole sentence is a question, and I answer it from your mail, papers and money.</p>
      </div>
    </sc-if>
    <sc-if value="{{{{isTyping}}}}" hint-placeholder-val="{{{{false}}}}">
      <div style="display: flex; flex-direction: column; gap: 20px">
        <sc-if value="{{{{canAsk}}}}" hint-placeholder-val="{{{{false}}}}">
          <div class="a-in" style="display: flex; align-items: center; justify-content: space-between; gap: 12px; background: {{{{sheet}}}}; border-radius: 18px; padding: 10px 10px 10px 14px">
            <span style="font-size: {px}px; line-height: 1.3; min-width: 0">Ask me this as a question</span>
            <button onClick="{{{{askNow}}}}" style="flex: none; background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 12px; padding: 10px 18px; min-height: 44px; font-weight: 600; font-size: 15px">Ask</button>
          </div>
        </sc-if>
        <sc-for list="{{{{groups}}}}" as="g" hint-placeholder-count="2">
          <div style="display: flex; flex-direction: column; gap: 8px">
            <div style="{M}; padding: 0 4px">{{{{g.name}}}}</div>
            <sc-for list="{{{{g.rows}}}}" as="r" hint-placeholder-count="2">
              <sc-if value="{{{{g.isOther}}}}" hint-placeholder-val="{{{{true}}}}">
                <button class="h-row" onClick="{{{{r.open}}}}" style="width: 100%; box-sizing: border-box; text-align: left; display: flex; flex-direction: column; gap: 3px; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 0; border-left: 6px solid {{{{r.strip}}}}; outline: 2px solid {{{{r.ring}}}}; outline-offset: -2px; border-radius: 18px; padding: 12px 14px; transition: background-color .4s, outline-color .2s">
                  <span style="font-weight: 600; font-size: {px+1}px; line-height: 1.25">{{{{r.title}}}}</span>
                  <span style="{M}; font-size: 11px">{{{{r.sub}}}}</span>
                </button>
              </sc-if>
              <sc-if value="{{{{g.isPeople}}}}" hint-placeholder-val="{{{{false}}}}">
                <div style="background: {{{{sheet}}}}; border-left: 6px solid {{{{r.strip}}}}; border-radius: 18px; padding: 12px 14px 4px; display: flex; flex-direction: column; transition: background-color .4s">
                  <span style="font-weight: 600; font-size: {px+1}px; line-height: 1.25">{{{{r.title}}}}</span>
                  <span style="{M}; font-size: 11px; padding-top: 3px">{{{{r.sub}}}}</span>
                  <sc-if value="{{{{r.isOpen}}}}" hint-placeholder-val="{{{{false}}}}">
                    <div class="fold a-unfold"><div>
                      <div style="display: flex; flex-direction: column; gap: 5px; padding: 10px 0 2px">
                        <sc-for list="{{{{r.facts}}}}" as="fact" hint-placeholder-count="3">
                          <div style="display: flex; gap: 12px; font-family: 'DM Mono', monospace; font-size: 13px; line-height: 1.5"><span style="flex: 0 0 132px; opacity: .75">{{{{fact.k}}}}</span><span>{{{{fact.v}}}}</span></div>
                        </sc-for>
                      </div>
                    </div></div>
                  </sc-if>
                  <button onClick="{{{{r.toggle}}}}" aria-expanded="{{{{r.isOpen}}}}" style="align-self: flex-start; background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; min-height: 40px; font-size: 15px; text-decoration: underline">{{{{r.label}}}}</button>
                </div>
              </sc-if>
            </sc-for>
            <sc-if value="{{{{g.hasMore}}}}" hint-placeholder-val="{{{{false}}}}">
              <a href="#" style="font-size: 15px; padding: 4px">{{{{g.more}}}}</a>
            </sc-if>
          </div>
        </sc-for>
        <sc-if value="{{{{noHits}}}}" hint-placeholder-val="{{{{false}}}}">
          <p style="margin: 0; padding: 0 4px; font-size: 17px; line-height: 1.42">Nothing with those words. Try fewer words, or ask it as a question.</p>
        </sc-if>
      </div>
    </sc-if>
    <sc-if value="{{{{isAsked}}}}" hint-placeholder-val="{{{{false}}}}">
      <div data-conversation style="display: flex; flex-direction: column; gap: 26px">
        <sc-for list="{{{{turns}}}}" as="t" hint-placeholder-count="1">
          <div data-turn style="display: flex; flex-direction: column; gap: 14px">
            <p style="margin: 0; align-self: flex-end; max-width: 85%; background: {{{{sheet}}}}; border-radius: 18px 18px 4px 18px; padding: 10px 14px; font-size: {px}px; line-height: 1.35; font-weight: 600; transition: background-color .4s">{{{{t.q}}}}</p>
            <sc-if value="{{{{t.hasAnswer}}}}" hint-placeholder-val="{{{{false}}}}">
              <button onClick="{{{{t.toggleHow}}}}" aria-expanded="{{{{t.showSteps}}}}" style="align-self: flex-start; background: transparent; color: {{{{ink}}}}; border: 0; padding: 4px; min-height: 36px; font-size: 14px; text-decoration: underline">{{{{t.howLabel}}}}</button>
            </sc-if>
            <sc-if value="{{{{t.showSteps}}}}" hint-placeholder-val="{{{{false}}}}">
              <div data-steps role="status" aria-live="polite" class="a-in" style="display: flex; flex-direction: column; gap: 6px; padding: 0 4px; border-left: 2px solid {{{{ink}}}}; margin-left: 4px; padding-left: 12px">
                <sc-for list="{{{{t.steps}}}}" as="st" hint-placeholder-count="2">
                  <div class="a-in" style="font-family: 'DM Mono', monospace; font-size: 13px; line-height: 1.45">{{{{st.line}}}}</div>
                </sc-for>
                <sc-if value="{{{{t.isWorking}}}}" hint-placeholder-val="{{{{false}}}}">
                  <div class="a-blink" style="font-family: 'DM Mono', monospace; font-size: 13px; line-height: 1.45">{{{{t.now}}}}</div>
                </sc-if>
                <sc-if value="{{{{t.hasThinking}}}}" hint-placeholder-val="{{{{false}}}}">
                  <button onClick="{{{{t.toggleThink}}}}" aria-expanded="{{{{t.isThink}}}}" style="align-self: flex-start; background: transparent; color: {{{{ink}}}}; border: 0; padding: 4px 0; min-height: 36px; font-size: 14px; text-decoration: underline">{{{{t.thinkLabel}}}}</button>
                  <sc-if value="{{{{t.isThink}}}}" hint-placeholder-val="{{{{false}}}}">
                    <div class="fold a-unfold"><div><p style="margin: 0; font-size: 15px; line-height: 1.45; font-style: italic; opacity: .85">{{{{t.thinking}}}}</p></div></div>
                  </sc-if>
                </sc-if>
                <sc-if value="{{{{t.isStopped}}}}" hint-placeholder-val="{{{{false}}}}">
                  <div style="display: flex; align-items: center; gap: 12px; flex-wrap: wrap; padding-top: 4px">
                    <span style="font-size: 15px; font-weight: 600">Stopped.</span>
                    <button onClick="{{{{t.again}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 4px 0; min-height: 36px; font-size: 15px; text-decoration: underline">Ask again</button>
                  </div>
                </sc-if>
              </div>
            </sc-if>
            <sc-if value="{{{{t.hasAnswer}}}}" hint-placeholder-val="{{{{false}}}}">
              <div class="a-in" style="display: flex; flex-direction: column; gap: 18px">
                <p style="margin: 0; padding: 0 4px; font-size: {px+4}px; line-height: 1.4"><span style="font-weight: 600; font-size: {px+10}px; letter-spacing: -0.01em; background: {{{{hl}}}}; color: {{{{hlText}}}}; padding: 0 6px; border-radius: 4px">{{{{t.figure}}}}</span> {{{{t.answer}}}}</p>
                <div data-related style="display: flex; flex-direction: column; gap: 4px; padding: 0 4px">
                  {sec(I_WITH, "Where I got this")}
                  <div style="display: flex; flex-direction: column">
                    <sc-for list="{{{{t.sources}}}}" as="src" hint-placeholder-count="2">
                      <button onClick="{{{{src.open}}}}" style="display: flex; align-items: center; gap: 10px; width: 100%; box-sizing: border-box; text-align: left; padding: 11px 2px; min-height: 22px; background: transparent; border: 0; border-top: 1px solid {{{{line}}}}; color: {{{{ink}}}}; font-size: 16px; line-height: 1.3">
                        <sc-if value="{{{{src.paper}}}}" hint-placeholder-val="{{{{true}}}}">{ico(I_PAPER, 18)}</sc-if>
                        <sc-if value="{{{{src.mail}}}}" hint-placeholder-val="{{{{false}}}}">{ico(I_MAIL, 18)}</sc-if>
                        <sc-if value="{{{{src.money}}}}" hint-placeholder-val="{{{{false}}}}">{ico(I_MONEY, 18)}</sc-if>
                        <span style="flex-grow: 1; min-width: 0; text-decoration: underline; text-underline-offset: 3px; font-weight: {{{{src.weight}}}}">{{{{src.label}}}}</span>
                        <span style="{M}; font-size: 11px; opacity: .8">{{{{src.where}}}}</span>
                        {ico(I_NEXT)}
                      </button>
                    </sc-for>
                  </div>
                  <a href="#" style="font-size: 15px; padding: 10px 0">Not right? Tell me</a>
                </div>
              </div>
            </sc-if>
            <sc-if value="{{{{t.noAnswer}}}}" hint-placeholder-val="{{{{false}}}}">
              <p class="a-in" style="margin: 0; padding: 0 4px; font-size: {px+2}px; line-height: 1.42">I looked, and I can't answer that from what I have. I'd rather say so than guess.</p>
            </sc-if>
          </div>
        </sc-for>
        <div data-ask-on style="display: flex; align-items: center; gap: 8px; background: {{{{sheet}}}}; border-radius: 18px; padding: 6px 6px 6px 14px; transition: background-color .4s">
          <input type="text" aria-label="Ask on" value="{{{{next}}}}" onChange="{{{{typeNext}}}}" onKeyDown="{{{{keyNext}}}}" disabled="{{{{isWorking}}}}" placeholder="Ask on about this" style="border: 0; outline: 0; background: transparent; font-family: Fraunces, Georgia, serif; font-size: {px}px; color: inherit; flex-grow: 1; min-width: 0; min-height: 40px">
          <sc-if value="{{{{isIdle}}}}" hint-placeholder-val="{{{{true}}}}">
            <button onClick="{{{{askOn}}}}" style="flex: none; background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 12px; padding: 10px 18px; min-height: 44px; font-weight: 600; font-size: 15px">Ask</button>
          </sc-if>
          <sc-if value="{{{{isWorking}}}}" hint-placeholder-val="{{{{false}}}}">
            <button onClick="{{{{stop}}}}" style="flex: none; display: flex; align-items: center; gap: 8px; background: {{{{ink}}}}; color: {{{{paper}}}}; border: 0; border-radius: 12px; padding: 10px 16px; min-height: 44px; font-weight: 600; font-size: 15px"><span aria-hidden="true" style="width: 10px; height: 10px; background: currentColor; border-radius: 2px"></span>Stop</button>
          </sc-if>
        </div>
      </div>
    </sc-if>"""
def itembody(panel):
    return f"""<div style="display: flex; flex-direction: column; gap: 6px">
        <div style="{M}">Found in {{{{openGroup}}}}</div>
        <h2 style="margin: 0; font-weight: 600; font-size: 28px; line-height: 1.08; letter-spacing: -0.015em">{{{{openTitle}}}}</h2>
      </div>
      <div style="background: {panel}; border-radius: 18px; padding: 14px 16px; display: flex; flex-direction: column; gap: 10px; transition: background-color .4s">
        <div style="{M}"><span style="background: {{{{hl}}}}; color: {{{{hlText}}}}; padding: 2px 6px; border-radius: 4px">In short</span></div>
        <div style="font-size: 17px; line-height: 1.4; font-weight: 500">{{{{openShort}}}}</div>
        <div style="display: flex; flex-direction: column; gap: 4px">
          <sc-for list="{{{{openFacts}}}}" as="fact" hint-placeholder-count="3">
            <div style="font-family: 'DM Mono', monospace; font-size: 13px; line-height: 1.5">{{{{fact.v}}}}</div>
          </sc-for>
        </div>
      </div>
      <a href="{{{{openHref}}}}" style="align-self: flex-start; text-decoration: none; background: {{{{ink}}}}; color: {{{{paper}}}}; border-radius: 12px; padding: 11px 16px; font-weight: 600; font-size: 15px; display: flex; gap: 8px; align-items: center"><span>{{{{openGo}}}}</span>{ARROW}</a>
      <p style="margin: 0; font-size: 15px; line-height: 1.42">This is the short version. The whole thing, with what it is linked to and where I put it, is one step further.</p>"""
fphone=f"""<div style="width: 390px; height: 844px; box-sizing: border-box; background: {{{{paper}}}}; color: {{{{ink}}}}; {FONT}; display: flex; flex-direction: column; position: relative; overflow: hidden; transition: background-color .4s, color .4s">
  {PAGE}
    {searchtop(field=livefield())}
    <div style="padding: 2px 20px 0; display: flex; justify-content: space-between; align-items: center">
      <span style="{M}">Find or ask</span>
      <a href="Today.dc.html" style="padding: 10px 0; font-size: 16px">Close</a>
    </div>
    <div style="padding: 12px 20px 28px">
      {findbody(16)}
    </div>
  </div>
  {bottombar()}
  <sc-if value="{{{{isOpen}}}}" hint-placeholder-val="{{{{false}}}}">
    <div role="dialog" aria-label="{{{{openTitle}}}}" class="{{{{openCls}}}}" style="position: absolute; inset: 0; z-index: 10; background: {{{{paper}}}}; color: {{{{ink}}}}; display: flex; flex-direction: column">
      <div style="padding: 14px 20px 0">
        <button onClick="{{{{closeItem}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 10px 4px; min-height: 44px; font-size: 16px; display: flex; align-items: center; gap: 6px">{BACK}{{{{backLabel}}}}</button>
      </div>
      <div class="scroll" style="flex: 1 1 0; min-height: 0; overflow-y: auto; padding: 6px 24px 32px; display: flex; flex-direction: column; gap: 20px">
        {itembody("{{sheet}}")}
      </div>
    </div>
  </sc-if>
</div>"""
fwide=f"""<div style="min-height: 100vh; box-sizing: border-box; background: {{{{paper}}}}; color: {{{{ink}}}}; {FONT}; display: flex; flex-wrap: wrap; transition: background-color .4s, color .4s">
  {rail("TodayWide.dc.html","Find")}
  <main style="flex: 999 1 560px; min-width: 0; box-sizing: border-box; padding: 21px 40px 48px; display: flex; flex-direction: column; gap: 24px">
    <div style="max-width: 520px">{findfield()}</div>
    <div style="max-width: 520px">
      {findbody(17)}
    </div>
  </main>
  <sc-if value="{{{{isOpen}}}}" hint-placeholder-val="{{{{false}}}}">
    <aside aria-label="{{{{openTitle}}}}" class="{{{{openCls}}}}" style="position: fixed; top: 12px; right: 12px; bottom: 12px; z-index: 10; width: 456px; max-width: calc(100% - 24px); box-sizing: border-box; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 26px; overflow: hidden; display: flex; flex-direction: column">
      <div style="display: flex; justify-content: flex-end; padding: 10px 12px 0">
        <button onClick="{{{{closeItem}}}}" aria-label="Close" style="background: transparent; color: {{{{ink}}}}; border: 0; width: 44px; height: 44px; display: flex; align-items: center; justify-content: center">{X}</button>
      </div>
      <div class="scroll" style="flex: 1 1 0; min-height: 0; overflow-y: auto; padding: 0 22px 26px; display: flex; flex-direction: column; gap: 20px">
        {itembody("{{paper}}")}
      </div>
    </aside>
  </sc-if>
</div>"""
i=fwide.index('      <div style="padding: 0 6px 6px"><details style="position: relative">\n      <summary aria-label="Which area"'); j=fwide.index("</details></div>\n",i)+len("</details></div>\n")
fwide=fwide[:i]+fwide[j:]
fjs, fjsw = findjs.replace("__WIDE__", "no"), findjs.replace("__WIDE__", "yes")
ASK = "How much did I spend on energy this year?"
ON = "And last year?"
WAR = "Is the dishwasher still under warranty?"
def turn(q, phase="done", shown=4, how=False, think=False):
    return {"q": q, "phase": phase, "shown": shown, "how": how, "think": think}
FIND = [("Before typing", {}), ("Matches while typing", {"q": "eneco"}),
        ("Working on an answer", {"q": ASK, "asked": ASK, "turns": [turn(ASK, "working", 4, think=True)]}),
        ("An answer", {"q": ASK, "asked": ASK, "turns": [turn(ASK)]}),
        ("Stopped", {"q": ASK, "asked": ASK, "turns": [turn(ASK, "stopped", 2)]}),
        ("A follow-up", {"q": ASK, "asked": ASK, "turns": [turn(ASK), turn(ON, shown=3, how=True)]}),
        ("A match opened", {"q": "eneco", "open": "MailEneco: Your bill for November"}),
        ("A source opened beside the chat", {"q": ASK, "asked": ASK, "turns": [turn(ASK)], "open": "PapersEneco, bill for November"}),
        ("A warranty question", {"q": WAR, "asked": WAR, "turns": [turn(WAR)]}),
        ("All chats", {"all": True})]
board("Find", "Find or ask", "Find or ask", fphone, 390, 844, fjs, RPROPS, FIND)
board("FindWide", "Find or ask, wide", "Find or ask", fwide, 1280, 860, fjsw, RPROPS, FIND)

# ---------------------------------------------------------------- back office (the plain look)
officejs=open("office.js").read()
OPROPS=RPROPS+',"connections":{"editor":"enum","options":["Set up","Just started","Copy failed"],"default":"Set up"},"bank":{"editor":"enum","options":["Connected","Renew soon","Ended"],"default":"Connected"},"sharing":{"editor":"enum","options":["Alone","Reader","Asked to hand over","Holder gone","Two versions"],"default":"Alone"}'
LOCK='<svg aria-hidden="true" width="14" height="14" viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6.4c2.7-.2 5.3-.2 8 0 .2 2 .2 3.900 0 5.800-2.700.2-5.300.2-8 0-.2-1.900-.2-3.800 0-5.800z"/><path d="M4.600 6.200c-.3-2.600.4-4.200 2.400-4.200s2.700 1.600 2.400 4.200"/></svg>'
SEG="border: 2px solid {{ink}}; border-radius: 999px; padding: 5px 12px; min-height: 36px; font-size: 14px; transition: background-color .2s, color .2s"
def may(px):
    return f"""<div style="display: flex; flex-direction: column; gap: 26px">
      <div style="display: flex; flex-direction: column; gap: 10px">
        <div style="{M}">How much I do on my own</div>
        <div role="group" aria-label="How much autodo does on its own" style="display: flex; gap: 6px; flex-wrap: wrap">
          <sc-for list="{{{{dials}}}}" as="d" hint-placeholder-count="3">
            <button class="h-pill" onClick="{{{{d.pick}}}}" aria-pressed="{{{{d.on}}}}" style="background: {{{{d.bg}}}}; color: {{{{d.fg}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 9px 16px; min-height: 44px; font-weight: 600; font-size: 16px; transition: background-color .2s, color .2s">{{{{d.label}}}}</button>
          </sc-for>
        </div>
        <p style="margin: 0; font-size: {px}px; line-height: 1.42">{{{{dialSays}}}}</p>
        <sc-if value="{{{{hasChanged}}}}" hint-placeholder-val="{{{{false}}}}">
          <p class="a-in" style="margin: 0; font-size: 15px; line-height: 1.42">{{{{changedLine}}}} <button onClick="{{{{resetAll}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 6px 0; font-size: 15px; text-decoration: underline">Follow the setting above again</button></p>
        </sc-if>
      </div>
      <sc-for list="{{{{groups}}}}" as="g" hint-placeholder-count="3">
        <div style="display: flex; flex-direction: column">
          <div style="{M}; padding-bottom: 6px; border-bottom: 2px solid {{{{ink}}}}">{{{{g.name}}}}</div>
          <sc-for list="{{{{g.rows}}}}" as="r" hint-placeholder-count="4">
            <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px 20px; flex-wrap: wrap; padding: 12px 0; border-bottom: {{{{r.rule}}}}">
              <div style="flex: 1 1 240px; min-width: 0; display: flex; flex-direction: column; gap: 2px">
                <div style="font-size: {px}px; font-weight: 500; line-height: 1.3">{{{{r.name}}}}</div>
                <sc-if value="{{{{r.isFree}}}}" hint-placeholder-val="{{{{true}}}}">
                  <div style="font-size: 14px; line-height: 1.35; opacity: .8">{{{{r.help}}}}</div>
                </sc-if>
                <sc-if value="{{{{r.isLocked}}}}" hint-placeholder-val="{{{{false}}}}">
                  <div style="font-size: 14px; line-height: 1.35; opacity: .8">{{{{r.why}}}}</div>
                </sc-if>
              </div>
              <sc-if value="{{{{r.isFree}}}}" hint-placeholder-val="{{{{true}}}}">
                <div style="display: flex; align-items: center; gap: 6px; flex-wrap: wrap">
                  <sc-for list="{{{{r.opts}}}}" as="o" hint-placeholder-count="2">
                    <button class="h-pill" onClick="{{{{o.pick}}}}" aria-pressed="{{{{o.on}}}}" style="background: {{{{o.bg}}}}; color: {{{{o.fg}}}}; {SEG}">{{{{o.label}}}}</button>
                  </sc-for>
                  <sc-if value="{{{{r.changed}}}}" hint-placeholder-val="{{{{false}}}}">
                    <button onClick="{{{{r.reset}}}}" class="a-in" style="background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 4px; padding: 2px 6px; {M}; font-size: 11px">By hand · reset</button>
                  </sc-if>
                </div>
              </sc-if>
              <sc-if value="{{{{r.isLocked}}}}" hint-placeholder-val="{{{{false}}}}">
                <div style="display: flex; align-items: center; gap: 6px; {M}; padding: 0 4px">{LOCK}{{{{r.lock}}}}</div>
              </sc-if>
            </div>
          </sc-for>
        </div>
      </sc-for>
      <p style="margin: 0; font-size: 15px; line-height: 1.42">Each line here is also a setting. <a href="#">See them in All settings</a></p>
    </div>"""
def H(s): return s
def rowsview(px):
    U="background: transparent; color: {{ink}}; border: 0; padding: 6px 0; min-height: 32px; font-size: 14px; text-decoration: underline"
    return f"""<div style="display: flex; flex-direction: column; gap: 16px">
      <p style="margin: 0; font-size: {px}px; line-height: 1.42">{{{{intro}}}}</p>
      <sc-if value="{{{{hasTell}}}}" hint-placeholder-val="{{{{false}}}}">
        <div style="display: flex; align-items: center; gap: 8px; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 4px 4px 4px 12px; min-height: 48px; box-sizing: border-box">
          <input type="text" aria-label="Tell me something to remember" value="{{{{tell}}}}" onChange="{{{{typeTell}}}}" onKeyDown="{{{{tellKey}}}}" placeholder="Tell me something to remember" style="border: 0; outline: 0; background: transparent; font: inherit; font-size: 16px; color: inherit; flex-grow: 1; min-width: 0">
          <button onClick="{{{{remember}}}}" style="flex: none; background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 9px; padding: 8px 14px; min-height: 38px; font-weight: 600; font-size: 15px; opacity: {{{{tellOp}}}}">Remember</button>
        </div>
      </sc-if>
      <sc-for list="{{{{filters}}}}" as="fl" hint-placeholder-count="1">
        <div role="group" aria-label="{{{{fl.label}}}}" style="display: flex; gap: 6px; flex-wrap: wrap">
          <sc-for list="{{{{fl.opts}}}}" as="o" hint-placeholder-count="3">
            <button class="h-pill" onClick="{{{{o.pick}}}}" aria-pressed="{{{{o.on}}}}" style="background: {{{{o.bg}}}}; color: {{{{o.fg}}}}; border: 2px solid {{{{ink}}}}; border-radius: 999px; padding: 4px 12px; min-height: 36px; font-size: 14px; font-weight: 500; white-space: nowrap; transition: background-color .2s, color .2s">{{{{o.label}}}}</button>
          </sc-for>
        </div>
      </sc-for>
      <sc-if value="{{{{noRows}}}}" hint-placeholder-val="{{{{false}}}}">
        <p class="a-in" style="margin: 0; font-size: {px}px; line-height: 1.42">{{{{none}}}}</p>
      </sc-if>
      <sc-for list="{{{{rgroups}}}}" as="g" hint-placeholder-count="3">
        <div style="display: flex; flex-direction: column; margin-top: 4px">
          <sc-if value="{{{{g.hasName}}}}" hint-placeholder-val="{{{{true}}}}">
            <div style="{M}; padding-bottom: 6px">{{{{g.name}}}}</div>
          </sc-if>
          <div style="display: flex; flex-direction: column; border-top: 2px solid {{{{ink}}}}"><sc-for list="{{{{g.rows}}}}" as="r" hint-placeholder-count="3">
            <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 6px 20px; flex-wrap: wrap; padding: 11px 0; border-bottom: {{{{r.rule}}}}">
              <sc-if value="{{{{r.hasFace}}}}" hint-placeholder-val="{{{{false}}}}"><span aria-hidden="true" style="flex: 0 0 auto; width: {{{{r.faceSize}}}}; height: {{{{r.faceSize}}}}; border-radius: 999px; overflow: hidden; background: {{{{r.faceBg}}}}; color: {{{{bg}}}}; display: flex; align-items: center; justify-content: center; font-size: {{{{r.faceFont}}}}; font-weight: 600; letter-spacing: -0.02em; margin-right: -6px">
                <sc-if value="{{{{r.photo}}}}" hint-placeholder-val="{{{{false}}}}"><svg viewBox="0 0 64 64" width="100%" height="100%"><rect width="64" height="64" fill="#F4B183"/><circle cx="32" cy="25" r="12" fill="#7A3E1D"/><path d="M10 64c2-14 11-21 22-21s20 7 22 21z" fill="#2E6F6A"/></svg></sc-if>
                <sc-if value="{{{{r.noPhoto}}}}" hint-placeholder-val="{{{{true}}}}">{{{{r.face}}}}</sc-if>
              </span></sc-if>
              <sc-if value="{{{{r.hasSwatch}}}}" hint-placeholder-val="{{{{false}}}}"><span aria-hidden="true" style="flex: 0 0 auto; width: 32px; height: 32px; box-sizing: border-box; border-radius: 8px; border: 2px solid {{{{ink}}}}; background: {{{{r.swatch}}}}; margin-right: -6px"></span></sc-if>
              <div style="flex: 1 1 250px; min-width: 0; display: flex; flex-direction: column; gap: 2px">
                <sc-if value="{{{{r.hasTitle}}}}" hint-placeholder-val="{{{{true}}}}"><div style="font-size: {px}px; font-weight: 500; line-height: 1.3; text-decoration: {{{{r.strike}}}}; opacity: {{{{r.op}}}}; overflow-wrap: anywhere">{{{{r.title}}}}</div></sc-if>
                <sc-if value="{{{{r.hasLine}}}}" hint-placeholder-val="{{{{true}}}}"><div style="font-size: 14px; line-height: 1.35; opacity: .8">{{{{r.line}}}}</div></sc-if>
                <sc-if value="{{{{r.hasMeta}}}}" hint-placeholder-val="{{{{true}}}}"><div style="font-family: 'DM Mono', monospace; font-size: 11px; opacity: .65; text-transform: uppercase; letter-spacing: .03em">{{{{r.meta}}}}</div></sc-if>
                <sc-if value="{{{{r.isOpen}}}}" hint-placeholder-val="{{{{false}}}}">
                  <div class="a-in" style="display: flex; flex-direction: column; gap: 6px; margin-top: 6px; background: {{{{soft}}}}; border-radius: 10px; padding: 10px 12px">
                    <sc-for list="{{{{r.detail}}}}" as="d" hint-placeholder-count="1"><div style="font-size: 15px; line-height: 1.4">{{{{d.text}}}}</div></sc-for>
                    <sc-if value="{{{{r.hasMono}}}}" hint-placeholder-val="{{{{false}}}}"><pre style="margin: 0; font-family: 'DM Mono', monospace; font-size: 12px; line-height: 1.5; white-space: pre-wrap; overflow-wrap: anywhere">{{{{r.mono}}}}</pre></sc-if>
                  </div>
                </sc-if>
                <sc-if value="{{{{r.hasLinks}}}}" hint-placeholder-val="{{{{false}}}}">
                  <div style="display: flex; gap: 0 16px; flex-wrap: wrap">
                    <sc-for list="{{{{r.links}}}}" as="l" hint-placeholder-count="1"><sc-if value="{{{{l.isBtn}}}}" hint-placeholder-val="{{{{true}}}}"><button onClick="{{{{l.go}}}}" style="{H(U)}">{{{{l.label}}}}</button></sc-if><sc-if value="{{{{l.isA}}}}" hint-placeholder-val="{{{{false}}}}"><a href="{{{{l.href}}}}" style="{H(U)}; text-decoration: underline">{{{{l.label}}}}</a></sc-if></sc-for>
                  </div>
                </sc-if>
              </div>
              <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap; min-height: 26px">
                <sc-if value="{{{{r.hasPills}}}}" hint-placeholder-val="{{{{false}}}}"><span role="group" aria-label="{{{{r.title}}}}" style="display: inline-flex; gap: 4px; flex-wrap: wrap">
                  <sc-for list="{{{{r.pills}}}}" as="o" hint-placeholder-count="2"><button class="h-pill" onClick="{{{{o.pick}}}}" aria-pressed="{{{{o.on}}}}" style="background: {{{{o.bg}}}}; color: {{{{o.fg}}}}; border: 2px solid {{{{ink}}}}; border-radius: 999px; padding: 3px 11px; min-height: 34px; font-size: 15px; font-weight: 500; white-space: nowrap; transition: background-color .2s, color .2s">{{{{o.label}}}}</button></sc-for>
                </span></sc-if>
                <sc-if value="{{{{r.hasStatus}}}}" hint-placeholder-val="{{{{true}}}}"><span class="{{{{r.blink}}}}" style="{M}; color: {{{{r.statusColor}}}}">{{{{r.status}}}}</span></sc-if>
                <sc-if value="{{{{r.hasStamp}}}}" hint-placeholder-val="{{{{false}}}}"><span class="a-thump" style="{H(STAMP)}">{{{{r.stampText}}}}</span></sc-if>
                <sc-if value="{{{{r.hasAct}}}}" hint-placeholder-val="{{{{false}}}}"><sc-if value="{{{{r.actsNow}}}}" hint-placeholder-val="{{{{true}}}}"><button onClick="{{{{r.act}}}}" style="background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 10px; padding: 7px 14px; min-height: 38px; font-weight: 600; font-size: 14px">{{{{r.actLabel}}}}</button></sc-if><sc-if value="{{{{r.opens}}}}" hint-placeholder-val="{{{{false}}}}"><button onClick="{{{{r.act}}}}" style="display: inline-flex; align-items: center; gap: 8px; background: transparent; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 10px; padding: 5px 14px; min-height: 38px; font-weight: 600; font-size: 14px">{{{{r.actLabel}}}}{ARROW}</button></sc-if></sc-if>
              </div>
            </div>
          </sc-for></div>
        </div>
      </sc-for>
      <sc-for list="{{{{foot}}}}" as="l" hint-placeholder-count="1">
        <p style="margin: 0; font-size: 15px; line-height: 1.42">{{{{l.pre}}}} <a href="{{{{l.href}}}}">{{{{l.label}}}}</a></p>
      </sc-for>
    </div>"""
def sheet(wide):
    box = ("position: fixed; top: 0; right: 0; bottom: 0; width: 440px; border-left: 2px solid {{ink}}; animation: slidein .35s cubic-bezier(.2,.8,.2,1)" if wide
           else "position: absolute; inset: 0; animation: up .35s cubic-bezier(.2,.8,.2,1)")
    return f"""<sc-if value="{{{{hasSheet}}}}" hint-placeholder-val="{{{{false}}}}">
      <div onClick="{{{{closeSheet}}}}" style="position: {'fixed' if wide else 'absolute'}; inset: 0; background: rgba(18,23,80,.25); animation: fade .25s"></div>
      <section aria-label="{{{{sheetTitle}}}}" style="{box}; box-sizing: border-box; background: {{{{bg}}}}; color: {{{{ink}}}}; padding: 18px 24px 28px; display: flex; flex-direction: column; gap: 14px; overflow-y: auto; z-index: 2">
        <div style="display: flex; justify-content: space-between; align-items: center; gap: 12px">
          <h2 style="margin: 0; font-size: 24px; font-weight: 600; line-height: 1.15">{{{{sheetTitle}}}}</h2>
          <button onClick="{{{{closeSheet}}}}" aria-label="Close" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 6px; min-width: 44px; min-height: 44px; font-size: 22px">×</button>
        </div>
        <sc-for list="{{{{sheetLines}}}}" as="l" hint-placeholder-count="1"><p style="margin: 0; font-size: 16px; line-height: 1.42">{{{{l.text}}}}</p></sc-for>
        <sc-if value="{{{{sheetHasQr}}}}" hint-placeholder-val="{{{{false}}}}"><div style="align-self: flex-start; padding: 14px; background: #fff; border-radius: 16px">{QR(200)}</div></sc-if>
        <sc-if value="{{{{sheetHasCode}}}}" hint-placeholder-val="{{{{false}}}}"><div style="font-family: 'DM Mono', monospace; font-size: 26px; letter-spacing: .08em">{{{{sheetCode}}}}</div></sc-if>
        <sc-for list="{{{{sheetLinks}}}}" as="l" hint-placeholder-count="1"><a href="{{{{l.href}}}}" target="_blank" style="align-self: flex-start; font-size: 16px; padding: 4px 0">{{{{l.label}}}} ↗</a></sc-for>
        <sc-for list="{{{{sheetFields}}}}" as="x" hint-placeholder-count="3">
          <label style="display: flex; flex-direction: column; gap: 4px; font-size: 14px">{{{{x.label}}}}
            <sc-if value="{{{{x.isShort}}}}" hint-placeholder-val="{{{{true}}}}"><input type="{{{{x.type}}}}" value="{{{{x.value}}}}" placeholder="{{{{x.hint}}}}" onChange="{{{{x.edit}}}}" style="min-height: 44px; box-sizing: border-box; padding: 0 12px; border: 2px solid {{{{ink}}}}; border-radius: 12px; background: transparent; color: inherit; font: inherit; font-size: 16px"></sc-if>
            <sc-if value="{{{{x.isLong}}}}" hint-placeholder-val="{{{{false}}}}"><textarea rows="4" value="{{{{x.value}}}}" placeholder="{{{{x.hint}}}}" onChange="{{{{x.edit}}}}" style="box-sizing: border-box; padding: 10px 12px; border: 2px solid {{{{ink}}}}; border-radius: 12px; background: transparent; color: inherit; font: inherit; font-size: 16px; line-height: 1.4; resize: vertical"></textarea></sc-if>
          </label>
        </sc-for>
        <sc-for list="{{{{sheetGroups}}}}" as="g" hint-placeholder-count="1">
          <div style="display: flex; flex-direction: column">
            <sc-if value="{{{{g.hasName}}}}" hint-placeholder-val="{{{{true}}}}"><div style="{M}; padding-bottom: 6px">{{{{g.name}}}}</div></sc-if>
            <div style="display: flex; flex-direction: column; border-top: 2px solid {{{{ink}}}}"><sc-for list="{{{{g.rows}}}}" as="r" hint-placeholder-count="2">
              <div style="display: flex; justify-content: space-between; align-items: center; gap: 6px 16px; flex-wrap: wrap; padding: 10px 0; border-bottom: {{{{r.rule}}}}">
                <sc-if value="{{{{r.hasSwatch}}}}" hint-placeholder-val="{{{{false}}}}"><span aria-hidden="true" style="flex: 0 0 auto; width: 32px; height: 32px; box-sizing: border-box; border-radius: 8px; border: 2px solid {{{{ink}}}}; background: {{{{r.swatch}}}}; margin-right: -4px"></span></sc-if>
                <div style="flex: 1 1 200px; min-width: 0; display: flex; flex-direction: column; gap: 2px">
                  <sc-if value="{{{{r.hasTitle}}}}" hint-placeholder-val="{{{{true}}}}"><div style="font-size: 16px; font-weight: 500; line-height: 1.3">{{{{r.title}}}}</div></sc-if>
                  <sc-if value="{{{{r.hasLine}}}}" hint-placeholder-val="{{{{true}}}}"><div style="font-size: 14px; line-height: 1.35; opacity: .8">{{{{r.line}}}}</div></sc-if>
                  <sc-if value="{{{{r.hasMeta}}}}" hint-placeholder-val="{{{{true}}}}"><div style="font-family: 'DM Mono', monospace; font-size: 11px; opacity: .65; text-transform: uppercase; letter-spacing: .03em">{{{{r.meta}}}}</div></sc-if>
                  <sc-if value="{{{{r.hasSegs}}}}" hint-placeholder-val="{{{{false}}}}"><pre data-call-text style="margin: 4px 0 0; width: calc(100% + 16px); box-sizing: border-box; background: {{{{soft}}}}; border-radius: 10px; padding: 10px 12px; font-family: 'DM Mono', monospace; font-size: 13px; line-height: 1.7; white-space: pre-wrap; overflow-wrap: anywhere"><sc-for list="{{{{r.segs}}}}" as="x" hint-placeholder-count="1"><sc-if value="{{{{x.isText}}}}" hint-placeholder-val="{{{{true}}}}">{{{{x.text}}}}</sc-if><sc-if value="{{{{x.isMark}}}}" hint-placeholder-val="{{{{false}}}}"><button onClick="{{{{x.flip}}}}" aria-pressed="{{{{x.on}}}}" aria-label="{{{{x.say}}}}" style="background: {{{{hl}}}}; color: {{{{hlText}}}}; border: 0; border-radius: 4px; padding: 1px 4px; font: inherit; line-height: 1.4">{{{{x.text}}}}</button></sc-if></sc-for></pre></sc-if>
                  <sc-if value="{{{{r.hasMono}}}}" hint-placeholder-val="{{{{false}}}}"><pre style="margin: 4px 0 0; font-family: 'DM Mono', monospace; font-size: 12px; line-height: 1.5; white-space: pre-wrap; overflow-wrap: anywhere">{{{{r.mono}}}}</pre></sc-if>
                  <sc-if value="{{{{r.hasLinks}}}}" hint-placeholder-val="{{{{false}}}}">
                    <div style="display: flex; gap: 0 16px; flex-wrap: wrap">
                      <sc-for list="{{{{r.links}}}}" as="l" hint-placeholder-count="1"><sc-if value="{{{{l.isBtn}}}}" hint-placeholder-val="{{{{true}}}}"><button onClick="{{{{l.go}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 6px 0; min-height: 32px; font-size: 14px; text-decoration: underline">{{{{l.label}}}}</button></sc-if><sc-if value="{{{{l.isA}}}}" hint-placeholder-val="{{{{false}}}}"><a href="{{{{l.href}}}}" style="color: {{{{ink}}}}; padding: 6px 0; min-height: 32px; font-size: 14px">{{{{l.label}}}}</a></sc-if></sc-for>
                    </div>
                  </sc-if>
                </div>
                <div style="display: flex; align-items: center; gap: 8px">
                  <sc-if value="{{{{r.hasPills}}}}" hint-placeholder-val="{{{{false}}}}"><span role="group" aria-label="{{{{r.title}}}}" style="display: inline-flex; gap: 6px; flex-wrap: wrap">
                    <sc-for list="{{{{r.pills}}}}" as="o" hint-placeholder-count="2"><button class="h-pill" onClick="{{{{o.pick}}}}" aria-pressed="{{{{o.on}}}}" style="background: {{{{o.bg}}}}; color: {{{{o.fg}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 8px 14px; min-height: 44px; font-size: 15px; font-weight: 600; white-space: nowrap; display: flex; align-items: center; gap: 8px; transition: background-color .2s, color .2s"><sc-if value="{{{{o.hasDot}}}}" hint-placeholder-val="{{{{false}}}}"><span aria-hidden="true" style="width: 13px; height: 13px; border-radius: 4px; background: {{{{o.dot}}}}"></span></sc-if>{{{{o.label}}}}</button></sc-for>
                  </span></sc-if>
                  <sc-if value="{{{{r.hasStatus}}}}" hint-placeholder-val="{{{{true}}}}"><span class="{{{{r.blink}}}}" style="{M}; color: {{{{r.statusColor}}}}">{{{{r.status}}}}</span></sc-if>
                  <sc-if value="{{{{r.hasStamp}}}}" hint-placeholder-val="{{{{false}}}}"><span class="a-thump" style="{H(STAMP)}">{{{{r.stampText}}}}</span></sc-if>
                  <sc-if value="{{{{r.hasAct}}}}" hint-placeholder-val="{{{{false}}}}"><button class="h-hl" onClick="{{{{r.act}}}}" style="background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 10px; padding: 7px 14px; min-height: 38px; font-weight: 600; font-size: 14px">{{{{r.actLabel}}}}</button></sc-if>
                </div>
              </div>
            </sc-for></div>
          </div>
        </sc-for>
        <sc-if value="{{{{sheetHasFoot}}}}" hint-placeholder-val="{{{{false}}}}"><p style="margin: 0; font-size: 15px; line-height: 1.42; opacity: .8">{{{{sheetFoot}}}}</p></sc-if>
        <div style="display: flex; gap: 10px; flex-wrap: wrap; align-items: center; margin-top: 4px">
          <sc-for list="{{{{sheetButtons}}}}" as="b" hint-placeholder-count="1">
            <sc-if value="{{{{b.isPrimary}}}}" hint-placeholder-val="{{{{true}}}}"><button class="h-hl" onClick="{{{{b.go}}}}" style="background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 10px; padding: 9px 16px; min-height: 44px; font-weight: 600; font-size: 15px">{{{{b.label}}}}</button></sc-if>
            <sc-if value="{{{{b.isLink}}}}" hint-placeholder-val="{{{{false}}}}"><button onClick="{{{{b.go}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 6px 0; font-size: 15px; text-decoration: underline">{{{{b.label}}}}</button></sc-if>
          </sc-for>
        </div>
      </section>
    </sc-if>"""
def section(px, receipt, settings):
    return f"""<sc-if value="{{{{isMay}}}}" hint-placeholder-val="{{{{true}}}}">
      {may(px).replace('href="#"',f'href="{settings}"')}
    </sc-if>
    <sc-if value="{{{{isRows}}}}" hint-placeholder-val="{{{{false}}}}">
      {rowsview(px)}
    </sc-if>
    <sc-if value="{{{{isSet}}}}" hint-placeholder-val="{{{{false}}}}">
      <p style="margin: 0; font-size: {px}px; line-height: 1.42">Every setting in one table, raw. <a href="{settings}">Open Settings</a></p>
    </sc-if>"""
ophone=f"""<div style="width: 390px; height: 844px; box-sizing: border-box; background: {{{{bg}}}}; color: {{{{ink}}}}; {FONT}; display: flex; flex-direction: column; position: relative; overflow: hidden; transition: background-color .4s, color .4s">
  <div style="padding: 14px 20px 12px; display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid {{{{ink}}}}">
    <a href="Today.dc.html" style="display: inline-flex; align-items: center; gap: 6px; padding: 8px 0; font-size: 16px">{BACK}Back to Today</a>
    <span style="{M}">autodo · Back office</span>
  </div>
  <div class="scroll" style="flex: 1 1 0; min-height: 0; overflow-y: auto; padding: 18px 20px 32px">
    <sc-if value="{{{{isHome}}}}" hint-placeholder-val="{{{{true}}}}">
      <div class="{{{{viewCls}}}}" style="display: flex; flex-direction: column; gap: 14px">
        <div style="display: flex; flex-direction: column; gap: 6px">
          <h1 style="margin: 0; font-weight: 600; font-size: 30px; line-height: 1.05; letter-spacing: -0.02em">Back office</h1>
          <p style="margin: 0; font-size: 16px; line-height: 1.42">How I work underneath. Nothing here needs you today.</p>
        </div>
        <div style="display: flex; flex-direction: column; border-top: 2px solid {{{{ink}}}}">
          <sc-for list="{{{{sections}}}}" as="x" hint-placeholder-count="7">
            <sc-if value="{{{{x.isBtn}}}}" hint-placeholder-val="{{{{true}}}}">
            <button onClick="{{{{x.open}}}}" style="display: flex; justify-content: space-between; align-items: center; gap: 12px; width: 100%; text-align: left; background: transparent; color: {{{{ink}}}}; border: 0; border-bottom: 1px solid {{{{ink}}}}; padding: 13px 0; min-height: 60px">
              <span style="display: flex; flex-direction: column; gap: 2px; min-width: 0">
                <span style="font-weight: 600; font-size: 17px">{{{{x.name}}}}</span>
                <span style="font-size: 14px; line-height: 1.35; opacity: .8">{{{{x.state}}}}</span>
              </span>
              <span style="flex: none; rotate: 180deg; display: flex">{BACK}</span>
            </button>
            </sc-if>
            <sc-if value="{{{{x.isLink}}}}" hint-placeholder-val="{{{{false}}}}">
            <a href="{{{{x.href}}}}" style="text-decoration: none; box-sizing: border-box; display: flex; justify-content: space-between; align-items: center; gap: 12px; width: 100%; text-align: left; background: transparent; color: {{{{ink}}}}; border: 0; border-bottom: 1px solid {{{{ink}}}}; padding: 13px 0; min-height: 60px">
              <span style="display: flex; flex-direction: column; gap: 2px; min-width: 0">
                <span style="font-weight: 600; font-size: 17px">{{{{x.name}}}}</span>
                <span style="font-size: 14px; line-height: 1.35; opacity: .8">{{{{x.state}}}}</span>
              </span>
              <span style="flex: none; rotate: 180deg; display: flex">{BACK}</span>
            </a>
            </sc-if>
          </sc-for>
        </div>
      </div>
    </sc-if>
    <sc-if value="{{{{secName}}}}" hint-placeholder-val="{{{{false}}}}">
      <div class="{{{{viewCls}}}}" style="display: flex; flex-direction: column; gap: 16px">
        <button onClick="{{{{home}}}}" style="align-self: flex-start; background: transparent; color: {{{{ink}}}}; border: 0; padding: 6px 4px; min-height: 40px; font-size: 16px; display: flex; align-items: center; gap: 6px">{BACK}Back office</button>
        <h1 style="margin: 0; font-weight: 600; font-size: 30px; line-height: 1.05; letter-spacing: -0.02em">{{{{secName}}}}</h1>
        {section(16,"Receipt.dc.html","Settings.dc.html")}
      </div>
    </sc-if>
  </div>
  {sheet(False)}
</div>"""
owide=f"""<div style="min-height: 100vh; box-sizing: border-box; background: {{{{bg}}}}; color: {{{{ink}}}}; {FONT}; display: flex; flex-direction: column; transition: background-color .4s, color .4s">
  <div style="padding: 14px 32px; display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid {{{{ink}}}}">
    <a href="TodayWide.dc.html" style="display: inline-flex; align-items: center; gap: 6px; padding: 6px 0; font-size: 16px">{BACK}Back to Today</a>
    <span style="{M}">autodo · Back office</span>
  </div>
  <div style="flex: 1 1 auto; display: flex; flex-wrap: wrap">
    <nav aria-label="Back office" style="flex: 1 1 250px; max-width: 320px; box-sizing: border-box; padding: 22px 16px 22px 32px; display: flex; flex-direction: column; gap: 2px">
      <sc-for list="{{{{sections}}}}" as="x" hint-placeholder-count="7">
        <sc-if value="{{{{x.isBtn}}}}" hint-placeholder-val="{{{{true}}}}">
        <button onClick="{{{{x.open}}}}" aria-current="{{{{x.on}}}}" style="text-align: left; background: {{{{x.navBg}}}}; color: {{{{x.navFg}}}}; border: 0; border-radius: 10px; padding: 9px 12px; min-height: 40px; font-size: 16px; font-weight: 500; transition: background-color .2s, color .2s">{{{{x.name}}}}</button>
        </sc-if>
        <sc-if value="{{{{x.isLink}}}}" hint-placeholder-val="{{{{false}}}}">
        <a href="{{{{x.href}}}}" style="text-decoration: none; box-sizing: border-box; text-align: left; background: {{{{x.navBg}}}}; color: {{{{x.navFg}}}}; border: 0; border-radius: 10px; padding: 9px 12px; min-height: 40px; font-size: 16px; font-weight: 500; transition: background-color .2s, color .2s">{{{{x.name}}}}</a>
        </sc-if>
      </sc-for>
    </nav>
    <main style="flex: 999 1 520px; min-width: 0; box-sizing: border-box; padding: 26px 40px 56px 24px">
      <div class="{{{{viewCls}}}}" style="max-width: 760px; display: flex; flex-direction: column; gap: 18px">
        <div style="display: flex; flex-direction: column; gap: 6px">
          <h1 style="margin: 0; font-weight: 600; font-size: 34px; line-height: 1.05; letter-spacing: -0.02em">{{{{secName}}}}</h1>
          <p style="margin: 0; font-size: 16px; line-height: 1.42; opacity: .8">{{{{secState}}}}</p>
        </div>
        {section(16,"ReceiptWide.dc.html","SettingsWide.dc.html")}
      </div>
    </main>
  </div>
  {sheet(True)}
</div>"""
ojs = officejs.replace("'__START__'", "null").replace("__REC__", "Receipt.dc.html").replace("__SET__", "Settings.dc.html").replace("__PROFILE__", "Profile.dc.html")
ojsw = officejs.replace("'__START__'", "'may'").replace("__REC__", "ReceiptWide.dc.html").replace("__SET__", "SettingsWide.dc.html").replace("__PROFILE__", "ProfileWide.dc.html")
SECTIONS = [("may", "What I may do"), ("know", "What I know"), ("conn", "Connections"), ("areas", "Areas"), ("reg", "Regional settings"), ("priv", "Privacy"), ("comp", "This installation"), ("log", "Logbook")]
CONN = [("Connections", {}), ("Add a mailbox", {"sheet": "addmail"}), ("Add a mailbox: Gmail", {"sheet": "addmail:gmail"}),
        ("Mailbox details", {"sheet": "ch:c1"}), ("Trust a certificate", {"sheet": "cert:cp"}), ("Tidying a mailbox", {"sheet": "tidy:c1"}),
        ("Bring in older mail", {"sheet": "back:c1"}), ("Add cloud storage", {"sheet": "cloud"}), ("What AI may cost", {"sheet": "cost"}),
        ("Connect a bank", {"sheet": "bank"}), ("Connect Trading 212", {"sheet": "bank:t212"}),
        ("Trading 212 connected", {"f": {"bank:t212": "on"}})]
KNOW = [("What I know", {"sec": "know"}), ("Facts, with the summary", {"sec": "know", "kt": "Facts"}),
        ("What the summary is made from", {"sec": "know", "kt": "Facts", "sheet": "sum:sumH"}), ("A thing with its warranty", {"sec": "know", "sheet": "p:k14"}),
        ("Changing a warranty", {"sec": "know", "sheet": "w:k14"}), ("A warranty that ended", {"sec": "know", "sheet": "p:k15"})]
PRIV = [("Privacy", {"sec": "priv"}), ("Turning on the recorder", {"sec": "priv", "sheet": "rec"}), ("Recording", {"sec": "priv", "f": {"rec": True}}),
        ("Inside a call", {"sec": "priv", "sheet": "call:c1", "f": {"rec": True}}), ("An answer that was not usable", {"sec": "priv", "sheet": "call:c2", "f": {"rec": True}}),
        ("Inside a call on this computer", {"sec": "priv", "sheet": "call:c1", "f": {"rec": True, "model": "qwen"}})]
COMP = [("This installation", {"sec": "comp"}), ("A new version", {"sec": "comp", "up": "launcher"}), ("Waiting for the window", {"sec": "comp", "up": "launcher", "f": {"up": "busy"}}),
        ("A new version on a NAS", {"sec": "comp", "up": "nas"}), ("Updating tonight", {"sec": "comp", "up": "nas", "f": {"up": "tonight"}}),
        ("The update didn't start", {"sec": "comp", "up": "back"}), ("From another device", {"sec": "comp", "up": "steps", "f": {"o:m4": True}})]
AREAS = [("Areas", {"sec": "areas"}), ("An area opened", {"sec": "areas", "sheet": "area:a2"}), ("Add an area", {"sec": "areas", "sheet": "add"})]
if "open('add')" in officejs:  # the AI services and the model choice (change `one-ai-model`)
    CONN += [("Add an AI service", {"sheet": "add"}), ("Choose the model", {"sheet": "model"})]
if "open('backup')" in officejs:  # cloud storage after setup (#251)
    CONN += [("A cloud storage", {"sheet": "drive:proton"}),
             ("Moving the papers folder", {"sheet": "folder:papers:proton", "f": {"v:root:proton": "Documents/Papers"}}),
             ("Papers folder already there", {"sheet": "folder:papers:proton", "f": {"v:root:proton": "Documents/Scans"}}),
             ("Moving the backup folder", {"sheet": "folder:backup:proton", "f": {"v:broot:proton": "Backups/autodo"}}),
             ("Google Drive's papers folder", {"sheet": "folder:papers:google", "f": {"drives": ["proton", "google"], "papers": "google", "v:root:google": "Documents/Papers"}}),
             ("Disconnect", {"sheet": "disconnect:proton"}),
             ("Where your papers are kept", {"sheet": "papers"}), ("A folder on your computer", {"sheet": "papers:here"}), ("Where the backup goes", {"sheet": "backup"}),
             ("Two versions", {"sheet": "fork"}), ("Use other data", {"sheet": "replace:proton"})]
board("BackOffice", "Back office", "Back office", ophone, 390, 844, ojs, OPROPS,
      [("The list", {})] + [(name, {"sec": sec}) for sec, name in SECTIONS] + [(f"Connections: {v}", {"sec": "conn", **s}) for v, s in CONN[1:]] + [(f"Privacy: {v}", s) for v, s in PRIV[1:]] + [(f"This installation: {v}", s) for v, s in COMP[1:]])
board("BackOfficeWide", "Back office: What I may do", "Back office", owide, 1280, 860, ojsw, OPROPS)
for sec, name in SECTIONS:
    if sec != "may":
        board(f"BackOffice{sec.title()}Wide", f"Back office: {name}", "Back office", owide, 1280, 860, ojsw, OPROPS,
              [(v, {"sec": sec, **s}) for v, s in CONN] if sec == "conn" else AREAS if sec == "areas" else KNOW if sec == "know" else PRIV if sec == "priv" else COMP if sec == "comp" else [(name, {"sec": sec})])

# ---------------------------------------------------------------- Your profile: a page of its own, plain, opened from your menu (UIX-027, CFG-032)
def profile_page(wide):
    pad = "14px 32px" if wide else "14px 20px 12px"
    body = "26px 40px 56px" if wide else "18px 20px 32px"
    size = 34 if wide else 30
    root = ('min-height: 100vh; box-sizing: border-box;' if wide else 'width: 390px; height: 844px; box-sizing: border-box; position: relative; overflow: hidden;')
    scroll = '' if wide else 'class="scroll" '
    flex = 'flex: 1 1 auto' if wide else 'flex: 1 1 0; min-height: 0; overflow-y: auto'
    return f"""<div style="{root} background: {{{{bg}}}}; color: {{{{ink}}}}; {FONT}; display: flex; flex-direction: column; transition: background-color .4s, color .4s">
  <div style="padding: {pad}; display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid {{{{ink}}}}">
    <a href="{'TodayWide' if wide else 'Today'}.dc.html" style="display: inline-flex; align-items: center; gap: 6px; padding: 6px 0; font-size: 16px">{BACK}Back to Today</a>
    <span style="{M}">autodo · Your profile</span>
  </div>
  <main {scroll}style="{flex}; box-sizing: border-box; padding: {body}">
    <div class="{{{{viewCls}}}}" style="max-width: 760px; {'margin: 0 auto; ' if wide else ''}display: flex; flex-direction: column; gap: 18px">
      <h1 style="margin: 0; font-weight: 600; font-size: {size}px; line-height: 1.05; letter-spacing: -0.02em">Your profile</h1>
      {rowsview(16)}
    </div>
  </main>
  {sheet(wide)}
</div>"""
pjs = officejs.replace("'__START__'", "'me'").replace("__REC__", "Receipt.dc.html").replace("__SET__", "Settings.dc.html").replace("__PROFILE__", "Profile.dc.html").replace("LogInWide.dc.html", "LogIn.dc.html")
pjsw = officejs.replace("'__START__'", "'me'").replace("__REC__", "ReceiptWide.dc.html").replace("__SET__", "SettingsWide.dc.html").replace("__PROFILE__", "ProfileWide.dc.html")
ME = [("Your profile", {}), ("Change your name", {"sheet": "name"}), ("Your picture", {"sheet": "pic"}), ("Change your password", {"sheet": "pw"}), ("Add a phone", {"sheet": "phone"})]
board("Profile", "Your profile", "Your profile", profile_page(False), 390, 844, pjs, OPROPS, ME)
board("ProfileWide", "Your profile, wide", "Your profile", profile_page(True), 1280, 860, pjsw, OPROPS, ME)

# ---------------------------------------------------------------- settings: every setting, as the table and as text
setjs=open("settings.js").read()
PILL="border: 2px solid {{ink}}; border-radius: 999px; padding: 3px 11px; min-height: 34px; font-size: 15px; font-weight: 500; white-space: nowrap; transition: background-color .2s, color .2s"
def control(v, px=16):
    return f"""<sc-if value="{{{{{v}.isField}}}}" hint-placeholder-val="{{{{false}}}}">
                <input type="text" inputMode="{{{{{v}.mode}}}}" aria-label="{{{{{v}.label}}}}" value="{{{{{v}.raw}}}}" onChange="{{{{{v}.type}}}}" onBlur="{{{{{v}.blur}}}}" style="width: {{{{{v}.width}}}}; box-sizing: border-box; border: 0; border-bottom: 2px dashed {{{{{v}.line}}}}; border-radius: 6px 6px 0 0; background: {{{{soft}}}}; color: {{{{{v}.line}}}}; font: inherit; font-size: {px}px; font-weight: 600; padding: 3px 8px; min-height: 34px; text-align: center">
              </sc-if>
              <sc-if value="{{{{{v}.isChoice}}}}" hint-placeholder-val="{{{{false}}}}">
                <span role="group" aria-label="{{{{{v}.label}}}}" style="display: inline-flex; gap: 4px; flex-wrap: wrap">
                  <sc-for list="{{{{{v}.opts}}}}" as="o" hint-placeholder-count="2">
                    <button class="h-pill" onClick="{{{{o.pick}}}}" aria-pressed="{{{{o.on}}}}" style="background: {{{{o.bg}}}}; color: {{{{o.fg}}}}; {H(PILL)}">{{{{o.label}}}}</button>
                  </sc-for>
                </span>
              </sc-if>
              <sc-if value="{{{{{v}.isBool}}}}" hint-placeholder-val="{{{{false}}}}">
                <button role="switch" aria-checked="{{{{{v}.on}}}}" aria-label="{{{{{v}.label}}}}" onClick="{{{{{v}.toggle}}}}" style="background: {{{{{v}.boolBg}}}}; color: {{{{{v}.boolFg}}}}; {H(PILL)}; min-width: 52px">{{{{{v}.boolText}}}}</button>
              </sc-if>"""
def allview(px):
    return f"""<div style="display: flex; flex-direction: column; gap: 14px">
      <div style="display: flex; align-items: center; gap: 10px; background: {{{{bg}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 0 6px 0 12px; min-height: 48px; box-sizing: border-box">
        {SEARCH}
        <input type="text" aria-label="Find a setting" value="{{{{q}}}}" onChange="{{{{typeQ}}}}" placeholder="Find a setting" style="border: 0; outline: 0; background: transparent; font: inherit; font-size: 17px; color: inherit; flex-grow: 1; min-width: 0">
        <sc-if value="{{{{hasQ}}}}" hint-placeholder-val="{{{{false}}}}">
          <button onClick="{{{{clearQ}}}}" aria-label="Clear" style="background: transparent; color: {{{{ink}}}}; border: 0; width: 40px; height: 40px; display: flex; align-items: center; justify-content: center">{X}</button>
        </sc-if>
      </div>
      <div style="display: flex; align-items: center; justify-content: space-between; gap: 8px 14px; flex-wrap: wrap">
        <span style="font-size: 15px; opacity: .8">{{{{countLine}}}}</span>
        <span style="display: flex; gap: 6px; flex-wrap: wrap">
          <button onClick="{{{{toggleChanged}}}}" aria-pressed="{{{{changedOnly}}}}" style="background: {{{{chBg}}}}; color: {{{{chFg}}}}; {H(PILL)}">{{{{changedLabel}}}}</button>
          <button onClick="{{{{goText}}}}" style="background: transparent; color: {{{{ink}}}}; {H(PILL)}">Edit as text</button>
        </span>
      </div>
      <sc-if value="{{{{noRows}}}}" hint-placeholder-val="{{{{false}}}}">
        <p class="a-in" style="margin: 0; font-size: {px}px; line-height: 1.42">{{{{noRowsLine}}}}</p>
      </sc-if>
      <sc-for list="{{{{tgroups}}}}" as="g" hint-placeholder-count="4">
        <div style="display: flex; flex-direction: column; margin-top: 8px">
          <div style="{M}; padding-bottom: 6px; border-bottom: 2px solid {{{{ink}}}}">{{{{g.name}}}}</div>
          <sc-for list="{{{{g.rows}}}}" as="r" hint-placeholder-count="3">
            <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px 20px; flex-wrap: wrap; padding: 12px 0; border-bottom: 1px solid {{{{ink}}}}">
              <div style="flex: 1 1 230px; min-width: 0; display: flex; flex-direction: column; gap: 2px">
                <div style="font-size: {px}px; font-weight: 500; line-height: 1.3">{{{{r.label}}}}</div>
                <div style="font-size: 14px; line-height: 1.35; opacity: .8">{{{{r.help}}}}</div>
                <div style="font-family: 'DM Mono', monospace; font-size: 11px; opacity: .6">{{{{r.key}}}}</div>
                <sc-if value="{{{{r.hasBad}}}}" hint-placeholder-val="{{{{false}}}}">
                  <div class="a-in" role="alert" style="font-size: 14px; line-height: 1.35; color: {{{{stamp}}}}">{{{{r.bad}}}}</div>
                </sc-if>
              </div>
              <div style="display: flex; align-items: center; gap: 6px; flex-wrap: wrap">
              {control("r")}
                <sc-if value="{{{{r.changed}}}}" hint-placeholder-val="{{{{false}}}}">
                  <button onClick="{{{{r.reset}}}}" title="{{{{r.was}}}}" class="a-in" style="background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 4px; padding: 2px 6px; {M}; font-size: 11px">Changed · reset</button>
                </sc-if>
              </div>
            </div>
          </sc-for>
        </div>
      </sc-for>
      <p style="margin: 6px 0 0; font-size: 14px; line-height: 1.42; opacity: .8">Passwords and keys are not here. They have their own screens under Connections.</p>
    </div>"""
MONO="font-family: 'DM Mono', monospace; font-size: 13px; line-height: 22px; font-variant-ligatures: none"
def textview(px):
    return f"""<div style="display: flex; flex-direction: column; gap: 14px">
      <button onClick="{{{{goTable}}}}" style="align-self: flex-start; background: transparent; color: {{{{ink}}}}; border: 0; padding: 6px 4px; min-height: 40px; font-size: 16px; display: flex; align-items: center; gap: 6px">{BACK}The table</button>
      <p style="margin: 0; font-size: {px}px; line-height: 1.42">The same settings as text. I check every line while you type, and nothing changes until you save.</p>
      <div style="display: flex; border: 2px solid {{{{ink}}}}; border-radius: 12px; overflow: hidden; background: {{{{bg}}}}">
        <div aria-hidden="true" style="flex: none; padding: 12px 8px 12px 10px; text-align: right; {MONO}; border-right: 1px solid {{{{ink}}}}; user-select: none">
          <sc-for list="{{{{gutter}}}}" as="n" hint-placeholder-count="30"><div style="color: {{{{n.color}}}}; font-weight: {{{{n.weight}}}}; opacity: {{{{n.op}}}}">{{{{n.n}}}}</div></sc-for>
        </div>
        <textarea aria-label="Settings as text" spellCheck="{{{{false}}}}" wrap="off" rows="{{{{rowsN}}}}" value="{{{{text}}}}" onChange="{{{{typeText}}}}" style="flex: 1 1 0; min-width: 0; border: 0; outline: 0; resize: none; background: transparent; color: {{{{ink}}}}; {MONO}; padding: 12px; white-space: pre; overflow-x: auto; overflow-y: hidden"></textarea>
      </div>
      <sc-if value="{{{{hasErrors}}}}" hint-placeholder-val="{{{{false}}}}">
        <div class="a-in" role="alert" style="display: flex; flex-direction: column; gap: 8px; border: 2px solid {{{{stamp}}}}; border-radius: 12px; padding: 12px 14px; color: {{{{stamp}}}}">
          <div style="font-size: 16px; font-weight: 600">{{{{errorHead}}}}</div>
          <sc-for list="{{{{errors}}}}" as="e" hint-placeholder-count="1">
            <div style="display: flex; flex-direction: column; gap: 1px">
              <div style="font-family: 'DM Mono', monospace; font-size: 12px"><b>{{{{e.where}}}}</b> · {{{{e.line}}}}</div>
              <div style="font-size: 15px; line-height: 1.35">{{{{e.why}}}}</div>
            </div>
          </sc-for>
        </div>
      </sc-if>
      <sc-if value="{{{{isClean}}}}" hint-placeholder-val="{{{{true}}}}">
        <p style="margin: 0; font-size: 15px; line-height: 1.42; opacity: .8">This is what is set now.</p>
      </sc-if>
      <sc-if value="{{{{isReady}}}}" hint-placeholder-val="{{{{false}}}}">
        <p class="a-in" style="margin: 0; font-size: 15px; line-height: 1.42">{{{{readyLine}}}}</p>
      </sc-if>
      <div style="display: flex; align-items: center; gap: 10px 14px; flex-wrap: wrap">
        <button onClick="{{{{save}}}}" aria-disabled="{{{{cantSave}}}}" style="background: {{{{saveBg}}}}; color: {{{{saveFg}}}}; border: {{{{saveBorder}}}}; opacity: {{{{saveOp}}}}; border-radius: 12px; padding: 10px 20px; min-height: 44px; font-weight: 600; font-size: 15px">Save</button>
        <sc-if value="{{{{edited}}}}" hint-placeholder-val="{{{{false}}}}">
          <button onClick="{{{{discard}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; font-size: 15px; text-decoration: underline">Throw away my edits</button>
        </sc-if>
        <sc-if value="{{{{saved}}}}" hint-placeholder-val="{{{{false}}}}">
          <span class="a-thump" style="{H(STAMP)}">Saved</span>
        </sc-if>
      </div>
    </div>"""
def setbody(px, title):
    return f"""<div style="display: flex; flex-direction: column; gap: 16px">
        <h1 style="margin: 0; font-weight: 600; font-size: {title}px; line-height: 1.05; letter-spacing: -0.02em">Settings</h1>
        <p style="margin: 0; font-size: 16px; line-height: 1.42; opacity: .8">Every setting, raw. Most have a friendlier place too: your look in Your profile, the language in Regional settings, AI costs in Connections.</p>
        <div class="{{{{viewCls}}}}">
          <sc-if value="{{{{isAll}}}}" hint-placeholder-val="{{{{true}}}}">{allview(px)}</sc-if>
          <sc-if value="{{{{isText}}}}" hint-placeholder-val="{{{{false}}}}">{textview(px)}</sc-if>
        </div>
      </div>"""
sphone=f"""<div style="width: 390px; height: 844px; box-sizing: border-box; background: {{{{bg}}}}; color: {{{{ink}}}}; {FONT}; display: flex; flex-direction: column; position: relative; overflow: hidden; transition: background-color .4s, color .4s">
  <div style="padding: 14px 20px 12px; display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid {{{{ink}}}}">
    <a href="Today.dc.html" style="display: inline-flex; align-items: center; gap: 6px; padding: 8px 0; font-size: 16px">{BACK}Back to Today</a>
    <span style="{M}">autodo · Back office</span>
  </div>
  <div class="scroll" style="flex: 1 1 0; min-height: 0; overflow-y: auto; padding: 12px 20px 32px">
    <a href="BackOffice.dc.html" style="display: inline-flex; align-items: center; gap: 6px; padding: 6px 4px; min-height: 40px; box-sizing: border-box; font-size: 16px; text-decoration: none; margin-bottom: 10px">{BACK}Back office</a>
    {setbody(16,30)}
  </div>
</div>"""
SECS=["What I may do","What I know","Connections","Areas","Regional settings","Privacy","This installation","Logbook"]
swide=f"""<div style="min-height: 100vh; box-sizing: border-box; background: {{{{bg}}}}; color: {{{{ink}}}}; {FONT}; display: flex; flex-direction: column; transition: background-color .4s, color .4s">
  <div style="padding: 14px 32px; display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid {{{{ink}}}}">
    <a href="TodayWide.dc.html" style="display: inline-flex; align-items: center; gap: 6px; padding: 6px 0; font-size: 16px">{BACK}Back to Today</a>
    <span style="{M}">autodo · Back office</span>
  </div>
  <div style="flex: 1 1 auto; display: flex; flex-wrap: wrap">
    <nav aria-label="Back office" style="flex: 1 1 250px; max-width: 320px; box-sizing: border-box; padding: 22px 16px 22px 32px; display: flex; flex-direction: column; gap: 2px">
      {"".join(f'<a href="BackOfficeWide.dc.html" style="text-decoration: none; border-radius: 10px; padding: 9px 12px; min-height: 40px; box-sizing: border-box; font-size: 16px; font-weight: 500">{n}</a>' for n in SECS)}
      <span aria-current="page" style="background: {{{{ink}}}}; color: {{{{bg}}}}; border-radius: 10px; padding: 9px 12px; min-height: 40px; box-sizing: border-box; font-size: 16px; font-weight: 500">Settings</span>
    </nav>
    <main style="flex: 999 1 520px; min-width: 0; box-sizing: border-box; padding: 26px 40px 56px 24px">
      <div style="max-width: 760px">
        {setbody(16,34)}
      </div>
    </main>
  </div>
</div>"""
SETTINGS = [("All settings", {}), ("As text", {"view": "text"})]
board("Settings", "Settings", "Settings", sphone, 390, 844, setjs, RPROPS, SETTINGS)
board("SettingsWide", "Settings, wide", "Settings", swide, 1280, 860, setjs, RPROPS, SETTINGS)

# ---------------------------------------------------------------- first run: one question per screen
runjs=open("firstrun.js").read()
OPT="display: flex; flex-direction: column; gap: 3px; width: 100%; text-align: left; border: 2px solid {{ink}}; border-radius: 16px; padding: 13px 16px; transition: background-color .2s, color .2s"
def runbody(big, px, today):
    Q=f"margin: 0; font-weight: 600; font-size: {big}px; line-height: 1.05; letter-spacing: -0.02em"
    P=f"margin: 0; font-size: {px}px; line-height: 1.42"
    nav=f"""<div style="display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-top: 8px">
          <button onClick="{{{{back}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; min-height: 44px; font-size: 16px; display: flex; align-items: center; gap: 6px">{BACK}Back</button>
          <button onClick="{{{{next}}}}" aria-disabled="{{{{cantNext}}}}" style="background: {{{{ink}}}}; color: {{{{sheet}}}}; border: 0; border-radius: 12px; padding: 12px 18px; min-height: 48px; font-weight: 600; font-size: 16px; display: flex; align-items: center; gap: 8px; opacity: {{{{nextOp}}}}; transition: opacity .2s">Next{ARROW}</button>
        </div>"""
    def pills(lst):
        return f"""<div style="display: flex; gap: 6px; flex-wrap: wrap">
            <sc-for list="{{{{{lst}}}}}" as="o" hint-placeholder-count="3">
              <button class="h-pill" onClick="{{{{o.pick}}}}" aria-pressed="{{{{o.on}}}}" style="background: {{{{o.bg}}}}; color: {{{{o.fg}}}}; border: 2px solid {{{{ink}}}}; border-radius: 999px; padding: 7px 15px; min-height: 42px; font-size: 16px; font-weight: 500; transition: background-color .2s, color .2s">{{{{o.label}}}}</button>
            </sc-for>
          </div>"""
    def cards(lst, tag=False):
        t = f"""<sc-if value="{{{{o.hasTag}}}}" hint-placeholder-val="{{{{false}}}}"><span style="background: {{{{hl}}}}; color: {{{{hlText}}}}; border-radius: 4px; padding: 1px 6px; {M}; font-size: 11px">{{{{o.tag}}}}</span></sc-if>""" if tag else ""
        return f"""<div style="display: flex; flex-direction: column; gap: 8px">
            <sc-for list="{{{{{lst}}}}}" as="o" hint-placeholder-count="3">
              <button class="h-pill" onClick="{{{{o.pick}}}}" aria-pressed="{{{{o.on}}}}" style="background: {{{{o.bg}}}}; color: {{{{o.fg}}}}; {OPT}">
                <span style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 18px; font-weight: 600">{{{{o.title}}}}{t}</span>
                <span style="font-size: 15px; line-height: 1.38">{{{{o.line}}}}</span>
                <sc-if value="{{{{o.hasFacts}}}}" hint-placeholder-val="{{{{false}}}}">
                  <span style="display: flex; flex-direction: column; gap: 2px; margin-top: 6px; padding-top: 8px; border-top: 1px solid currentColor; font-size: 14px; line-height: 1.35">
                    <span><span style="opacity: .75">Can you open them yourself?</span> <b>{{{{o.open}}}}</b></span>
                    <span><span style="opacity: .75">If this computer breaks?</span> <b>{{{{o.broken}}}}</b></span>
                  </span>
                </sc-if>
              </button>
            </sc-for>
          </div>"""
    return f"""<div class="{{{{viewCls}}}}" style="display: flex; flex-direction: column; gap: 18px">
      <sc-if value="{{{{isQuestion}}}}" hint-placeholder-val="{{{{false}}}}">
        <div style="{M}">{{{{stepLine}}}}</div>
      </sc-if>
      <sc-if value="{{{{isS0}}}}" hint-placeholder-val="{{{{true}}}}">
        <div style="display: flex; flex-direction: column; gap: 18px">
          <h1 style="{Q}; font-size: {big+10}px">Hello. I am <span style="background: {{{{hl}}}}; color: {{{{hlText}}}}; border-radius: 10px; padding: 0 8px">autodo</span>.</h1>
          <p style="{P}; font-size: {px+3}px">I read your mail, your papers and your bank statements, and each morning I tell you what needs you. The rest I put away where you can find it.</p>
          <p style="{P}">I can look, file and remind. I cannot pay, and I do not send anything without you.</p>
          <p style="{P}">Five questions, about two minutes. You can change every answer later.</p>
          <button onClick="{{{{start}}}}" style="align-self: flex-start; background: {{{{ink}}}}; color: {{{{sheet}}}}; border: 0; border-radius: 12px; padding: 14px 22px; min-height: 52px; font-weight: 600; font-size: 18px; display: flex; align-items: center; gap: 10px">Start{ARROW}</button>
        </div>
      </sc-if>
      <sc-if value="{{{{isS1}}}}" hint-placeholder-val="{{{{false}}}}">
        <div style="display: flex; flex-direction: column; gap: 16px">
          <h1 style="{Q}">What shall I call you?</h1>
          <input type="text" aria-label="Your name" autoFocus="{{{{true}}}}" value="{{{{name}}}}" onChange="{{{{typeName}}}}" onKeyDown="{{{{nameKey}}}}" placeholder="Your first name" style="box-sizing: border-box; width: 100%; max-width: 360px; border: 2px solid {{{{ink}}}}; border-radius: 16px; background: {{{{sheet}}}}; color: {{{{ink}}}}; font: inherit; font-size: 24px; font-weight: 600; padding: 10px 16px; min-height: 58px; outline-offset: 2px">
          <sc-if value="{{{{hello}}}}" hint-placeholder-val="{{{{false}}}}"><p class="a-in" style="{P}">{{{{hello}}}}</p></sc-if>
          {nav}
        </div>
      </sc-if>
      <sc-if value="{{{{isS2}}}}" hint-placeholder-val="{{{{false}}}}">
        <div style="display: flex; flex-direction: column; gap: 16px">
          <h1 style="{Q}">Which mail shall I read?</h1>
          <p style="{P}">Most of what needs you arrives by mail, so this is where I start. I read and file. I never send.</p>
          {pills("providers")}
          <sc-if value="{{{{mailNone}}}}" hint-placeholder-val="{{{{true}}}}">
            <div style="display: flex; flex-direction: column; gap: 10px; align-items: flex-start">
              <button onClick="{{{{signIn}}}}" style="background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 12px; padding: 12px 20px; min-height: 48px; font-weight: 600; font-size: 16px">{{{{signInLabel}}}}</button>
              <p style="{P}; font-size: 15px">You sign in there yourself. I never see your password.</p>
            </div>
          </sc-if>
          <sc-if value="{{{{mailConnecting}}}}" hint-placeholder-val="{{{{false}}}}">
            <p class="a-blink" style="{P}">{{{{waitLine}}}}</p>
          </sc-if>
          <sc-if value="{{{{mailDone}}}}" hint-placeholder-val="{{{{false}}}}">
            <div class="a-in" style="display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; background: {{{{sheet}}}}; border-radius: 16px; padding: 14px 16px">
              <div style="display: flex; flex-direction: column; gap: 2px">
                <div style="font-size: 18px; font-weight: 600">alex@example.com</div>
                <div style="font-size: 15px">I can read and file. I cannot send. <button onClick="{{{{disconnect}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 4px 0; font-size: 15px; text-decoration: underline">Take it off</button></div>
              </div>
              <span class="a-thump" style="{H(STAMP)}">Connected</span>
            </div>
          </sc-if>
          <div style="display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-top: 8px">
            <button onClick="{{{{back}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; min-height: 44px; font-size: 16px; display: flex; align-items: center; gap: 6px">{BACK}Back</button>
            <sc-if value="{{{{mailDone}}}}" hint-placeholder-val="{{{{false}}}}">
              <button onClick="{{{{next}}}}" style="background: {{{{ink}}}}; color: {{{{sheet}}}}; border: 0; border-radius: 12px; padding: 12px 18px; min-height: 48px; font-weight: 600; font-size: 16px; display: flex; align-items: center; gap: 8px">Next{ARROW}</button>
            </sc-if>
            <sc-if value="{{{{mailNone}}}}" hint-placeholder-val="{{{{true}}}}">
              <button onClick="{{{{later}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 4px; min-height: 44px; font-size: 16px; text-decoration: underline">Not now</button>
            </sc-if>
          </div>
        </div>
      </sc-if>
      <sc-if value="{{{{isS3}}}}" hint-placeholder-val="{{{{false}}}}">
        <div style="display: flex; flex-direction: column; gap: 16px">
          <h1 style="{Q}">Where shall I keep a backup?</h1>
          <p style="{P}">I keep a fresh copy of everything in cloud storage of yours, locked so that only autodo can read it. If this computer breaks, nothing is lost.</p>
          {pills("drives")}
          <sc-if value="{{{{bkNone}}}}" hint-placeholder-val="{{{{true}}}}">
            <div style="display: flex; flex-direction: column; gap: 10px; align-items: flex-start">
              <button onClick="{{{{bkSignIn}}}}" style="background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 12px; padding: 12px 20px; min-height: 48px; font-weight: 600; font-size: 16px">{{{{bkLabel}}}}</button>
              <p style="{P}; font-size: 15px">You sign in there yourself. I only use a folder of my own there.</p>
            </div>
          </sc-if>
          <sc-if value="{{{{bkConnecting}}}}" hint-placeholder-val="{{{{false}}}}">
            <p class="a-blink" style="{P}">{{{{bkWait}}}}</p>
          </sc-if>
          <sc-if value="{{{{bkDone}}}}" hint-placeholder-val="{{{{false}}}}">
            <div class="a-in" style="display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; background: {{{{sheet}}}}; border-radius: 16px; padding: 14px 16px">
              <div style="display: flex; flex-direction: column; gap: 2px">
                <div style="font-size: 18px; font-weight: 600">{{{{bkTitle}}}}</div>
                <div style="font-size: 15px">A backup whenever something changed. <button onClick="{{{{bkOff}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 4px 0; font-size: 15px; text-decoration: underline">Take it off</button></div>
              </div>
              <span class="a-thump" style="{H(STAMP)}">Connected</span>
            </div>
          </sc-if>
          <div style="display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-top: 8px">
            <button onClick="{{{{back}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; min-height: 44px; font-size: 16px; display: flex; align-items: center; gap: 6px">{BACK}Back</button>
            <sc-if value="{{{{bkDone}}}}" hint-placeholder-val="{{{{false}}}}">
              <button onClick="{{{{next}}}}" style="background: {{{{ink}}}}; color: {{{{sheet}}}}; border: 0; border-radius: 12px; padding: 12px 18px; min-height: 48px; font-weight: 600; font-size: 16px; display: flex; align-items: center; gap: 8px">Next{ARROW}</button>
            </sc-if>
            <sc-if value="{{{{bkNone}}}}" hint-placeholder-val="{{{{true}}}}">
              <button onClick="{{{{bkLater}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 4px; min-height: 44px; font-size: 16px; text-decoration: underline">Not now</button>
            </sc-if>
          </div>
        </div>
      </sc-if>
      <sc-if value="{{{{isS4}}}}" hint-placeholder-val="{{{{false}}}}">
        <div style="display: flex; flex-direction: column; gap: 16px">
          <h1 style="{Q}">Where shall I keep your papers?</h1>
          <p style="{P}">Bills, letters, contracts: everything I file goes in one place.</p>
          {cards("stores")}
          <sc-if value="{{{{isHere}}}}" hint-placeholder-val="{{{{false}}}}">
            <label class="a-in" style="display: flex; flex-direction: column; gap: 6px; {P}">Which folder?
              <input type="text" value="{{{{folder}}}}" onChange="{{{{typeFolder}}}}" spellCheck="{{{{false}}}}" style="box-sizing: border-box; width: 100%; border: 2px solid {{{{ink}}}}; border-radius: 12px; background: {{{{sheet}}}}; color: {{{{ink}}}}; font-family: 'DM Mono', monospace; font-size: 15px; padding: 10px 14px; min-height: 48px">
            </label>
          </sc-if>
          {nav}
        </div>
      </sc-if>
      <sc-if value="{{{{isS5}}}}" hint-placeholder-val="{{{{false}}}}">
        <div style="display: flex; flex-direction: column; gap: 16px">
          <h1 style="{Q}">How much shall I do on my own?</h1>
          <p style="{P}">Whatever you pick, you can put back what I did, and for what cannot be undone I always ask first.</p>
          {cards("trusts", True)}
          {nav}
        </div>
      </sc-if>
      <sc-if value="{{{{isS6}}}}" hint-placeholder-val="{{{{false}}}}">
        <div style="display: flex; flex-direction: column; gap: 16px">
          <div style="{M}">Your first report</div>
          <div style="display: flex; flex-direction: column; gap: 6px; min-height: 96px">
            <sc-for list="{{{{reading}}}}" as="r" hint-placeholder-count="2"><p class="a-in" style="{P}">{{{{r.text}}}}</p></sc-for>
            <sc-if value="{{{{isReading}}}}" hint-placeholder-val="{{{{false}}}}"><p class="a-blink" style="{P}">…</p></sc-if>
          </div>
          <sc-if value="{{{{isReport}}}}" hint-placeholder-val="{{{{false}}}}">
            <div class="a-in" style="display: flex; flex-direction: column; gap: 16px">
              <h1 style="{Q}; font-size: {big+10}px"><span style="background: {{{{hl}}}}; color: {{{{hlText}}}}; border-radius: 10px; padding: 0 8px">{{{{word}}}}</span>{{{{who}}}}</h1>
              <p style="{P}; font-size: {px+3}px">{{{{reportLine}}}}</p>
              <div style="display: flex; align-items: center; gap: 10px 18px; flex-wrap: wrap">
                <a href="{today}" style="text-decoration: none; background: {{{{ink}}}}; color: {{{{sheet}}}}; border: 0; border-radius: 12px; padding: 14px 22px; min-height: 52px; box-sizing: border-box; font-weight: 600; font-size: 18px; display: flex; align-items: center; gap: 10px">Open Today{ARROW}</a>
                <sc-if value="{{{{noMail}}}}" hint-placeholder-val="{{{{false}}}}">
                  <button onClick="{{{{toMail}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; font-size: 16px; text-decoration: underline">Connect a mailbox first</button>
                </sc-if>
              </div>
              <button onClick="{{{{again}}}}" style="align-self: flex-start; background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; font-size: 14px; opacity: .7; text-decoration: underline">Prototype only: start over</button>
            </div>
          </sc-if>
        </div>
      </sc-if>
    </div>"""
rphone=f"""<div style="width: 390px; height: 844px; box-sizing: border-box; background: {{{{paper}}}}; color: {{{{ink}}}}; {FONT}; display: flex; flex-direction: column; position: relative; overflow: hidden; transition: background-color .4s, color .4s">
  <div style="padding: 18px 24px 0; display: flex; justify-content: space-between; align-items: center">
    <span style="font-weight: 600; font-size: 22px; letter-spacing: -0.02em">autodo</span>
    <span aria-hidden="true" style="display: flex; gap: 6px">
      <sc-for list="{{{{steps}}}}" as="x" hint-placeholder-count="5"><span style="width: 18px; height: 6px; border-radius: 3px; background: {{{{ink}}}}; opacity: {{{{x.op}}}}; transition: opacity .3s"></span></sc-for>
    </span>
  </div>
  <div class="scroll" style="flex: 1 1 0; min-height: 0; overflow-y: auto; padding: 44px 24px 32px">
    {runbody(34,17,"Today.dc.html")}
  </div>
</div>"""
rwide=f"""<div style="min-height: 100vh; box-sizing: border-box; background: {{{{paper}}}}; color: {{{{ink}}}}; {FONT}; display: flex; flex-wrap: wrap; transition: background-color .4s, color .4s">
  <div style="flex: 1 1 260px; max-width: 340px; box-sizing: border-box; background: #1F2DBA; color: #FFDDE4; padding: 36px 32px; display: flex; flex-direction: column; gap: 40px">
    <span style="font-weight: 600; font-size: 28px; letter-spacing: -0.02em">autodo</span>
    <ol style="list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 14px">
      <sc-for list="{{{{steps}}}}" as="x" hint-placeholder-count="5">
        <li style="display: flex; align-items: center; gap: 12px; font-size: 18px; font-weight: {{{{x.weight}}}}; opacity: {{{{x.op}}}}; transition: opacity .3s">
          <span style="width: 28px; height: 28px; border-radius: 999px; border: 2px solid #FFDDE4; display: flex; align-items: center; justify-content: center; font-family: 'DM Mono', monospace; font-size: 13px">{{{{x.mark}}}}</span>{{{{x.name}}}}
        </li>
      </sc-for>
    </ol>
  </div>
  <main style="flex: 999 1 520px; min-width: 0; box-sizing: border-box; padding: 96px 48px 56px; display: flex; justify-content: center">
    <div style="width: 100%; max-width: 560px">
      {runbody(44,18,"TodayWide.dc.html")}
    </div>
  </main>
</div>"""
RUN = [("Hello", {})] + [(f"Question {step}: {name}", {"step": step, "name": "Alex" if step > 1 else ""}) for step, name in
       [(1, "your name"), (2, "your mail"), (3, "a backup"), (4, "your papers"), (5, "how much I do")]] + [("The first report", {"step": 6, "name": "Alex", "read": 4})]
board("FirstRun", "First run", "First run", rphone, 390, 844, runjs, RPROPS, RUN)
board("FirstRunWide", "First run, wide", "First run", rwide, 1280, 860, runjs, RPROPS, RUN)


# ---------------------------------------------------------------- before the report: log in, a new password, setup, the certificate
entryjs = open("entry.js").read()
def entrybody(big, px):
    Q = f"margin: 0; font-weight: 600; font-size: {big}px; line-height: 1.05; letter-spacing: -0.02em"
    P = f"margin: 0; font-size: {px}px; line-height: 1.42"
    def field(label, value="", kind="text"):
        return f"""<label style="display: flex; flex-direction: column; gap: 6px"><span style="{M}">{label}</span><input type="{kind}" value="{value}" style="font: inherit; font-size: 17px; color: {{{{ink}}}}; background: {{{{sheet}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 10px 12px; min-height: 48px; box-sizing: border-box; width: 100%"></label>"""
    def go(label, click="next"):
        return f"""<button class="h-ink" onClick="{{{{{click}}}}}" style="align-self: flex-start; background: {{{{sheet}}}}; color: {{{{ink}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 12px 18px; min-height: 48px; font-weight: 600; font-size: 16px; display: flex; align-items: center; gap: 8px">{label}{ARROW}</button>"""
    refused = lambda text: f"""<sc-if value="{{{{refused}}}}" hint-placeholder-val="{{{{false}}}}"><p role="alert" style="{P}; color: {{{{stamp}}}}; font-weight: 600">{text}</p></sc-if>"""
    back = f"""<sc-if value="{{{{hasBack}}}}" hint-placeholder-val="{{{{false}}}}"><button onClick="{{{{back}}}}" style="align-self: flex-start; background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; min-height: 44px; font-size: 16px; display: flex; align-items: center; gap: 6px">{BACK}Back</button></sc-if>"""
    def quiet(label, click):
        return f"""<button onClick="{{{{{click}}}}}" style="background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 2px; min-height: 44px; font-size: 16px; text-decoration: underline">{label}</button>"""
    # The browser's own passkey sheet, drawn plainly: autodo does not style it.
    passkey_sheet = f"""<div role="dialog" aria-label="Choose a passkey" style="background: #FFFFFF; color: #1A1A1A; border-radius: 14px; box-shadow: 0 8px 30px rgba(0,0,0,.25); padding: 16px; font-family: system-ui, sans-serif; font-size: 15px; display: flex; flex-direction: column; gap: 12px; max-width: 360px">
            <div style="font-weight: 600">Sign in to {{{{host}}}} with a passkey</div>
            <a href="Today.dc.html" style="display: flex; align-items: center; gap: 12px; border: 1px solid #D0D0D0; border-radius: 10px; padding: 10px 12px; color: inherit; text-decoration: none"><span aria-hidden="true" style="width: 32px; height: 32px; border-radius: 999px; background: #E8E8E8; display: flex; align-items: center; justify-content: center">a</span><span style="display: flex; flex-direction: column"><b>alex</b><span style="color: #666; font-size: 13px">Passkey on this device</span></span></a>
            <button onClick="{{{{stopAsking}}}}" style="align-self: flex-end; background: transparent; border: 0; color: #1A57D6; font-size: 15px; padding: 6px 4px">Cancel</button>
          </div>"""
    passkey_why = f"""<p style="{P}">Add a passkey on this device. Next time your fingerprint, your face or the screen lock is enough: no name, no password. Your password stays as the backup.</p>"""
    def passkey_added(then):
        return f"""<sc-if value="{{{{added}}}}" hint-placeholder-val="{{{{false}}}}"><p role="status" style="{P}; font-weight: 600">Passkey added. You find it in the Back office, under Your profile.</p>{then}</sc-if>"""
    passkey_add = f"""<sc-if value="{{{{notAdded}}}}" hint-placeholder-val="{{{{true}}}}"><div style="display: flex; align-items: center; gap: 16px; flex-wrap: wrap">{go("Add a passkey", "add")}<a href="Today.dc.html" style="color: {{{{ink}}}}; font-size: 16px; padding: 8px 2px">Not now</a></div></sc-if>""" + passkey_added(f"""<a href="Today.dc.html" style="align-self: flex-start; background: {{{{ink}}}}; color: {{{{sheet}}}}; border: 0; border-radius: 12px; padding: 12px 18px; font-weight: 600; font-size: 16px; text-decoration: none; display: inline-flex; gap: 8px; align-items: center">Go on{ARROW}</a>""")
    choice = lambda key, title, line: f"""<button class="h-pill" onClick="{{{{{key}.pick}}}}" aria-pressed="{{{{{key}.on}}}}" style="background: {{{{{key}.bg}}}}; color: {{{{{key}.fg}}}}; {OPT}"><span style="font-size: 18px; font-weight: 600">{title}</span><span style="font-size: 15px; line-height: 1.38">{line}</span></button>"""
    return f"""<div style="display: flex; flex-direction: column; gap: 18px">
      <sc-if value="{{{{isLogin}}}}" hint-placeholder-val="{{{{true}}}}">
        <h1 style="{Q}">Log in</h1>
        <sc-if value="{{{{isPasskey}}}}" hint-placeholder-val="{{{{true}}}}">
          <p style="{P}">With the passkey on this device: your fingerprint, your face or the screen lock. Your name comes with it.</p>
          {go("Log in with a passkey", "ask")}
          <sc-if value="{{{{asking}}}}" hint-placeholder-val="{{{{false}}}}">{passkey_sheet}</sc-if>
          <div>{quiet("Use name and password", "usePassword")}</div>
        </sc-if>
        <sc-if value="{{{{isPassword}}}}" hint-placeholder-val="{{{{false}}}}">
          <sc-if value="{{{{byIp}}}}" hint-placeholder-val="{{{{false}}}}"><p style="{P}">A passkey needs this computer's name in the address, not a number like {{{{host}}}}. Add a name under Settings, Names on the certificate, and open me by that name.</p></sc-if>
          <sc-if value="{{{{byOther}}}}" hint-placeholder-val="{{{{false}}}}"><p style="{P}">Your passkeys are for another address. Log in with your password here, and I will offer to add a passkey for {{{{host}}}}.</p></sc-if>
          {field("Login name", "alex")}{field("Password", "", "password")}
          {refused("That name and password do not match.")}
          <div style="display: flex; align-items: center; gap: 16px; flex-wrap: wrap">{go("Log in", "refuse")}{quiet("Forgot your password?", "forgot")}</div>
          <sc-if value="{{{{notIp}}}}" hint-placeholder-val="{{{{true}}}}"><div>{quiet("Use a passkey", "usePasskey")}</div></sc-if>
        </sc-if>
      </sc-if>
      <sc-if value="{{{{isOffer}}}}" hint-placeholder-val="{{{{false}}}}">
        <h1 style="{Q}">Log in faster next time?</h1>
        {passkey_why}
        {passkey_add}
      </sc-if>
      <sc-if value="{{{{isRecovery}}}}" hint-placeholder-val="{{{{false}}}}">
        <h1 style="{Q}">A new password</h1>
        <p style="{P}">With the recovery key from your sheet you can set a new password.</p>
        {field("Recovery key")}{field("Login name", "alex")}{field("Password", "", "password")}{field("The password again", "", "password")}
        <div style="display: flex; align-items: center; gap: 16px; flex-wrap: wrap">{go("Set the new password", "toLogin")}</div>
      </sc-if>
      <sc-if value="{{{{isSetup}}}}" hint-placeholder-val="{{{{false}}}}">
        <div style="{M}">{{{{stepLine}}}}</div>
        <sc-if value="{{{{isToken}}}}" hint-placeholder-val="{{{{true}}}}">
          <h1 style="{Q}">First, the setup code</h1>
          <p style="{P}">autodo printed a setup code in its log when it started. Paste it here, so I know this is your computer.</p>
          {field("Setup code")}{refused("That is not the setup code. Look in the log again.")}{go("Go on")}
        </sc-if>
        <sc-if value="{{{{isStart}}}}" hint-placeholder-val="{{{{false}}}}">
          <h1 style="{Q}">Is this your first autodo?</h1>
          <div style="display: flex; flex-direction: column; gap: 8px">{choice("fresh", "Start fresh", "A new, empty autodo on this computer.")}{choice("existing", "Use your existing data", "From the backup of another autodo, in your online storage.")}</div>
          {back}{go("Go on")}
        </sc-if>
        <sc-if value="{{{{isMachine}}}}" hint-placeholder-val="{{{{false}}}}">
          <h1 style="{Q}">Name this computer</h1>
          {field("Name of this computer", "autodo-home")}{field("Language", "English")}{back}{go("Go on")}
        </sc-if>
        <sc-if value="{{{{isUser}}}}" hint-placeholder-val="{{{{false}}}}">
          <h1 style="{Q}">Your login</h1>
          {field("Login name", "alex")}{field("Password", "", "password")}{field("The password again", "", "password")}{back}{go("Go on")}
        </sc-if>
        <sc-if value="{{{{isPasskeyStep}}}}" hint-placeholder-val="{{{{false}}}}">
          <h1 style="{Q}">Add a passkey?</h1>
          {passkey_why}
          <sc-if value="{{{{notAdded}}}}" hint-placeholder-val="{{{{true}}}}"><div style="display: flex; align-items: center; gap: 16px; flex-wrap: wrap">{go("Add a passkey", "add")}<a href="FirstRun.dc.html" style="color: {{{{ink}}}}; font-size: 16px; padding: 8px 2px">Not now</a></div></sc-if>
          {passkey_added(f"""<a href="FirstRun.dc.html" style="align-self: flex-start; background: {{{{ink}}}}; color: {{{{sheet}}}}; border: 0; border-radius: 12px; padding: 12px 18px; font-weight: 600; font-size: 16px; text-decoration: none; display: inline-flex; gap: 8px; align-items: center">Go on{ARROW}</a>""")}
        </sc-if>
        <sc-if value="{{{{isSheet}}}}" hint-placeholder-val="{{{{false}}}}">
          <h1 style="{Q}">Your recovery sheet</h1>
          <p style="{P}">If you forget your password, this sheet is the only way back in. Print it or write it down, and keep it somewhere safe. I do not keep it.</p>
          <div style="display: flex; flex-wrap: wrap; gap: 8px; background: {{{{sheet}}}}; border-radius: 16px; padding: 14px 16px; font-family: 'DM Mono', monospace; font-size: 20px; letter-spacing: .08em">
            <sc-for list="{{{{groups}}}}" as="x" hint-placeholder-count="6"><span>{{{{x.g}}}}</span></sc-for>
          </div>
          {field("Type the last group, to show you have it")}{back}{go("I have it")}
        </sc-if>
      </sc-if>
      <sc-if value="{{{{isTls}}}}" hint-placeholder-val="{{{{false}}}}">
        <h1 style="{Q}">Security certificate</h1>
        <p style="{P}">To open me from another device without a browser warning, install this computer's certificate on that device once. It proves the connection really goes to this computer.</p>
        <p style="{P}">Before you install it, check that this fingerprint matches the one in the container log:</p>
        <p style="margin: 0; font-family: 'DM Mono', monospace; font-size: 15px; line-height: 1.5; overflow-wrap: anywhere">SHA-256<br>61:CE:7A:22:79:01:7B:AF:6A:17:50:B5:88:68:11:D1:CF:53:F5:E7:D7:BD:43:5A:85:97:8C:9E:68:91:FD:D7</p>
        <p style="{P}">Download: <a href="#">autodo-ca.pem</a> (Windows, macOS, Linux) or <a href="#">autodo-ca.crt</a> (Android, iOS).</p>
        <h2 style="margin: 8px 0 0; font-size: 22px; font-weight: 600">Windows</h2>
        <ol style="{P}; padding-left: 22px"><li>Open the downloaded autodo-ca.pem and choose <i>Install Certificate…</i></li><li>Choose <i>Current User</i>, then <i>Place all certificates in the following store</i>, and pick <i>Trusted Root Certification Authorities</i>.</li><li>Confirm the security warning after checking the fingerprint, then restart the browser.</li></ol>
        <h2 style="margin: 8px 0 0; font-size: 22px; font-weight: 600">macOS, Linux, Android, iOS</h2>
        <p style="{P}">The same steps for each system follow, one heading each.</p>
      </sc-if>
    </div>"""
ewide = f"""<div style="min-height: 100vh; box-sizing: border-box; background: {{{{paper}}}}; color: {{{{ink}}}}; {FONT}; display: flex">
  <div style="flex: 0 0 260px; box-sizing: border-box; background: #1F2DBA; color: #FFDDE4; padding: 36px 32px"><span style="font-weight: 600; font-size: 28px; letter-spacing: -0.02em">autodo</span></div>
  <main style="flex: 1 1 0; min-width: 0; box-sizing: border-box; padding: 96px 48px 56px; display: flex; justify-content: center"><div style="width: 100%; max-width: 560px">{entrybody(44, 18)}</div></main>
</div>"""
ephone = f"""<div style="width: 390px; height: 844px; box-sizing: border-box; background: {{{{paper}}}}; color: {{{{ink}}}}; {FONT}; display: flex; flex-direction: column; overflow: hidden">
  <div style="padding: 18px 24px 0"><span style="font-weight: 600; font-size: 22px; letter-spacing: -0.02em">autodo</span></div>
  <div class="scroll" style="flex: 1 1 0; min-height: 0; overflow-y: auto; padding: 44px 24px 32px">{entrybody(34, 17)}</div>
</div>"""
LOGIN = [("Log in", {}), ("Choosing a passkey", {"asking": True}), ("Name and password", {"mode": "password"}),
         ("Refused", {"mode": "password", "refused": True}), ("Opened by IP address", {"ip": True}), ("Opened at another address", {"other": True}),
         ("Faster next time", {"screen": "offer"})]
SETUP = [(name, {"screen": "setup", "step": step}) for step, name in
         [("token", "The setup code"), ("start", "Start fresh or not"), ("machine", "Name this computer"), ("user", "Your login"), ("sheet", "Your recovery sheet"), ("passkey", "A passkey")]]
board("LogIn", "Log in", "Before the report", ephone, 390, 844, entryjs, RPROPS, LOGIN)
board("LogInWide", "Log in, wide", "Before the report", ewide, 1280, 860, entryjs, RPROPS, LOGIN)
board("RecoveryWide", "A new password", "Before the report", ewide, 1280, 860, entryjs, RPROPS, [("A new password", {"screen": "recovery", "mode": "password"})])
board("Setup", "Setup", "Before the report", ephone, 390, 844, entryjs, RPROPS, SETUP)
board("SetupWide", "Setup, wide", "Before the report", ewide, 1280, 860, entryjs, RPROPS, SETUP)
board("TlsWide", "Security certificate", "Before the report", ewide, 1280, 860, entryjs, RPROPS, [("The certificate", {"screen": "tls"})])

# ---------------------------------------------------------------- the autodo app on Android: its own screens around the server's frontend
androidjs = open("android.js").read()
def appbody():
    Q = "margin: 0; font-weight: 600; font-size: 34px; line-height: 1.05; letter-spacing: -0.02em"
    P = "margin: 0; font-size: 17px; line-height: 1.42"
    solid = lambda label, click=None, href=None: (f'<a class="h-hl" href="{href}" ' if href else f'<button class="h-hl" onClick="{{{{{click}}}}}" ') + f'style="align-self: flex-start; background: {{{{act}}}}; color: {{{{actText}}}}; --il: {{{{solidLine}}}}; --io: {{{{solidOp}}}}; border: 0; border-radius: 12px; padding: 12px 18px; min-height: 48px; box-sizing: border-box; font-weight: 600; font-size: 16px; text-decoration: none; display: inline-flex; align-items: center; gap: 8px">{label}' + ('</a>' if href else '</button>')
    quiet = lambda label, click: f'<button onClick="{{{{{click}}}}}" style="align-self: flex-start; background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 2px; min-height: 44px; font-size: 16px; text-decoration: underline">{label}</button>'
    field = lambda label, value: f'<label style="display: flex; flex-direction: column; gap: 6px"><span style="{M}">{label}</span><input type="url" value="{value}" style="font: inherit; font-size: 17px; color: {{{{ink}}}}; background: {{{{sheet}}}}; border: 2px solid {{{{ink}}}}; border-radius: 12px; padding: 10px 12px; min-height: 48px; box-sizing: border-box; width: 100%"></label>'
    status = '<div aria-hidden="true" style="display: flex; justify-content: space-between; padding: 10px 22px 0; font-family: system-ui, sans-serif; font-size: 13px; font-weight: 600">9:41<span>▾ ▴ ▮</span></div>'
    word = '<div style="padding: 14px 24px 0"><span style="font-weight: 600; font-size: 22px; letter-spacing: -0.02em">autodo</span></div>'
    cam = '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 7.5c0-1 .8-1.8 1.8-1.8h2l1.4-2h3.6l1.4 2h2c1 0 1.8.8 1.8 1.8v7.2c0 1-.8 1.8-1.8 1.8H4.8C3.8 16.5 3 15.7 3 14.7z"/><circle cx="10" cy="10.8" r="3"/></svg>'
    qr = QR
    page = lambda inner: f'<div style="display: flex; flex-direction: column; gap: 18px; padding: 40px 24px 32px">{inner}</div>'
    row = lambda title, line, link="": f'<div style="display: flex; flex-direction: column; gap: 4px; padding: 14px 0; border-bottom: 1px solid {{{{ink}}}}"><div style="font-size: 17px; font-weight: 500">{title}</div><div style="font-size: 15px; line-height: 1.4; opacity: .85">{line}</div>{link}</div>'
    policy = '<a href="https://autodo.now/docs/privacy/" target="_blank" rel="noreferrer" style="color: {{ink}}; font-size: 15px; padding: 10px 0; display: inline-block">Privacy policy</a>'
    return f"""{status}
  <sc-if value="{{{{isConnect}}}}" hint-placeholder-val="{{{{true}}}}">{word}{page(f'''
      <h1 style="{Q}">Connect to your autodo</h1>
      <p style="{P}">On a computer, open autodo, go to Your profile and choose Add a phone. Then scan the code it shows.</p>
      {solid(cam + "Scan the code", "toScan")}
      {quiet("Type the address instead", "toType")}
      <p style="margin: 8px 0 0; font-size: 15px; line-height: 1.4; opacity: .85">Your phone has to reach autodo: at home, or from anywhere with Tailscale on.</p>
      {policy}''')}</sc-if>
  <sc-if value="{{{{isScan}}}}" hint-placeholder-val="{{{{false}}}}">
    <div style="position: absolute; inset: 0; background: #1A1A1A; color: #fff; font-family: system-ui, sans-serif; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 28px">
      <a href="LogIn.dc.html" aria-label="Connect with this code" style="padding: 26px; border: 3px solid #fff; border-radius: 24px; display: block">{qr(180)}</a>
      <p style="margin: 0; max-width: 280px; text-align: center; font-size: 16px; line-height: 1.4">Point the camera at the code in autodo.</p>
      <button onClick="{{{{toConnect}}}}" style="background: transparent; color: #fff; border: 2px solid #fff; border-radius: 12px; padding: 10px 18px; min-height: 44px; font-size: 16px">Cancel</button>
    </div>
  </sc-if>
  <sc-if value="{{{{isType}}}}" hint-placeholder-val="{{{{false}}}}">{word}{page(f'''
      <button onClick="{{{{toConnect}}}}" style="align-self: flex-start; background: transparent; color: {{{{ink}}}}; border: 0; padding: 8px 0; min-height: 44px; font-size: 16px; display: flex; align-items: center; gap: 6px">{BACK}Back</button>
      <h1 style="{Q}">Type the address</h1>
      <p style="{P}">The address you open autodo at, as autodo shows it under This installation.</p>
      {field("Address", "https://autodo.example-tailnet.ts.net")}
      <sc-if value="{{{{hasErr}}}}" hint-placeholder-val="{{{{false}}}}"><p role="alert" style="{P}; color: {{{{stamp}}}}; font-weight: 600">{{{{errText}}}}</p></sc-if>
      {solid("Connect" + ARROW, href="LogIn.dc.html")}''')}</sc-if>
  <sc-if value="{{{{isAway}}}}" hint-placeholder-val="{{{{false}}}}">{word}{page(f'''
      <h1 style="{Q}">I can't reach autodo</h1>
      <p style="{P}">autodo.example-tailnet.ts.net doesn't answer. Is Tailscale on, on this phone? And is the computer autodo runs on switched on?</p>
      {solid("Try again", href="LogIn.dc.html")}
      {quiet("Change the address", "toType")}''')}</sc-if>
  <sc-if value="{{{{isShare}}}}" hint-placeholder-val="{{{{false}}}}">
    <div style="position: absolute; inset: 0; background: #E9E9EE; font-family: system-ui, sans-serif; color: #1A1A1A">
      <div style="padding: 40px 20px; display: flex; flex-direction: column; gap: 10px; opacity: .5"><b style="font-size: 20px">Files</b><div style="background: #fff; border-radius: 12px; padding: 14px">scan-0412.pdf</div><div style="background: #fff; border-radius: 12px; padding: 14px">IMG_2031.jpg</div></div>
      <div role="dialog" aria-label="Share" style="position: absolute; left: 0; right: 0; bottom: 0; background: #fff; border-radius: 24px 24px 0 0; padding: 20px 20px 36px; display: flex; flex-direction: column; gap: 18px; box-shadow: 0 -6px 24px rgba(0,0,0,.15)">
        <div style="font-size: 15px">Sharing scan-0412.pdf</div>
        <div style="display: flex; justify-content: space-between">
          <button onClick="{{{{toMine}}}}" style="background: transparent; border: 0; padding: 0; display: flex; flex-direction: column; align-items: center; gap: 6px; font-size: 13px; color: inherit"><span style="width: 56px; height: 56px; border-radius: 16px; background: #1F2DBA; color: #FFF04D; display: flex; align-items: center; justify-content: center; font-family: Fraunces, Georgia, serif; font-weight: 700; font-size: 24px">a</span>autodo</button>
          {"".join(f'<span style="display: flex; flex-direction: column; align-items: center; gap: 6px; font-size: 13px"><span style="width: 56px; height: 56px; border-radius: 16px; background: {c}"></span>{n}</span>' for n, c in [("Gmail", "#F4C7C3"), ("Drive", "#C8E6C9"), ("Messages", "#BBDEFB")])}
        </div>
      </div>
    </div>
  </sc-if>
  <sc-if value="{{{{isMine}}}}" hint-placeholder-val="{{{{false}}}}">{word}{page(f'''
      <h1 style="{Q}">Put this in Papers?</h1>
      <div style="background: {{{{sheet}}}}; border-radius: 16px; padding: 14px 16px; display: flex; flex-direction: column; gap: 4px"><b style="font-size: 17px">scan-0412.pdf</b><span style="{M}">1 page · 240 KB</span></div>
      <sc-if value="{{{{notShared}}}}" hint-placeholder-val="{{{{true}}}}">
        <p style="{P}">It goes to the Inbox of Papers. I read it and file it like any other paper.</p>
        <div style="display: flex; align-items: center; gap: 16px">{solid("Put it in", "putIn")}{quiet("Cancel", "toConnect")}</div>
      </sc-if>
      <sc-if value="{{{{shared}}}}" hint-placeholder-val="{{{{false}}}}">
        <div style="display: flex; align-items: center; gap: 12px"><span class="a-thump" style="{H(STAMP)}; white-space: nowrap">Put in</span><span style="{P}">In the Inbox. I read it in a few minutes.</span></div>
        <a href="Papers.dc.html" style="color: {{{{ink}}}}; font-size: 16px">Open Papers</a>
      </sc-if>
      <p style="margin: 8px 0 0; font-size: 15px; line-height: 1.4; opacity: .85">Shared text, like a link or a message, opens Find or ask with that text in it.</p>''')}</sc-if>
  <sc-if value="{{{{isPhone}}}}" hint-placeholder-val="{{{{false}}}}">
    <div style="padding: 14px 20px 12px; display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid {{{{ink}}}}"><span style="{M}">autodo · This phone</span><a href="Today.dc.html" style="color: {{{{ink}}}}; font-size: 16px; padding: 6px 0">Back to autodo</a></div>
    <div style="padding: 18px 20px 32px; display: flex; flex-direction: column">
      <h1 style="margin: 0 0 8px; font-weight: 600; font-size: 30px; letter-spacing: -0.02em">This phone</h1>
      <p style="margin: 0 0 8px; font-size: 15px; line-height: 1.4; opacity: .85">Only in the app: the menu in autodo has This phone under Your profile.</p>
      {row("autodo is at", "https://autodo.example-tailnet.ts.net", quiet("Change", "toType"))}
      {row("Notifications", "{{notifyLine}}", '<button onClick="{{flipNotify}}" style="align-self: flex-start; background: transparent; color: {{ink}}; border: 0; padding: 6px 0; min-height: 40px; font-size: 15px; text-decoration: underline">{{notifyLabel}}</button>')}
      {row("Logged in as alex", "With the passkey on this phone: your fingerprint, face or screen lock.", '<a href="LogIn.dc.html" style="color: {{ink}}; font-size: 15px; padding: 6px 0">Log out</a>')}
      {row("The app", "Version 1.3.0. The screens come from your autodo, version 1.3.0.", policy)}
    </div>
  </sc-if>
  <sc-if value="{{{{isNote}}}}" hint-placeholder-val="{{{{false}}}}">
    <div style="position: absolute; inset: 0; background: linear-gradient(160deg, #2A2F6E, #0D1030); color: #fff; font-family: system-ui, sans-serif; padding: 70px 16px; display: flex; flex-direction: column; gap: 40px">
      <div style="text-align: center; font-size: 72px; font-weight: 300">07:42</div>
      <a href="{{{{noteHref}}}}" style="background: rgba(255,255,255,.92); color: #1A1A1A; border-radius: 22px; padding: 14px 16px; text-decoration: none; display: flex; gap: 12px; align-items: flex-start">
        <span aria-hidden="true" style="flex: 0 0 auto; width: 36px; height: 36px; border-radius: 10px; background: #1F2DBA; color: #FFF04D; display: flex; align-items: center; justify-content: center; font-family: Fraunces, Georgia, serif; font-weight: 700">a</span>
        <span style="display: flex; flex-direction: column; gap: 2px"><span style="font-size: 12px; opacity: .7">autodo · now</span><b style="font-size: 15px">{{{{noteTitle}}}}</b><span style="font-size: 14px">{{{{noteLine}}}}</span></span>
      </a>
      <p style="margin: 0; font-size: 13px; opacity: .7; text-align: center">No names, amounts or subjects in a notification: they show on the lock screen.</p>
    </div>
  </sc-if>"""
aphone = f"""<div style="width: 390px; height: 844px; position: relative; box-sizing: border-box; background: {{{{paper}}}}; color: {{{{ink}}}}; {FONT}; overflow: hidden">{appbody()}</div>"""
APP = [("Connect", {}), ("Scanning the code", {"screen": "scan"}), ("Type the address", {"screen": "type"}),
       ("Not https", {"screen": "type", "err": "http"}), ("Certificate not trusted", {"screen": "type", "err": "cert"}),
       ("Out of reach", {"screen": "away"}), ("Share to autodo", {"screen": "share"}), ("Putting it in Papers", {"screen": "mine"}),
       ("This phone", {"screen": "phone"}), ("Notification", {"screen": "note"}), ("Notification: locked", {"screen": "note", "note": "locked"})]
board("AndroidApp", "The Android app", "The Android app", aphone, 390, 844, androidjs, RPROPS, APP)

# ---------------------------------------------------------------- the kit (the app's component page at /gallery)
# The waiting mark (guidelines §4 Motion): ink loops drawn, wiped and drawn again; still with reduced motion.
SCRIB = '<svg class="a-scrib" width="136" height="40" viewBox="0 0 136 40" aria-hidden="true"><path pathLength="1" d="M2 30 C 12 30, 24 18, 20 10 C 17 4, 8 8, 10 18 C 12 28, 22 31, 28 30 C 36 30, 48 18, 44 10 C 41 4, 32 8, 34 18 C 36 28, 46 31, 52 30 C 60 30, 72 18, 68 10 C 65 4, 56 8, 58 18 C 60 28, 70 31, 76 30 C 84 30, 96 18, 92 10 C 89 4, 80 8, 82 18 C 84 28, 94 31, 100 30 C 108 30, 120 18, 116 10 C 113 4, 104 8, 106 18 C 108 28, 118 31, 124 30 C 128 29, 132 26, 134 22" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"></path></svg>'
# The small scribble on a busy button: the first three loops, half size, in the button's own ink.
MINI = '<svg class="a-scrib" width="39" height="16" viewBox="0 2 78 32" aria-hidden="true"><path pathLength="1" d="M2 30 C 12 30, 24 18, 20 10 C 17 4, 8 8, 10 18 C 12 28, 22 31, 28 30 C 36 30, 48 18, 44 10 C 41 4, 32 8, 34 18 C 36 28, 46 31, 52 30 C 60 30, 72 18, 68 10 C 65 4, 56 8, 58 18 C 60 28, 70 31, 76 30" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"></path></svg>'
BUSY = "cursor: progress; opacity: .6; scale: .96"
def kitpanel(name, paper, sheet, ink, stamp, edge):
    L = f"{M}; margin: 6px 0 0"
    night = ink != "#1F2DBA"
    hl, hlText = ("#3B45C4", "#FFF04D") if night else ("#FFF04D", "#1F2DBA")
    btn = lambda bg, fg, label, extra="": f'<button style="background: {bg}; color: {fg}; border: 0; border-radius: 12px; padding: 10px 16px; min-height: 44px; font-weight: 600; font-size: 15px; display: inline-flex; align-items: center; gap: 8px; {extra}">{label}</button>'
    quiet = lambda label, extra="": f'<button style="background: transparent; color: {ink}; border: 0; padding: 6px 2px; font-size: 15px; text-decoration: underline; {extra}">{label}</button>'
    pill = lambda label, on, extra="": f'<span style="border: 2px solid {ink}; border-radius: 999px; padding: 6px 14px; font-size: 15px; font-weight: 500; background: {ink if on else "transparent"}; color: {sheet if on else ink}; {extra}">{label}</span>'
    stampw = lambda w: f'<span style="{STAMP}; color: {stamp}; border: 2px solid {stamp}">{w}</span>'
    il, io, sl, so = ("#FFF04D", "0", "currentColor", "1") if night else ("currentColor", "1", "#FFF04D", "0")
    solid = f"--il: {sl}; --io: {so}"
    return f"""<section aria-label="{name}" style="flex: 1 1 0; background: {paper}; color: {ink}; --il: {il}; --io: {io}; border-radius: 18px; padding: 24px; display: flex; flex-direction: column; gap: 12px">
  <div style="{M}">{name}</div>
  <h1 style="margin: 0; font-weight: 600; font-size: 48px; line-height: 1; letter-spacing: -0.02em"><mark style="background: linear-gradient({hl}, {hl}) no-repeat 0 85% / 100% 62%; color: {hlText}; padding: 0 8px; border-radius: 4px">Mostly clear.</mark></h1>
  <p style="margin: 0; font-size: 17px; font-weight: 500">Two small things today, then you're free.</p>
  <div style="{L}">Buttons: normal, hover, pressed, disabled</div>
  <div style="display: flex; flex-wrap: wrap; gap: 10px; align-items: center">{btn(ink, sheet, "I've paid it")}{btn("#0E1670" if ink == "#1F2DBA" else "#FFFFFF", sheet, "Hover")}{btn(ink, sheet, "Pressed", "scale: .96")}{btn(ink, sheet, "Disabled", "opacity: .45")}</div>
  <div style="display: flex; flex-wrap: wrap; gap: 10px; align-items: center">{btn(sheet, ink, "How to sign" + ARROW, f"outline: 2px solid {ink}; outline-offset: -2px")}{btn(paper, ink, "Hover" + ARROW, f"outline: 2px solid {ink}; outline-offset: -2px")}{quiet("Later")}{quiet("Hover", "opacity: .8")}</div>
  <div style="display: flex; flex-wrap: wrap; gap: 10px; align-items: center"><span style="border: 2px solid {ink}; border-radius: 12px; padding: 10px 16px; font-weight: 600; font-size: 15px">Later</span><span style="background: {sheet}; border: 2px solid {ink}; border-radius: 12px; padding: 10px 14px; font-weight: 600; font-size: 15px">Next week</span><span style="outline: 3px solid {ink}; outline-offset: 2px; border-radius: 12px; padding: 10px 16px; font-weight: 600; font-size: 15px">Focus ring</span></div>
  <div style="{L}">With an icon: yellow-lined on a solid button by day, ink-lined on a light one</div>
  <div style="display: flex; flex-wrap: wrap; gap: 10px; align-items: center">{btn(ink, sheet, ico(I_CHECK, 18) + "I've paid it", solid)}{btn(sheet, ink, ico(I_CAL, 18) + "Add to calendar" + ARROW, f"outline: 2px solid {ink}; outline-offset: -2px")}{quiet(ico(I_WITH, 17) + "Match a paper", "display: inline-flex; align-items: center; gap: 8px")}</div>
  <div style="{L}">Busy: pressed in and faded at once, after 0.4s a small scribble, until the press is done</div>
  <div style="display: flex; flex-wrap: wrap; gap: 10px; align-items: center">{btn(ink, sheet, "Add a passkey" + MINI, BUSY)}{btn(sheet, ink, "Log in with a passkey" + MINI, f"{BUSY}; outline: 2px solid {ink}; outline-offset: -2px")}{quiet("Remove" + MINI, f"display: inline-flex; align-items: center; gap: 8px; text-decoration: none; {BUSY}")}</div>
  <div style="{L}">Pills, tabs and the paper choice</div>
  <div style="display: flex; flex-wrap: wrap; gap: 6px">{pill("Needs you 3", True)}{pill("For reading 4", False)}{pill("Hover", False, f"background: {sheet}")}{pill("2026", True, "font-family: 'DM Mono', monospace; font-size: 12px; text-transform: uppercase")}{pill("Mint", True, "background: #CFF3DD; color: #1F2DBA")}</div>
  <div style="display: flex; gap: 4px; border-bottom: 2px solid {ink}"><span style="background: {ink}; color: {sheet}; border-radius: 12px 12px 0 0; padding: 10px 14px; {M}">Needs you 3</span><span style="padding: 10px 14px; {M}">For reading 4</span></div>
  <div style="{L}">Stamps</div>
  <div style="display: flex; flex-wrap: wrap; gap: 10px; align-items: center">{"".join(stampw(w) for w in ["Done", "Paid", "Put away", "Put back", "Later", "Noted", "Fixed", "Connected", "Saved"])}</div>
  <div style="{L}">Cards: area edge, hover, open</div>
  <div style="background: {sheet}; border-radius: 14px; border-left: 6px solid {edge}; padding: 12px 14px"><b>Sign the daycare renewal</b><div style="font-size: 15px">Due Friday. Sign it in the parent portal.</div></div>
  <div style="background: {sheet}; border-radius: 14px; outline: 2px solid {ink}; padding: 12px 14px"><b>Studio Vos</b><div style="font-size: 15px">Open in the side sheet: the full ink ring.</div></div>
  <div style="{L}">Done line, and lines that say how it went</div>
  <div style="display: flex; align-items: center; gap: 10px">{stampw("Paid")}<span style="flex: 1">Dentist bill paid.</span>{quiet("Undo")}</div>
  <div style="{L}">Waiting: the one mark that loops, until the page is there</div>
  <div role="status" style="display: flex; align-items: center; gap: 14px">{SCRIB}<span style="font-size: 16px; font-weight: 500">I'm adding it up.</span></div>
  <p role="alert" style="margin: 0; font-size: 15px; color: {stamp}; font-weight: 600">That didn't work on my side, and nothing was changed. Try again.</p>
  <div style="{L}">Find or ask</div>
  <label style="display: flex; align-items: center; gap: 10px; background: {sheet}; border-radius: 14px; padding: 0 14px; min-height: 48px">{SEARCH}<span style="opacity: .6">Find in mail, or ask</span></label>
</section>"""
kitjs = "class Component extends DCLogic {\n  renderVals() { return { iconLine: 'currentColor', iconOp: '1' }; }\n}\n"
kitboard = f"""<div style="min-height: 100vh; box-sizing: border-box; background: #FFF; {FONT}; padding: 32px; display: flex; flex-direction: column; gap: 20px">
  <h1 style="margin: 0; font-size: 32px; font-weight: 600; color: #1F2DBA">The kit</h1>
  <p style="margin: 0; font-size: 16px; color: #1F2DBA">The app's component page at /gallery, as a board: every piece in its states, light and night. The page in the app adds a switch that forces hover, focus and pressed, large text, every paper and replay buttons for the motion.</p>
  <div style="display: flex; gap: 20px; align-items: flex-start">{kitpanel("Light, pink", "#FFDDE4", "#FFF6F7", "#1F2DBA", "#C2271D", "#2FC27D")}{kitpanel("Night", "#121750", "#1C2370", "#FFDDE4", "#FF9A90", "#4A9DFF")}</div>
</div>"""
board("Kit", "The kit (component page)", "The kit", kitboard, 1280, 1330, kitjs, RPROPS)

# ---------------------------------------------------------------- the canvas layout
# One row per group, labelled; phone boards first, then the wide ones. canvas.py merges this into the live canvas.json.
GAP, ROW = 80, 220
layout, notes, y = {}, {}, 0
groups = list(dict.fromkeys(b["group"] for b in BOARDS))
for n, g in enumerate(groups):
    row = sorted((b for b in BOARDS if b["group"] == g), key=lambda b: b["w"])
    notes[f"proto-{n}"] = {"kind": "title1", "page": "proto", "text": g, "x": 0, "y": y - 120, "w": 400, "maxW": 1330}
    x = 0
    for b in row:
        layout[b["file"]] = {"page": "proto", "title": b["title"], "x": x, "y": y, "w": b["w"], "h": b["h"], "is_interactive": True,
                             **({"radius": 36} if b["w"] < 600 else {"expand": "fill"})}
        x += b["w"] + GAP
    y += max(b["h"] for b in row) + ROW
json.dump({"boards": layout, "notes": notes, "order": [b["file"] for b in BOARDS]}, open(out + "/proto-layout.json", "w"), indent=1)
